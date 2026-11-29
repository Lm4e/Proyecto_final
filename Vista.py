import os
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from qt_compat import (
    ECHO_PASSWORD, QDialog, QMessageBox, QPainter, QPixmap, QPushButton, QWidget, loadUi, QFileDialog, QTableWidgetItem
)

from qt_compat import QT_VERSION

# qt_compat solo exporta lo básico; lo demás se importa según la versión de Qt que esté en uso
if QT_VERSION == 6:
    from PyQt6.QtWidgets import QFileDialog, QTableWidgetItem, QVBoxLayout
    from PyQt6.QtCore import Qt
    _SOLO_LECTURA = ~Qt.ItemFlag.ItemIsEditable
else:
    from PyQt5.QtWidgets import QFileDialog, QTableWidgetItem, QVBoxLayout
    from PyQt5.QtCore import Qt
    _SOLO_LECTURA = ~Qt.ItemIsEditable

from matplotlib.figure import Figure
try:
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
except ImportError:   # matplotlib antiguo
    from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

CARPETA_UI = os.path.join(os.path.dirname(__file__), "ui")


def poner_imagen(label, nombre_archivo):
    """Carga una imagen de la carpeta ui/ en un QLabel desde codigo."""
    pixmap = QPixmap(os.path.join(CARPETA_UI, nombre_archivo))
    if pixmap.isNull():
        print(f"AVISO: no se pudo cargar la imagen {nombre_archivo}")
        return
    label.setPixmap(pixmap)
    label.setScaledContents(True)


class VentanaBienvenida(QWidget):
    def __init__(self):
        super().__init__()
        loadUi(os.path.join(CARPETA_UI, "bienvenida.ui"), self)
        poner_imagen(self.label_2, "fondo_bienvenida.png")  # fondo
        poner_imagen(self.lbl_imagen_app, "logo_app_ok.png")  # logo
        self._controlador = None
        if hasattr(self, "btn_iniciar"):
            self.btn_iniciar.clicked.connect(self.ir_login)

    def asignarControlador(self, c):
        self._controlador = c

    def ir_login(self):
        if self._controlador is not None:
            self._controlador.mostrar_login()


class VentanaLogin(QWidget):
    def __init__(self):
        super().__init__()
        loadUi(os.path.join(CARPETA_UI, "login.ui"), self)
        self.setStyleSheet("")  # quita el fondo por recurso (:/...) que trae el .ui
        self._fondo = QPixmap(os.path.join(CARPETA_UI, "fondo_login.png"))  # fondo de toda la ventana
        if self._fondo.isNull():
            print("AVISO: no se pudo cargar la imagen fondo_login.png")
        poner_imagen(self.label, "logo_app_ok.png")  # logo
        self._controlador = None
        if hasattr(self, "btn_ingresar"):
            self.btn_ingresar.clicked.connect(self.ingresar)
        if hasattr(self, "btn_limpiar"):
            self.btn_limpiar.clicked.connect(self.limpiar)
        self._crear_boton_registro()

    def _crear_boton_registro(self):
        """Usa btn_registrar si existe en el .ui; si no, lo crea debajo de los otros botones."""
        if not hasattr(self, "btn_registrar"):
            self.btn_registrar = QPushButton("Crear cuenta")
            self.btn_registrar.setStyleSheet("background-color: rgb(255, 255, 255);")
            self.gridLayout_2.addWidget(self.btn_registrar, 1, 0, 1, 2)
        self.btn_registrar.clicked.connect(self.abrir_registro)

    def abrir_registro(self):
        if self._controlador is not None:
            self._controlador.abrir_registro()

    def poner_usuario(self, usuario):
        """Deja el usuario escrito y el cursor en la contraseña (tras registrarse)."""
        self.txt_usuario.setText(usuario)
        self.txt_password.setText("")
        self.txt_password.setFocus()

    def asignarControlador(self, c):
        self._controlador = c

    def paintEvent(self, event):
        """Dibuja el fondo estirado a todo el tamano de la ventana."""
        if not self._fondo.isNull():
            pintor = QPainter(self)
            pintor.drawPixmap(self.rect(), self._fondo)
            pintor.end()

    def limpiar(self):
        if hasattr(self, "txt_usuario"):
            self.txt_usuario.setText("")
        if hasattr(self, "txt_password"):
            self.txt_password.setText("")

    def ingresar(self):
        u = self.txt_usuario.text() if hasattr(self, "txt_usuario") else ""
        p = self.txt_password.text() if hasattr(self, "txt_password") else ""
        if self._controlador is not None:
            self._controlador.login(u, p)

    def mensaje(self, texto, error=False):
        if error:
            QMessageBox.warning(self, "Aviso", texto)
        else:
            QMessageBox.information(self, "Información", texto)


