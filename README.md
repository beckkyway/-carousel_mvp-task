# AI Carousel Generator

MVP SaaS для генерации Instagram-каруселей из текста или видео. Async LLM-пайплайн, редактор слайдов, экспорт PNG/ZIP.

## Стек

| Слой | Технологии |
|------|------------|
| Backend | Python 3.11, FastAPI, SQLAlchemy 2 async, Alembic |
| AI | OpenAI API (GPT-4.1-mini + Whisper), Figma API |
| Инфра | PostgreSQL, Redis, MinIO, Playwright, Docker |
| Frontend | Nuxt 3, Vue 3, TailwindCSS, Pinia |

## Быстрый запуск

```bash
# 1. Скопировать конфиг
cp .env.example .env

# 2. Прописать OPENAI_API_KEY в .env (обязательно)
#    Опционально: FIGMA_TOKEN, FIGMA_FILE_KEY

# 3. Запустить
docker compose up --build
```

> Если директория проекта содержит не-ASCII символы и у вас старая версия Compose:
> ```bash
> docker compose -p carousel up --build
> ```

### Доступные адреса

| Сервис | URL |
|--------|-----|
| Frontend | http://localhost:3000 |
| Backend API / Swagger | http://localhost:8000/docs |
| MinIO console | http://localhost:9001 (minioadmin / minioadmin) |

## Миграции

Запускаются автоматически при старте backend-контейнера. Ручной запуск:

```bash
docker compose exec backend alembic upgrade head
```

## Переменные окружения

| Переменная | Обязательна | Описание |
|-----------|:-----------:|----------|
| `OPENAI_API_KEY` | да | Ключ OpenAI |
| `OPENAI_MODEL` | — | Модель генерации (по умолч. `gpt-4.1-mini`) |
| `OPENAI_TRANSCRIPTION_MODEL` | — | Модель ASR (по умолч. `whisper-1`) |
| `FIGMA_TOKEN` | — | Для подтягивания дизайн-токенов из Figma |
| `FIGMA_FILE_KEY` | — | Ключ Figma-файла |
| `AUTH_REQUIRED` | — | `true` — включить API-key авторизацию |

Полный список: [.env.example](.env.example)

## API

### Создать карусель

```bash
curl -X POST http://localhost:8000/api/carousels \
  -H "Content-Type: application/json" \
  -d '{
    "title": "AI в e-commerce",
    "source_type": "text",
    "source_payload": {"text": "Исходный текст..."},
    "slides_count": 7,
    "language": "ru",
    "style_hint": "Экспертный, с примерами"
  }'
```

### Запустить генерацию

```bash
curl -X POST http://localhost:8000/api/generations \
  -H "Content-Type: application/json" \
  -d '{"carousel_id": "<UUID>"}'
```

### Статус генерации (polling или SSE)

```bash
# Polling
curl http://localhost:8000/api/generations/<GENERATION_ID>

# SSE-стрим
curl http://localhost:8000/api/generations/<GENERATION_ID>/stream
```

### Оценка токенов

```bash
curl "http://localhost:8000/api/generations/estimate?carousel_id=<UUID>"
```

### Редактирование слайда

```bash
curl -X PATCH http://localhost:8000/api/carousels/<UUID>/slides/<SLIDE_ID> \
  -H "Content-Type: application/json" \
  -d '{"title": "Новый заголовок", "body": "Новый текст"}'
```

### Изменить порядок слайдов

```bash
curl -X POST http://localhost:8000/api/carousels/<UUID>/slides/reorder \
  -H "Content-Type: application/json" \
  -d '{"order": ["<SLIDE_ID_1>", "<SLIDE_ID_2>"]}'
```

### Дизайн карусели

```bash
curl -X PATCH http://localhost:8000/api/carousels/<UUID>/design \
  -H "Content-Type: application/json" \
  -d '{
    "template": "Bold",
    "background_type": "color",
    "background_color": "#0f172a",
    "padding": 56,
    "alignment": "center",
    "show_header": true,
    "show_footer": true,
    "apply_to_all": true
  }'
```

### Загрузить фоновое изображение

```bash
curl -X POST http://localhost:8000/api/assets/upload \
  -F "file=@/path/to/bg.jpg"
```

### Экспорт

```bash
# Создать экспорт (формат, выбранные слайды, ZIP)
curl -X POST http://localhost:8000/api/exports \
  -H "Content-Type: application/json" \
  -d '{"carousel_id": "<UUID>", "format": "png", "as_zip": true}'

# Статус / ссылка на скачивание
curl http://localhost:8000/api/exports/<EXPORT_ID>

# SSE-стрим
curl http://localhost:8000/api/exports/<EXPORT_ID>/stream
```

### Список каруселей

```bash
curl "http://localhost:8000/api/carousels?status=ready&lang=ru"
```

### История генераций по карусели

```bash
curl http://localhost:8000/api/generations/carousel/<CAROUSEL_ID>
```

## Ограничения MVP

- Слайды: максимум 12 на карусель.
- Экспорт: PNG 1080×1350 px, упакованные в ZIP.
- Загружаемый фон: максимум 10 MB.
- Видео (`source_type=video`): если `source_payload.transcript` пустой, backend скачивает видео по `source_payload.video_url` и транскрибирует через Whisper. Поддерживаются YouTube-ссылки — требуют `yt-dlp` и `ffmpeg` в backend-контейнере.
- Авторизация по API-ключу включается через `AUTH_REQUIRED=true`; заголовок: `X-API-Key: <ключ>`.
- Токены OpenAI сохраняются в `generations.tokens_spent` после каждого запуска.

## Figma-интеграция

При первом экспорте сервис вызывает `GET /v1/files/{file_key}`, извлекает цвета, типографику и размеры из Figma-файла и применяет их к шаблонам `Classic`, `Bold`, `Minimal`.

Реализация: [backend/app/services/figma_service.py](backend/app/services/figma_service.py)

## Мониторинг

- Метрики Prometheus: `GET /metrics`
- Трассировка запросов: заголовок `X-Request-ID` во всех ответах

## Smoke-тест

```bash
python3 scripts/smoke_e2e.py http://localhost:8000/api [API_KEY]
```
