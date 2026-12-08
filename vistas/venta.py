"""Punto de venta: productos a la izquierda, carrito a la derecha."""

import pandas as pd
import streamlit as st

import estado
from gestor import ErrorValidacion, ItemVenta
from ui import avisar, encabezado, estado_vacio, imagen_producto, moneda, tarjeta_producto

METODOS_PAGO = ["Efectivo", "Tarjeta", "Transferencia", "Otro"]
COLUMNAS = 3
CLAVE_CARRITO = "carrito"


def carrito() -> dict[int, int]:
    """Carrito como {producto_id: cantidad}. Se reemplaza entero en cada cambio."""
    return st.session_state.get(CLAVE_CARRITO, {})


def _guardar(nuevo: dict[int, int]) -> None:
    st.session_state[CLAVE_CARRITO] = {pid: c for pid, c in nuevo.items() if c > 0}


def agregar(producto_id: int, stock: int) -> None:
    actual = carrito()
    _guardar({**actual, producto_id: min(actual.get(producto_id, 0) + 1, stock)})


def cambiar(producto_id: int, cantidad: int) -> None:
    _guardar({**carrito(), producto_id: cantidad})


def _productos(lista) -> None:
    busqueda = st.text_input("Buscar producto", placeholder="Nombre o marca", icon=":material/search:",
                             label_visibility="collapsed")
    termino = busqueda.strip().lower()
    visibles = [p for p in lista if not termino or termino in f"{p.nombre} {p.marca or ''}".lower()]
    if not visibles:
        estado_vacio(":material/search_off:", "Sin resultados", "Prueba con otro nombre o marca.")
        return
    en_carrito = carrito()
    columnas = st.columns(COLUMNAS)
    for i, p in enumerate(visibles):
        with columnas[i % COLUMNAS], st.container(border=True, key=f"pcard-pos-{p.id}"):
            tarjeta_producto(p, f"pos-{p.id}")
            ya = en_carrito.get(p.id, 0)
            st.button(
                f"Añadir ({ya})" if ya else "Añadir", key=f"add-{p.id}", icon=":material/add_shopping_cart:",
                width="stretch", disabled=p.stock <= ya, on_click=agregar, args=(p.id, p.stock),
                type="primary" if ya else "secondary",
            )


def _lineas(por_id) -> float:
    total = 0.0
    for pid, cant in carrito().items():
        p = por_id.get(pid)
        if p is None:
            continue
        subtotal = p.precio_venta * cant
        total += subtotal
        with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"mini-cart-{pid}"):
            with st.container(width=48):
                imagen_producto(p)
            with st.container(gap=None):
                st.markdown(f"**{p.nombre}**")
                st.caption(f"{moneda(p.precio_venta)} c/u · {moneda(subtotal)}")
            st.number_input("Cantidad", min_value=0, max_value=p.stock, value=cant, step=1, width=96,
                            key=f"cant-{pid}-{cant}", label_visibility="collapsed",
                            on_change=lambda pid=pid, cant=cant: cambiar(pid, st.session_state[f"cant-{pid}-{cant}"]))
    return total


def _carrito(por_id) -> None:
    with st.container(border=True):
        unidades = sum(carrito().values())
        st.subheader(f"Carrito · {unidades} ud." if unidades else "Carrito", anchor=False)
        if not carrito():
            st.caption("Añade productos desde la lista para empezar la venta.")
            return
        total = _lineas(por_id)
        st.divider()
        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown("**Total**")
            st.space("stretch")
            st.markdown(f"<p class='cifra' style='font-size:1.6rem;font-weight:700;margin:0'>{moneda(total)}</p>",
                        unsafe_allow_html=True)
        metodo = st.segmented_control("Método de pago", METODOS_PAGO, default="Efectivo", required=True)
        cliente = st.text_input("Cliente (opcional)")
        notas = st.text_input("Notas (opcional)")
        if st.button("Cobrar " + moneda(total), type="primary", icon=":material/point_of_sale:", width="stretch"):
            _cobrar(total, metodo, cliente, notas)
        if st.button("Vaciar carrito", icon=":material/remove_shopping_cart:", type="tertiary", width="stretch"):
            _guardar({})
            st.rerun()


def _cobrar(total: float, metodo: str, cliente: str, notas: str) -> None:
    items = [ItemVenta(pid, cant) for pid, cant in carrito().items()]
    try:
        estado.transacciones.registrar_venta_carrito(
            items, cliente.strip() or None, f"Método: {metodo}. {notas}".strip()
        )
    except (ErrorValidacion, ValueError) as e:
        st.error(str(e), icon=":material/error:")
        return
    _guardar({})
    avisar(f"Venta registrada: {moneda(total)} ({metodo})", ":material/point_of_sale:")
    st.rerun()


def _recientes() -> None:
    ventas = estado.transacciones.obtener_ultimas_ventas(8)
    if not ventas:
        return
    st.subheader("Últimas ventas", anchor=False)
    df = pd.DataFrame([
        {"Fecha": v.fecha, "Producto": v.producto.nombre if v.producto else "—",
         "Unidades": abs(v.cantidad or 0), "Total": v.total, "Cliente": v.cliente or "—"}
        for v in ventas
    ])
    st.dataframe(df, hide_index=True, column_config={
        "Fecha": st.column_config.DatetimeColumn(format="DD/MM HH:mm"),
        "Total": st.column_config.NumberColumn(format="$%.2f"),
    })


def render() -> None:
    from paginas import PAGINAS

    encabezado("Punto de venta")
    lista = estado.productos.obtener_todos_productos()
    if not lista:
        estado_vacio(":material/checkroom:", "No hay productos para vender",
                     "Añade productos al catálogo para empezar.", PAGINAS["nuevo"], "Añadir producto")
        return
    por_id = {p.id: p for p in lista}
    izquierda, derecha = st.columns([5, 3], gap="medium")
    with izquierda:
        _productos(lista)
    with derecha:
        _carrito(por_id)
    _recientes()
