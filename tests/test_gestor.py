import pytest

from database import reset_db
from gestor import ErrorValidacion, ItemVenta, StockInsuficiente
from seed import CATEGORIAS_DEMO, PRODUCTOS_DEMO, cargar_datos_demo


# ---------- Productos ----------

def test_crear_producto_guarda_datos_y_categoria(gestores, producto, categoria):
    gp, _, _ = gestores
    guardado = gp.obtener_producto(producto.id)
    assert guardado.nombre == "Camisa Test"
    assert guardado.categoria.nombre == categoria.nombre
    assert guardado.ganancia == 10
    assert guardado.margen_ganancia == 50


@pytest.mark.parametrize(
    "costo, venta, stock, mensaje",
    [
        (-1, 20, 5, "costo"),
        (10, 0, 5, "mayor que 0"),
        (30, 20, 5, "menor que el costo"),
        (10, 20, -1, "stock"),
    ],
)
def test_crear_producto_rechaza_datos_invalidos(gestores, categoria, costo, venta, stock, mensaje):
    gp, _, _ = gestores
    with pytest.raises(ErrorValidacion, match=mensaje):
        gp.crear_producto("X", "", costo, venta, stock, categoria.id)


def test_crear_producto_exige_nombre(gestores, categoria):
    gp, _, _ = gestores
    with pytest.raises(ErrorValidacion, match="nombre"):
        gp.crear_producto("   ", "", 10, 20, 1, categoria.id)


def test_actualizar_producto_valida_y_cambia(gestores, producto):
    gp, _, _ = gestores
    actualizado = gp.actualizar_producto(producto.id, precio_venta=25, stock=7)
    assert actualizado.precio_venta == 25
    assert actualizado.stock == 7
    with pytest.raises(ErrorValidacion):
        gp.actualizar_producto(producto.id, stock=-3)


def test_actualizar_producto_no_permite_campos_internos(gestores, producto):
    gp, _, _ = gestores
    with pytest.raises(ErrorValidacion, match="no editables"):
        gp.actualizar_producto(producto.id, id=999)


def test_eliminar_producto_es_borrado_logico(gestores, producto):
    gp, _, _ = gestores
    assert gp.eliminar_producto(producto.id)
    assert gp.obtener_todos_productos() == []
    assert len(gp.obtener_todos_productos(activos_only=False)) == 1


def test_buscar_por_termino_y_categoria(gestores, producto, categoria):
    gp, gc, _ = gestores
    otra = gc.crear_categoria("Zapatos")
    gp.crear_producto("Zapatilla", "", 30, 60, 2, otra.id, marca="Nike")
    assert [p.nombre for p in gp.buscar_productos("camisa")] == ["Camisa Test"]
    assert [p.nombre for p in gp.buscar_productos("nike")] == ["Zapatilla"]
    assert [p.nombre for p in gp.buscar_productos("", categoria_id=categoria.id)] == ["Camisa Test"]


def test_actualizar_stock_no_deja_negativo(gestores, producto):
    gp, _, _ = gestores
    assert gp.actualizar_stock(producto.id, 3).stock == 8
    with pytest.raises(StockInsuficiente):
        gp.actualizar_stock(producto.id, -100)


def test_productos_bajo_stock(gestores, producto):
    gp, _, _ = gestores
    assert [p.id for p in gp.obtener_productos_bajo_stock(5)] == [producto.id]
    assert gp.obtener_productos_bajo_stock(4) == []


# ---------- Categorías ----------

def test_categoria_duplicada_da_error(gestores, categoria):
    _, gc, _ = gestores
    with pytest.raises(ErrorValidacion, match="Ya existe"):
        gc.crear_categoria("Camisas")


def test_no_elimina_categoria_con_productos_activos(gestores, producto, categoria):
    gp, gc, _ = gestores
    assert not gc.eliminar_categoria(categoria.id)
    gp.eliminar_producto(producto.id)
    assert gc.eliminar_categoria(categoria.id)


# ---------- Ventas ----------

def test_venta_descuenta_stock_y_suma_total(gestores, producto):
    gp, _, gt = gestores
    gt.registrar_venta(producto.id, 2, cliente="Ana")
    assert gp.obtener_producto(producto.id).stock == 3
    totales = gt.obtener_ventas_totales()
    assert totales.total == 40
    assert totales.cantidad == 1


