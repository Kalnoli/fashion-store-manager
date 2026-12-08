"""Categorías como tarjetas, con su número de productos."""

from collections import Counter

import streamlit as st

import estado
from gestor import ErrorValidacion
from ui import avisar, encabezado, estado_vacio

COLUMNAS = 3


def _formulario() -> None:
    with st.form("form-categoria", clear_on_submit=True):
        st.markdown("**Nueva categoría**")
        c1, c2 = st.columns([1, 2])
        nombre = c1.text_input("Nombre")
        descripcion = c2.text_input("Descripción (opcional)")
        if st.form_submit_button("Crear categoría", type="primary", icon=":material/add:"):
            try:
                estado.categorias.crear_categoria(nombre, descripcion or None)
                avisar(f"Categoría creada: {nombre.strip()}")
                st.rerun()
            except (ErrorValidacion, ValueError) as e:
                st.error(str(e), icon=":material/error:")


def render() -> None:
    encabezado("Categorías", "Agrupa tu catálogo para encontrar y analizar productos más rápido.")
    _formulario()

    cats = estado.categorias.obtener_todas_categorias()
    if not cats:
        estado_vacio(":material/sell:", "Sin categorías", "Crea la primera con el formulario de arriba.")
        return

    conteo = Counter(p.categoria_id for p in estado.productos.obtener_todos_productos())
    columnas = st.columns(COLUMNAS)
    for i, c in enumerate(cats):
        n = conteo.get(c.id, 0)
        with columnas[i % COLUMNAS], st.container(border=True):
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f"**{c.nombre}**")
                st.space("stretch")
                st.badge(f"{n} producto{'s' if n != 1 else ''}", color="gray" if n == 0 else "blue")
            st.caption(c.descripcion or "Sin descripción")
            if st.button("Eliminar", key=f"delcat-{c.id}", icon=":material/delete:", disabled=n > 0,
                         help="Solo se pueden eliminar categorías sin productos" if n else None):
                try:
                    estado.categorias.eliminar_categoria(c.id)
                    avisar(f"Categoría eliminada: {c.nombre}", ":material/delete:")
                    st.rerun()
                except (ErrorValidacion, ValueError) as e:
                    st.error(str(e), icon=":material/error:")
