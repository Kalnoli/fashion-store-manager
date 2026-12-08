"""
Datos de demostración: categorías, productos y un historial de ventas de 30 días,
para que el panel y los reportes se vean con datos realistas.
Solo se cargan si la base de datos no tiene productos.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from database import Producto, Transaccion, get_session
from gestor import GestorCategorias, GestorProductos

UNSPLASH = "https://images.unsplash.com/photo-{}?w=600&h=750&fit=crop&q=80"
DIAS_HISTORIAL = 30
CLIENTES_DEMO = ["Ana Torres", "Luis Gómez", "Marta Ríos", "Sofía Vargas", "Diego Paz", None, None]
METODOS_DEMO = ["Efectivo", "Tarjeta", "Transferencia"]

CATEGORIAS_DEMO = [
    ("Camisas", "Camisas, blusas y camisetas"),
    ("Pantalones", "Jeans, joggers y pantalones de vestir"),
    ("Vestidos", "Vestidos de día y de noche"),
    ("Zapatos", "Calzado"),
    ("Accesorios", "Bolsos y complementos"),
    ("Deportivo", "Ropa deportiva y de descanso"),
    ("Abrigos", "Chaquetas, blazers y abrigos"),
    ("Ropa Interior", "Ropa interior"),
]


@dataclass(frozen=True)
class ProductoDemo:
    nombre: str
    descripcion: str
    costo: float
    venta: float
    stock_inicial: int
    vendidos: int
    talla: str
    color: str
    marca: str
    categoria: str
    foto: str

    @property
    def stock_final(self) -> int:
        return self.stock_inicial - self.vendidos


# Marcas ficticias: la demo no usa marcas ni logotipos reales.
PRODUCTOS_DEMO = [
    ProductoDemo("Camisa Oxford Blanca", "Algodón peinado, corte clásico", 25, 49, 40, 18, "M", "Blanco", "Casa Lino", "Camisas", "1596755094514-f87e34085b2c"),
    ProductoDemo("Camiseta Básica", "Algodón orgánico, cuello redondo", 8, 22, 60, 34, "L", "Blanco", "Casa Lino", "Camisas", "1521572163474-6864f9cf17ab"),
    ProductoDemo("Jeans Slim Fit", "Denim elástico, tiro medio", 30, 65, 35, 15, "32", "Azul", "Norte Denim", "Pantalones", "1542272454315-4c01d7abdf4a"),
    ProductoDemo("Jogger Rosa Palo", "Tejido fluido con pinzas", 18, 42, 20, 11, "S", "Rosa", "Atelier Sol", "Pantalones", "1594633312681-425c7b97ccd1"),
    ProductoDemo("Vestido Floral Verano", "Viscosa ligera, largo midi", 22, 58, 25, 12, "M", "Multicolor", "Atelier Sol", "Vestidos", "1595777457583-95e059d581b8"),
    ProductoDemo("Vestido Largo Celeste", "Gasa con escote en V", 28, 72, 14, 9, "S", "Celeste", "Atelier Sol", "Vestidos", "1539008835657-9e8e9680c956"),
    ProductoDemo("Zapatillas Blancas", "Cuero sintético, suela de goma", 35, 79, 30, 13, "41", "Blanco", "Paso Urbano", "Zapatos", "1525507119028-ed4c629a60a3"),
    ProductoDemo("Bolso de Cuero Rojo", "Cuero genuino, asa corta", 38, 89, 12, 12, "Único", "Rojo", "Cuero & Co", "Accesorios", "1584917865442-de89df76afd3"),
    ProductoDemo("Poncho Tejido", "Punto calado con flecos", 20, 48, 15, 6, "Único", "Crudo", "Tejido Andino", "Accesorios", "1434389677669-e08b4cac3105"),
    ProductoDemo("Sudadera con Capucha", "Felpa perchada, bolsillo canguro", 16, 39, 28, 10, "L", "Gris", "Movimiento", "Deportivo", "1556821840-3a63f95609a7"),
    ProductoDemo("Chaqueta de Cuero", "Cuero sintético, cierre asimétrico", 55, 129, 10, 4, "M", "Negro", "Cuero & Co", "Abrigos", "1551028719-00167b16eac5"),
    ProductoDemo("Bomber Terracota", "Satén con puños elásticos", 32, 74, 16, 7, "M", "Terracota", "Norte Denim", "Abrigos", "1591047139829-d91aecb6caea"),
    ProductoDemo("Blazer Azul Marino", "Lana fría, dos botones", 60, 139, 9, 3, "50", "Azul marino", "Casa Lino", "Abrigos", "1617137968427-85924c800a22"),
]


def cargar_datos_demo(db_path: str | None = None, con_historial: bool = True) -> None:
    """Crea las categorías que falten y, si no hay productos, el catálogo y su historial."""
    gestor_cat = GestorCategorias(db_path)
    existentes = {c.nombre for c in gestor_cat.obtener_todas_categorias()}
    for nombre, descripcion in CATEGORIAS_DEMO:
        if nombre not in existentes:
            gestor_cat.crear_categoria(nombre, descripcion)

    gestor_prod = GestorProductos(db_path)
    if gestor_prod.obtener_todos_productos(activos_only=False):
        return

    ids_categoria = {c.nombre: c.id for c in gestor_cat.obtener_todas_categorias()}
    creados = {}
    for demo in PRODUCTOS_DEMO:
        producto = gestor_prod.crear_producto(
            nombre=demo.nombre,
            descripcion=demo.descripcion,
            precio_costo=demo.costo,
            precio_venta=demo.venta,
            stock=demo.stock_inicial if con_historial else demo.stock_final,
            categoria_id=ids_categoria[demo.categoria],
            talla=demo.talla,
            color=demo.color,
            marca=demo.marca,
            imagen_url=UNSPLASH.format(demo.foto),
        )
        creados[producto.id] = demo

    if con_historial:
        _generar_historial(db_path, creados)


def _generar_historial(db_path: str | None, productos: dict[int, ProductoDemo], semilla: int = 7) -> None:
    """Reparte las unidades vendidas de cada producto en ventas de los últimos 30 días."""
    azar = random.Random(semilla)
    ahora = datetime.now()
    hoy = ahora.date()
    with get_session(db_path) as session:
        for producto_id, demo in productos.items():
            producto = session.get(Producto, producto_id)
            pendientes = demo.vendidos
            while pendientes > 0:
                cantidad = min(pendientes, azar.choice([1, 1, 1, 2, 2, 3]))
                pendientes -= cantidad
                dia = hoy - timedelta(days=azar.randrange(DIAS_HISTORIAL))
                hora = time(azar.randint(10, 19), azar.randint(0, 59))
                fecha = min(datetime.combine(dia, hora), ahora)  # nunca en el futuro
                session.add(
                    Transaccion(
                        tipo="venta",
                        producto_id=producto_id,
                        cantidad=-cantidad,
                        precio_unitario=demo.venta,
                        total=cantidad * demo.venta,
                        cliente=azar.choice(CLIENTES_DEMO),
                        notas=f"Método: {azar.choice(METODOS_DEMO)}.",
                        fecha=fecha,
                    )
                )
            producto.stock = demo.stock_final
        session.commit()
