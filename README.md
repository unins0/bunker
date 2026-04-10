# bunker

minimal web edition of bunker.

## stack

- api: fastapi
- web: vue 3, tailwind
- ops: docker, nginx (alpine-slim)

## run

```sh
docker compose up -d
```

- web: http://localhost:80
- api: http://localhost:8000
- health: http://localhost:8000/api/health

## api

`POST /api/create_room`

```json
{"room_code":"AX8B7"}
```

## websocket

`GET /ws`

client:
```json
{"action":"join_room","room_code":"AX8B7","name":"alice"}
{"action":"start_game"}
{"action":"reveal_stat","stat_name":"phobia"}
```

server:
```json
{"event":"joined","payload":{"player_id":"abc12345","room_code":"AX8B7"}}
{"event":"room_state_update","payload":{"room_code":"AX8B7","status":"lobby","players":[]}}
```
