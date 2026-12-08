"""Páginas de la app y su agrupación en el menú lateral."""

import streamlit as st

from vistas import ajustes, catalogo, categorias, nuevo, reportes, resumen, venta

PAGINAS = {
    "resumen": st.Page(resumen.render, title="Resumen", icon=":material/space_dashboard:",
                       url_path="resumen", default=True),
    "catalogo": st.Page(catalogo.render, title="Catálogo", icon=":material/checkroom:", url_path="catalogo"),
    "nuevo": st.Page(nuevo.render, title="Nuevo producto", icon=":material/add_circle:", url_path="nuevo"),
    "categorias": st.Page(categorias.render, title="Categorías", icon=":material/sell:", url_path="categorias"),
    "venta": st.Page(venta.render, title="Punto de venta", icon=":material/point_of_sale:", url_path="venta"),
    "reportes": st.Page(reportes.render, title="Reportes", icon=":material/insights:", url_path="reportes"),
    "ajustes": st.Page(ajustes.render, title="Configuración", icon=":material/settings:", url_path="ajustes"),
}

SECCIONES = {
    "Tienda": [PAGINAS[k] for k in ("resumen", "catalogo", "nuevo", "categorias")],
    "Ventas": [PAGINAS[k] for k in ("venta", "reportes")],
    "Ajustes": [PAGINAS["ajustes"]],
}
