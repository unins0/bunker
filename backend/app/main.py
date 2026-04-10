from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.models import CreateRoomResponse
from app.room_manager import RoomManager


app = FastAPI(title="Bunker API", version="0.1.0")
room_manager = RoomManager()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/create_room", response_model=CreateRoomResponse)
async def create_room() -> CreateRoomResponse:
    room = room_manager.create_room()
    return CreateRoomResponse(room_code=room.room_code)

