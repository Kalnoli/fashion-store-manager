"""
Módulo de gestión de la tienda
CRUD de productos y categorías, y registro de ventas.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable, NamedTuple

from sqlalchemy import func
from sqlalchemy.orm import joinedload

from database import Categoria, Producto, Transaccion, get_session

# Campos que se pueden cambiar desde actualizar_producto (evita que se
# sobrescriban id, fechas u otros atributos internos).
CAMPOS_EDITABLES = frozenset(
    {
        "nombre",
        "descripcion",
        "precio_costo",
        "precio_venta",
        "stock",
        "categoria_id",
        "talla",
        "color",
        "marca",
        "imagen_url",
    }
)


class ErrorValidacion(ValueError):
    """Datos de entrada no válidos."""


class StockInsuficiente(ErrorValidacion):
    """No hay stock suficiente para completar una venta."""


@dataclass(frozen=True)
class ItemVenta:
    producto_id: int
    cantidad: int


class VentaDiaria(NamedTuple):
    dia: date
    total: float
    unidades: int


class ProductoVendido(NamedTuple):
    producto_id: int
    nombre: str
    unidades: int
    total: float


def validar_producto(nombre: str, precio_costo: float, precio_venta: float, stock: int) -> None:
    """Lanza ErrorValidacion si los datos de un producto no tienen sentido."""
    if not nombre or not nombre.strip():
        raise ErrorValidacion("El nombre es obligatorio.")
    if precio_costo is None or precio_costo < 0:
        raise ErrorValidacion("El costo no puede ser negativo.")
    if precio_venta is None or precio_venta <= 0:
        raise ErrorValidacion("El precio de venta debe ser mayor que 0.")
    if precio_venta < precio_costo:
        raise ErrorValidacion("El precio de venta no puede ser menor que el costo.")
    if stock is None or stock < 0:
        raise ErrorValidacion("El stock no puede ser negativo.")


class GestorProductos:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path

    def obtener_session(self):
        return get_session(self.db_path)

    def crear_producto(
        self,
        nombre: str,
        descripcion: str | None,
        precio_costo: float,
        precio_venta: float,
        stock: int,
        categoria_id: int | None,
        talla: str | None = None,
        color: str | None = None,
        marca: str | None = None,
        imagen_url: str | None = None,
    ) -> Producto:
        """Crear un nuevo producto"""
        validar_producto(nombre, precio_costo, precio_venta, stock)
        with self.obtener_session() as session:
            producto = Producto(
                nombre=nombre.strip(),
                descripcion=descripcion,
                precio_costo=precio_costo,
                precio_venta=precio_venta,
                stock=stock,
                categoria_id=categoria_id,
                talla=talla,
                color=color,
                marca=marca,
                imagen_url=imagen_url,
            )
            session.add(producto)
            session.commit()
            return self._cargar(session, producto.id)

    @staticmethod
    def _cargar(session, producto_id: int) -> Producto | None:
        return (
            session.query(Producto)
            .options(joinedload(Producto.categoria))
            .filter(Producto.id == producto_id)
            .first()
        )

    def obtener_producto(self, producto_id: int) -> Producto | None:
        """Obtener un producto por ID"""
        with self.obtener_session() as session:
            return self._cargar(session, producto_id)

    def obtener_todos_productos(self, activos_only: bool = True) -> list[Producto]:
        """Obtener todos los productos"""
        with self.obtener_session() as session:
            query = (
                session.query(Producto)
                .options(joinedload(Producto.categoria))
                .order_by(Producto.fecha_creacion.desc())
            )
            if activos_only:
                query = query.filter(Producto.activo.is_(True))
            return query.all()

    def buscar_productos(
        self,
        termino: str | None,
        categoria_id: int | None = None,
        talla: str | None = None,
        color: str | None = None,
        marca: str | None = None,
        min_precio: float | None = None,
        max_precio: float | None = None,
    ) -> list[Producto]:
        """Búsqueda avanzada de productos"""
        with self.obtener_session() as session:
            query = (
                session.query(Producto)
                .options(joinedload(Producto.categoria))
                .filter(Producto.activo.is_(True))
            )
            if termino:
                patron = f"%{termino}%"
                query = query.filter(
                    Producto.nombre.ilike(patron)
                    | Producto.descripcion.ilike(patron)
                    | Producto.marca.ilike(patron)
                )
            if categoria_id:
                query = query.filter(Producto.categoria_id == categoria_id)
            if talla:
                query = query.filter(Producto.talla == talla)
            if color:
                query = query.filter(Producto.color.ilike(f"%{color}%"))
            if marca:
                query = query.filter(Producto.marca.ilike(f"%{marca}%"))
            if min_precio is not None:
                query = query.filter(Producto.precio_venta >= min_precio)
            if max_precio is not None:
                query = query.filter(Producto.precio_venta <= max_precio)
            return query.all()

    def actualizar_producto(self, producto_id: int, **cambios) -> Producto | None:
        """Actualizar un producto existente (solo campos de CAMPOS_EDITABLES)."""
        desconocidos = set(cambios) - CAMPOS_EDITABLES
        if desconocidos:
            raise ErrorValidacion(f"Campos no editables: {', '.join(sorted(desconocidos))}")
        with self.obtener_session() as session:
            producto = session.get(Producto, producto_id)
            if producto is None:
                return None
            validar_producto(
                cambios.get("nombre", producto.nombre),
                cambios.get("precio_costo", producto.precio_costo),
                cambios.get("precio_venta", producto.precio_venta),
                cambios.get("stock", producto.stock),
            )
            for campo, valor in cambios.items():
                setattr(producto, campo, valor)
            producto.fecha_actualizacion = datetime.now()
            session.commit()
            return self._cargar(session, producto_id)

    def eliminar_producto(self, producto_id: int, soft_delete: bool = True) -> bool:
        """Eliminar un producto (soft delete por defecto)"""
        with self.obtener_session() as session:
            producto = session.get(Producto, producto_id)
            if producto is None:
                return False
            if soft_delete:
                producto.activo = False
                producto.fecha_actualizacion = datetime.now()
            else:
                session.delete(producto)
            session.commit()
            return True

    def actualizar_stock(self, producto_id: int, cantidad: int, tipo: str = "ajuste") -> Producto | None:
        """Sumar (o restar, con cantidad negativa) unidades al stock."""
        with self.obtener_session() as session:
            producto = session.get(Producto, producto_id)
            if producto is None:
                return None
            if producto.stock + cantidad < 0:
                raise StockInsuficiente(f"'{producto.nombre}' quedaría con stock negativo.")
            producto.stock += cantidad
            session.add(
                Transaccion(
                    tipo=tipo,
                    producto_id=producto_id,
                    cantidad=cantidad,
                    precio_unitario=producto.precio_venta,
                    total=cantidad * producto.precio_venta,
                    fecha=datetime.now(),
                )
            )
            session.commit()
            return self._cargar(session, producto_id)

    def obtener_productos_bajo_stock(self, limite: int = 5) -> list[Producto]:
        """Obtener productos con stock bajo"""
        with self.obtener_session() as session:
            return (
                session.query(Producto)
                .options(joinedload(Producto.categoria))
                .filter(Producto.activo.is_(True), Producto.stock <= limite)
                .order_by(Producto.stock.asc())
                .all()
            )


class GestorCategorias:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path

    def obtener_session(self):
        return get_session(self.db_path)

    def crear_categoria(self, nombre: str, descripcion: str | None = None) -> Categoria:
        """Crear una nueva categoría"""
        if not nombre or not nombre.strip():
            raise ErrorValidacion("El nombre de la categoría es obligatorio.")
        nombre = nombre.strip()
        with self.obtener_session() as session:
            if session.query(Categoria).filter(Categoria.nombre == nombre).first():
                raise ErrorValidacion(f"Ya existe la categoría '{nombre}'.")
            categoria = Categoria(nombre=nombre, descripcion=descripcion)
            session.add(categoria)
            session.commit()
            return categoria

    def obtener_todas_categorias(self) -> list[Categoria]:
        """Obtener todas las categorías con sus productos."""
        with self.obtener_session() as session:
            return (
                session.query(Categoria)
                .options(joinedload(Categoria.productos))
                .order_by(Categoria.nombre)
                .all()
            )

    def actualizar_categoria(
        self, categoria_id: int, nombre: str | None = None, descripcion: str | None = None
    ) -> Categoria | None:
        """Actualizar una categoría"""
        with self.obtener_session() as session:
            categoria = session.get(Categoria, categoria_id)
            if categoria is None:
                return None
            if nombre:
                categoria.nombre = nombre.strip()
            if descripcion:
                categoria.descripcion = descripcion
            session.commit()
            return categoria

    def eliminar_categoria(self, categoria_id: int) -> bool:
        """Eliminar una categoría (solo si no tiene productos activos)."""
        with self.obtener_session() as session:
            categoria = session.get(Categoria, categoria_id)
            if categoria is None:
                return False
            if any(p.activo for p in categoria.productos):
                return False
            for producto in categoria.productos:
                producto.categoria_id = None
            session.delete(categoria)
            session.commit()
            return True


class GestorTransacciones:
    def __init__(self, db_path: str | None = None):
        self.db_path = db_path

    def obtener_session(self):
        return get_session(self.db_path)

    def registrar_venta(
        self, producto_id: int, cantidad: int, cliente: str | None = None, notas: str | None = None
    ) -> Transaccion:
        """Registrar la venta de un solo producto."""
        return self.registrar_venta_carrito([ItemVenta(producto_id, cantidad)], cliente, notas)[0]

    def registrar_venta_carrito(
        self, items: Iterable[ItemVenta], cliente: str | None = None, notas: str | None = None
    ) -> list[Transaccion]:
        """Registrar todas las líneas de un carrito como una sola operación.

        Si algún producto no existe o no tiene stock suficiente (sumando todas
        las líneas del mismo producto), no se registra ninguna venta.
        """
        items = list(items)
        if not items:
            raise ErrorValidacion("El carrito está vacío.")
        if any(it.cantidad <= 0 for it in items):
            raise ErrorValidacion("Las cantidades deben ser mayores que 0.")

        pedido: Counter[int] = Counter()
        for it in items:
            pedido[it.producto_id] += it.cantidad

        with self.obtener_session() as session:
            productos = {}
            for producto_id, cantidad in pedido.items():
                producto = session.get(Producto, producto_id)
                if producto is None or not producto.activo:
                    raise ErrorValidacion(f"El producto {producto_id} no existe.")
                if producto.stock < cantidad:
                    raise StockInsuficiente(
                        f"Stock insuficiente para '{producto.nombre}': "
                        f"pides {cantidad}, hay {producto.stock}."
                    )
                productos[producto_id] = producto

            transacciones = []
            for it in items:
                producto = productos[it.producto_id]
                producto.stock -= it.cantidad
                transaccion = Transaccion(
                    tipo="venta",
                    producto_id=it.producto_id,
                    cantidad=-it.cantidad,
                    precio_unitario=producto.precio_venta,
                    total=it.cantidad * producto.precio_venta,
                    cliente=cliente,
                    notas=notas,
                )
                session.add(transaccion)
                transacciones.append(transaccion)
            session.commit()
            return transacciones

    def obtener_todas_transacciones(self, limite: int = 100) -> list[Transaccion]:
        """Obtener las últimas transacciones"""
        with self.obtener_session() as session:
            return (
                session.query(Transaccion)
                .options(joinedload(Transaccion.producto))
                .order_by(Transaccion.fecha.desc(), Transaccion.id.desc())
                .limit(limite)
                .all()
            )

    def obtener_ultimas_ventas(self, limite: int = 5) -> list[Transaccion]:
        """Obtener las últimas ventas"""
        with self.obtener_session() as session:
            return (
                session.query(Transaccion)
                .options(joinedload(Transaccion.producto))
                .filter(Transaccion.tipo == "venta")
                .order_by(Transaccion.fecha.desc(), Transaccion.id.desc())
                .limit(limite)
                .all()
            )

    def obtener_transacciones_por_fecha(self, fecha_inicio: datetime, fecha_fin: datetime) -> list[Transaccion]:
        """Obtener transacciones en un rango de fechas"""
        with self.obtener_session() as session:
            return (
                session.query(Transaccion)
                .filter(Transaccion.fecha >= fecha_inicio, Transaccion.fecha <= fecha_fin)
                .order_by(Transaccion.fecha.desc())
                .all()
            )

    def obtener_ventas_totales(self):
        """Obtener total de ventas (fila con .total y .cantidad)."""
        with self.obtener_session() as session:
            return (
                session.query(
                    func.sum(Transaccion.total).label("total"),
                    func.count(Transaccion.id).label("cantidad"),
                )
                .filter(Transaccion.tipo == "venta")
                .first()
            )

    def ventas_por_dia(self, dias: int = 30, hasta: date | None = None) -> list[VentaDiaria]:
        """Total vendido y unidades por día, incluyendo los días sin ventas (en 0)."""
        hasta = hasta or date.today()
        desde = hasta - timedelta(days=dias - 1)
        with self.obtener_session() as session:
            filas = (
                session.query(Transaccion.fecha, Transaccion.total, Transaccion.cantidad)
                .filter(
                    Transaccion.tipo == "venta",
                    Transaccion.fecha >= datetime.combine(desde, datetime.min.time()),
                    Transaccion.fecha < datetime.combine(hasta + timedelta(days=1), datetime.min.time()),
                )
                .all()
            )
        totales: dict[date, list[float]] = {desde + timedelta(days=i): [0.0, 0] for i in range(dias)}
        for fecha, total, cantidad in filas:
            acumulado = totales[fecha.date()]
            acumulado[0] += total or 0
            acumulado[1] += abs(cantidad or 0)
        return [VentaDiaria(dia, round(t, 2), int(u)) for dia, (t, u) in sorted(totales.items())]

    def productos_mas_vendidos(self, limite: int = 5) -> list[ProductoVendido]:
        """Productos ordenados por unidades vendidas."""
        unidades = func.sum(-Transaccion.cantidad)
        with self.obtener_session() as session:
            filas = (
                session.query(Producto.id, Producto.nombre, unidades.label("unidades"), func.sum(Transaccion.total))
                .join(Transaccion, Transaccion.producto_id == Producto.id)
                .filter(Transaccion.tipo == "venta")
                .group_by(Producto.id, Producto.nombre)
                .order_by(unidades.desc(), Producto.nombre)
                .limit(limite)
                .all()
            )
        return [ProductoVendido(pid, nombre, int(u or 0), round(t or 0, 2)) for pid, nombre, u, t in filas]
