"""Resumen: el pulso de la tienda en una pantalla."""

from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

import estado
from gestor import ErrorValidacion
from ui import (
    NOMBRE_TIENDA,
    UMBRAL_STOCK_BAJO,
    avisar,
    encabezado,
    estado_vacio,
    estilo_grafico,
    etiqueta_stock,
    fecha_larga,
    imagen_producto,
    moneda,
    moneda_corta,
)


@st.dialog("Reponer stock", icon=":material/inventory:")
def dialogo_reponer(producto_id: int, nombre: str, stock: int) -> None:
    st.write(f"**{nombre}** · stock actual: {stock}")
    cantidad = st.number_input("Unidades que entran", min_value=1, value=10, step=1)
    if st.button("Registrar entrada", type="primary", icon=":material/add_box:", width="stretch"):
        try:
            estado.productos.actualizar_stock(producto_id, int(cantidad), tipo="compra")
            avisar(f"Entraron {int(cantidad)} unidades de {nombre}")
            st.rerun()
        except ErrorValidacion as e:
            st.error(str(e))


def _variacion(actual: float, anterior: float) -> str | None:
    if anterior == 0:
        return None
    return f"{(actual - anterior) / anterior * 100:+.0f}% vs. 7 días previos"


def _indicadores(productos, diarias) -> None:
    total_30 = sum(d.total for d in diarias)
    unidades_30 = sum(d.unidades for d in diarias)
    ultimos7 = sum(d.total for d in diarias[-7:])
    previos7 = sum(d.total for d in diarias[-14:-7])
    unid7 = sum(d.unidades for d in diarias[-7:])
    unid_prev7 = sum(d.unidades for d in diarias[-14:-7])
    criticos = [p for p in productos if p.stock <= UMBRAL_STOCK_BAJO]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(
        "Ventas · 30 días", moneda_corta(total_30), _variacion(ultimos7, previos7),
        chart_data=[d.total for d in diarias], chart_type="area", border=True,
    )
    c2.metric(
        "Unidades vendidas", f"{unidades_30:,}", _variacion(unid7, unid_prev7),
        chart_data=[d.unidades for d in diarias], chart_type="bar", border=True,
    )
    c3.metric(
        "Valor del inventario", moneda_corta(sum(p.precio_costo * p.stock for p in productos)),
        help="Unidades en stock por su precio de costo.", border=True,
    )
    c4.metric(
        "Por reponer", len(criticos),
        help=f"Productos agotados o con {UMBRAL_STOCK_BAJO} unidades o menos.", border=True,
    )


def _grafico_ventas(diarias) -> None:
    with st.container(border=True):
        st.subheader("Ventas diarias", anchor=False)
        df = pd.DataFrame({"Día": [d.dia for d in diarias], "Ventas": [d.total for d in diarias]})
        fig = px.area(df, x="Día", y="Ventas", line_shape="linear")
        fig.update_traces(hovertemplate="%{x|%d %b}<br><b>$%{y:,.2f}</b><extra></extra>")
        fig.update_yaxes(tickprefix="$", separatethousands=True, rangemode="tozero")
        st.plotly_chart(estilo_grafico(fig, 300), width="stretch", config={"displayModeBar": False})


def _mas_vendidos(por_id) -> None:
    with st.container(border=True, height="stretch"):
        st.subheader("Más vendidos", anchor=False)
        top = estado.transacciones.productos_mas_vendidos(5)
        if not top:
            st.caption("Aún no hay ventas.")
        for posicion, item in enumerate(top, start=1):
            with st.container(horizontal=True, vertical_alignment="center", key=f"mini-top-{item.producto_id}"):
                producto = por_id.get(item.producto_id)
                with st.container(width=52):
                    if producto:
                        imagen_producto(producto)
                with st.container(gap=None):
                    st.markdown(f"**{posicion}. {item.nombre}**")
                    st.caption(f"{item.unidades} unidades · {moneda(item.total)}")


def _reposicion(productos) -> None:
    st.subheader("Necesitan reposición", anchor=False)
    criticos = sorted((p for p in productos if p.stock <= UMBRAL_STOCK_BAJO), key=lambda p: p.stock)
    if not criticos:
        st.success("Todo el inventario tiene stock suficiente.", icon=":material/check_circle:")
        return
    columnas = st.columns(3)
    for i, p in enumerate(criticos[:6]):
        with columnas[i % 3], st.container(border=True, key=f"mini-rep-{p.id}"):
            with st.container(horizontal=True, vertical_alignment="center"):
                with st.container(width=64):
                    imagen_producto(p)
                with st.container(gap=None):
                    st.markdown(f"**{p.nombre}**")
                    etiqueta_stock(p.stock)
            if st.button("Reponer", key=f"rep-{p.id}", icon=":material/add_box:", width="stretch"):
                dialogo_reponer(p.id, p.nombre, p.stock)


def render() -> None:
    from paginas import PAGINAS

    encabezado(f"Resumen de {NOMBRE_TIENDA}", fecha_larga(date.today()))
    productos = estado.productos.obtener_todos_productos()
    if not productos:
        estado_vacio(
            ":material/checkroom:", "Tu catálogo está vacío",
            "Añade tu primer producto para ver aquí ventas, stock y alertas.",
            PAGINAS["nuevo"], "Añadir producto",
        )
        return

    diarias = estado.transacciones.ventas_por_dia(30)
    _indicadores(productos, diarias)

    izquierda, derecha = st.columns([2, 1])
    with izquierda:
        if any(d.total for d in diarias):
            _grafico_ventas(diarias)
        else:
            estado_vacio(
                ":material/point_of_sale:", "Todavía no hay ventas",
                "Cuando registres ventas verás aquí su evolución día a día.",
                PAGINAS["venta"], "Registrar una venta",
            )
    with derecha:
        _mas_vendidos({p.id: p for p in productos})

    _reposicion(productos)
