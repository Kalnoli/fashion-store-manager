"""
Utilidades de seguridad: credenciales de acceso y escapado de HTML.
"""

from __future__ import annotations

import base64
import hmac
import os
from dataclasses import dataclass
from html import escape

# Tipos de imagen que se aceptan al subir un archivo.
MIME_IMAGEN = {
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}
MAX_BYTES_IMAGEN = 2 * 1024 * 1024  # 2 MB


@dataclass(frozen=True)
class Credenciales:
    usuario: str
    password: str
    modo_demo: bool


def cargar_credenciales(entorno: dict | None = None) -> Credenciales:
    """Lee APP_USER y APP_PASSWORD del entorno.

    Si APP_PASSWORD no está definida, la app arranca en modo demo
    (admin / admin) y lo avisa en pantalla. Para publicarla, define
    APP_PASSWORD.
    """
    entorno = os.environ if entorno is None else entorno
    password = entorno.get("APP_PASSWORD", "")
    usuario = entorno.get("APP_USER", "admin")
    if password:
        return Credenciales(usuario=usuario, password=password, modo_demo=False)
    return Credenciales(usuario="admin", password="admin", modo_demo=True)


def credenciales_validas(credenciales: Credenciales, usuario: str, password: str) -> bool:
    """Compara usuario y contraseña en tiempo constante."""
    usuario_ok = hmac.compare_digest(usuario.encode(), credenciales.usuario.encode())
    password_ok = hmac.compare_digest(password.encode(), credenciales.password.encode())
    return usuario_ok and password_ok


def texto_seguro(valor: object) -> str:
    """Escapa cualquier valor para insertarlo dentro de HTML."""
    return escape("" if valor is None else str(valor), quote=True)


def url_imagen_segura(url: str | None) -> str:
    """Devuelve la URL escapada si es http(s) o una imagen embebida; si no, cadena vacía."""
    if not url:
        return ""
    url = url.strip()
    es_web = url.startswith(("https://", "http://"))
    es_embebida = url.startswith("data:image/") and ";base64," in url
    if not (es_web or es_embebida):
        return ""
    return escape(url, quote=True)


def imagen_a_data_uri(nombre_archivo: str, contenido: bytes) -> str:
    """Convierte un archivo de imagen subido en una data URI.

    Lanza ValueError si el tipo no está permitido o el archivo es demasiado grande.
    """
    extension = nombre_archivo.rsplit(".", 1)[-1].lower() if "." in nombre_archivo else ""
    mime = MIME_IMAGEN.get(extension)
    if mime is None:
        raise ValueError("Formato de imagen no permitido (usa JPG, PNG o WEBP).")
    if len(contenido) > MAX_BYTES_IMAGEN:
        raise ValueError("La imagen supera los 2 MB.")
    return f"data:{mime};base64,{base64.b64encode(contenido).decode()}"
