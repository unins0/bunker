# HTTP endpoint smoke tests

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


class TestRoot:
    def test_root_200(self, client):
        assert client.get("/").status_code == 200


class TestCreateRoom:
    def test_create_room_200(self, client):
        assert client.post("/api/create_room").status_code == 200

    def test_create_room_returns_code(self, client):
        r = client.post("/api/create_room")
        assert "room_code" in r.json()


class TestRoomEndpoints:
    def test_join_nonexistent_room_404(self, client):
        assert client.post("/api/room/ZZZZZ/join",
            json={"name": "Alice"}).status_code == 404


class TestStats:
    def test_get_stat_file(self, client):
        assert client.get("/api/stats/sex_age").status_code == 200

    def test_get_nonexistent_stat_404(self, client):
        assert client.get("/api/stats/invalid").status_code == 404