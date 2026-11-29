"""Errores propios de la API. main.py los convierte en respuestas HTTP claras."""
class ErrorBanxico(Exception):
    """Banxico no respondió bien (sin conexión, token inválido, respuesta rara)."""
class DatosInsuficientes(Exception):
    """Hay muy pocos datos para calcular una proyección confiable."""