def test_carrito_con_stock_insuficiente_no_registra_nada(gestores, producto, categoria):
    gp, _, gt = gestores
    otro = gp.crear_producto("Pantalón", "", 10, 30, 10, categoria.id)
    # Dos líneas del mismo producto que juntas superan su stock (5).
    items = [ItemVenta(otro.id, 1), ItemVenta(producto.id, 3), ItemVenta(producto.id, 3)]
    with pytest.raises(StockInsuficiente):
        gt.registrar_venta_carrito(items)
    assert gp.obtener_producto(producto.id).stock == 5
    assert gp.obtener_producto(otro.id).stock == 10
    assert gt.obtener_todas_transacciones() == []


def test_carrito_valido_registra_todas_las_lineas(gestores, producto, categoria):
    gp, _, gt = gestores
    otro = gp.crear_producto("Pantalón", "", 10, 30, 10, categoria.id)
    ventas = gt.registrar_venta_carrito([ItemVenta(producto.id, 2), ItemVenta(otro.id, 4)], "Luis", "Efectivo")
    assert len(ventas) == 2
    assert gp.obtener_producto(producto.id).stock == 3
    assert gp.obtener_producto(otro.id).stock == 6
    assert gt.obtener_ventas_totales().total == 2 * 20 + 4 * 30
    assert [v.producto.nombre for v in gt.obtener_ultimas_ventas()] == ["Pantalón", "Camisa Test"]


@pytest.mark.parametrize("items", [[], [ItemVenta(1, 0)]])
def test_carrito_vacio_o_cantidad_cero_da_error(gestores, producto, items):
    _, _, gt = gestores
    with pytest.raises(ErrorValidacion):
        gt.registrar_venta_carrito(items)


def test_no_vende_producto_eliminado(gestores, producto):
    gp, _, gt = gestores
    gp.eliminar_producto(producto.id)
    with pytest.raises(ErrorValidacion, match="no existe"):
        gt.registrar_venta(producto.id, 1)


# ---------- Datos demo y reset ----------

def test_datos_demo_usan_la_categoria_correcta(db_path, gestores):
    gp, gc, _ = gestores
    cargar_datos_demo(db_path)
    cargar_datos_demo(db_path)  # idempotente: no duplica nada
    assert len(gc.obtener_todas_categorias()) == len(CATEGORIAS_DEMO)
    productos = gp.obtener_todos_productos()
    assert len(productos) == len(PRODUCTOS_DEMO)
    esperado = {d.nombre: d.categoria for d in PRODUCTOS_DEMO}
    for p in productos:
        assert p.categoria.nombre == esperado[p.nombre]


def test_historial_demo_cuadra_con_el_stock(db_path, gestores):
    gp, _, gt = gestores
    cargar_datos_demo(db_path)
    por_nombre = {d.nombre: d for d in PRODUCTOS_DEMO}
    for p in gp.obtener_todos_productos():
        assert p.stock == por_nombre[p.nombre].stock_final
    vendidos = {v.nombre: v.unidades for v in gt.productos_mas_vendidos(limite=50)}
    assert vendidos == {d.nombre: d.vendidos for d in PRODUCTOS_DEMO}
    diarias = gt.ventas_por_dia(30)
    assert sum(d.unidades for d in diarias) == sum(d.vendidos for d in PRODUCTOS_DEMO)
    assert round(sum(d.total for d in diarias), 2) == sum(d.vendidos * d.venta for d in PRODUCTOS_DEMO)


def test_demo_sin_historial_deja_stock_final_y_sin_ventas(db_path, gestores):
    gp, _, gt = gestores
    cargar_datos_demo(db_path, con_historial=False)
    assert gt.obtener_todas_transacciones() == []
    assert sum(p.stock for p in gp.obtener_todos_productos()) == sum(d.stock_final for d in PRODUCTOS_DEMO)


def test_ventas_por_dia_rellena_dias_sin_ventas(gestores, producto):
    _, _, gt = gestores
    gt.registrar_venta(producto.id, 2)
    diarias = gt.ventas_por_dia(7)
    assert len(diarias) == 7
    assert diarias[-1].total == 40 and diarias[-1].unidades == 2
    assert all(d.total == 0 for d in diarias[:-1])


def test_productos_mas_vendidos_ordena_por_unidades(gestores, producto, categoria):
    gp, _, gt = gestores
    otro = gp.crear_producto("Pantalón", "", 10, 30, 10, categoria.id)
    gt.registrar_venta(producto.id, 1)
    gt.registrar_venta(otro.id, 3)
    top = gt.productos_mas_vendidos()
    assert [(t.nombre, t.unidades, t.total) for t in top] == [("Pantalón", 3, 90), ("Camisa Test", 1, 20)]


def test_reset_db_vacia_todo(db_path, gestores):
    gp, gc, _ = gestores
    cargar_datos_demo(db_path)
    reset_db(db_path)
    assert gp.obtener_todos_productos(activos_only=False) == []
    assert gc.obtener_todas_categorias() == []
