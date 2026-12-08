"""
Componentes visuales compartidos: estilos, tarjetas de producto, estados vacíos,
etiquetas de stock y formato de gráficos.

Los colores base vienen del tema de Streamlit (.streamlit/config.toml); aquí solo
se añaden los detalles que el tema no cubre.
"""

from __future__ import annotations

import os
from html import escape

import streamlit as st

from seguridad import url_imagen_segura

NOMBRE_TIENDA = os.environ.get("STORE_NAME", "Fashion Store")
UMBRAL_STOCK_BAJO = 10
IMAGEN_ACCESO = "https://images.unsplash.com/photo-1490481651871-ab68de25d43d?w=1200&h=1400&fit=crop&q=80"

_CSS = """
<style>
/* Números que cambian: cifras tabulares para que no "bailen" */
[data-testid="stMetricValue"], .cifra { font-variant-numeric: tabular-nums; }
[data-testid="stMetricValue"] > div { font-size: clamp(1.35rem, 1rem + 1.1vw, 2.1rem); white-space: nowrap; }
h1, h2, h3 { text-wrap: balance; }
[data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"] p { text-wrap: pretty; }

/* Tarjetas de producto (contenedores con key "pcard-...") */
[class*="st-key-pcard"] [data-testid="stImage"] img {
  aspect-ratio: 4 / 5; object-fit: cover; width: 100%;
  border-radius: 6px; outline: 1px solid var(--borde-imagen); outline-offset: -1px;
}
[class*="st-key-pcard"] .nombre { font-weight: 600; line-height: 1.3; margin: 0; }
[class*="st-key-pcard"] .meta { opacity: .72; font-size: .85rem; margin: 0; }
[class*="st-key-pcard"] .precio { font-weight: 700; font-size: 1.05rem; margin: 0; }

@media (max-width: 640px) {
  [class*="st-key-pcard"] [data-testid="stImage"] img { aspect-ratio: 4 / 3; max-height: 300px; }
}

/* Miniaturas en listas */
[class*="st-key-mini"] [data-testid="stImage"] img {
  aspect-ratio: 1; object-fit: cover; border-radius: 6px;
  outline: 1px solid var(--borde-imagen); outline-offset: -1px;
}

/* Portada de la pantalla de acceso */
.st-key-portada {
  background:
    linear-gradient(180deg, rgba(22,19,15,.15) 0%, rgba(22,19,15,.55) 45%, rgba(22,19,15,.88) 100%),
    url("__IMAGEN_ACCESO__") center / cover no-repeat;
  border-radius: 16px; padding: 40px 36px; min-height: 560px;
  justify-content: flex-end;
}
.st-key-portada, .st-key-portada * { color: #FFFFFF !important; }
.st-key-portada h1 { font-size: 2.6rem; line-height: 1.1; }
@media (max-width: 640px) { .st-key-portada { min-height: 300px; padding: 28px 22px; } }

/* Botones: respuesta táctil discreta, sin "transition: all" */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {
  transition-property: transform, background-color, border-color, box-shadow;
  transition-duration: 150ms; transition-timing-function: ease-out;
}
.stButton button:active, .stDownloadButton button:active, .stFormSubmitButton button:active {
  transform: scale(.97);
}
@media (prefers-reduced-motion: reduce) {
  * { transition-duration: 0ms !important; animation: none !important; }
  .stButton button:active, .stFormSubmitButton button:active { transform: none; }
}
:root { --borde-imagen: __BORDE__; }
</style>
"""


def es_oscuro() -> bool:
    tema = getattr(st.context, "theme", None)
    return bool(tema and tema.type == "dark")


def aplicar_estilos() -> None:
    borde = "rgba(255,255,255,.10)" if es_oscuro() else "rgba(0,0,0,.08)"
    css = _CSS.replace("__BORDE__", borde).replace("__IMAGEN_ACCESO__", IMAGEN_ACCESO)
    st.html(css)


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def fecha_larga(fecha) -> str:
    return f"{DIAS[fecha.weekday()].capitalize()} {fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}"


