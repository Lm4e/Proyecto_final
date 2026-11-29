
import sys
from qt_compat import QApplication
from Modelo import BaseDatos
from Modelo import ArchivoMat
from Vista import (
    VentanaBienvenida,
    VentanaLogin,
    VentanaMenuImagenes,
    VentanaMenuSenales,
    VentanaRegistro,
    VentanaImagenes,
    VentanaSenalesCSV,
    VentanaSenalesMat
)
from Controlador import Coordinador, ControladorImagenes, ControladorCSV, CoordinadorMat


def main():
    app = QApplication(sys.argv)

    modelo = BaseDatos()
    v_bienvenida = VentanaBienvenida()
    v_login = VentanaLogin()
    v_menu_img = VentanaMenuImagenes()
    v_menu_sen = VentanaMenuSenales()
    v_registro = VentanaRegistro(v_login)
    v_imagenes = VentanaImagenes()

    coordinador = Coordinador(modelo, v_bienvenida, v_login, v_menu_img, v_menu_sen, v_registro)
    coordinador.ventana_imagenes = v_imagenes

    v_bienvenida.asignarControlador(coordinador)
    v_login.asignarControlador(coordinador)
    v_menu_img.asignarControlador(coordinador)
    v_menu_sen.asignarControlador(coordinador)
    v_registro.asignarControlador(coordinador)
    v_imagenes.asignarControlador(ControladorImagenes(modelo))
    v_csv = VentanaSenalesCSV()
    ControladorCSV(v_csv, v_menu_sen)
    coordinador.ventana_csv = v_csv
    v_mat = VentanaSenalesMat()
    coord_mat = CoordinadorMat(v_mat, ArchivoMat())
    v_mat.asignarControlador(coord_mat)
    coordinador.ventana_mat = v_mat

    coordinador.iniciar()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()