"""Consulta la API del SIE de Banxico en segundo plano. Adaptado de tu banxico.py."""

import re
from datetime import date, datetime, timedelta

import requests

from cache import CacheTTL
from config import BANXICO_TOKEN, BANXICO_URL_BASE, CACHE_TTL_SEGUNDOS, CATALOGO, TIMEOUT_SEGUNDOS
from errores import ErrorBanxico
from schemas import Indicador, PuntoSerie, SerieHistorica

cache_series = CacheTTL(CACHE_TTL_SEGUNDOS)


def _limpiar_titulo(titulo: str) -> str:
    """Algunos títulos de Banxico traen letras separadas ('I n d i c e'). Las junta y separa las palabras."""
    sin_espacios_raros = re.sub(r"\b(?:\w\s+){2,}\w\b", lambda m: re.sub(r"\s+", "", m.group(0)), titulo)
    return re.sub(r"(?<=[a-záéíóúñ])(?=[A-ZÁÉÍÓÚÑ])", " ", sin_espacios_raros).strip()


def _convertir_a_puntos(datos_crudos: list[dict]) -> list[PuntoSerie]:
    """Convierte los datos de Banxico a PuntoSerie. Ignora valores no numéricos (ej. 'N/E')."""
    puntos: list[PuntoSerie] = []
    for dato in datos_crudos:
        try:
            fecha = datetime.strptime(dato["fecha"], "%d/%m/%Y").date()
            valor = float(str(dato["dato"]).replace(",", ""))
        except (KeyError, ValueError):
            continue
        puntos.append(PuntoSerie(fecha=fecha, valor=valor))
    puntos.sort(key=lambda punto: punto.fecha)
    return puntos


def _descargar_serie(indicador: Indicador) -> SerieHistorica:
    """Descarga la historia reciente de un indicador directamente de Banxico."""
    config = CATALOGO[indicador]
    fecha_final = date.today()
    fecha_inicial = fecha_final - timedelta(days=config.ventana_dias)

    url = (
        f"{BANXICO_URL_BASE}/series/{config.serie_id}/datos/"
        f"{fecha_inicial.isoformat()}/{fecha_final.isoformat()}"
    )
    encabezados = {"Bmx-Token": BANXICO_TOKEN, "Accept": "application/json"}

    try:
        respuesta = requests.get(url, headers=encabezados, timeout=TIMEOUT_SEGUNDOS)
    except requests.RequestException as error:
        raise ErrorBanxico(f"No se pudo conectar con Banxico: {error}") from error

    if respuesta.status_code in (401, 403):
        raise ErrorBanxico("Banxico rechazó el token (BANXICO_TOKEN). Revisa que sea válido.")
    if respuesta.status_code != 200:
        raise ErrorBanxico(
            f"Banxico respondió con estatus {respuesta.status_code} para la serie {config.serie_id}."
        )

    try:
        serie_cruda = respuesta.json()["bmx"]["series"][0]
        titulo = serie_cruda["titulo"]
        datos_crudos = serie_cruda["datos"]
    except (ValueError, KeyError, IndexError, TypeError) as error:
        raise ErrorBanxico(
            f"Banxico no devolvió datos para la serie {config.serie_id} en los últimos {config.ventana_dias} días."
        ) from error

    puntos = _convertir_a_puntos(datos_crudos)
    if not puntos:
        raise ErrorBanxico(f"La serie {config.serie_id} no trae datos numéricos en ese periodo.")

    return SerieHistorica(serie_id=config.serie_id, titulo=_limpiar_titulo(titulo), puntos=puntos)


def obtener_serie(indicador: Indicador) -> SerieHistorica:
    """Regresa la serie del indicador; usa la caché para no saturar a Banxico."""
    return cache_series.obtener_o_calcular(indicador.value, lambda: _descargar_serie(indicador))
