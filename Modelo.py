import os
from datetime import datetime
import sqlite3
import cv2
import numpy as np
import pydicom
import nibabel as nib
import pandas as pd
import scipy.io as sio

class BaseDatos:
    def __init__(self, nombre_bd="proyecto_bio.db"):
        self.nombre_bd = nombre_bd
        self.crear_tablas()

    def conectar(self):
        return sqlite3.connect(self.nombre_bd)

    def crear_tablas(self):
        conn = self.conectar()
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario TEXT UNIQUE,
                password TEXT,
                nombre TEXT,
                rol TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS ingresos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                usuario_id INTEGER,
                nombre TEXT,
                rol TEXT,
                fecha TEXT,
                hora TEXT
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS imagenes_dicom (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                paciente TEXT,
                modalidad TEXT,
                filas INTEGER,
                columnas INTEGER,
                voxel_alto REAL,
                voxel_ancho REAL,
                voxel_largo REAL,
                dimensiones TEXT
            )
        """)
        # Usuarios iniciales de prueba
        cur.execute("""
            INSERT OR IGNORE INTO usuarios (usuario, password, nombre, rol)
            VALUES ('img', '123', 'Usuario Imagenes', 'imagenes')
        """)
        cur.execute("""
            INSERT OR IGNORE INTO usuarios (usuario, password, nombre, rol)
            VALUES ('sen', '123', 'Usuario Senales', 'senales')
        """)
        conn.commit()
        conn.close()

    def validar_usuario(self, usuario, password):
        conn = self.conectar()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, nombre, rol FROM usuarios
            WHERE usuario = ? AND password = ?
        """, (usuario, password))
        fila = cur.fetchone()

        if fila is None:
            conn.close()
            return None

        uid, nombre, rol = fila
        ahora = datetime.now()
        fecha = ahora.strftime("%Y-%m-%d")
        hora = ahora.strftime("%H:%M:%S")

        cur.execute("""
            INSERT INTO ingresos (usuario_id, nombre, rol, fecha, hora)
            VALUES (?, ?, ?, ?, ?)
        """, (uid, nombre, rol, fecha, hora))
        conn.commit()
        conn.close()

        return {
            "id": uid,
            "nombre": nombre,
            "rol": rol,
            "fecha": fecha,
            "hora": hora,
        }

    def guardar_dicom(self, datos):
        conn = self.conectar()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO imagenes_dicom (
                paciente, modalidad, filas, columnas,
                voxel_alto, voxel_ancho, voxel_largo, dimensiones
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datos.get("paciente", ""),
            datos.get("modalidad", ""),
            datos.get("filas", 0),
            datos.get("columnas", 0),
            datos.get("voxel_alto", 0.0),
            datos.get("voxel_ancho", 0.0),
            datos.get("voxel_largo", 0.0),
            str(datos.get("dimensiones", "")),
        ))
        conn.commit()
        conn.close()
    def registrar_usuario(self, usuario, password, nombre, rol):
        conn = self.conectar()
        try:
            conn.execute(
                "INSERT INTO usuarios (usuario, password, nombre, rol) VALUES (?, ?, ?, ?)",
                (usuario, password, nombre, rol),
            )
            conn.commit()
            return True, f"Usuario '{usuario}' registrado correctamente"
        except sqlite3.IntegrityError:
            return False, f"El usuario '{usuario}' ya existe, elige otro"
        finally:
            conn.close()

# ======================= MODULO IMAGENES =======================
PLANOS = ("transversal", "coronal", "sagital")
TIPOS = {"Binary": cv2.THRESH_BINARY, "Binary_inv": cv2.THRESH_BINARY_INV,
         "Trunc": cv2.THRESH_TRUNC, "ToZero": cv2.THRESH_TOZERO,
         "ToZero_inv": cv2.THRESH_TOZERO_INV}


def normalizar(img):
    """Lleva cualquier imagen al rango 0-255 (uint8)."""
    img = img.astype(np.float32)
    minimo = img.min()
    maximo = img.max()
    if maximo == minimo:                      # imagen de un solo tono (evita dividir por cero)
        return np.zeros(img.shape, np.uint8)
    img = (img - minimo) / (maximo - minimo) * 255
    return img.astype(np.uint8)


class VolumenImagen:
    def __init__(self, ruta):
        self.ruta = ruta
        self.paciente, self.modalidad = "N/A", "IMG"
        self.voxel = (1.0, 1.0, 1.0)      # alto, ancho, largo (mm)
        self.base = "transversal"          # plano en que se adquirieron los cortes
        self._cargar(ruta)                 # llena self.matriz (cortes, filas, columnas)

        if self.matriz.dtype not in (np.uint8, np.uint16, np.int16, np.float32):
            self.matriz = self.matriz.astype(np.float32)
