"""Middleware de seguridad del proyecto."""

from django.core.cache import cache
from django.shortcuts import render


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
        if request.path != self.LOGIN_PATH:
            return self.get_response(request)

        ip = self._client_ip(request)
        key = f"login_attempts:{ip}"
        current_attempts = cache.get(key, 0)

        request.login_max_attempts = self.MAX_ATTEMPTS
        request.login_attempt_range = range(1, self.MAX_ATTEMPTS + 1)
        request.login_attempts_on_error = min(current_attempts + 1, self.MAX_ATTEMPTS)
        request.login_remaining_on_error = max(0, self.MAX_ATTEMPTS - (current_attempts + 1))

        if request.method != "POST":
            return self.get_response(request)

        if current_attempts >= self.MAX_ATTEMPTS:
            return render(
                request,
                "registration/login_bloqueado.html",
                {
                    "window_seconds": self.WINDOW_SECONDS,
                    "max_attempts": self.MAX_ATTEMPTS,
                },
                status=429,
            )

        response = self.get_response(request)

        # LoginView devuelve 200 cuando vuelve a mostrar el formulario con errores.
        if response.status_code == 200:
            attempts = current_attempts + 1
            cache.set(key, attempts, self.WINDOW_SECONDS)
        elif response.status_code in (301, 302):
            # Inicio de sesión correcto: se reinicia el contador.
            cache.delete(key)

        return response

    @staticmethod
    def _client_ip(request):
        # No se confía en X-Forwarded-For salvo que exista un proxy de confianza.
        return request.META.get("REMOTE_ADDR", "desconocida")
