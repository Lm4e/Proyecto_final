import os
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from qt_compat import (
    ECHO_PASSWORD, QDialog, QMessageBox, QPainter, QPixmap, QPushButton, QWidget, loadUi, QFileDialog, QTableWidgetItem
)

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
        self.axes.imshow(img, cmap="gray", vmin=0, vmax=255, extent=ext, aspect="equal")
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
        self._habilitar(True)
        self.dial_angulo.setValue(0)
        self.cambiar_plano(True)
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