#tamaño duplicado cortes
        cortes = []
        for corte in self.matriz:
            cortes.append(cv2.resize(corte, None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR))
        self.volumen = np.stack(cortes)
        self.voxel_esc = (self.voxel[0] / 2, self.voxel[1] / 2, self.voxel[2])
        self.activo = self.volumen         # volumen que se muestra (rotado o no)

    # carga
    def _cargar(self, ruta):
        if os.path.isdir(ruta):
            self._cargar_dicom(ruta)
        elif ruta.lower().endswith((".nii", ".nii.gz")):
            nii = nib.load(ruta)
            datos = np.asanyarray(nii.dataobj).astype(np.float32)
            self.matriz = np.transpose(datos, (2, 1, 0))[:, ::-1, :]
            z = nii.header.get_zooms()
            self.voxel = (float(z[1]), float(z[0]), float(z[2]))
            self.modalidad = "NIFTI"
        else: 
            img = cv2.imdecode(np.fromfile(ruta, np.uint8), cv2.IMREAD_GRAYSCALE)
            if img is None:
                raise ValueError("No se pudo leer la imagen")
            self.matriz = img[np.newaxis]

    def _cargar_dicom(self, carpeta):
        lista = []
        for raiz, _, nombres in os.walk(carpeta):
            lista += [pydicom.dcmread(os.path.join(raiz, n)) for n in nombres
                      if n.lower().endswith(".dcm")]
        if not lista:
            raise ValueError("No hay archivos .dcm en la carpeta")
        f, c = lista[0].Rows, lista[0].Columns
        lista = [d for d in lista if (d.Rows, d.Columns) == (f, c)]
        lista.sort(key=self._posicion)

        d = lista[0]
        self.paciente, self.modalidad = str(d.PatientName), str(d.Modality)
        esp = d.PixelSpacing
        self.voxel = (float(esp[0]), float(esp[1]), float(getattr(d, "SliceThickness", 1.0)))
        try:  
            o = np.array(d.ImageOrientationPatient, float)
            normal = np.abs(np.cross(o[:3], o[3:]))
            self.base = ("sagital", "coronal", "transversal")[int(np.argmax(normal))]
        except AttributeError:
            pass
        self.matriz = np.stack([x.pixel_array for x in lista])
        
# ordena por posicion real
    def _posicion(self, d):  
        try:
            o = np.array(d.ImageOrientationPatient, float)
            return float(np.dot(np.cross(o[:3], o[3:]), np.array(d.ImagePositionPatient, float)))
        except AttributeError:
            return float(getattr(d, "InstanceNumber", 0))

    # Planos
    def _eje(self, plano):
        resto = [p for p in PLANOS if p != self.base]
        return {self.base: 0, resto[0]: 1, resto[1]: 2}[plano]

    def num_cortes(self, plano):
        return self.activo.shape[self._eje(plano)]

    def obtener_corte(self, plano, i):
        n = self.num_cortes(plano)
        if not 0 <= i < n:
            raise ValueError(f"El corte debe estar entre 1 y {n}")
        e, v = self._eje(plano), self.activo
        img = v[i] if e == 0 else (v[:, i, :] if e == 1 else v[:, :, i])
        img = normalizar(img)
        if e != 0 and self.base == "transversal":
            img = img[::-1].copy()               # cabeza arriba
        return img

    def extension(self, plano, img):
        """extent de imshow en mm: asi cada pixel respeta el tamaño real (aspect)."""
        mm_f, mm_c, mm_z = self.voxel_esc
        mm_alto, mm_ancho = {0: (mm_f, mm_c), 1: (mm_z, mm_c), 2: (mm_z, mm_f)}[self._eje(plano)]
        return [0, img.shape[1] * mm_ancho, img.shape[0] * mm_alto, 0]   # izq, der, abajo, arriba

    
    def corregir_angulo(self, grados):
        if grados == 0:
            self.activo = self.volumen
            return
        n, f, c = self.volumen.shape
        M = cv2.getRotationMatrix2D((c / 2, f / 2), grados, 1)
        fondo = float(self.volumen.min())
        self.activo = np.stack([cv2.warpAffine(s, M, (c, f), borderValue=fondo) for s in self.volumen])

    def ecualizar(self, plano, i):
        antes = self.obtener_corte(plano, i)    
        return antes, cv2.equalizeHist(antes)

    def binarizar(self, plano, i, umbral, kernel, tipo):
        img = self.obtener_corte(plano, i)
        _, binaria = cv2.threshold(img, umbral, 255, TIPOS[tipo])
        tam = max(1, int(kernel))                 
        kernel = np.ones((tam, tam), np.uint8)
        return cv2.morphologyEx(binaria, cv2.MORPH_OPEN, kernel)

    # info
    def datos(self):  # Para el QTableWidget
        n, f, c = self.matriz.shape
        a, l, g = self.voxel
        return [("Paciente", self.paciente), ("Modalidad", self.modalidad),
                ("Filas", f), ("Columnas", c), ("Cortes", n),
                ("Voxel alto (mm)", a), ("Voxel ancho (mm)", l), ("Voxel largo (mm)", g),
                ("Tamaño escalado x2", self.volumen.shape),
                ("Voxel escalado alto/ancho (mm)", f"{self.voxel_esc[0]:.3f} / {self.voxel_esc[1]:.3f}")]

    def registro(self): 
        n, f, c = self.matriz.shape
        return {"paciente": self.paciente, "modalidad": self.modalidad, "filas": f, "columnas": c,
                "voxel_alto": self.voxel[0], "voxel_ancho": self.voxel[1],
                "voxel_largo": self.voxel[2], "dimensiones": self.matriz.shape,
                "ruta": self.ruta}