class VentanaRegistro(QDialog):
    """Formulario para crear un usuario nuevo (se disena en ui/registro.ui)."""

    # Texto de cada item de cmb_rol (Designer) -> rol que se guarda en la base de datos.
    ROLES = {
        "Imágenes médicas": "imagenes",
        "Señales biomédicas": "senales",
    }

    def __init__(self, padre=None):
        super().__init__(padre)
        loadUi(os.path.join(CARPETA_UI, "registro.ui"), self)
        self._controlador = None
        if hasattr(self, "fondo_registro"):
            poner_imagen(self.fondo_registro, "imagen_fondo_registro.png")  # fondo
        self.txt_password.setEchoMode(ECHO_PASSWORD)
        self.txt_confirmar.setEchoMode(ECHO_PASSWORD)
        self.btn_registrar.clicked.connect(self.registrar)
        self.btn_cancelar.clicked.connect(self.reject)

    def asignarControlador(self, c):
        self._controlador = c

    def limpiar(self):
        for campo in (self.txt_nombre, self.txt_usuario, self.txt_password, self.txt_confirmar):
            campo.setText("")
        self.cmb_rol.setCurrentIndex(0)
        self.txt_nombre.setFocus()

    def registrar(self):
        rol = self.ROLES.get(self.cmb_rol.currentText())
        if rol is None:
            self.mensaje("Elige un rol: Imágenes médicas o Señales biomédicas", error=True)
            return
        if self._controlador is not None:
            self._controlador.registrar(
                self.txt_nombre.text(),
                self.txt_usuario.text(),
                self.txt_password.text(),
                self.txt_confirmar.text(),
                rol,
            )

    def mensaje(self, texto, error=False):
        if error:
            QMessageBox.warning(self, "Aviso", texto)
        else:
            QMessageBox.information(self, "Información", texto)


class VentanaMenuImagenes(QWidget):
    def __init__(self):
        super().__init__()
        loadUi(os.path.join(CARPETA_UI, "menu_imagenes.ui"), self)
        self._controlador = None
        if hasattr(self, "btn_imagenes"):
            self.btn_imagenes.clicked.connect(self.abrir_imagenes)

    def asignarControlador(self, c):
        self._controlador = c

    def poner_datos_usuario(self, info):
        if hasattr(self, "lbl_usuario"):
            self.lbl_usuario.setText(
                f"ID: {info['id']} | {info['nombre']} | Rol: {info['rol']} | {info['fecha']} {info['hora']}"
            )

    def abrir_imagenes(self):
        if self._controlador is not None:
            self._controlador.abrir_ventana_imagenes()


class VentanaMenuSenales(QWidget):
    def __init__(self):
        super().__init__()
        loadUi(os.path.join(CARPETA_UI, "menu_senales.ui"), self)
        self._controlador = None
        if hasattr(self, "btn_csv"):
            self.btn_csv.clicked.connect(self.abrir_csv)
        if hasattr(self, "btn_mat"):
            self.btn_mat.clicked.connect(self.abrir_mat)

    def asignarControlador(self, c):
        self._controlador = c

    def poner_datos_usuario(self, info):
        if hasattr(self, "lbl_usuario"):
            self.lbl_usuario.setText(
                f"ID: {info['id']} | {info['nombre']} | Rol: {info['rol']} | {info['fecha']} {info['hora']}"
            )

    def abrir_csv(self):
        if self._controlador is not None:
            self._controlador.abrir_ventana_csv()

    def abrir_mat(self):
        if self._controlador is not None:
            self._controlador.abrir_ventana_mat()

class VentanaMenuImagenes(QWidget):
    def __init__(self):
        super().__init__()
        loadUi(os.path.join(CARPETA_UI, "menu_imagenes.ui"), self)
        poner_imagen(self.fondo_menu_imagenes, "imagen_fondo_ecografia.png")  # fondo
        self._controlador = None
        if hasattr(self, "btn_imagenes"):
            self.btn_imagenes.clicked.connect(self.abrir_imagenes)
        if hasattr(self, "btn_volver"):
            self.btn_volver.clicked.connect(self.volver)

    def asignarControlador(self, c):
        self._controlador = c

    def poner_datos_usuario(self, info):
        if hasattr(self, "lbl_usuario"):
            self.lbl_usuario.setText(
                f"ID: {info['id']} | {info['nombre']} | Rol: {info['rol']} | {info['fecha']} {info['hora']}"
            )

    def abrir_imagenes(self):
        if self._controlador is not None:
            self._controlador.abrir_ventana_imagenes()

    def volver(self):
        if self._controlador is not None:
            self._controlador.volver_bienvenida()

class VentanaImagenes(QWidget):
    def __init__(self):
        super().__init__()
        loadUi(os.path.join(CARPETA_UI, "imagenes.ui"), self)
        self._controlador = None

    def asignarControlador(self, c):
        self._controlador = c


