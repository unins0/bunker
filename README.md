# bunker
# Bunker

веб-версия игры Бункер

## Tech Stack

- Backend: FastAPI, Pydantic, Uvicorn (uvloop)
- Frontend: Vue 3 + TypeScript + Vite + TailwindCSS
- Infra: Docker Compose

## Quick Start

```bash
docker compose up --build
```

После запуска:

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- Healthcheck: http://localhost:8000/api/health

## Sprint 1 Status (MVP 0.1)

- [x] Базовый `docker-compose.yml` для backend/frontend
- [x] Backend endpoint `POST /api/create_room`
- [x] Главный экран: "Создать игру" и "Присоединиться по коду"
- [x] Датасеты `backend/data/` (50+ профессий и 50+ фобий)

## Sprint 2 Status (MVP 0.5)

- [x] WebSocket endpoint `GET /ws` с обработкой `join_room`
- [x] In-memory WebSocketManager с broadcast обновлений комнаты
- [x] Экран лобби на frontend (список игроков + бейдж `Хост`)

## API

### `POST /api/create_room`

Создает комнату и возвращает код из 5 символов.

Response:

```json
{
  "room_code": "AX8B7"
}
```
