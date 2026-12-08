"""
Estado compartido de la app: gestores de datos e inicialización única de la base.

Las consultas son rápidas (SQLite local), así que las vistas leen los datos en cada
recarga en lugar de guardar copias que podrían quedar desactualizadas.
"""

import streamlit as st

from database import init_db
from gestor import GestorCategorias, GestorProductos, GestorTransacciones
from seed import cargar_datos_demo

productos = GestorProductos()
categorias = GestorCategorias()
transacciones = GestorTransacciones()


@st.cache_resource(show_spinner="Preparando la tienda…")
def inicializar() -> bool:
    """Crea las tablas y carga los datos de demostración una sola vez por proceso."""
    init_db()
    cargar_datos_demo()
    return True
