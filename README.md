# SpyBase — учебный прототип

SpyBase — веб-сервис для медиабайеров: база платных рекламных креативов с поиском по нише, стране и сроку показа.
Это учебный прототип MVP. В нём источник данных — демо-набор `data/demo_ads.json`
(вымышленные рекламодатели, домены `.example`). Через тот же интерфейс сборщика подключается реальный источник.

**Команда (РЭУ, 15.27Д-ИВТ02/24б):**

| Участник | Роль | Код в репозитории |
|---|---|---|
| Рязанцев Данил | тимлид, Backend & Data | `db.py`, `models.py`, `collector.py`, `repository.py`, `api.py`, CLI; тесты сборщика и поиска |
| Исматов Амир | Data Analyst / AI-ML | `classifier.py` (ниши, FR-14), `analytics.py` (срок показа, группы похожих, FR-03); их тесты |
| Саргсян Лион | Frontend & QA | `web/` (интерфейс), `errors.py` (ошибки), тесты API и ошибок, CI, pre-commit |

## Макет и рабочий интерфейс

[Макет на Tilda](https://spybase-demo.tilda.ws/) показывает расположение элементов на демонстрационных данных.
Веб-интерфейс в папке `web/` работает с локальным FastAPI. События макета в журнал API не попадают.
Учебная сборка читает JSON. Рабочий парсер TikTok развёртывается отдельно.

## Архитектура

```
data/demo_ads.json ──► collector (нормализация, отбор только платной рекламы, дедупликация)
                           │  classifier → ниша + уверенность      analytics → ключ группы похожих
                           ▼
                        SQLite (в целевой версии PostgreSQL): ads, advertisers, niches, users, favorites, collect_log
                           ▲
                    repository (поиск с фильтрами, карточка, избранное)
                           ▲
                    api (FastAPI, REST, единый формат ошибок)  ◄──  web (HTML/JS, только через API)
```

## Запуск

```bash
python -m venv .venv && . .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m spybase collect data/demo_ads.json      # загрузить демо-объявления в базу
uvicorn spybase.api:app --reload                  # http://127.0.0.1:8000 — интерфейс, /docs — Swagger
```

## Проверки

После установки зависимостей выполните в корне проекта следующие команды.

```bash
ruff check .
mypy
bandit -q -r spybase -c pyproject.toml
python static_review.py
node --check web/app.js
python role_checks.py
python check_demo.py
python -m pytest -q tests/test_repository.py
```

Для проверки JavaScript нужен Node.js. Локальные проверки перед коммитом включаются командой `pre-commit install`.
GitHub Actions настроен на статический анализ и базовые сценарии при push и pull request.
Полный прогон pytest запускается вручную. Результаты и ограничения приведены в [отчёте](docs/STATIC_TESTING.md).

[Репозиторий опыта](docs/Репозиторий_опыта.md) · [Использование ИИ](docs/AI_USAGE.md)

## API

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/api/ads?q=&country=&niche=&min_days=&sort=&limit=&offset=` | поиск с фильтрами |
| GET | `/api/ads/{id}` | карточка объявления + похожие |
| GET | `/api/niches`, `/api/stats` | справочник ниш, статистика базы |
| GET/POST/DELETE | `/api/favorites[/{id}]` (заголовок `X-User`) | избранное пользователя |
| GET | `/api/activity` | число событий по видам действий |

Журнал хранится отдельно в `<путь к БД>.activity.db`. События отражают запросы к каталогу, применение фильтров,
открытие карточек, добавление и удаление избранного. Это не число уникальных посетителей.
`check_demo.py` использует временную базу и не пополняет рабочий журнал.

Коды ошибок описаны в [docs/ERRORS.md](docs/ERRORS.md).