# Módulo de CSV
class Abrir_csv:
    """Modelo del módulo de señales CSV: solo carga y calcula, no dibuja nada."""

    def __init__(self, nombre_archivo):
        try:
            df = pd.read_csv(nombre_archivo)
        except FileNotFoundError:
            raise FileNotFoundError(f"Error, archivo {nombre_archivo} no encontrado.")
        except (pd.errors.EmptyDataError, pd.errors.ParserError):
            raise ValueError(f"Error, el archivo {nombre_archivo} no es un CSV válido.")

        for columna in ("time_ms", "condition"):
            if columna not in df.columns:
                raise ValueError(f"Error, el archivo no tiene la columna {columna}.")

        self.__nombre = nombre_archivo
        self.__df = df.set_index("time_ms")
        self.__condiciones = []
        for c in self.__df.loc[:, "condition"].dropna():
            if int(c) not in self.__condiciones:
                self.__condiciones.append(int(c))
        self.__condiciones.sort()

    def ver_nombre(self):
        return self.__nombre

    def ver_dataframe(self):
        return self.__df.copy()

    def ver_canales(self):
        canales = []
        for c in self.__df.columns:
            if c != "subject" and c != "condition":
                canales.append(c)
        return canales

    def ver_condiciones(self):
        return list(self.__condiciones)

    def ver_forma(self):
        # (filas, columnas) contando también time_ms, que es el índice
        return self.__df.shape[0], self.__df.shape[1] + 1

    # Equivalente a df.info(): por cada columna, cuántos datos no nulos tiene y de qué tipo es
    def ver_info(self):
        tabla = self.__df.reset_index()
        info = []
        for c in tabla.columns:
            info.append((c, int(tabla[c].count()), str(tabla[c].dtype)))
        return info

    def ver_describe(self):
        return self.__df.describe()

    # Filas de una condición (el índice es el tiempo en ms)
    def datos_condicion(self, condicion):
        if condicion not in self.__condiciones:
            raise ValueError("Error, la condición elegida no existe en el archivo")
        return self.__df.loc[self.__df.loc[:, "condition"] == condicion]

    def serie_canal(self, condicion, canal):
        if canal not in self.ver_canales():
            raise ValueError(f"Error, el canal {canal} no existe en el archivo")
        return self.datos_condicion(condicion).loc[:, canal]

    # Diferencia interhemisférica: canal izquierdo - canal derecho (en µV)
    def diferencia_interhemisferica(self, condicion, canal_izq, canal_der):
        if canal_izq == canal_der:
            raise ValueError("Error, debe elegir dos canales diferentes")
        izquierdo = self.serie_canal(condicion, canal_izq)
        derecho = self.serie_canal(condicion, canal_der)
        return izquierdo.sub(derecho)

    def __str__(self):
        filas, columnas = self.ver_forma()
        return f"Archivo CSV: {self.__nombre} ({filas} filas x {columnas} columnas)"


# Módulo de MAT
#frecuencia de muestreo de las senales
FS = 250
MENSAJE_NO_ARREGLO = "No es un arreglo, vuelva a intentarlo"
OPERACIONES = {"suma": "µV", "resta": "µV", "multiplicacion": "µV^4"}

