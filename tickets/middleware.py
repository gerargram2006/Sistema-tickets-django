"""Middleware de seguridad del proyecto."""

import logging
import time

from django.conf import settings
from django.core.cache import cache
from django.shortcuts import render

security_logger = logging.getLogger("django.security")


class LoginRateLimitMiddleware:
    """Limita los intentos fallidos de inicio de sesión por IP.

    Tras ``MAX_ATTEMPTS`` intentos fallidos dentro de ``WINDOW_SECONDS``,
    se responde con HTTP 429 (con cabecera ``Retry-After``) hasta que
    expire la ventana.
    """

    MAX_ATTEMPTS = 5
    WINDOW_SECONDS = 300
    LOGIN_PATH = "/cuentas/login/"
    PROTECTED_LOGIN_PATHS = ("/cuentas/login/", "/admin/login/")

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path not in self.PROTECTED_LOGIN_PATHS:
            return self.get_response(request)

        ip = self._client_ip(request)
        key = f"login_attempts:{ip}"
        now = time.time()
        state = cache.get(key)
        if isinstance(state, dict) and state.get("expires_at", 0) > now:
            current_attempts = int(state.get("count", 0))
            expires_at = float(state["expires_at"])
        else:
            current_attempts = 0
            expires_at = now + self.WINDOW_SECONDS

        request.login_max_attempts = self.MAX_ATTEMPTS
        request.login_attempt_range = range(1, self.MAX_ATTEMPTS + 1)
        request.login_attempts_on_error = min(current_attempts + 1, self.MAX_ATTEMPTS)
        request.login_remaining_on_error = max(0, self.MAX_ATTEMPTS - (current_attempts + 1))

        if request.method != "POST":
            return self.get_response(request)

        if current_attempts >= self.MAX_ATTEMPTS:
            retry_after = max(1, int(expires_at - now))
            security_logger.warning(
                "Bloqueo temporal de login (HTTP 429) para IP=%s ruta=%s retry_after=%ss",
                ip,
                request.path,
                retry_after,
            )
            response = render(
                request,
                "registration/login_bloqueado.html",
                {
                    "window_seconds": retry_after,
                    "max_attempts": self.MAX_ATTEMPTS,
                },
                status=429,
            )
            response["Retry-After"] = str(retry_after)
            return response

        response = self.get_response(request)

        # LoginView (y admin login) devuelven 200 cuando vuelven a mostrar el formulario con errores.
        if response.status_code == 200:
            new_count = current_attempts + 1
            ttl = max(1, int(expires_at - now))
            cache.set(
                key,
                {"count": new_count, "expires_at": expires_at},
                ttl,
            )
            if new_count >= self.MAX_ATTEMPTS:
                security_logger.warning(
                    "Límite de intentos fallidos alcanzado (%s/%s) para IP=%s ruta=%s",
                    new_count,
                    self.MAX_ATTEMPTS,
                    ip,
                    request.path,
                )
        elif response.status_code in (301, 302):
            # Inicio de sesión correcto: se reinicia el contador.
            cache.delete(key)

        return response

    @staticmethod
    def _client_ip(request):
        header = getattr(settings, "CLIENT_IP_HEADER", "REMOTE_ADDR") or "REMOTE_ADDR"
        raw_value = request.META.get(header) or request.META.get("REMOTE_ADDR", "desconocida")
        if header == "HTTP_X_FORWARDED_FOR" and "," in raw_value:
            return raw_value.split(",")[0].strip() or "desconocida"
        return raw_value.strip() or "desconocida"
