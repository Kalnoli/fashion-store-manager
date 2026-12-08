"""Catálogo en formato lookbook, con edición y borrado en ventanas modales."""

from datetime import datetime

import pandas as pd
import streamlit as st

import estado
from gestor import ErrorValidacion
from seguridad import imagen_a_data_uri
from ui import avisar, encabezado, estado_vacio, tarjeta_producto

COLUMNAS = 4
ORDENES = {
    "Más recientes": (lambda p: p.fecha_creacion, True),
    "Nombre (A-Z)": (lambda p: p.nombre.lower(), False),
    "Precio: menor a mayor": (lambda p: p.precio_venta, False),
    "Precio: mayor a menor": (lambda p: p.precio_venta, True),
    "Menos stock primero": (lambda p: p.stock, False),
}
TIPOS_IMAGEN = ["jpg", "jpeg", "png", "webp"]


def imagen_elegida(archivo, url: str) -> str | None:
    """La imagen subida (validada) tiene prioridad sobre la URL escrita."""
    if archivo is not None:
        return imagen_a_data_uri(archivo.name, archivo.getvalue())
    return url.strip() or None


@st.dialog("Editar producto", width="large", icon=":material/edit:")
def dialogo_editar(producto_id: int) -> None:
    p = estado.productos.obtener_producto(producto_id)
    if p is None:
        st.error("El producto ya no existe.")
        return
    cats = estado.categorias.obtener_todas_categorias()
    nombres = [c.nombre for c in cats]
    with st.form("form-editar", border=False):
        c1, c2 = st.columns(2)
        nombre = c1.text_input("Nombre", value=p.nombre)
        categoria = c2.selectbox(
            "Categoría", nombres,
            index=nombres.index(p.categoria.nombre) if p.categoria and p.categoria.nombre in nombres else 0,
        )
        descripcion = st.text_area("Descripción", value=p.descripcion or "", height=80)
        c1, c2, c3 = st.columns(3)
        costo = c1.number_input("Costo ($)", min_value=0.0, value=float(p.precio_costo), step=0.5, format="%.2f")
        venta = c2.number_input("Precio de venta ($)", min_value=0.0, value=float(p.precio_venta), step=0.5, format="%.2f")
        stock = c3.number_input("Stock", min_value=0, value=int(p.stock or 0), step=1)
        c1, c2, c3 = st.columns(3)
        talla = c1.text_input("Talla", value=p.talla or "")
        color = c2.text_input("Color", value=p.color or "")
        marca = c3.text_input("Marca", value=p.marca or "")
        url = st.text_input("URL de la imagen", value=p.imagen_url if (p.imagen_url or "").startswith("http") else "")
        archivo = st.file_uploader("O sube una foto nueva (JPG, PNG o WEBP, máx. 2 MB)", type=TIPOS_IMAGEN)
        guardar = st.form_submit_button("Guardar cambios", type="primary", icon=":material/save:", width="stretch")
    if guardar:
        try:
            imagen = imagen_elegida(archivo, url) if (archivo or url.strip()) else p.imagen_url
            estado.productos.actualizar_producto(
                p.id, nombre=nombre, descripcion=descripcion, precio_costo=costo, precio_venta=venta,
                stock=int(stock), talla=talla, color=color, marca=marca, imagen_url=imagen,
                categoria_id=cats[nombres.index(categoria)].id if cats else None,
            )
            avisar(f"Guardado: {nombre}")
            st.rerun()
        except (ErrorValidacion, ValueError) as e:
            st.error(str(e), icon=":material/error:")


@st.dialog("¿Eliminar producto?", icon=":material/delete:")
def dialogo_eliminar(producto_id: int, nombre: str) -> None:
    st.write(f"**{nombre}** dejará de aparecer en el catálogo y en el punto de venta. "
             "Su historial de ventas se conserva.")
    c1, c2 = st.columns(2)
    if c1.button("Cancelar", width="stretch"):
        st.rerun()
    if c2.button("Eliminar", type="primary", icon=":material/delete:", width="stretch"):
        estado.productos.eliminar_producto(producto_id)
        avisar(f"Eliminado: {nombre}", ":material/delete:")
        st.rerun()


def _filtros(cats):
    with st.container(horizontal=True, vertical_alignment="bottom"):
        busqueda = st.text_input("Buscar", placeholder="Nombre, marca o descripción", icon=":material/search:", width=320)
        orden = st.selectbox("Ordenar por", list(ORDENES), width=220)
    opciones = ["Todas"] + [c.nombre for c in cats]
    categoria = st.pills("Categoría", opciones, default="Todas", label_visibility="collapsed") or "Todas"
    return busqueda, orden, categoria


def _exportar(lista) -> None:
    df = pd.DataFrame([
        {
            "ID": p.id, "Nombre": p.nombre, "Categoría": p.categoria.nombre if p.categoria else "",
            "Marca": p.marca, "Talla": p.talla, "Color": p.color,
            "Costo": p.precio_costo, "Venta": p.precio_venta, "Stock": p.stock,
        }
        for p in lista
    ])
    st.download_button(
        "Exportar CSV", df.to_csv(index=False, encoding="utf-8-sig"),
        f"catalogo_{datetime.now():%Y%m%d_%H%M}.csv", mime="text/csv", icon=":material/download:",
    )


def render() -> None:
    from paginas import PAGINAS

    with st.container(horizontal=True, vertical_alignment="bottom"):
        encabezado("Catálogo")
        st.space("stretch")
        st.page_link(PAGINAS["nuevo"], label="Nuevo producto", icon=":material/add:")

    cats = estado.categorias.obtener_todas_categorias()
    busqueda, orden, categoria = _filtros(cats)
    cat_id = next((c.id for c in cats if c.nombre == categoria), None)
    lista = estado.productos.buscar_productos(termino=busqueda, categoria_id=cat_id)
    clave, descendente = ORDENES[orden]
    lista = sorted(lista, key=clave, reverse=descendente)

    if not lista:
        if busqueda or cat_id:
            estado_vacio(":material/search_off:", "Sin resultados",
                         "Prueba con otra búsqueda o elige «Todas» las categorías.")
        else:
            estado_vacio(":material/checkroom:", "Todavía no hay productos",
                         "Crea tu primer producto para empezar a vender.", PAGINAS["nuevo"], "Añadir producto")
        return

    with st.container(horizontal=True, vertical_alignment="center"):
        st.caption(f"{len(lista)} producto{'s' if len(lista) != 1 else ''}")
        st.space("stretch")
        _exportar(lista)

    columnas = st.columns(COLUMNAS)
    for i, p in enumerate(lista):
        with columnas[i % COLUMNAS], st.container(border=True, key=f"pcard-cat-{p.id}"):
            tarjeta_producto(p, f"cat-{p.id}")
            with st.container(horizontal=True, gap="small"):
                if st.button("Editar", key=f"ed-{p.id}", icon=":material/edit:", width="stretch"):
                    dialogo_editar(p.id)
                if st.button("Eliminar", key=f"el-{p.id}", icon=":material/delete:", width="stretch",
                             help=f"Eliminar {p.nombre}"):
                    dialogo_eliminar(p.id, p.nombre)
