"""
Datos de demostración: categorías y productos de ejemplo.
Solo se cargan si la base de datos está vacía.
"""

from __future__ import annotations

from gestor import GestorCategorias, GestorProductos

CATEGORIAS_DEMO = [
    ("Camisas", "Camisas y blusas"),
    ("Pantalones", "Jeans y pantalones"),
    ("Vestidos", "Vestidos"),
    ("Zapatos", "Calzado"),
    ("Accesorios", "Bolsos y complementos"),
    ("Deportivo", "Ropa deportiva"),
    ("Abrigos", "Chaquetas y abrigos"),
    ("Ropa Interior", "Ropa interior"),
]

# (nombre, descripción, costo, venta, stock, talla, color, marca, categoría, imagen)
PRODUCTOS_DEMO = [
    ("Camisa Oxford Blanca", "Clásica de algodón", 25, 45, 50, "M", "Blanco", "Polo", "Camisas",
     "https://images.unsplash.com/photo-1596755094514-f87e34085b2c?w=400"),
    ("Jeans Slim Fit", "Corte moderno", 30, 60, 40, "32", "Azul", "Levi's", "Pantalones",
     "https://images.unsplash.com/photo-1542272454315-4c01d7abdf4a?w=400"),
    ("Vestido Floral Verano", "Tela ligera", 20, 55, 30, "M", "Multicolor", "Zara", "Vestidos",
     "https://images.unsplash.com/photo-1595777457583-95e059d581b8?w=400"),
    ("Zapatillas Running", "Deportivas con amortiguación", 40, 85, 25, "42", "Negro", "Nike", "Zapatos",
     "https://images.unsplash.com/photo-1542291026-7eec264c27ff?w=400"),
    ("Bolso de Cuero", "Elegante, cuero genuino", 35, 75, 8, "Único", "Marrón", "Gucci", "Accesorios",
     "https://images.unsplash.com/photo-1584917865442-de89df76afd3?w=400"),
]


def cargar_datos_demo(db_path: str | None = None) -> None:
    """Crea las categorías y productos de ejemplo que falten."""
    gestor_cat = GestorCategorias(db_path)
    existentes = {c.nombre for c in gestor_cat.obtener_todas_categorias()}
    for nombre, descripcion in CATEGORIAS_DEMO:
        if nombre not in existentes:
            gestor_cat.crear_categoria(nombre, descripcion)

    gestor_prod = GestorProductos(db_path)
    if gestor_prod.obtener_todos_productos(activos_only=False):
        return

    ids_categoria = {c.nombre: c.id for c in gestor_cat.obtener_todas_categorias()}
    for nombre, desc, costo, venta, stock, talla, color, marca, categoria, imagen in PRODUCTOS_DEMO:
        gestor_prod.crear_producto(
            nombre=nombre,
            descripcion=desc,
            precio_costo=costo,
            precio_venta=venta,
            stock=stock,
            categoria_id=ids_categoria[categoria],
            talla=talla,
            color=color,
            marca=marca,
            imagen_url=imagen,
        )
