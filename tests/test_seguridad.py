import pytest

from seguridad import (
    cargar_credenciales,
    credenciales_validas,
    imagen_a_data_uri,
    texto_seguro,
    url_imagen_segura,
)


def test_sin_password_entra_en_modo_demo():
    cred = cargar_credenciales({})
    assert cred.modo_demo
    assert credenciales_validas(cred, "admin", "admin")


def test_con_password_desactiva_admin_admin():
    cred = cargar_credenciales({"APP_USER": "kevin", "APP_PASSWORD": "s3creta-larga"})
    assert not cred.modo_demo
    assert credenciales_validas(cred, "kevin", "s3creta-larga")
    assert not credenciales_validas(cred, "admin", "admin")
    assert not credenciales_validas(cred, "kevin", "otra")


def test_texto_seguro_escapa_html():
    assert texto_seguro("<script>alert(1)</script>") == "&lt;script&gt;alert(1)&lt;/script&gt;"
    assert texto_seguro("O'Neil \"x\"") == "O&#x27;Neil &quot;x&quot;"
    assert texto_seguro(None) == ""


@pytest.mark.parametrize(
    "url, esperado",
    [
        ("https://ejemplo.com/a.jpg", "https://ejemplo.com/a.jpg"),
        ("data:image/png;base64,AAAA", "data:image/png;base64,AAAA"),
        ("javascript:alert(1)", ""),
        ("x' onerror='alert(1)", ""),
        ("https://e.com/a.jpg' onerror='alert(1)", "https://e.com/a.jpg&#x27; onerror=&#x27;alert(1)"),
        (None, ""),
    ],
)
def test_url_imagen_segura(url, esperado):
    assert url_imagen_segura(url) == esperado


def test_imagen_a_data_uri_usa_mime_correcto():
    assert imagen_a_data_uri("foto.JPG", b"abc").startswith("data:image/jpeg;base64,")


def test_imagen_a_data_uri_rechaza_tipo_y_tamano():
    with pytest.raises(ValueError, match="Formato"):
        imagen_a_data_uri("virus.svg", b"<svg/>")
    with pytest.raises(ValueError, match="2 MB"):
        imagen_a_data_uri("grande.png", b"0" * (2 * 1024 * 1024 + 1))
