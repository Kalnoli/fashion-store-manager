# 👗 Fashion Store Manager

[![Tests](https://github.com/Kalnoli/fashion-store-manager/actions/workflows/tests.yml/badge.svg)](https://github.com/Kalnoli/fashion-store-manager/actions/workflows/tests.yml)

Aplicación web para gestionar una tienda de ropa pequeña: catálogo con imágenes, inventario,
categorías, punto de venta con carrito y reportes de margen. Hecha con **Python, Streamlit,
SQLAlchemy y SQLite**, y lista para desplegar con **Docker**.

![Dashboard](docs/dashboard.jpg)

## Funcionalidades

- **Dashboard** con productos, valor del inventario, ventas y alertas de stock bajo.
- **Catálogo** con búsqueda, filtro por categoría, orden, edición y exportación a CSV.
- **Productos** con precio de costo y de venta, talla, color, marca e imagen (URL o archivo subido).
- **Punto de venta** con carrito: no deja vender más de lo que hay en stock y registra todas las
  líneas en una sola operación (si una falla, no se guarda ninguna).
- **Reportes** de margen y ganancia potencial, con exportación a Excel.
- **Acceso con usuario y contraseña** configurables por variables de entorno.

![Catálogo](docs/catalogo.jpg)

## Probarla en local

Requiere Python 3.11 o superior.

```bash
git clone https://github.com/Kalnoli/fashion-store-manager.git
cd fashion-store-manager
python -m venv .venv
source .venv/bin/activate        # En Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Abre http://localhost:8501. Sin configuración, la app arranca en **modo demo**
(usuario `admin`, contraseña `admin`) con productos de ejemplo.

## Con Docker

```bash
cp .env.example .env    # define APP_PASSWORD
docker compose up -d --build
```

La base de datos se guarda en `./data/tienda.db`, fuera del contenedor, así que no se pierde al
reconstruirlo. Para publicarla en internet (Railway, VPS, dominio con HTTPS) sigue
[DEPLOY.md](DEPLOY.md).

## Configuración

| Variable | Por defecto | Uso |
|---|---|---|
| `APP_USER` | `admin` | Usuario de acceso |
| `APP_PASSWORD` | *(vacía)* | Contraseña. Si está vacía, la app funciona en modo demo con `admin`/`admin` |
| `DB_PATH` | `data/tienda.db` | Ruta del archivo SQLite |
| `PORT` | `8501` | Puerto (solo en Docker; lo usan Railway y similares) |

## Estructura

```
app.py           Interfaz Streamlit (páginas, formularios, gráficos)
gestor.py        Lógica de negocio: productos, categorías y ventas, con validación
database.py      Modelos SQLAlchemy y conexión a SQLite
seguridad.py     Credenciales, escapado de HTML y validación de imágenes
seed.py          Datos de demostración
tests/           Pruebas con pytest
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

Las pruebas cubren la lógica de negocio (validaciones, ventas atómicas, control de stock,
borrado lógico) y las utilidades de seguridad. Se ejecutan automáticamente en GitHub Actions en
cada push.

## Seguridad

- Todo el texto que introduce el usuario se escapa antes de mostrarse como HTML (protección XSS).
- Solo se aceptan imágenes JPG, PNG o WEBP de hasta 2 MB, y URLs `http(s)`.
- La contraseña se compara en tiempo constante y nunca se muestra en pantalla fuera del modo demo.
- El contenedor Docker se ejecuta con un usuario sin privilegios.