# Ventana de imágenes
#Creación del "lienzo"
class MyGraphCanvas(FigureCanvas):

    def __init__(self, parent=None, width=5, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        FigureCanvas.__init__(self, self.fig)
        self.setParent(parent)

    def mostrar(self, img, ext):
        self.axes.clear()
        self.axes.imshow(img, cmap="gray", vmin=0, vmax=255, extent=ext, aspect="equal", interpolation="bicubic")
        self.axes.set_xlabel("mm")
        self.axes.set_ylabel("mm")
        self.draw()                       # vuelve a dibujar sobre el mismo espacio

    def aviso(self, texto):
        self.axes.clear()
        self.axes.text(0.5, 0.5, texto, ha="center")
        self.draw()

class VentanaImagenes(QWidget):
    def __init__(self):
        super().__init__()
        loadUi(os.path.join(CARPETA_UI, "imagenes.ui"), self)
        poner_imagen(self.label_7, "logo_app_ok.png") 
        self._c = None
        self.tabWidget.setCurrentIndex(0)

        # graficadoras
        self.lienzo_visor = MyGraphCanvas(self.campo_visor)
        self.layout_visor.addWidget(self.lienzo_visor)
        self.lienzo_bina = MyGraphCanvas(self.campo_bina)
        self.layout_bina.addWidget(self.lienzo_bina)
        self.fig_ecu = Figure(figsize=(9, 5))
        self.canvas_ecu = FigureCanvas(self.fig_ecu)
        self.layout_ecu.addWidget(self.canvas_ecu)

        # valores iniciales
        self.rb_transversal.setChecked(True)
        self.label_angulo.setText(f"{self.dial_angulo.value()}°")
        self.label_umbral.setText(str(self.dial_umbral.value()))
        self.label_kernel.setText(str(self.dial_kernel.value()))

        # su función es que todo queda deshabilitado hasta cargar una imagen
        self._controles = [self.rb_transversal, self.rb_coronal, self.rb_sagital, self.scroll_corte,
                           self.dial_angulo, self.combo_ecu_plano, self.spinBox_corte, self.boton_ecu,
                           self.combo_bin_plano, self.spin_bin_corte, self.combo_bina_tipo,
                           self.dial_umbral, self.dial_kernel]
        self._habilitar(False)


        self.salida_boton.clicked.connect(self.close)
        self.btn_dicom.clicked.connect(self.cargar_dicom)
        self.btn_archivo.clicked.connect(self.cargar_archivo)
        for rb in (self.rb_transversal, self.rb_coronal, self.rb_sagital):
            rb.toggled.connect(self.cambiar_plano)
        self.scroll_corte.valueChanged.connect(self.graficar_corte)
        self.dial_angulo.valueChanged.connect(self.rotar)
        self.boton_ecu.clicked.connect(self.ecualizar)
        self.dial_umbral.valueChanged.connect(lambda u: self.label_umbral.setText(str(u)))
        self.dial_kernel.valueChanged.connect(lambda k: self.label_kernel.setText(str(k)))
        for w in (self.dial_umbral, self.dial_kernel, self.spin_bin_corte):
            w.valueChanged.connect(self.binarizar)
        for w in (self.combo_bin_plano, self.combo_bina_tipo):
            w.currentIndexChanged.connect(self.binarizar)

    def asignarControlador(self, c):
        self._c = c

    def _habilitar(self, estado):
        for w in self._controles:
            w.setEnabled(estado)

    def mensaje(self, texto):
        QMessageBox.warning(self, "Aviso", texto)

    # para cargar archivos o cargar dicom
    def cargar_dicom(self):
        self._cargar(QFileDialog.getExistingDirectory(self, "Carpeta DICOM"))

    def cargar_archivo(self):
        ruta = QFileDialog.getOpenFileName(self, "Abrir imagen", "",
                                           "Imágenes (*.nii *.nii.gz *.jpg *.jpeg *.png);;Todos los archivos (*)")[0]
        self._cargar(ruta)

    def _cargar(self, ruta):
        if not ruta:
            return
        try:
            filas = self._c.cargar(ruta)           
        except Exception as e:
            self.mensaje(f"No se pudo cargar: {e}")
            return
        self.tabla_info.setRowCount(len(filas))
        for r, (campo, valor) in enumerate(filas):
            self.tabla_info.setItem(r, 0, QTableWidgetItem(str(campo)))
            self.tabla_info.setItem(r, 1, QTableWidgetItem(str(valor)))
        self.tabla_info.resizeColumnsToContents()
        self.tabla_info.horizontalHeader().setStretchLastSection(True)
        self._reiniciar()    

    def _reiniciar(self):
    
        self._habilitar(True)
        hay_3d = self._c.num_cortes("transversal") > 1
        self.rb_coronal.setEnabled(hay_3d)    # un JPG/PNG tiene un solo corte: solo el plano transversal
        self.rb_sagital.setEnabled(hay_3d)

        # visor: plano transversal, corte del medio, sin rotación
        self.rb_transversal.setChecked(True)
        self.cambiar_plano(True)              
        self.dial_angulo.setValue(0)         

        # ecualización
        self.combo_ecu_plano.setCurrentIndex(0)
        self.spinBox_corte.setValue(1)
        self.fig_ecu.clear()
        ax = self.fig_ecu.add_subplot(111)
        ax.text(0.5, 0.5, "Elija el plano y el corte, y presione Ecualizar", ha="center")
        ax.axis("off")
        self.canvas_ecu.draw()

        # binarización
        self.combo_bin_plano.setCurrentIndex(0)
        self.combo_bina_tipo.setCurrentIndex(0)
        self.spin_bin_corte.setValue(1)
        self.dial_umbral.setValue(128)        # los mismos valores iniciales del diseño
        self.dial_kernel.setValue(3)
        self.binarizar()                

    # planos
    def plano_actual(self):
        if self.rb_coronal.isChecked():
            return "coronal"
        return "sagital" if self.rb_sagital.isChecked() else "transversal"

    def cambiar_plano(self, marcado=True):
        if not marcado or not self._c.hay_volumen():
            return
        n = self._c.num_cortes(self.plano_actual())
        self.scroll_corte.setMaximum(n - 1)
        self.scroll_corte.setValue(n // 2)
        self.graficar_corte()

    def graficar_corte(self):
        if not self._c.hay_volumen():
            return
        i = self.scroll_corte.value()
        if i >= self._c.num_cortes(self.plano_actual()):
            return           
        img, ext = self._c.corte(self.plano_actual(), i)
        self.lienzo_visor.mostrar(img, ext)
        self.label_corte.setText(f"Corte {i + 1} de {self.scroll_corte.maximum() + 1}")

    def rotar(self, grados):
        self.label_angulo.setText(f"{grados}°")
        if self._c.hay_volumen():
            self._c.rotar(grados)
            self.graficar_corte()

    # Ecualización
    def ecualizar(self):
        if self.combo_ecu_plano.currentIndex() == 0:
            self.mensaje("Seleccione el plano anatómico")
            return
        plano, i = self.combo_ecu_plano.currentText(), self.spinBox_corte.value()
        try:
            antes, despues, ext = self._c.ecualizar(plano, i - 1)
        except ValueError as e:
            self.mensaje(str(e))
            return
        self.fig_ecu.clear()
        ax = self.fig_ecu.add_subplot(111)
        ax.imshow(despues, cmap="gray", vmin=0, vmax=255, extent=ext, aspect="equal")
        ax.set_title("Corte ecualizado")
        ax.set_xlabel("mm")
        ax.set_ylabel("mm")
        self.fig_ecu.tight_layout()
        self.canvas_ecu.draw()

    # Binarización
    def binarizar(self):
        if not self._c.hay_volumen():
            return
        if self.combo_bin_plano.currentIndex() == 0 or self.combo_bina_tipo.currentIndex() == 0:
            self.lienzo_bina.aviso("Seleccione el plano y el tipo de binarización")
            return
        try:
            img, ext = self._c.binarizar(self.combo_bin_plano.currentText(), self.spin_bin_corte.value() - 1,
                                         self.dial_umbral.value(), self.dial_kernel.value(),
                                         self.combo_bina_tipo.currentText())
            self.lienzo_bina.mostrar(img, ext)
        except ValueError as e:
            self.lienzo_bina.aviso(str(e))

# Módulo del CSV

# Lienzos de matplotlib que se dibujan DENTRO de la interfaz (nada de plt.show())
class LienzoCondicion(FigureCanvas):
    """Una sola figura con los 3 gráficos: stem arriba, histograma y scatter abajo."""

    def __init__(self):
        self.fig = Figure(figsize=(9, 7), dpi=100)
        cuadricula = self.fig.add_gridspec(2, 2)
        self.eje_stem = self.fig.add_subplot(cuadricula[0, :])
        self.eje_hist = self.fig.add_subplot(cuadricula[1, 0])
        self.eje_scatter = self.fig.add_subplot(cuadricula[1, 1])
        super().__init__(self.fig)


class LienzoDiferencia(FigureCanvas):
    def __init__(self):
        self.fig = Figure(figsize=(9, 5), dpi=100)
        self.eje = self.fig.add_subplot(111)
        super().__init__(self.fig)


class VentanaSenalesCSV(QWidget):
    def __init__(self):
        super().__init__()
        loadUi(os.path.join(CARPETA_UI, "senales_csv.ui"), self)
        self.setWindowTitle("Señales CSV")
        self._controlador = None

        # Los espacios vacíos (campo_graficos y campo_diferencia) se diseñan en Designer;
        # aquí solo se les pega el lienzo de matplotlib (como en el ejemplo del profe)
        self.lienzo_condicion = LienzoCondicion()
        self.__pegar_lienzo(self.campo_graficos, self.lienzo_condicion)
        self.lienzo_diferencia = LienzoDiferencia()
        self.__pegar_lienzo(self.campo_diferencia, self.lienzo_diferencia)

        self.lbl_archivo.setText("Ningún archivo cargado")
        self.btn_cargar_csv.clicked.connect(self.__al_cargar)
        self.btn_graficar.clicked.connect(self.__al_graficar)
        self.btn_diferencia.clicked.connect(self.__al_calcular_diferencia)
        self.btn_volver.clicked.connect(self.__al_volver)

    def asignarControlador(self, c):
        self._controlador = c

    # ---------- Lo que el controlador le pide a la vista ----------
    def mensaje(self, texto, error=False):
        if error:
            QMessageBox.warning(self, "Aviso", texto)
        else:
            QMessageBox.information(self, "Información", texto)

    def mostrar_archivo(self, nombre, forma, canales, condiciones, info, describe):
        self.lbl_archivo.setText(f"{os.path.basename(nombre)}  |  {forma[0]} filas x {forma[1]} columnas")

        # Combos: condición (compartida por todos los gráficos) y canales
        self.combo_condicion.clear()
        self.combo_condicion.addItems([str(c) for c in condiciones])
        for combo in (self.combo_canal, self.combo_canal_x, self.combo_canal_y,
                      self.combo_canal_izq, self.combo_canal_der):
            combo.clear()
            combo.addItems(canales)
        # Para que scatter y diferencia no arranquen con el mismo canal repetido
        if len(canales) > 1:
            self.combo_canal_y.setCurrentIndex(1)
            self.combo_canal_der.setCurrentIndex(1)

        # Info (equivalente a df.info()) y Describe (df.describe())
        self.__llenar_tabla(self.tabla_info, ["Columna", "No nulos", "Tipo"],
                            [[c, str(n), t] for c, n, t in info])
        filas = [[f"{v:.3f}" for v in describe.loc[estadistico]] for estadistico in describe.index]
        self.__llenar_tabla(self.tabla_describe, list(describe.columns), filas, list(describe.index))

    def dibujar_condicion(self, condicion, canal, tiempo, amplitud, canal_x, datos_x, canal_y, datos_y):
        lienzo = self.lienzo_condicion

        # 1. Stem del canal elegido, con una línea vertical roja en t = 0 ms
        eje = lienzo.eje_stem
        eje.clear()
        eje.stem(tiempo, amplitud, markerfmt=".", basefmt=" ")
        eje.axvline(0, color="red", linestyle="--", label="t = 0 ms")
        eje.set_title(f"Stem del canal {canal} - Condición {condicion}", fontsize=10)
        eje.set_xlabel("Tiempo (ms)")
        eje.set_ylabel("Amplitud (µV)")
        eje.legend(loc="upper right")

        # 2. Histograma del mismo canal
        eje = lienzo.eje_hist
        eje.clear()
        eje.hist(amplitud, bins=30, edgecolor="black")
        eje.set_title(f"Histograma del canal {canal} - Condición {condicion}", fontsize=10)
        eje.set_xlabel("Amplitud (µV)")
        eje.set_ylabel("Frecuencia (número de muestras)")

        # 3. Scatter entre dos canales
        eje = lienzo.eje_scatter
        eje.clear()
        eje.scatter(datos_x, datos_y, s=5)
        eje.set_title(f"Scatter {canal_x} vs {canal_y} - Condición {condicion}", fontsize=10)
        eje.set_xlabel(f"Canal {canal_x} (µV)")
        eje.set_ylabel(f"Canal {canal_y} (µV)")

        lienzo.fig.tight_layout()
        lienzo.draw()

    def dibujar_diferencia(self, condicion, canal_izq, canal_der, tiempo, diferencia):
        lienzo = self.lienzo_diferencia
        eje = lienzo.eje
        eje.clear()
        eje.plot(tiempo, diferencia)
        eje.axvline(0, color="red", linestyle="--", label="t = 0 ms")
        eje.set_title(f"Diferencia interhemisférica {canal_izq} - {canal_der} - Condición {condicion}", fontsize=10)
        eje.set_xlabel("Tiempo (ms)")
        eje.set_ylabel("Diferencia de amplitud (µV)")
        eje.legend(loc="upper right")
        lienzo.fig.tight_layout()
        lienzo.draw()

    # ---------- Utilidades internas ----------
    def __pegar_lienzo(self, campo, lienzo):
        # Si el campo no tiene layout (Designer no lo crea en un widget vacío), se crea aquí
        layout = campo.layout()
        if layout is None:
            layout = QVBoxLayout(campo)
        layout.addWidget(lienzo)

    def __llenar_tabla(self, tabla, columnas, filas, encabezados_fila=None):
        tabla.clear()
        tabla.setColumnCount(len(columnas))
        tabla.setRowCount(len(filas))
        tabla.setHorizontalHeaderLabels([str(c) for c in columnas])
        if encabezados_fila is not None:
            tabla.setVerticalHeaderLabels([str(e) for e in encabezados_fila])
        for i, fila in enumerate(filas):
            for j, valor in enumerate(fila):
                item = QTableWidgetItem(str(valor))
                item.setFlags(item.flags() & _SOLO_LECTURA)   # solo lectura
                tabla.setItem(i, j, item)
        tabla.resizeColumnsToContents()

    def __condicion(self):
        texto = self.combo_condicion.currentText()
        return int(texto) if texto != "" else None

    # ---------- Eventos (solo avisan al controlador) ----------
    def __al_cargar(self):
        ruta, _ = QFileDialog.getOpenFileName(self, "Abrir archivo CSV", "", "Archivos CSV (*.csv);;Todos los archivos (*)")
        if ruta:
            self._controlador.cargar_csv(ruta)

    def __al_graficar(self):
        self._controlador.graficar(self.__condicion(), self.combo_canal.currentText(),
                                   self.combo_canal_x.currentText(), self.combo_canal_y.currentText())

    def __al_calcular_diferencia(self):
        self._controlador.graficar_diferencia(self.__condicion(), self.combo_canal_izq.currentText(),
                                              self.combo_canal_der.currentText())

    def __al_volver(self):
        self._controlador.volver()

class VentanaMenuSenales(QWidget):
    def __init__(self):
        super().__init__()
        loadUi(os.path.join(CARPETA_UI, "menu_senales.ui"), self)
        poner_imagen(self.fondo_menu_senales, "fondo_menu_senales.png")  # fondo
        self._controlador = None
        if hasattr(self, "btn_csv"):
            self.btn_csv.clicked.connect(self.abrir_csv)
        if hasattr(self, "btn_mat"):
            self.btn_mat.clicked.connect(self.abrir_mat)
        if hasattr(self, "btn_volver"):
            self.btn_volver.clicked.connect(self.volver)

    def asignarControlador(self, c):
        self._controlador = c

    def poner_datos_usuario(self, info):
        if hasattr(self, "lbl_usuario"):
            self.lbl_usuario.setText(
                f"ID: {info['id']} | {info['nombre']} | Rol: {info['rol']} | {info['fecha']} {info['hora']}"
            )

    def abrir_csv(self):
        if self._controlador is not None:
            self._controlador.abrir_ventana_csv()

    def abrir_mat(self):
        if self._controlador is not None:
            self._controlador.abrir_ventana_mat()
            
    def volver(self):
        if self._controlador is not None:
            self._controlador.volver_bienvenida()


# Módulo MAT
class LienzoSenales(FigureCanvas):
    def __init__(self, parent=None, width=6, height=4, dpi=100):
        #se crea un objeto figura con dos graficos (arriba y abajo)
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes_canales = self.fig.add_subplot(211)
        self.axes_resultado = self.fig.add_subplot(212)
        #se inicializa la clase FigureCanvas con el objeto fig
        FigureCanvas.__init__(self, self.fig)

    def graficar(self, info):
        #limpiamos los graficos
        self.axes_canales.clear()
        self.axes_resultado.clear()
        canales = info["canales"]
        tiempo = info["tiempo"]
        #grafico 1: los 4 canales, cada uno desplazado hacia arriba para que no se encimen
        separacion = 2 * abs(info["senales"]).max()
        posiciones = []
        for i in range(4):
            desplazamiento = i * separacion
            posiciones.append(desplazamiento)
            self.axes_canales.plot(tiempo, info["senales"][i] + desplazamiento,
                                   label="Canal " + str(canales[i]))
        self.axes_canales.set_yticks(posiciones)
        self.axes_canales.set_yticklabels(["Canal " + str(c) for c in canales])
        self.axes_canales.set_xlabel("Tiempo (s)")
        self.axes_canales.set_ylabel("Amplitud (µV)")
        nombres = ", ".join(str(c) for c in canales)
        self.axes_canales.set_title("Canales " + nombres + " (llave '" + info["llave"] + "')", fontsize=9)
        self.axes_canales.legend(loc="best", fontsize=7)
        #grafico 2: el resultado de la operacion
        self.axes_resultado.plot(tiempo, info["resultado"], color="#1565C0",
                                 label=info["operacion"].capitalize() + " (" + info["unidad"] + ")")
        self.axes_resultado.set_xlabel("Tiempo (s)")
        self.axes_resultado.set_ylabel("Amplitud (" + info["unidad"] + ")")
        self.axes_resultado.set_title("Resultado de la " + info["operacion"] + " ("
                                      + str(round(tiempo[0], 2)) + " s a "
                                      + str(round(tiempo[-1], 2)) + " s)", fontsize=9)
        self.axes_resultado.legend(loc="best", fontsize=7)
        self.fig.tight_layout()
        #ordenamos que dibuje
        self.draw()


# lienzo con los dos boxplot en el mismo eje
class LienzoBoxplot(FigureCanvas):
    def __init__(self, parent=None, width=6, height=3, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        FigureCanvas.__init__(self, self.fig)

    def graficar(self, info):
        self.axes.clear()
        #dos boxplot en el mismo eje: el del promedio y el de la desviacion estandar
        self.axes.boxplot([info["promedio"], info["desviacion"]])
        self.axes.set_xticks([1, 2])
        self.axes.set_xticklabels(["Promedio (µV)", "Desviación estándar (µV)"])
        self.axes.set_ylabel("Amplitud (µV)")
        self.axes.set_title("Promedio y desviación estándar a lo largo de los ejes "
                            + str(info["ejes"][0]) + " y " + str(info["ejes"][1])
                            + "\nllave '" + info["llave"] + "', " + str(len(info["promedio"])) + " valores", fontsize=9)
        self.fig.tight_layout()
        self.draw()


# ventana del modulo de senales .mat
class VentanaSenalesMat(QWidget):
    def __init__(self, ppal=None):
        #llamamos al constructor de la clase padre
        super(VentanaSenalesMat, self).__init__(ppal)
        #se carga el diseno hecho en Designer
        loadUi(os.path.join(CARPETA_UI, "senales_mat.ui"), self)
        self.setup()

    #codigo de configuracion de la interfaz
    def setup(self):
        #se añade el lienzo dentro del contenedor del grafico (clase 21)
        self.layout_grafico = QVBoxLayout()
        self.frm_grafico.setLayout(self.layout_grafico)
        self.sc = LienzoSenales(self.frm_grafico, width=6, height=4, dpi=100)
        self.layout_grafico.addWidget(self.sc)
       
        #los checkbox de operacion son mutuamente excluyentes
        self.chk_suma.setAutoExclusive(True)
        self.chk_resta.setAutoExclusive(True)
        self.chk_mult.setAutoExclusive(True)

        #senales y slots
        self.btn_cargar_mat.clicked.connect(self.cargar_mat)
        #activated solo se emite cuando el usuario escoge una llave
        self.cmb_llaves.activated.connect(self.seleccionar_llave)
        self.btn_pasar_2d.clicked.connect(self.pasar_2d)
        self.btn_graficar.clicked.connect(self.graficar)

        #se añade el lienzo de los boxplot dentro de su contenedor
        self.layout_boxplot = QVBoxLayout()
        self.frm_boxplot.setLayout(self.layout_boxplot)
        self.sc_box = LienzoBoxplot(self.frm_boxplot, width=6, height=3, dpi=100)
        self.layout_boxplot.addWidget(self.sc_box)

        #combos de los ejes de la matriz 3D (0, 1 o 2)
        self.cmb_eje_1.addItems(["Eje 0", "Eje 1", "Eje 2"])
        self.cmb_eje_2.addItems(["Eje 0", "Eje 1", "Eje 2"])
        self.cmb_eje_2.setCurrentIndex(1)
        self.btn_estadisticas.clicked.connect(self.estadisticas)

        #hasta cargar un archivo y pasar a 2D los controles quedan bloqueados
        self.cmb_llaves.setEnabled(False)
        self.btn_pasar_2d.setEnabled(False)
        self.habilitar_operacion(False)
        self.habilitar_estadisticas(False)

        self.btn_graficar.clicked.connect(self.graficar)
        self.btn_volver.clicked.connect(self.volver)

    #habilita o inhabilita los controles de operacion
    def habilitar_operacion(self, estado):
        for widget in (self.chk_suma, self.chk_resta, self.chk_mult,
                       self.spn_canal_1, self.spn_canal_2, self.spn_canal_3,
                       self.spn_canal_4, self.spn_inicio, self.spn_fin,
                       self.btn_graficar):
            widget.setEnabled(estado)

    #habilita o inhabilita los controles de promedio y desviacion
    def habilitar_estadisticas(self, estado):
        for widget in (self.cmb_eje_1, self.cmb_eje_2, self.btn_estadisticas):
            widget.setEnabled(estado)

    #recibe el controlador desde el main
    def asignarControlador(self, c):
        self.__coordinador = c

    #el controlador oculta esta ventana y muestra el menu de senales
    def volver(self):
        self.__coordinador.volver()

    #muestra un mensaje emergente
    def mostrar_mensaje(self, texto, error=False):
        if error:
            QMessageBox.warning(self, "Aviso", texto)
        else:
            QMessageBox.information(self, "Información", texto)

    #muestra un texto en la etiqueta de estado
    def mostrar_estado(self, texto):
        self.lbl_mensaje.setText(texto)
        self.lbl_mensaje.adjustSize()

    def cargar_mat(self):
        #se abre el cuadro de dialogo para cargar
        archivo_cargado, _ = QFileDialog.getOpenFileName(
            self, "Abrir señal", "", "Archivos mat (*.mat);;Todos los archivos (*)")
        if archivo_cargado == '':
            return
        #1 se pasa la ruta al controlador
        ok, mensaje, llaves = self.__coordinador.cargar_mat(archivo_cargado)
        if not ok:
            self.mostrar_mensaje(mensaje, error=True)
            return
        #2 se listan las llaves en el combo sin dejar ninguna seleccionada
        self.cmb_llaves.clear()
        self.cmb_llaves.addItems(llaves)
        self.cmb_llaves.setCurrentIndex(-1)
        self.cmb_llaves.setEnabled(True)
        #3 se bloquea lo demas hasta escoger una llave valida
        self.btn_pasar_2d.setEnabled(False)
        self.habilitar_operacion(False)
        self.habilitar_estadisticas(False)
        self.lbl_forma.setText("Forma")
        self.lbl_forma.adjustSize()
        self.mostrar_estado(mensaje + ". Seleccione una llave")

    def seleccionar_llave(self):
        llave = self.cmb_llaves.currentText()
        ok, mensaje, forma = self.__coordinador.seleccionar_llave(llave)
        #siempre se bloquea la operacion hasta volver a pasar a 2D
        self.habilitar_operacion(False)
        self.habilitar_estadisticas(ok)
        if not ok:
            #mensaje exacto: "No es un arreglo, vuelva a intentarlo"
            self.mostrar_mensaje(mensaje, error=True)
            self.btn_pasar_2d.setEnabled(False)
            self.lbl_forma.setText("Forma")
            self.lbl_forma.adjustSize()
            self.mostrar_estado("Seleccione otra llave")
            return
        self.lbl_forma.setText("Forma: " + str(forma))
        self.lbl_forma.adjustSize()
        self.btn_pasar_2d.setEnabled(True)
        self.mostrar_estado(mensaje)

    def pasar_2d(self):
        ok, mensaje, forma, canales, puntos = self.__coordinador.pasar_2d()
        if not ok:
            self.mostrar_mensaje(mensaje, error=True)
            return
        self.lbl_forma.setText("Forma 2D: " + str(forma))
        self.lbl_forma.adjustSize()
        #se configuran los limites de los spin box segun la senal
        for spn in (self.spn_canal_1, self.spn_canal_2,
                    self.spn_canal_3, self.spn_canal_4):
            spn.setMinimum(0)
            spn.setMaximum(canales - 1)
        self.spn_inicio.setMinimum(0)
        self.spn_inicio.setMaximum(puntos - 1)
        self.spn_fin.setMinimum(1)
        self.spn_fin.setMaximum(puntos)
        self.spn_inicio.setValue(0)
        self.spn_fin.setValue(min(puntos, 1000))
        self.habilitar_operacion(True)
        self.mostrar_estado(mensaje)

    def graficar(self):
        #1 se recupera la operacion escogida
        operacion = None
        if self.chk_suma.isChecked():
            operacion = "suma"
        elif self.chk_resta.isChecked():
            operacion = "resta"
        elif self.chk_mult.isChecked():
            operacion = "multiplicacion"
        #2 se recuperan los canales y el rango
        canales = [self.spn_canal_1.value(), self.spn_canal_2.value(),
                   self.spn_canal_3.value(), self.spn_canal_4.value()]
        inicio = self.spn_inicio.value()
        fin = self.spn_fin.value()
        #3 se envia la informacion al controlador (el modelo valida)
        ok, resultado = self.__coordinador.operar(operacion, canales, inicio, fin)
        if not ok:
            self.mostrar_mensaje(resultado, error=True)
            return
        #4 se grafica
        self.sc.graficar(resultado)
        self.mostrar_estado("Grafica: " + operacion)

    def estadisticas(self):
        #1 se recuperan los dos ejes elegidos (el indice del combo es el numero del eje)
        eje_1 = self.cmb_eje_1.currentIndex()
        eje_2 = self.cmb_eje_2.currentIndex()
        #2 el controlador devuelve los resultados calculados sobre la matriz original
        ok, resultado = self.__coordinador.estadisticas(eje_1, eje_2)
        if not ok:
            self.mostrar_mensaje(resultado, error=True)
            return
        #3 se muestra la forma del vector resultante y se grafican los dos boxplot
        self.lbl_forma_estadistica.setText("Forma del vector resultante: " + str(resultado["forma"]))
        self.lbl_forma_estadistica.adjustSize()
        self.sc_box.graficar(resultado)
        self.mostrar_estado("Promedio y desviación sobre los ejes " + str(eje_1) + " y " + str(eje_2))

    