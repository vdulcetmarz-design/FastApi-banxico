"""Caché en memoria con tiempo de vida (TTL).

Si llegan muchas peticiones por segundo, solo la primera consulta a Banxico;
las demás reciben el dato guardado. Un candado por clave evita que dos
peticiones simultáneas descarguen lo mismo al mismo tiempo.
"""

import threading
import time
from typing import Any, Callable


class CacheTTL:
    def __init__(self, ttl_segundos: int) -> None:
        self.ttl_segundos = ttl_segundos
        self._datos: dict[str, tuple[float, Any]] = {}  # clave -> (expira_en, valor)
        self._candados_por_clave: dict[str, threading.Lock] = {}
        self._candado_general = threading.Lock()
        self.aciertos = 0
        self.fallos = 0

    def _leer_vigente(self, clave: str) -> Any | None:
        """Regresa el valor guardado si todavía no expira; si no, None. (Llamar con el candado general.)"""
        entrada = self._datos.get(clave)
        if entrada is not None and entrada[0] > time.monotonic():
            return entrada[1]
        return None

    def obtener_o_calcular(self, clave: str, calcular: Callable[[], Any]) -> Any:
        with self._candado_general:
            valor = self._leer_vigente(clave)
            if valor is not None:
                self.aciertos += 1
                return valor
            candado_clave = self._candados_por_clave.setdefault(clave, threading.Lock())

        with candado_clave:
            with self._candado_general:
                valor = self._leer_vigente(clave)
                if valor is not None:
                    self.aciertos += 1
                    return valor

            valor = calcular()  # aquí se consulta a Banxico

            with self._candado_general:
                self._datos[clave] = (time.monotonic() + self.ttl_segundos, valor)
                self.fallos += 1
            return valor

    @property
    def entradas(self) -> int:
        with self._candado_general:
            return len(self._datos)
