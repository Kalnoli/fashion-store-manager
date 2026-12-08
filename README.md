# Fashion Store Manager

[![Tests](https://github.com/Kalnoli/fashion-store-manager/actions/workflows/tests.yml/badge.svg)](https://github.com/Kalnoli/fashion-store-manager/actions/workflows/tests.yml)

Aplicación web para gestionar una tienda de ropa pequeña: catálogo con imágenes, inventario,
categorías, punto de venta con carrito y reportes de margen. Hecha con **Python, Streamlit,
SQLAlchemy y SQLite**, y lista para desplegar con **Docker**.

![Resumen](docs/dashboard.jpg)

## Funcionalidades

- **Resumen** con ventas de los últimos 30 días, tendencia frente a la semana anterior, productos
  más vendidos y una lista de lo que hay que reponer (con reposición en un clic).
- **Catálogo visual** tipo lookbook: fotos, talla, color, marca y stock con etiqueta de texto y color.
  Búsqueda, filtro por categoría, orden, edición en ventana y exportación a CSV.
- **Punto de venta** con tarjetas de producto y carrito: no deja vender más de lo que hay en stock y
  registra todas las líneas en una sola operación (si una falla, no se guarda ninguna).
- **Reportes** de ventas por periodo, inventario por categoría y margen, exportables a Excel.
- **Tema claro y oscuro** con una identidad propia (tipografías Fraunces e Inter, tono terracota).
- **Acceso con usuario y contraseña** configurables por variables de entorno.

![Catálogo](docs/catalogo.jpg)

![Punto de venta en tema oscuro](docs/venta.jpg)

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
| `STORE_NAME` | `Fashion Store` | Nombre de la tienda que se muestra en la app |
| `DB_PATH` | `data/tienda.db` | Ruta del archivo SQLite |
| `PORT` | `8501` | Puerto (solo en Docker; lo usan Railway y similares) |

## Estructura

```
app.py           Punto de entrada: acceso y navegación
paginas.py       Páginas del menú lateral
vistas/          Una vista por página (resumen, catálogo, venta, reportes…)
ui.py            Componentes visuales compartidos y estilos
estado.py        Gestores compartidos e inicialización de la base de datos
.streamlit/      Tema (colores, tipografías) y configuración de Streamlit
gestor.py        Lógica de negocio: productos, categorías y ventas, con validación
database.py      Modelos SQLAlchemy y conexión a SQLite
seguridad.py     Credenciales, escapado de HTML y validación de imágenes
seed.py          Catálogo de ejemplo con fotos y 30 días de ventas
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
