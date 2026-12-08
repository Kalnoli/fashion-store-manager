"""Ajustes: información de la tienda y gestión de datos."""

import streamlit as st

import estado
from database import reset_db
from seed import cargar_datos_demo
from ui import NOMBRE_TIENDA, avisar, encabezado, moneda


def render() -> None:
    encabezado("Configuración")
    productos = estado.productos.obtener_todos_productos()
    categorias = estado.categorias.obtener_todas_categorias()
    ventas = estado.transacciones.obtener_ventas_totales()

    with st.container(border=True):
        st.subheader("Tu tienda", anchor=False)
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Nombre", NOMBRE_TIENDA)
        c2.metric("Productos", len(productos))
        c3.metric("Categorías", len(categorias))
        c4.metric("Ventas históricas", moneda(ventas.total if ventas else 0))
        st.caption("El nombre se cambia con la variable de entorno STORE_NAME.")

    with st.container(border=True):
        st.subheader("Datos de demostración", anchor=False)
        st.caption("Carga un catálogo de ejemplo con fotos y 30 días de ventas. "
                   "Solo añade productos si la tienda está vacía.")
        if st.button("Cargar datos de ejemplo", icon=":material/auto_awesome:"):
            cargar_datos_demo()
            avisar("Datos de ejemplo cargados")
            st.rerun()

    with st.container(border=True):
        st.subheader("Zona de peligro", anchor=False)
        st.caption("Borra todos los productos, categorías y ventas. No se puede deshacer.")
        confirmar = st.checkbox("Entiendo que se borrará todo y no se puede deshacer")
        if st.button("Vaciar base de datos", icon=":material/delete_forever:", disabled=not confirmar,
                     type="primary"):
            reset_db()
            st.session_state.pop("carrito", None)
            avisar("Base de datos vaciada", ":material/delete_forever:")
            st.rerun()