def avisar(mensaje: str, icono: str = ":material/check_circle:") -> None:
    """Guarda un aviso para mostrarlo después del próximo st.rerun()."""
    st.session_state["_aviso"] = (mensaje, icono)


def mostrar_avisos() -> None:
    aviso = st.session_state.pop("_aviso", None)
    if aviso:
        st.toast(aviso[0], icon=aviso[1])


def moneda(valor: float | None) -> str:
    return f"${(valor or 0):,.2f}"


def moneda_corta(valor: float | None) -> str:
    """Sin centavos, para indicadores grandes."""
    return f"${(valor or 0):,.0f}"


def encabezado(titulo: str, subtitulo: str | None = None) -> None:
    st.title(titulo, anchor=False)
    if subtitulo:
        st.caption(subtitulo)


def estado_vacio(icono: str, titulo: str, texto: str, enlace=None, etiqueta: str | None = None) -> None:
    """Bloque para listas vacías: explica qué falta y ofrece el siguiente paso."""
    with st.container(border=True, horizontal_alignment="center", gap="small"):
        st.markdown(f"## {icono}", text_alignment="center")
        st.markdown(f"**{titulo}**", text_alignment="center")
        st.caption(texto, text_alignment="center")
        if enlace is not None:
            st.page_link(enlace, label=etiqueta or "Continuar", icon=":material/arrow_forward:")


def estado_stock(stock: int) -> tuple[str, str, str]:
    """(texto, color, icono) para mostrar el stock con palabras, no solo con color."""
    if stock <= 0:
        return "Agotado", "red", ":material/block:"
    if stock <= UMBRAL_STOCK_BAJO:
        return f"Quedan {stock}", "orange", ":material/warning:"
    return f"{stock} en stock", "green", ":material/check_circle:"


def etiqueta_stock(stock: int) -> None:
    texto, color, icono = estado_stock(stock)
    st.badge(texto, icon=icono, color=color)


def _marcador_imagen(nombre: str) -> str:
    inicial = escape((nombre or "?").strip()[:1].upper())
    return (
        "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 400 500'>"
        "<rect width='400' height='500' fill='rgba(127,127,127,0.14)'/>"
        "<text x='200' y='290' text-anchor='middle' font-family='Georgia, serif' "
        f"font-size='160' fill='rgba(127,127,127,0.65)'>{inicial}</text></svg>"
    )


def imagen_producto(producto) -> None:
    url = producto.imagen_url or ""
    if url_imagen_segura(url):
        st.image(url, width="stretch", alt=producto.nombre)
    else:
        st.image(_marcador_imagen(producto.nombre), width="stretch", alt=producto.nombre)


def tarjeta_producto(producto, clave: str) -> None:
    """Imagen, nombre, datos y precio. Quien llama añade los botones debajo."""
    imagen_producto(producto)
    detalles = " · ".join(x for x in [producto.marca, producto.talla, producto.color] if x)
    st.markdown(
        f"<p class='nombre'>{escape(producto.nombre)}</p>"
        f"<p class='meta'>{escape(detalles) or '&nbsp;'}</p>",
        unsafe_allow_html=True,
    )
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"fila-{clave}"):
        st.markdown(f"<p class='precio cifra'>{moneda(producto.precio_venta)}</p>", unsafe_allow_html=True)
        etiqueta_stock(producto.stock)


def estilo_grafico(fig, alto: int = 320):
    """Márgenes y fondos coherentes; los colores los pone el tema de Streamlit."""
    fig.update_layout(
        height=alto,
        margin=dict(l=8, r=8, t=8, b=8),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None),
        hoverlabel=dict(font_size=13),
    )
    fig.update_xaxes(title=None, showgrid=False)
    fig.update_yaxes(title=None)
    return fig
