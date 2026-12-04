"""Default-off deployment gate: only the public health probe remains available."""

import os

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class DeploymentMaintenanceMiddleware:
    def __init__(self, app: ASGIApp, health_path: str):
        self.app = app
        self.health_path = health_path

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        enabled = os.environ.get("PAYROLL_MAINTENANCE", "false").lower() == "true"
        if scope["type"] == "http" and enabled and scope["path"] != self.health_path:
            response = JSONResponse(
                {"detail": "Payroll is temporarily unavailable during a verified deployment."},
                status_code=503,
                headers={"Retry-After": "60", "Cache-Control": "no-store"},
            )
            await response(scope, receive, send)
            return

        async def with_state(message):
            if message["type"] == "http.response.start":
                message = dict(message)
                message["headers"] = list(message.get("headers", [])) + [
                    (b"x-payroll-maintenance", b"true" if enabled else b"false")
                ]
            await send(message)

        await self.app(scope, receive, with_state)
