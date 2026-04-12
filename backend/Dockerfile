FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY data ./data

# Все ключи STAT_KEYS → DATA_FILES должны лежать в ./data (контекст сборки — каталог backend/)
RUN python -c "from pathlib import Path; from app.stat_keys import DATA_FILES, STAT_KEYS; d = Path('data'); missing = [DATA_FILES[k] for k in STAT_KEYS if not (d / DATA_FILES[k]).is_file()]; raise SystemExit('Отсутствуют файлы данных: ' + ', '.join(missing) if missing else None)"

RUN useradd -m -r bunkeruser && \
    chown -R bunkeruser:bunkeruser /app

USER bunkeruser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--loop", "uvloop"]
