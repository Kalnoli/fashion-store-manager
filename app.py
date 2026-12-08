"""
Fashion Store Manager v4
Gestión de tienda de ropa con Streamlit + SQLite.

Punto de entrada: configura la página, muestra el acceso y, una vez dentro,
la navegación entre las vistas de la carpeta vistas/.
"""

import streamlit as st

from ui import NOMBRE_TIENDA

# Debe ser la primera llamada a Streamlit
st.set_page_config(page_title=NOMBRE_TIENDA, page_icon=":material/checkroom:", layout="wide")

import estado  # noqa: E402
from seguridad import cargar_credenciales, credenciales_validas  # noqa: E402
from ui import aplicar_estilos, mostrar_avisos  # noqa: E402

BENEFICIOS = [
    (":material/checkroom:", "Catálogo visual con fotos, tallas y colores"),
    (":material/point_of_sale:", "Punto de venta con carrito y control de stock"),
    (":material/insights:", "Reportes de ventas y margen, exportables a Excel"),
]


def pantalla_acceso(credenciales) -> None:
    portada, formulario = st.columns([1.25, 1], gap="large", vertical_alignment="center")
    with portada, st.container(key="portada", gap="small"):
        st.caption("GESTIÓN PARA TIENDAS DE ROPA")
        st.title(NOMBRE_TIENDA, anchor=False)
        st.markdown("Tu inventario, tus ventas y tus números, en un solo lugar.")
        for icono, texto in BENEFICIOS:
            st.markdown(f"{icono} {texto}")
    with formulario, st.container(border=True):
        st.subheader("Inicia sesión", anchor=False)
        with st.form("acceso", border=False):
            usuario = st.text_input("Usuario", autocomplete="username", icon=":material/person:")
            password = st.text_input("Contraseña", type="password", autocomplete="current-password",
                                     icon=":material/lock:")
            entrar = st.form_submit_button("Entrar", type="primary", width="stretch",
                                           icon=":material/login:")
        if entrar:
            if credenciales_validas(credenciales, usuario, password):
                st.session_state.logged_in = True
                st.rerun()
            st.error("Usuario o contraseña incorrectos.", icon=":material/error:")
        if credenciales.modo_demo:
            st.info("Modo demo: usuario **admin**, contraseña **admin**.", icon=":material/info:")


def barra_lateral(credenciales) -> None:
    with st.sidebar:
        st.markdown(f"### {NOMBRE_TIENDA}")
        if credenciales.modo_demo:
            st.caption("Modo demo · los datos son de ejemplo")
        if st.button("Cerrar sesión", icon=":material/logout:", width="stretch"):
            st.session_state.clear()
            st.rerun()


def main() -> None:
    estado.inicializar()
    aplicar_estilos()
    mostrar_avisos()
    credenciales = cargar_credenciales()

    if not st.session_state.get("logged_in"):
        pantalla_acceso(credenciales)
        return

    from paginas import SECCIONES

    navegacion = st.navigation(SECCIONES)
    barra_lateral(credenciales)
    navegacion.run()


main()
