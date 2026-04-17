"""Tests for bunker/backend/app/main.py — FastAPI HTTP endpoints"""

import pytest
from fastapi.testclient import TestClient
from app.main import app


@pytest.fixture
def client():
    return TestClient(app)


# ---------------------------------------------------------------------------
# Health / root
# ---------------------------------------------------------------------------

class TestRootEndpoint:
    def test_root_returns_200(self, client):
        response = client.get("/")
        assert response.status_code == 200

    def test_root_json_response(self, client):
        response = client.get("/")
        assert response.headers["content-type"].startswith("application/json")

    def test_root_contains_bunker_reference(self, client):
        response = client.get("/")
        body = response.json()
        text = str(body).lower()
        assert "bunker" in text or "api" in text


# ---------------------------------------------------------------------------
# Create room
# ---------------------------------------------------------------------------

class TestCreateRoomEndpoint:
    def test_create_room_returns_200(self, client):
        response = client.post("/api/rooms/create")
        assert response.status_code == 200

    def test_response_has_room_code(self, client):
        response = client.post("/api/rooms/create")
        data = response.json()
        assert "room_code" in data
        assert isinstance(data["room_code"], str)
        assert len(data["room_code"]) == 5

    def test_room_code_alphanumeric_uppercase(self, client):
        response = client.post("/api/rooms/create")
        code = response.json()["room_code"]
        assert code.isupper()
        assert code.isalnum()


# ---------------------------------------------------------------------------
# Room info
# ---------------------------------------------------------------------------

class TestGetRoomEndpoint:
    def test_get_existing_room(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        response = client.get(f"/api/rooms/{code}")
        assert response.status_code == 200

    def test_get_nonexistent_room(self, client):
        response = client.get("/api/rooms/XXXXX")
        assert response.status_code == 404

    def test_room_info_contains_players(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        response = client.get(f"/api/rooms/{code}")
        data = response.json()
        assert "players" in data
        assert isinstance(data["players"], dict)


# ---------------------------------------------------------------------------
# Room join
# ---------------------------------------------------------------------------

class TestJoinRoomEndpoint:
    def test_join_existing_room(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        response = client.post(
            f"/api/rooms/{code}/join",
            json={"player_name": "Alice", "stats": {}},
        )
        assert response.status_code in (200, 201)

    def test_join_nonexistent_room(self, client):
        response = client.post(
            "/api/rooms/XXXXX/join",
            json={"player_name": "Alice", "stats": {}},
        )
        assert response.status_code == 404

    def test_join_requires_player_name(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        response = client.post(
            f"/api/rooms/{code}/join",
            json={"stats": {}},
        )
        assert response.status_code in (400, 422)

    def test_join_response_has_player_id(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        response = client.post(
            f"/api/rooms/{code}/join",
            json={"player_name": "Alice", "stats": {}},
        )
        data = response.json()
        assert "player_id" in data


# ---------------------------------------------------------------------------
# Start / finish / reset
# ---------------------------------------------------------------------------

class TestGameFlowEndpoints:
    def test_start_game(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        client.post(f"/api/rooms/{code}/join", json={"player_name": "A", "stats": {}})
        response = client.post(f"/api/rooms/{code}/start")
        assert response.status_code in (200, 400)  # 400 if not enough players

    def test_start_nonexistent_room(self, client):
        response = client.post("/api/rooms/XXXXX/start")
        assert response.status_code == 404

    def test_finish_game(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        response = client.post(f"/api/rooms/{code}/finish")
        assert response.status_code == 200

    def test_finish_nonexistent_room(self, client):
        response = client.post("/api/rooms/XXXXX/finish")
        assert response.status_code == 404

    def test_reset_room(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        response = client.post(f"/api/rooms/{code}/reset")
        assert response.status_code == 200


# ---------------------------------------------------------------------------
# Voting
# ---------------------------------------------------------------------------

class TestVoteEndpoints:
    def test_add_vote(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        # Add two players
        p1_resp = client.post(f"/api/rooms/{code}/join",
                               json={"player_name": "A", "stats": {}}).json()
        p2_resp = client.post(f"/api/rooms/{code}/join",
                               json={"player_name": "B", "stats": {}}).json()
        response = client.post(
            f"/api/rooms/{code}/vote",
            json={
                "from_player_id": p1_resp["player_id"],
                "to_player_id": p2_resp["player_id"],
                "vote_type": "exclude",
            },
        )
        assert response.status_code in (200, 400)  # 400 if game not started

    def test_clear_votes(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        response = client.post(f"/api/rooms/{code}/votes/clear")
        assert response.status_code == 200


# ---------------------------------------------------------------------------
# Room deletion
# ---------------------------------------------------------------------------

class TestDeleteRoomEndpoint:
    def test_delete_existing_room(self, client):
        create_resp = client.post("/api/rooms/create").json()
        code = create_resp["room_code"]
        response = client.delete(f"/api/rooms/{code}")
        assert response.status_code == 200

    def test_delete_nonexistent_room(self, client):
        response = client.delete("/api/rooms/XXXXX")
        assert response.status_code == 404


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

class TestStatsEndpoint:
    def test_get_stat_keys(self, client):
        response = client.get("/api/stats/keys")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_get_stat_file(self, client):
        response = client.get("/api/stats/sex_age")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0

    def test_get_nonexistent_stat_file(self, client):
        response = client.get("/api/stats/invalid_stat")
        assert response.status_code == 404

    def test_get_all_stat_files(self, client):
        response = client.get("/api/stats/all")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        # Should contain all 10 stat keys
        assert len(data) >= 10