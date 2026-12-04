from fastapi import FastAPI
from fastapi.testclient import TestClient

from payroll.deployment_maintenance import DeploymentMaintenanceMiddleware


def client():
    app = FastAPI()
    app.add_middleware(DeploymentMaintenanceMiddleware, health_path="/health")

    @app.get("/health")
    def health():
        return {"status": "healthy"}

    @app.api_route("/probe", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
    def probe():
        return {"untouched": True}

    return TestClient(app)


def test_default_off(monkeypatch):
    monkeypatch.delenv("PAYROLL_MAINTENANCE", raising=False)
    response = client().post("/probe")
    assert response.status_code == 200
    assert response.headers["x-payroll-maintenance"] == "false"


def test_blocks_all_requests_except_health(monkeypatch):
    monkeypatch.setenv("PAYROLL_MAINTENANCE", "true")
    c = client()
    for method in ["GET", "POST", "PUT", "PATCH", "DELETE"]:
        response = c.request(method, "/probe")
        assert response.status_code == 503
        assert response.headers["Retry-After"] == "60"
    response = c.get("/health")
    assert response.status_code == 200
    assert response.headers["x-payroll-maintenance"] == "true"
