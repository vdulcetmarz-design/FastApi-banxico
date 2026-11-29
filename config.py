"""Configuración central. Aquí se cambian series, ventanas y tiempos de caché."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from schemas import Indicador, MetodoProyeccion

load_dotenv()

BANXICO_TOKEN: str = os.getenv("BANXICO_TOKEN", "").strip()
BANXICO_URL_BASE: str = "https://www.banxico.org.mx/SieAPIRest/service/v1"
TIMEOUT_SEGUNDOS: int = 10

CACHE_TTL_SEGUNDOS: int = int(os.getenv("CACHE_TTL_SEGUNDOS", "3600"))


@dataclass(frozen=True)
class ConfigIndicador:
    nombre: str
    serie_id: str
    unidad: str
    ventana_dias: int  
    metodo: MetodoProyeccion
    decimales: int  
    descripcion_metodo: str


CATALOGO: dict[Indicador, ConfigIndicador] = {
    Indicador.cetes: ConfigIndicador(
        nombre="CETES a 28 días",
        serie_id="SF43939",  # la misma que usa tu banxico.py
        unidad="% anual",
        ventana_dias=120,
        metodo=MetodoProyeccion.tendencia_lineal,
        decimales=4,
        descripcion_metodo=(
            "Regresión lineal (mínimos cuadrados) sobre los últimos 120 días. "
            "La banda es aproximada al 95% y usa el error estándar de los residuos."
        ),
    ),
    Indicador.udis: ConfigIndicador(
        nombre="UDIS",
        serie_id="SP68257",
        unidad="pesos por UDI",
        ventana_dias=60,
        metodo=MetodoProyeccion.crecimiento_compuesto,
        decimales=6,
        descripcion_metodo=(
            "Crecimiento compuesto diario calculado entre el primer y el último dato "
            "de los últimos 60 días, extendido hacia adelante."
        ),
    ),
    Indicador.inpc: ConfigIndicador(
        nombre="INPC",
        serie_id="SP1",
        unidad="puntos de índice",
        ventana_dias=400,
        metodo=MetodoProyeccion.crecimiento_compuesto,
        decimales=4,
        descripcion_metodo=(
            "Crecimiento compuesto diario calculado entre el primer y el último dato "
            "de los últimos 400 días (unos 13 meses), extendido hacia adelante."
        ),
    ),
}


def validar_configuracion() -> None:
    """Se llama al arrancar: si falta el token, falla con un mensaje claro."""
    if not BANXICO_TOKEN:
        raise RuntimeError(
            "Falta BANXICO_TOKEN. Crea un archivo .env con la línea: BANXICO_TOKEN=tu_token"
        )
