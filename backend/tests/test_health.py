from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_endpoint():

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["application"] == "EduFinance ERP"


def test_health_endpoint():

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_database_health():

    response = client.get("/api/health/database")

    assert response.status_code == 200
    assert response.json()["connection"] == "successful"
