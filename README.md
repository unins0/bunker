# bunker

Minimal open source web edition of Bunker.

## stack

- backend: fastapi, pydantic, uvicorn, uvloop
- frontend: vue 3, typescript, vite, tailwindcss
- runtime: docker compose

## run

```sh
docker compose up --build
```

- frontend: http://localhost:5173
- backend: http://localhost:8000
- health: http://localhost:8000/api/health

## api

`POST /api/create_room`

Response:

```json
{"room_code":"AX8B7"}
```

## websocket

`GET /ws`

First client message:

```json
{"action":"join_room","room_code":"AX8B7","name":"alice"}
```

Server events:

```json
{"event":"joined","payload":{"player_id":"abc12345","room_code":"AX8B7"}}
{"event":"room_state_update","payload":{"room_code":"AX8B7","status":"lobby","players":[]}}
{"event":"error","message":"Room not found"}
```

Client actions after join:

```json
{"action":"start_game"}
{"action":"reveal_stat","stat_name":"phobia"}
```
