"""Une todo: pide la serie (con caché), calcula la proyección y arma la respuesta."""

from datetime import date, datetime, timedelta

from banxico_client import obtener_serie
from config import CATALOGO
from proyecciones import proyectar_crecimiento_compuesto, proyectar_tendencia_lineal
from schemas import (
    Horizonte,
    Indicador,
    MetodoProyeccion,
    RespuestaProyecciones,
    ResultadoInversion,
    Resumen,
    SolicitudInversion,
    ValorActual,
)

DIAS_ANIO_INVERSION: int = 365  
AVISO: str = (
    "Estimación estadística con fines académicos a partir de datos históricos de Banxico. "
    "No es una predicción oficial ni una recomendación de inversión."
)


def construir_valor_actual(indicador: Indicador) -> ValorActual:
    config = CATALOGO[indicador]
    serie = obtener_serie(indicador)
    ultimo_dato = serie.puntos[-1]
    return ValorActual(
        indicador=indicador,
        serie_id=serie.serie_id,
        titulo=serie.titulo,
        unidad=config.unidad,
        fecha=ultimo_dato.fecha,
        valor=ultimo_dato.valor,
    )


def construir_proyecciones(indicador: Indicador, horizontes: list[Horizonte]) -> RespuestaProyecciones:
    config = CATALOGO[indicador]
    serie = obtener_serie(indicador)
    fecha_base = date.today()
    horizontes_dias = [horizonte.value for horizonte in horizontes]

    if config.metodo == MetodoProyeccion.tendencia_lineal:
        calcular = proyectar_tendencia_lineal
    else:
        calcular = proyectar_crecimiento_compuesto

    proyecciones, parametros = calcular(serie.puntos, fecha_base, horizontes_dias, config.decimales)

    return RespuestaProyecciones(
        indicador=indicador,
        serie_id=serie.serie_id,
        titulo=serie.titulo,
        unidad=config.unidad,
        metodo=config.metodo,
        descripcion_metodo=config.descripcion_metodo,
        fecha_base=fecha_base,
        ultimo_dato=serie.puntos[-1],
        observaciones_usadas=len(serie.puntos),
        parametros_modelo=parametros,
        proyecciones=proyecciones,
        aviso=AVISO,
    )


def construir_resumen() -> Resumen:
    todos_los_horizontes = list(Horizonte)
    return Resumen(
        generado_en=datetime.now(),
        indicadores=[construir_proyecciones(indicador, todos_los_horizontes) for indicador in Indicador],
    )


DESCRIPCION_INVERSION: dict[Indicador, str] = {
    Indicador.cetes: "Inversión en CETES: ganancia = monto × tasa proyectada × plazo / 365.",
    Indicador.udis: (
        "Inversión en UDIS: tu monto se convierte a UDIS hoy y se valúa con la UDI proyectada "
        "al vencimiento; la ganancia es lo que tu dinero sube junto con la inflación."
    ),
    Indicador.inpc: (
        "El INPC mide la inflación, no es un instrumento de inversión. Aquí se calcula cuánto "
        "necesitarías al vencimiento para conservar el poder de compra de tu monto."
    ),
}

ETIQUETA_GANANCIA: dict[Indicador, str] = {
    Indicador.cetes: "Ganancia estimada",
    Indicador.udis: "Ganancia por UDIS",
    Indicador.inpc: "Aumento por inflación",
}


def calcular_inversion(solicitud: SolicitudInversion) -> ResultadoInversion:
    """Simula la inversión según el indicador elegido (CETES, UDIS o INPC)."""
    indicador = solicitud.indicador
    monto = solicitud.monto
    plazo_dias = solicitud.plazo_dias.value

    respuesta = construir_proyecciones(indicador, [solicitud.plazo_dias])
    proyeccion = respuesta.proyecciones[0]
    valor_actual = respuesta.ultimo_dato.valor

    ganancia_minima: float | None = None
    ganancia_maxima: float | None = None

    if indicador == Indicador.cetes:
        factor_plazo = plazo_dias / DIAS_ANIO_INVERSION
        ganancia = monto * (proyeccion.valor_proyectado / 100) * factor_plazo
        ganancia_minima = round(monto * (proyeccion.limite_inferior / 100) * factor_plazo, 2)
        ganancia_maxima = round(monto * (proyeccion.limite_superior / 100) * factor_plazo, 2)
    else:
        # UDIS e INPC: el monto crece en la misma proporción que el índice proyectado.
        monto_ajustado = monto * proyeccion.valor_proyectado / valor_actual
        ganancia = monto_ajustado - monto

    ganancia = round(ganancia, 2)
    return ResultadoInversion(
        indicador=indicador,
        descripcion=DESCRIPCION_INVERSION[indicador],
        unidad=respuesta.unidad,
        monto_invertido=monto,
        plazo_dias=plazo_dias,
        fecha_vencimiento=date.today() + timedelta(days=plazo_dias),
        valor_actual=valor_actual,
        valor_proyectado=proyeccion.valor_proyectado,
        etiqueta_ganancia=ETIQUETA_GANANCIA[indicador],
        ganancia_estimada=ganancia,
        ganancia_minima=ganancia_minima,
        ganancia_maxima=ganancia_maxima,
        monto_final_estimado=round(monto + ganancia, 2),
        aviso=AVISO,
    )
