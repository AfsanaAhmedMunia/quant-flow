"""Content Security Policy (CSP) middleware for FastAPI.

This middleware adds CSP headers to prevent XSS attacks.
To be integrated when FastAPI app is created in Phase 4.
"""

from collections.abc import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware


class CSPMiddleware(BaseHTTPMiddleware):
    """Middleware to add Content Security Policy headers.

    CSP helps prevent XSS attacks by controlling which resources
    can be loaded and executed by the browser.
    """

    def __init__(
        self,
        app,
        csp_policy: str | None = None,
    ):
        """Initialize CSP middleware.

        Args:
            app: FastAPI application
            csp_policy: Custom CSP policy string. If None, uses default restrictive policy.
        """
        super().__init__(app)
        self.csp_policy = csp_policy or self._default_csp_policy()

    def _default_csp_policy(self) -> str:
        """Get default restrictive CSP policy.

        Returns:
            CSP policy string
        """
        # Restrictive policy - only allow resources from same origin
        return "; ".join(
            [
                "default-src 'self'",  # Only load from same origin by default
                "script-src 'self'",  # Only scripts from same origin
                "style-src 'self' 'unsafe-inline'",  # Styles from same origin + inline
                "img-src 'self' data: https:",  # Images from same origin, data URLs, HTTPS
                "font-src 'self'",  # Fonts from same origin
                "connect-src 'self'",  # AJAX/WebSocket to same origin
                "frame-ancestors 'none'",  # Prevent clickjacking
                "base-uri 'self'",  # Restrict base tag
                "form-action 'self'",  # Forms submit to same origin only
            ]
        )

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Process request and add CSP headers to response.

        Args:
            request: Incoming request
            call_next: Next middleware/handler

        Returns:
            Response with CSP headers
        """
        response = await call_next(request)

        # Add CSP header
        response.headers["Content-Security-Policy"] = self.csp_policy

        # Also add X-Content-Type-Options to prevent MIME sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Add X-Frame-Options as additional clickjacking protection
        response.headers["X-Frame-Options"] = "DENY"

        # Add X-XSS-Protection for older browsers
        response.headers["X-XSS-Protection"] = "1; mode=block"

        return response


# Usage example (when FastAPI app is created):
# from fastapi import FastAPI
# from src.utils.csp_middleware import CSPMiddleware
#
# app = FastAPI()
# app.add_middleware(CSPMiddleware)
#
# # Or with custom policy:
# custom_csp = "default-src 'self'; script-src 'self' 'unsafe-inline'"
# app.add_middleware(CSPMiddleware, csp_policy=custom_csp)
