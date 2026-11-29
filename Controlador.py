from Modelo import VolumenImagen
from Modelo import Abrir_csv
from Modelo import ArchivoMat

class Coordinador:
    def __init__(self, modelo, v_bienvenida, v_login, v_menu_img, v_menu_sen, v_registro):
        self._modelo = modelo
        self._v_bienvenida = v_bienvenida
        self._v_login = v_login
        self._v_menu_img = v_menu_img
        self._v_menu_sen = v_menu_sen
        self._v_registro = v_registro

        self.ventana_imagenes = None
        self.ventana_csv = None
        self.ventana_mat = None

    def iniciar(self):
        self._v_bienvenida.show()

    def mostrar_login(self):
        self._v_bienvenida.hide()
        self._v_login.limpiar()
        self._v_login.show()

    def volver_bienvenida(self):
        self._v_menu_img.hide()
        self._v_menu_sen.hide()
        for ventana in (self.ventana_imagenes, self.ventana_csv, self.ventana_mat):
            if ventana is not None:
                ventana.hide()
        self._v_bienvenida.show()

    def login(self, usuario, password):
        datos = self._modelo.validar_usuario(usuario, password)
        if datos is None:
            self._v_login.mensaje("Usuario o contraseña incorrectos", error=True)
            return

        self._v_login.hide()
        if datos["rol"] == "imagenes":
            self._v_menu_img.poner_datos_usuario(datos)
            self._v_menu_img.show()
        elif datos["rol"] == "senales":
            self._v_menu_sen.poner_datos_usuario(datos)
            self._v_menu_sen.show()

    def abrir_registro(self):
        self._v_registro.limpiar()
        self._v_registro.exec()

    def registrar(self, nombre, usuario, password, confirmar, rol):
        nombre, usuario = nombre.strip(), usuario.strip()
        if not nombre or not usuario or not password:
            self._v_registro.mensaje("Completa todos los campos", error=True)
            return
        if password != confirmar:
            self._v_registro.mensaje("Las contraseñas no coinciden", error=True)
            return
        if len(password) < 4:
            self._v_registro.mensaje("La contraseña debe tener al menos 4 caracteres", error=True)
            return

        guardado, texto = self._modelo.registrar_usuario(usuario, password, nombre, rol)
        if not guardado:
            self._v_registro.mensaje(texto, error=True)
            return

        self._v_registro.mensaje(texto)
        self._v_registro.accept()  # cierra el formulario
        self._v_login.poner_usuario(usuario)  # deja listo el login para entrar

    def abrir_ventana_imagenes(self):
        if self.ventana_imagenes is not None:
            self.ventana_imagenes.show()
        else:
            QMessageBox_info = getattr(self._v_menu_img, "lbl_usuario", None)
            if QMessageBox_info is None:
                print("Módulo de imágenes pendiente por conectar.")

    def abrir_ventana_csv(self):
        if self.ventana_csv is not None:
            self.ventana_csv.show()

    def abrir_ventana_mat(self):
        if self.ventana_mat is not None:
            self.ventana_mat.show()

# Imágenes

class ControladorImagenes:
    def __init__(self, bd):
        self._bd = bd          
        self._vol = None       

    def hay_volumen(self):
        return self._vol is not None

    def cargar(self, ruta):
        self._vol = VolumenImagen(ruta)
        # registro en la base de datos
        self._bd.guardar_dicom(self._vol.registro())     
        return self._vol.datos()

    def num_cortes(self, plano):
        return self._vol.num_cortes(plano)

    def corte(self, plano, i):
        img = self._vol.obtener_corte(plano, i)
        return img, self._vol.extension(plano, img)

    def rotar(self, grados):
        self._vol.corregir_angulo(grados)

    def ecualizar(self, plano, i):
        antes, despues = self._vol.ecualizar(plano, i)
        return antes, despues, self._vol.extension(plano, antes)

    def binarizar(self, plano, i, umbral, kernel, tipo):
        img = self._vol.binarizar(plano, i, umbral, kernel, tipo)
        return img, self._vol.extension(plano, img)


