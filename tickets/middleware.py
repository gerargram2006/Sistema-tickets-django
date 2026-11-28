"""Middleware de seguridad del proyecto."""

from django.core.cache import cache
from django.http import HttpResponse


class LoginRateLimitMiddleware:
    """Limita los intentos fallidos de inicio de sesión por IP.

    Tras ``MAX_ATTEMPTS`` intentos fallidos dentro de ``WINDOW_SECONDS``,
    se responde con HTTP 429 hasta que expire la ventana.
    """

    MAX_ATTEMPTS = 5
    WINDOW_SECONDS = 300
    LOGIN_PATH = "/cuentas/login/"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        is_login_post = (
            request.method == "POST" and request.path == self.LOGIN_PATH
        )
        if not is_login_post:
            return self.get_response(request)

        ip = self._client_ip(request)
        key = f"login_attempts:{ip}"

        if cache.get(key, 0) >= self.MAX_ATTEMPTS:
            return HttpResponse(
                "Demasiados intentos fallidos. Intenta de nuevo en unos minutos.",
                status=429,
                content_type="text/plain; charset=utf-8",
            )

        response = self.get_response(request)

        # LoginView devuelve 200 cuando vuelve a mostrar el formulario con errores.
        if response.status_code == 200:
            attempts = cache.get(key, 0) + 1
            cache.set(key, attempts, self.WINDOW_SECONDS)
        elif response.status_code in (301, 302):
            # Inicio de sesión correcto: se reinicia el contador.
            cache.delete(key)

        return response

    @staticmethod
    def _client_ip(request):
        # No se confía en X-Forwarded-For salvo que exista un proxy de confianza.
        return request.META.get("REMOTE_ADDR", "desconocida")
