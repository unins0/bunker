# Тесты Bunker Backend

## Структура

```
tests/
├── __init__.py
├── conftest.py          # Pytest fixtures: data slices, RoomManager, PlayerStats
├── test_stat_keys.py    # stat_keys.py — константы, get_stat_file, validate_stat_key
├── test_models.py       # models.py — все Pydantic-модели, валидация, enum'ы
├── test_room_manager.py # room_manager.py — все методы RoomManager
├── test_data_files.py   # data/*.json — целостность, формат, минимумы
└── test_main_api.py     # main.py — HTTP-эндпоинты через FastAPI TestClient
```

## Запуск

```bash
cd bunker/backend
pytest -v
```

## Покрытие

| Файл | Тесты |
|------|-------|
| `stat_keys.py` | Константы, get_stat_file, get_all_stat_files, validate_stat_key |
| `models.py` | PlayerStats, PublicPlayer, ActiveVote, GameRoom, CreateRoomResponse, enum'ы |
| `room_manager.py` | create_room, delete_room, add_player, remove_player, update_player_status, start_game, finish_game, add_vote, remove_vote, clear_votes, get_public_room_info, is_player_in_room, get_player_count, is_room_full, get_player_by_name, set_occupied_category, reset_room |
| `data/*.json` | Все 10 файлов: формат, типы, минимумы, отсутствие дубликатов |
| `main.py` | Создание комнаты, получение комнаты, join, start, finish, reset, голосование, удаление, stats endpoints |

##Fixtures (conftest.py)

- `sex_age_data`, `gender_data`, `body_type_data`, `professions_data`, `health_data`, `hobbies_data`, `phobias_data`, `large_inventory_data`, `backpack_data`, `extra_info_data` — загруженные JSON-списки
- `all_data` — dict со всеми 10 файлами
- `room_manager` — чистый RoomManager для каждого теста
- `player_stats_valid` / `player_stats_minimal` — готовые PlayerStats dict