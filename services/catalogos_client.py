import requests
from config import CATALOGOS_URL

TIMEOUT = 5


class CatalogosError(Exception):
    pass


def get_cliente(cliente_id: int) -> dict:
    url = f"{CATALOGOS_URL}/clientes/{cliente_id}"
    try:
        r = requests.get(url, timeout=TIMEOUT)
    except requests.RequestException as e:
        raise CatalogosError(f"No se pudo contactar catalogos-service: {e}")
    if r.status_code == 404:
        raise CatalogosError(f"Cliente {cliente_id} no encontrado")
    if r.status_code != 200:
        raise CatalogosError(f"catalogos-service respondió {r.status_code}")
    return r.json()


def get_domicilio(domicilio_id: int) -> dict:
    url = f"{CATALOGOS_URL}/domicilios/{domicilio_id}"
    try:
        r = requests.get(url, timeout=TIMEOUT)
    except requests.RequestException as e:
        raise CatalogosError(f"No se pudo contactar catalogos-service: {e}")
    if r.status_code == 404:
        raise CatalogosError(f"Domicilio {domicilio_id} no encontrado")
    if r.status_code != 200:
        raise CatalogosError(f"catalogos-service respondió {r.status_code}")
    return r.json()


def get_producto(producto_id: int) -> dict:
    url = f"{CATALOGOS_URL}/productos/{producto_id}"
    try:
        r = requests.get(url, timeout=TIMEOUT)
    except requests.RequestException as e:
        raise CatalogosError(f"No se pudo contactar catalogos-service: {e}")
    if r.status_code == 404:
        raise CatalogosError(f"Producto {producto_id} no encontrado")
    if r.status_code != 200:
        raise CatalogosError(f"catalogos-service respondió {r.status_code}")
    return r.json()
