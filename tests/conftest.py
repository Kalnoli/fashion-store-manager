import os
import sys

import pytest

# Permite importar los módulos de la raíz del proyecto (database, gestor...).
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gestor import GestorCategorias, GestorProductos, GestorTransacciones  # noqa: E402


@pytest.fixture
def db_path(tmp_path):
    return str(tmp_path / "test.db")


@pytest.fixture
def gestores(db_path):
    return GestorProductos(db_path), GestorCategorias(db_path), GestorTransacciones(db_path)


@pytest.fixture
def categoria(gestores):
    _, gc, _ = gestores
    return gc.crear_categoria("Camisas", "Camisas y blusas")


@pytest.fixture
def producto(gestores, categoria):
    gp, _, _ = gestores
    return gp.crear_producto(
        nombre="Camisa Test",
        descripcion="Algodón",
        precio_costo=10,
        precio_venta=20,
        stock=5,
        categoria_id=categoria.id,
    )