class ArchivoMat:
    def __init__(self):
        self.__datos = {}        #diccionario que devuelve loadmat
        self.__llave = ''        #llave seleccionada
        self.__senal = None      #arreglo original de la llave
        self.__senal_2d = None   #arreglo despues del reshape

    #carga el archivo y devuelve un mensaje para la vista
    def cargar(self, ruta):
        try:
            self.__datos = sio.loadmat(ruta)
        except Exception:
            self.__datos = {}
            return False, "No se pudo leer el archivo .mat"
        #cada vez que se carga un archivo nuevo se reinicia lo anterior
        self.__llave = ''
        self.__senal = None
        self.__senal_2d = None
        return True, "Archivo cargado"

    #devuelve las llaves sin las de matlab que empiezan con __
    def verLlaves(self):
        return [llave for llave in self.__datos if not llave.startswith('__')]

    #verifica que la llave corresponda a un arreglo numerico
    def es_arreglo(self, llave):
        if llave not in self.__datos:
            return False
        valor = self.__datos[llave]
        #debe ser ndarray, numerico (no texto, ni struct, ni celda) y no vacio
        return (isinstance(valor, np.ndarray)
                and np.issubdtype(valor.dtype, np.number)
                and valor.ndim >= 1
                and valor.size > 0)

    #selecciona una llave: si no es arreglo devuelve el mensaje exacto
    def seleccionar_llave(self, llave):
        if not self.es_arreglo(llave):
            self.__llave = ''
            self.__senal = None
            self.__senal_2d = None
            return False, MENSAJE_NO_ARREGLO
        self.__llave = llave
        self.__senal = self.__datos[llave]
        self.__senal_2d = None
        return True, "Llave seleccionada: " + llave

    def verForma(self):
        if self.__senal is None:
            return None
        return self.__senal.shape

    def verForma2D(self):
        if self.__senal_2d is None:
            return None
        return self.__senal_2d.shape

    #pasa la senal a 2D (canales x puntos) como en la clase 21
    def reshape_2d(self):
        if self.__senal is None:
            return False, "Primero seleccione una llave valida"
        datos = self.__senal.astype(np.float64)
        if datos.ndim == 1:
            #un solo canal: queda como una fila
            self.__senal_2d = datos.reshape(1, datos.shape[0])
        elif datos.ndim == 2:
            #ya esta en 2D, no se cambia
            self.__senal_2d = datos
        else:
            #3D (canales, puntos, ensayos): se pegan los ensayos uno tras otro
            sensores = datos.shape[0]
            self.__senal_2d = np.reshape(datos, (sensores, -1), order='F')
        return True, "Senal en 2D con forma " + str(self.__senal_2d.shape)

    #numero de canales y de puntos de la senal 2D (para configurar la vista)
    def verCanales(self):
        return 0 if self.__senal_2d is None else self.__senal_2d.shape[0]

    def verPuntos(self):
        return 0 if self.__senal_2d is None else self.__senal_2d.shape[1]

    #opera los 4 canales en el rango [inicio, fin)
    def operar_canales(self, operacion, canales, inicio, fin):
        #1 validaciones
        if self.__senal_2d is None:
            return False, "Primero pase la senal a 2D"
        if operacion not in OPERACIONES:
            return False, "Seleccione una operacion (suma, resta o multiplicacion)"
        if len(canales) != 4:
            return False, "Debe seleccionar 4 canales"
        num_canales = self.__senal_2d.shape[0]
        for c in canales:
            if c < 0 or c >= num_canales:
                return False, "Los canales deben estar entre 0 y " + str(num_canales - 1)
        puntos = self.__senal_2d.shape[1]
        if inicio < 0 or fin > puntos or inicio >= fin:
            return False, ("El rango debe cumplir 0 <= minimo < maximo <= "
                           + str(puntos))
        #2 se recorta el segmento (copia para no modificar el original)
        senales = self.__senal_2d[canales, inicio:fin].copy()
        #3 se aplica la operacion
        if operacion == "suma":
            resultado = senales[0] + senales[1] + senales[2] + senales[3]
        elif operacion == "resta":
            resultado = senales[0] - senales[1] - senales[2] - senales[3]
        else:
            resultado = senales[0] * senales[1] * senales[2] * senales[3]
        #4 eje de tiempo en segundos
        tiempo = np.arange(inicio, fin) / FS
        info = {"tiempo": tiempo, "canales": canales, "senales": senales,
                "resultado": resultado, "operacion": operacion,
                "unidad": OPERACIONES[operacion], "llave": self.__llave}
        return True, info

    #promedio y desviacion estandar de la matriz 3D ORIGINAL a lo largo de dos ejes
    def estadisticas(self, eje_1, eje_2):
        #1 validaciones
        if self.__senal is None:
            return False, "Primero seleccione una llave valida"
        if self.__senal.ndim != 3:
            return False, ("Esta opcion necesita una matriz 3D y la llave elegida tiene "
                           + str(self.__senal.ndim) + " dimension(es)")
        if eje_1 == eje_2:
            return False, "Elija dos ejes diferentes"
        #2 se calcula sobre la matriz original (no se modifica)
        ejes = (eje_1, eje_2)
        promedio = np.mean(self.__senal, axis=ejes, dtype=np.float64)
        desviacion = np.std(self.__senal, axis=ejes, dtype=np.float64)
        info = {"promedio": promedio, "desviacion": desviacion,
                "forma": promedio.shape, "ejes": ejes, "llave": self.__llave}
        return True, info