"""Matemática de las proyecciones. No consulta internet: solo recibe datos y calcula.

Dos métodos:
  - tendencia_lineal:      para tasas (CETES). Ajusta una recta y la extiende.
  - crecimiento_compuesto: para índices que crecen (UDIS, INPC). Extiende la tasa diaria compuesta.
"""

from datetime import date, timedelta
from math import sqrt

from errores import DatosInsuficientes
from schemas import Proyeccion, PuntoSerie

Z_95 = 1.96 
DIAS_POR_ANIO = 365


def proyectar_tendencia_lineal(
    puntos: list[PuntoSerie],
    fecha_base: date,
    horizontes_dias: list[int],
    decimales: int,
) -> tuple[list[Proyeccion], dict[str, float]]:
    """Regresión lineal simple: valor = intercepto + pendiente * días_desde_el_primer_dato."""
    cantidad = len(puntos)
    if cantidad < 3:
        raise DatosInsuficientes("Se necesitan al menos 3 datos para ajustar la tendencia.")

    fecha_origen = puntos[0].fecha
    dias = [(punto.fecha - fecha_origen).days for punto in puntos]
    valores = [punto.valor for punto in puntos]

    dias_promedio = sum(dias) / cantidad
    valor_promedio = sum(valores) / cantidad
    suma_cuadrados_dias = sum((d - dias_promedio) ** 2 for d in dias)
    if suma_cuadrados_dias == 0:
        raise DatosInsuficientes("Todos los datos tienen la misma fecha.")

    covarianza = sum((d - dias_promedio) * (v - valor_promedio) for d, v in zip(dias, valores))
    pendiente_por_dia = covarianza / suma_cuadrados_dias
    intercepto = valor_promedio - pendiente_por_dia * dias_promedio

    residuos = [v - (intercepto + pendiente_por_dia * d) for d, v in zip(dias, valores)]
    error_estandar = sqrt(sum(r**2 for r in residuos) / (cantidad - 2))
    margen = Z_95 * error_estandar

    proyecciones: list[Proyeccion] = []
    for horizonte in horizontes_dias:
        fecha_objetivo = fecha_base + timedelta(days=horizonte)
        dias_objetivo = (fecha_objetivo - fecha_origen).days
        valor = max(intercepto + pendiente_por_dia * dias_objetivo, 0.0)  
        proyecciones.append(
            Proyeccion(
                horizonte_dias=horizonte,
                fecha_proyectada=fecha_objetivo,
                valor_proyectado=round(valor, decimales),
                limite_inferior=round(max(valor - margen, 0.0), decimales),
                limite_superior=round(valor + margen, decimales),
            )
        )

    parametros = {
        "pendiente_por_dia": round(pendiente_por_dia, 8),
        "pendiente_por_mes": round(pendiente_por_dia * 30, 6),
        "error_estandar": round(error_estandar, 6),
    }
    return proyecciones, parametros


def proyectar_crecimiento_compuesto(
    puntos: list[PuntoSerie],
    fecha_base: date,
    horizontes_dias: list[int],
    decimales: int,
) -> tuple[list[Proyeccion], dict[str, float]]:
    """Valor futuro = último valor * (1 + tasa_diaria) ** días_desde_el_último_dato."""
    if len(puntos) < 2:
        raise DatosInsuficientes("Se necesitan al menos 2 datos para calcular el crecimiento.")

    primero, ultimo = puntos[0], puntos[-1]
    dias_de_historia = (ultimo.fecha - primero.fecha).days
    if dias_de_historia <= 0 or primero.valor <= 0:
        raise DatosInsuficientes("Los datos no permiten calcular una tasa de crecimiento.")

    tasa_diaria = (ultimo.valor / primero.valor) ** (1 / dias_de_historia) - 1

    proyecciones: list[Proyeccion] = []
    for horizonte in horizontes_dias:
        fecha_objetivo = fecha_base + timedelta(days=horizonte)
        dias_desde_ultimo_dato = max((fecha_objetivo - ultimo.fecha).days, 0)
        valor = ultimo.valor * (1 + tasa_diaria) ** dias_desde_ultimo_dato
        proyecciones.append(
            Proyeccion(
                horizonte_dias=horizonte,
                fecha_proyectada=fecha_objetivo,
                valor_proyectado=round(valor, decimales),
            )
        )

    parametros = {
        "tasa_diaria_pct": round(tasa_diaria * 100, 6),
        "tasa_anual_implicita_pct": round(((1 + tasa_diaria) ** DIAS_POR_ANIO - 1) * 100, 4),
    }
    return proyecciones, parametros