# Módulo del CSV
class ControladorCSV:
    """Controlador del módulo de señales CSV: lleva los pedidos de la vista al modelo y devuelve el resultado."""

    def __init__(self, vista, ventana_menu=None):
        self.__vista = vista
        self.__menu = ventana_menu      # menú de señales, al que se vuelve con "Volver"
        self.__archivo = None           # objeto Abrir_csv cargado actualmente
        vista.asignarControlador(self)

    def cargar_csv(self, ruta):
        try:
            archivo = Abrir_csv(ruta)
        except (FileNotFoundError, ValueError) as error:
            self.__vista.mensaje(str(error), error=True)
            return
        self.__archivo = archivo
        self.__vista.mostrar_archivo(ruta, archivo.ver_forma(), archivo.ver_canales(),
                                     archivo.ver_condiciones(), archivo.ver_info(), archivo.ver_describe())

    def graficar(self, condicion, canal, canal_x, canal_y):
        if not self.__hay_archivo():
            return
        try:
            serie = self.__archivo.serie_canal(condicion, canal)
            datos_x = self.__archivo.serie_canal(condicion, canal_x)
            datos_y = self.__archivo.serie_canal(condicion, canal_y)
        except ValueError as error:
            self.__vista.mensaje(str(error), error=True)
            return
        self.__vista.dibujar_condicion(condicion, canal, serie.index, serie.values,
                                       canal_x, datos_x.values, canal_y, datos_y.values)

    def graficar_diferencia(self, condicion, canal_izq, canal_der):
        if not self.__hay_archivo():
            return
        try:
            diferencia = self.__archivo.diferencia_interhemisferica(condicion, canal_izq, canal_der)
        except ValueError as error:
            self.__vista.mensaje(str(error), error=True)
            return
        self.__vista.dibujar_diferencia(condicion, canal_izq, canal_der, diferencia.index, diferencia.values)

    def volver(self):
        self.__vista.hide()
        if self.__menu is not None:
            self.__menu.show()

    def __hay_archivo(self):
        if self.__archivo is None:
            self.__vista.mensaje("Primero cargue un archivo CSV.", error=True)
            return False
        return True


# Módulo mat
class CoordinadorMat(object):
    #como el coordinador enlaza el modelo con la vista debe
    #tener acceso a objetos de ambas clases
    def __init__(self, vista, archivo,menu=None):
        self.__mi_vista = vista
        self.__mi_archivo = archivo
        self.__menu = menu

    #oculta la ventana .mat y vuelve al menu de senales
    def volver(self):
        self.__mi_vista.hide()
        if self.__menu is not None:
            self.__menu.show()

    #la vista pasa la ruta y recibe (exito, mensaje, llaves)
    def cargar_mat(self, ruta):
        ok, mensaje = self.__mi_archivo.cargar(ruta)
        return ok, mensaje, self.__mi_archivo.verLlaves()

    #la vista pasa la llave y recibe (exito, mensaje, forma)
    def seleccionar_llave(self, llave):
        ok, mensaje = self.__mi_archivo.seleccionar_llave(llave)
        return ok, mensaje, self.__mi_archivo.verForma()

    #devuelve (exito, mensaje, forma2D, canales, puntos)
    def pasar_2d(self):
        ok, mensaje = self.__mi_archivo.reshape_2d()
        return (ok, mensaje, self.__mi_archivo.verForma2D(),
                self.__mi_archivo.verCanales(), self.__mi_archivo.verPuntos())

    #devuelve (exito, mensaje o diccionario con los datos a graficar)
    def operar(self, operacion, canales, inicio, fin):
        return self.__mi_archivo.operar_canales(operacion, canales, inicio, fin)

    #devuelve (exito, mensaje o diccionario con promedio y desviacion)
    def estadisticas(self, eje_1, eje_2):
        return self.__mi_archivo.estadisticas(eje_1, eje_2)