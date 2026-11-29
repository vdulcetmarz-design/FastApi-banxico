"""Modelos Pydantic: validan los datos de entrada/salida y alimentan Swagger (/docs)."""

from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, Field

class Indicador(str, Enum):
    cetes = "cetes"
    udis = "udis"
    inpc = "inpc"

class Horizonte(int, Enum):
    """Días hacia adelante (contados desde hoy) a los que se proyecta."""
    treinta = 30
    sesenta = 60
    noventa = 90

class MetodoProyeccion(str, Enum):
    tendencia_lineal = "tendencia_lineal"
    crecimiento_compuesto = "crecimiento_compuesto"

class PuntoSerie(BaseModel):
    fecha: date = Field(description="Fecha del dato")
    valor: float = Field(description="Valor publicado por Banxico")

class SerieHistorica(BaseModel):
    serie_id: str = Field(description="ID de la serie en el SIE de Banxico")
    titulo: str = Field(description="Título oficial de la serie, tal como lo manda Banxico")
    puntos: list[PuntoSerie] = Field(min_length=1, description="Datos ordenados de más antiguo a más reciente")


class ValorActual(BaseModel):
    indicador: Indicador
    serie_id: str
    titulo: str
    unidad: str = Field(description="Unidad del valor, por ejemplo '% anual'")
    fecha: date = Field(description="Fecha del último dato publicado")
    valor: float = Field(description="Último dato publicado")


class Proyeccion(BaseModel):
    horizonte_dias: int = Field(ge=1, description="Días a futuro desde la fecha base")
    fecha_proyectada: date = Field(description="Fecha base + horizonte")
    valor_proyectado: float
    limite_inferior: float | None = Field(default=None, description="Extremo bajo de la banda aproximada de 95% (solo CETES)")
    limite_superior: float | None = Field(default=None, description="Extremo alto de la banda aproximada de 95% (solo CETES)")


class RespuestaProyecciones(BaseModel):
    indicador: Indicador
    serie_id: str
    titulo: str
    unidad: str
    metodo: MetodoProyeccion
    descripcion_metodo: str = Field(description="Explicación corta del método usado")
    fecha_base: date = Field(description="Fecha desde la que se cuentan los días de proyección (hoy)")
    ultimo_dato: PuntoSerie
    observaciones_usadas: int = Field(ge=2, description="Cantidad de datos históricos usados")
    parametros_modelo: dict[str, float] = Field(description="Parámetros calculados por el método")
    proyecciones: list[Proyeccion]
    aviso: str


class Resumen(BaseModel):
    generado_en: datetime
    indicadores: list[RespuestaProyecciones]


class EstadoServicio(BaseModel):
    estado: str
    cache_ttl_segundos: int
    cache_entradas: int
    cache_aciertos: int = Field(description="Veces que se respondió desde la caché")
    cache_fallos: int = Field(description="Veces que hubo que consultar a Banxico")


class SolicitudInversion(BaseModel):
    indicador: Indicador = Field(description="Con qué indicador simular: cetes, udis o inpc")
    monto: float = Field(gt=0, le=1_000_000_000, description="Dinero que quieres invertir, en pesos", examples=[10000])
    plazo_dias: Horizonte = Field(description="Plazo de la inversión en días: 30, 60 o 90")


class ResultadoInversion(BaseModel):
    indicador: Indicador
    descripcion: str = Field(description="Qué significa el cálculo para este indicador")
    unidad: str = Field(description="Unidad del valor actual y proyectado")
    monto_invertido: float
    plazo_dias: int
    fecha_vencimiento: date
    valor_actual: float = Field(description="Último dato publicado del indicador")
    valor_proyectado: float = Field(description="Valor proyectado al plazo elegido")
    etiqueta_ganancia: str = Field(description="Nombre de la ganancia según el indicador")
    ganancia_estimada: float = Field(description="Ganancia (o aumento necesario) estimada, en pesos")
    ganancia_minima: float | None = Field(default=None, description="Extremo bajo de la banda de 95% (solo CETES)")
    ganancia_maxima: float | None = Field(default=None, description="Extremo alto de la banda de 95% (solo CETES)")
    monto_final_estimado: float = Field(description="Monto invertido + ganancia estimada")
    aviso: str
