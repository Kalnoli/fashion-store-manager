"""
Base de datos para la Tienda de Ropa
Gestión de productos, categorías y transacciones.

La ruta de la base de datos se toma de la variable de entorno DB_PATH
(por defecto ``data/tienda.db``), para que en Docker quede dentro del
volumen persistente.
"""

from __future__ import annotations

import os
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    event,
)
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, declarative_base, relationship, sessionmaker

Base = declarative_base()

DEFAULT_DB_PATH = os.environ.get("DB_PATH", os.path.join("data", "tienda.db"))

# Un engine y un sessionmaker por ruta de base de datos (las pruebas usan
# rutas temporales distintas; la app usa siempre la misma).
_engines: dict[str, Engine] = {}
_sessionmakers: dict[str, sessionmaker] = {}


def _configurar_sqlite(dbapi_connection, _connection_record) -> None:
    """Ajustes que SQLite necesita en cada conexión nueva."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA busy_timeout=10000")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def get_engine(db_path: str | None = None) -> Engine:
    """Devuelve el engine de la ruta indicada, creándolo (y sus tablas) una sola vez."""
    db_path = db_path or DEFAULT_DB_PATH
    if db_path not in _engines:
        carpeta = os.path.dirname(os.path.abspath(db_path))
        os.makedirs(carpeta, exist_ok=True)
        engine = create_engine(f"sqlite:///{db_path}", echo=False)
        event.listen(engine, "connect", _configurar_sqlite)
        Base.metadata.create_all(engine)
        _engines[db_path] = engine
        # expire_on_commit=False: los objetos devueltos siguen siendo legibles
        # después de cerrar la sesión.
        _sessionmakers[db_path] = sessionmaker(bind=engine, expire_on_commit=False)
    return _engines[db_path]


class Categoria(Base):
    __tablename__ = "categorias"

    id = Column(Integer, primary_key=True)
    nombre = Column(String(100), nullable=False, unique=True)
    descripcion = Column(Text)
    fecha_creacion = Column(DateTime, default=datetime.now)

    productos = relationship("Producto", back_populates="categoria")

    def __repr__(self) -> str:
        return f"<Categoria(nombre='{self.nombre}')>"


class Producto(Base):
    __tablename__ = "productos"

    id = Column(Integer, primary_key=True)
    nombre = Column(String(200), nullable=False)
    descripcion = Column(Text)
    precio_costo = Column(Float, nullable=False)
    precio_venta = Column(Float, nullable=False)
    stock = Column(Integer, default=0)
    categoria_id = Column(Integer, ForeignKey("categorias.id"))
    talla = Column(String(20))
    color = Column(String(50))
    marca = Column(String(100))
    imagen_url = Column(Text)
    activo = Column(Boolean, default=True)
    fecha_creacion = Column(DateTime, default=datetime.now)
    fecha_actualizacion = Column(DateTime, default=datetime.now, onupdate=datetime.now)

    categoria = relationship("Categoria", back_populates="productos")

    def __repr__(self) -> str:
        return f"<Producto(nombre='{self.nombre}', precio={self.precio_venta})>"

    @property
    def ganancia(self) -> float:
        return self.precio_venta - self.precio_costo

    @property
    def margen_ganancia(self) -> float:
        if self.precio_venta > 0:
            return (self.ganancia / self.precio_venta) * 100
        return 0


class Transaccion(Base):
    __tablename__ = "transacciones"

    id = Column(Integer, primary_key=True)
    tipo = Column(String(20))  # 'venta', 'compra', 'ajuste'
    producto_id = Column(Integer, ForeignKey("productos.id"))
    cantidad = Column(Integer)
    precio_unitario = Column(Float)
    total = Column(Float)
    cliente = Column(String(200))
    notas = Column(Text)
    fecha = Column(DateTime, default=datetime.now)

    producto = relationship("Producto")

    def __repr__(self) -> str:
        return f"<Transaccion(tipo='{self.tipo}', total={self.total})>"


class Configuracion(Base):
    __tablename__ = "configuracion"

    id = Column(Integer, primary_key=True)
    clave = Column(String(100), unique=True)
    valor = Column(Text)
    descripcion = Column(Text)


def init_db(db_path: str | None = None) -> None:
    """Crea las tablas si no existen."""
    get_engine(db_path)


def get_session(db_path: str | None = None) -> Session:
    """Abre una sesión nueva contra la base de datos indicada."""
    db_path = db_path or DEFAULT_DB_PATH
    get_engine(db_path)
    return _sessionmakers[db_path]()


def reset_db(db_path: str | None = None) -> None:
    """Borra todos los datos y deja las tablas vacías (sin borrar el archivo)."""
    engine = get_engine(db_path)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
