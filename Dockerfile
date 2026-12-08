# Dockerfile para Fashion Store Manager
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DB_PATH=/app/data/tienda.db

WORKDIR /app

# Instalar curl para el healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Código de la app
COPY app.py database.py gestor.py seed.py seguridad.py ui.py estado.py paginas.py ./
COPY vistas/ ./vistas/
COPY .streamlit/ ./.streamlit/

# Usuario sin privilegios y carpeta de datos (montada como volumen)
RUN useradd --create-home --uid 1000 appuser \
    && mkdir -p /app/data \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -fs "http://localhost:${PORT:-8501}/_stcore/health" || exit 1

# Arranque
CMD streamlit run app.py \
    --server.headless true \
    --server.address 0.0.0.0 \
    --server.port ${PORT:-8501} \
    --browser.gatherUsageStats false
