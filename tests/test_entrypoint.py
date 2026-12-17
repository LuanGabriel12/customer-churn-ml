from fastapi.testclient import TestClient

from app.main import app


def test_entrypoint_redirects_to_demo():
    with TestClient(app) as client:
        response = client.get("/", follow_redirects=False)
        assert response.status_code == 307
        assert response.headers["location"] == "/demo"
        demo = client.get("/")
        assert demo.status_code == 200
        assert demo.url.path == "/demo"
        assert demo.headers["content-type"].startswith("text/html")
        assert "/" not in app.openapi()["paths"]
