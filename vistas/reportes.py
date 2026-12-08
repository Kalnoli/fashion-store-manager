"""Reportes: ventas, inventario y exportación."""

from datetime import datetime
from io import BytesIO

import pandas as pd
import plotly.express as px
import streamlit as st

import estado
from ui import encabezado, estado_vacio, estilo_grafico, moneda

PERIODOS = {"7 días": 7, "30 días": 30, "90 días": 90}
CONFIG_GRAFICO = {"displayModeBar": False}


def _tabla_productos(productos) -> pd.DataFrame:
    return pd.DataFrame([
        {
            "ID": p.id, "Producto": p.nombre, "Categoría": p.categoria.nombre if p.categoria else "Sin categoría",
            "Marca": p.marca or "", "Costo": p.precio_costo, "Venta": p.precio_venta,
            "Ganancia": round(p.ganancia, 2), "Margen %": round(p.margen_ganancia, 1), "Stock": p.stock,
        }
        for p in productos
    ])


def _ventas() -> None:
    periodo = st.segmented_control("Periodo", list(PERIODOS), default="30 días", required=True,
                                   label_visibility="collapsed")
    diarias = estado.transacciones.ventas_por_dia(PERIODOS[periodo])
    total = sum(d.total for d in diarias)
    unidades = sum(d.unidades for d in diarias)
    dias_con_venta = sum(1 for d in diarias if d.unidades)
    c1, c2, c3 = st.columns(3)
    c1.metric("Ingresos", moneda(total), border=True)
    c2.metric("Unidades", f"{unidades:,}", border=True)
    c3.metric("Ticket medio por día con ventas", moneda(total / dias_con_venta if dias_con_venta else 0),
              border=True)
    if not unidades:
        estado_vacio(":material/bar_chart:", "Sin ventas en este periodo",
                     "Cuando registres ventas verás aquí su evolución.")
        return
    df = pd.DataFrame(diarias)
    fig = px.bar(df, x="dia", y="total", labels={"dia": "Día", "total": "Ventas"})
    fig.update_traces(hovertemplate="%{x|%d %b}<br>$%{y:,.2f}<extra></extra>")
    fig.update_yaxes(tickprefix="$")
    st.plotly_chart(estilo_grafico(fig), config=CONFIG_GRAFICO)

    top = estado.transacciones.productos_mas_vendidos(8)
    if top:
        st.subheader("Productos más vendidos", anchor=False)
        df_top = pd.DataFrame(top).rename(columns={"nombre": "Producto", "unidades": "Unidades", "total": "Ingresos"})
        st.dataframe(df_top[["Producto", "Unidades", "Ingresos"]], hide_index=True, column_config={
            "Unidades": st.column_config.ProgressColumn(format="%d", min_value=0,
                                                         max_value=int(df_top["Unidades"].max())),
            "Ingresos": st.column_config.NumberColumn(format="$%.2f"),
        })


def _inventario(df: pd.DataFrame) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Valor a costo", moneda((df["Costo"] * df["Stock"]).sum()), border=True)
    c2.metric("Valor a precio de venta", moneda((df["Venta"] * df["Stock"]).sum()), border=True)
    c3.metric("Ganancia potencial", moneda((df["Ganancia"] * df["Stock"]).sum()), border=True)
    c4.metric("Margen medio", f"{df['Margen %'].mean():.1f}%", border=True)

    izquierda, derecha = st.columns(2, gap="large")
    with izquierda:
        st.subheader("Stock por categoría", anchor=False)
        por_cat = df.groupby("Categoría", as_index=False)["Stock"].sum().sort_values("Stock")
        fig = px.bar(por_cat, x="Stock", y="Categoría", orientation="h")
        fig.update_traces(hovertemplate="%{y}: %{x} ud.<extra></extra>")
        st.plotly_chart(estilo_grafico(fig), config=CONFIG_GRAFICO)
    with derecha:
        st.subheader("Mayor margen por unidad", anchor=False)
        mejores = df.nlargest(8, "Ganancia").sort_values("Ganancia")
        fig = px.bar(mejores, x="Ganancia", y="Producto", orientation="h")
        fig.update_traces(hovertemplate="%{y}: $%{x:,.2f}<extra></extra>")
        fig.update_xaxes(tickprefix="$")
        st.plotly_chart(estilo_grafico(fig), config=CONFIG_GRAFICO)


def _exportar(df: pd.DataFrame) -> None:
    st.caption("Descarga tu inventario y tus ventas para tu contador o tu hoja de cálculo.")
    ventas = estado.transacciones.obtener_todas_transacciones(limite=5000)
    df_ventas = pd.DataFrame([
        {"Fecha": t.fecha, "Tipo": t.tipo, "Producto": t.producto.nombre if t.producto else "",
         "Cantidad": t.cantidad, "Precio unitario": t.precio_unitario, "Total": t.total,
         "Cliente": t.cliente or "", "Notas": t.notas or ""}
        for t in ventas
    ])
    salida = BytesIO()
    with pd.ExcelWriter(salida, engine="xlsxwriter") as libro:
        df.to_excel(libro, sheet_name="Inventario", index=False)
        df_ventas.to_excel(libro, sheet_name="Movimientos", index=False)
    marca = f"{datetime.now():%Y%m%d_%H%M}"
    with st.container(horizontal=True):
        st.download_button("Excel (inventario + movimientos)", salida.getvalue(), f"reporte_{marca}.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           icon=":material/table_view:", type="primary")
        st.download_button("Inventario en CSV", df.to_csv(index=False, encoding="utf-8-sig"),
                           f"inventario_{marca}.csv", mime="text/csv", icon=":material/download:")


def render() -> None:
    from paginas import PAGINAS

    encabezado("Reportes")
    productos = estado.productos.obtener_todos_productos()
    if not productos:
        estado_vacio(":material/insights:", "Aún no hay datos", "Añade productos para ver reportes.",
                     PAGINAS["nuevo"], "Añadir producto")
        return
    df = _tabla_productos(productos)
    ventas, inventario, exportar = st.tabs(["Ventas", "Inventario", "Exportar"])
    with ventas:
        _ventas()
    with inventario:
        _inventario(df)
    with exportar:
        _exportar(df)
