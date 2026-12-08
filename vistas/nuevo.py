"""Alta de producto en un formulario agrupado por secciones."""

import streamlit as st

import estado
from gestor import ErrorValidacion
from ui import avisar, encabezado, estado_vacio, moneda
from vistas.catalogo import TIPOS_IMAGEN, imagen_elegida


def render() -> None:
    from paginas import PAGINAS

    encabezado("Nuevo producto", "Completa los datos básicos; el resto es opcional.")
    cats = estado.categorias.obtener_todas_categorias()
    if not cats:
        estado_vacio(":material/sell:", "Primero crea una categoría",
                     "Cada producto pertenece a una categoría.", PAGINAS["categorias"], "Crear categoría")
        return

    with st.form("form-nuevo", clear_on_submit=True, border=False):
        with st.container(border=True):
            st.subheader("Producto", anchor=False)
            c1, c2 = st.columns([2, 1])
            nombre = c1.text_input("Nombre *", placeholder="Ej.: Camisa de lino blanca")
            categoria = c2.selectbox("Categoría *", [c.nombre for c in cats])
            descripcion = st.text_area("Descripción", height=80, placeholder="Tejido, corte, detalles…")
        with st.container(border=True):
            st.subheader("Precio y stock", anchor=False)
            c1, c2, c3 = st.columns(3)
            costo = c1.number_input("Costo ($) *", min_value=0.0, step=0.5, format="%.2f")
            venta = c2.number_input("Precio de venta ($) *", min_value=0.0, step=0.5, format="%.2f")
            stock = c3.number_input("Stock inicial", min_value=0, step=1)
        with st.container(border=True):
            st.subheader("Detalles", anchor=False)
            c1, c2, c3 = st.columns(3)
            talla = c1.text_input("Talla", placeholder="S, M, L, 38…")
            color = c2.text_input("Color")
            marca = c3.text_input("Marca")
        with st.container(border=True):
            st.subheader("Foto", anchor=False)
            archivo = st.file_uploader("Sube una foto (JPG, PNG o WEBP, máx. 2 MB)", type=TIPOS_IMAGEN)
            url = st.text_input("…o pega la URL de una imagen", placeholder="https://")
        guardar = st.form_submit_button("Guardar producto", type="primary", icon=":material/save:")

    if guardar:
        try:
            p = estado.productos.crear_producto(
                nombre=nombre, descripcion=descripcion or None, precio_costo=costo, precio_venta=venta,
                stock=int(stock), categoria_id=next(c.id for c in cats if c.nombre == categoria),
                talla=talla or None, color=color or None, marca=marca or None,
                imagen_url=imagen_elegida(archivo, url),
            )
            avisar(f"Producto creado: {p.nombre} · margen {p.margen_ganancia:.0f}% ({moneda(p.ganancia)})")
            st.switch_page(PAGINAS["catalogo"])
        except (ErrorValidacion, ValueError) as e:
            st.error(str(e), icon=":material/error:")
