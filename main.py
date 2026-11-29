"""API wrapper de Banxico (CETES, UDIS, INPC) con proyecciones a 30, 60 y 90 días.

Correr:   uvicorn main:app --reload
Interfaz: http://127.0.0.1:8000/
Swagger:  http://127.0.0.1:8000/docs
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse

from banxico_client import cache_series
from config import validar_configuracion
from errores import DatosInsuficientes, ErrorBanxico
from schemas import (
    EstadoServicio,
    Horizonte,
    Indicador,
    RespuestaProyecciones,
    ResultadoInversion,
    Resumen,
    SolicitudInversion,
    ValorActual,
)
from servicio import calcular_inversion, construir_proyecciones, construir_resumen, construir_valor_actual

RUTA_INTERFAZ: Path = Path(__file__).parent / "static" / "index.html"

DESCRIPCION_API: str = """
Intermediario (wrapper) sobre la API del SIE de Banxico.

* Consulta **CETES, UDIS e INPC** en segundo plano.
* Devuelve **proyecciones a 30, 60 y 90 días** (contados desde hoy).
* Los datos de Banxico se guardan en **caché**, así que muchas peticiones por segundo no saturan a Banxico.
"""


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    validar_configuracion()  
    yield


app = FastAPI(
    title="Indicadores Macroeconómicos I",
    description=DESCRIPCION_API,
    version="1.0.0",
    lifespan=ciclo_de_vida,
)


@app.exception_handler(ErrorBanxico)
async def manejar_error_banxico(solicitud: Request, error: ErrorBanxico) -> JSONResponse:
    return JSONResponse(status_code=502, content={"detail": str(error)})


@app.exception_handler(DatosInsuficientes)
async def manejar_datos_insuficientes(solicitud: Request, error: DatosInsuficientes) -> JSONResponse:
    return JSONResponse(status_code=503, content={"detail": str(error)})

@app.get("/", include_in_schema=False)
def interfaz() -> FileResponse:
    return FileResponse(RUTA_INTERFAZ)


@app.get(
    "/api/indicadores/{indicador}",
    response_model=ValorActual,
    tags=["Indicadores"],
    summary="Último dato publicado",
)
def ultimo_dato(indicador: Indicador) -> ValorActual:
    """Devuelve el dato más reciente de CETES, UDIS o INPC."""
    return construir_valor_actual(indicador)


@app.get(
    "/api/indicadores/{indicador}/proyecciones",
    response_model=RespuestaProyecciones,
    tags=["Proyecciones"],
    summary="Proyecciones a 30, 60 y 90 días",
)
def proyecciones_completas(indicador: Indicador) -> RespuestaProyecciones:
    """Devuelve las tres proyecciones (30, 60 y 90 días) del indicador elegido."""
    return construir_proyecciones(indicador, list(Horizonte))


@app.get(
    "/api/indicadores/{indicador}/proyecciones/{dias}",
    response_model=RespuestaProyecciones,
    tags=["Proyecciones"],
    summary="Proyección a un solo plazo",
)
def proyeccion_un_plazo(indicador: Indicador, dias: Horizonte) -> RespuestaProyecciones:
    """Devuelve la proyección a 30, 60 o 90 días (cualquier otro valor se rechaza)."""
    return construir_proyecciones(indicador, [dias])


@app.get(
    "/api/resumen",
    response_model=Resumen,
    tags=["Proyecciones"],
    summary="Los tres indicadores con sus proyecciones",
)
def resumen() -> Resumen:
    """Lo usa la interfaz: CETES, UDIS e INPC con proyecciones a 30, 60 y 90 días."""
    return construir_resumen()


@app.post(
    "/api/inversion",
    response_model=ResultadoInversion,
    tags=["Inversión"],
    summary="Simula tu inversión (CETES, UDIS o INPC)",
)
def simular_inversion(solicitud: SolicitudInversion) -> ResultadoInversion:
    """Tú mandas el indicador, el monto y el plazo (30, 60 o 90 días); la API calcula el resultado con la proyección."""
    return calcular_inversion(solicitud)


@app.get("/api/salud", response_model=EstadoServicio, tags=["Sistema"], summary="Estado y caché")
def salud() -> EstadoServicio:
    """Revisa que la API esté viva y muestra cuánto está trabajando la caché."""
    return EstadoServicio(
        estado="ok",
        cache_ttl_segundos=cache_series.ttl_segundos,
        cache_entradas=cache_series.entradas,
        cache_aciertos=cache_series.aciertos,
        cache_fallos=cache_series.fallos,
    )
