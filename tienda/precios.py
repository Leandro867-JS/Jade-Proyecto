"""
Única fuente de verdad para precios, tasas y envíos.
El catálogo y el cobro usan estas mismas funciones; el navegador nunca fija precios.
"""
import logging
import time
from decimal import ROUND_HALF_UP, Decimal

import requests

log = logging.getLogger(__name__)

TASAS_RESPALDO = {'CLP': 1.0, 'USD': 0.00105263, 'COP': 4.10526}
# Rangos razonables: si la API externa devuelve algo absurdo, se ignora.
RANGOS = {'USD': (0.0005, 0.003), 'COP': (2.0, 8.0)}

_CACHE = {'expira': 0, 'rates': dict(TASAS_RESPALDO)}

TARIFAS_ENVIO = {
    'retiro': {'pais': 'Chile', 'ciudad': 'Retiro en tienda (Calama)', 'moneda': 'CLP', 'costo': 0, 'dias': 'Coordinar retiro'},
    'calama': {'pais': 'Chile', 'ciudad': 'Calama', 'moneda': 'CLP', 'costo': 2000, 'dias': 'Se envía al día siguiente'},
    'santiago': {'pais': 'Chile', 'ciudad': 'Santiago', 'moneda': 'CLP', 'costo': 5000, 'dias': 'Se envía al día siguiente'},
    'standard': {'pais': 'Chile', 'ciudad': 'Standard (Otras regiones)', 'moneda': 'CLP', 'costo': 12000, 'dias': '2-5 días hábiles'},
    'bogota': {'pais': 'Colombia', 'ciudad': 'Bogotá', 'moneda': 'COP', 'costo': 18000, 'dias': '2-3 días hábiles'},
    'medellin': {'pais': 'Colombia', 'ciudad': 'Medellín', 'moneda': 'COP', 'costo': 22000, 'dias': '3-5 días hábiles'},
    'otras_co': {'pais': 'Colombia', 'ciudad': 'Otras ciudades Colombia', 'moneda': 'COP', 'costo': 25000, 'dias': '3-6 días hábiles'},
}


def obtener_tasas():
    """Tasas por 1 CLP. Se guardan 1 hora; si la API falla se reintenta en 5 minutos."""
    ahora = time.time()
    if ahora < _CACHE['expira']:
        return _CACHE['rates']

    try:
        resp = requests.get('https://open.er-api.com/v6/latest/CLP', timeout=3)
        resp.raise_for_status()
        datos = resp.json()['rates']
        nuevas = {'CLP': 1.0}
        for moneda, (minimo, maximo) in RANGOS.items():
            valor = float(datos[moneda])
            if not minimo <= valor <= maximo:
                raise ValueError(f'Tasa {moneda} fuera de rango: {valor}')
            nuevas[moneda] = valor
        _CACHE.update(rates=nuevas, expira=ahora + 3600)
    except (requests.RequestException, ValueError, KeyError, TypeError) as e:
        log.warning('No se pudieron actualizar las tasas: %s', e)
        _CACHE['expira'] = ahora + 300

    return _CACHE['rates']


def _redondear(valor):
    return int(valor.quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def precio_en(precio_base_usd, moneda, tasas):
    """Precio de un producto en CLP o COP a partir de su precio base en USD."""
    clp = _redondear(Decimal(precio_base_usd) / Decimal(str(tasas['USD'])))
    if moneda == 'COP':
        return _redondear(Decimal(clp) * Decimal(str(tasas['COP'])))
    return clp


def convertir(monto, origen, destino, tasas):
    """Convierte entre CLP y COP."""
    if origen == destino:
        return int(monto)
    cop_por_clp = Decimal(str(tasas['COP']))
    if destino == 'COP':
        return _redondear(Decimal(monto) * cop_por_clp)
    return _redondear(Decimal(monto) / cop_por_clp)


def calcular_tarifa_envio(ciudad, pais='Chile', tipo_entrega='envio'):
    if (tipo_entrega or '').strip().lower() == 'retiro':
        return TARIFAS_ENVIO['retiro']

    es_colombia = (pais or '').strip().lower() == 'colombia'
    clave = (ciudad or '').strip().lower().replace('á', 'a').replace('í', 'i')
    tarifa = TARIFAS_ENVIO.get(clave)
    # La ciudad debe corresponder al país indicado.
    if tarifa and clave != 'retiro' and (tarifa['pais'] == 'Colombia') == es_colombia:
        return tarifa
    return TARIFAS_ENVIO['otras_co' if es_colombia else 'standard']
