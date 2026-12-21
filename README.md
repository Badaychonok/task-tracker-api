# Task Tracker API

Бэкенд трекера задач на Django REST Framework: пользователь раскладывает дела по категориям, ставит приоритет и дедлайн, отмечает выполненные и видит свой прогресс в цифрах.

Демо: https://task-tracker-api-ur8y.onrender.com/api/docs/

## Возможности

- Регистрация, вход и выход по токену (`rest_framework.authtoken`)
- Категории и задачи: создание, просмотр, изменение, удаление
- Каждый пользователь видит и меняет только свои данные
- Фильтры по статусу, приоритету, категории и просрочке, поиск, сортировка, страницы по 10 задач
- Статистика: общая и по дням
- Документация Swagger

## Технологии

Python · Django · Django REST Framework · django-filter · drf-spectacular · PostgreSQL · SQLite · Render

## Запуск у себя

```bash
git clone <ссылка на репозиторий>
cd <папка проекта>
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

На macOS и Linux окружение включается командой `source .venv/bin/activate`, а `.env` создаётся через `cp .env.example .env`.

- Swagger: http://127.0.0.1:8000/api/docs/
- Админка: http://127.0.0.1:8000/admin/

Тестовый пользователь с категориями и 12 задачами:

```bash
python manage.py seed_demo --password <пароль>
```

Тесты:

```bash
python manage.py test
```

## Переменные окружения

Пример `.env`:

```
SECRET_KEY=change-me
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=sqlite:///db.sqlite3
```

Без `DATABASE_URL` используется SQLite. На Render адрес PostgreSQL приходит в `DATABASE_URL` сам.

## Запросы

Без токена открыты только регистрация, вход и Swagger. В остальных запросах нужен заголовок `Authorization: Token <токен>`. В Swagger токен вводится через кнопку Authorize вместе со словом Token: `Token <токен>`.

| Метод | Адрес | Что делает |
|---|---|---|
| POST | /api/auth/register/ | регистрация |
| POST | /api/auth/login/ | вход, в ответе токен |
| POST | /api/auth/logout/ | выход, токен удаляется |
| GET | /api/auth/me/ | текущий пользователь |
| GET, POST | /api/categories/ | список и создание категорий |
| GET, PATCH, DELETE | /api/categories/{id}/ | одна категория |
| GET, POST | /api/tasks/ | список и создание задач |
| GET, PATCH, DELETE | /api/tasks/{id}/ | одна задача |
| GET | /api/stats/summary/ | общая статистика |
| GET | /api/stats/daily/?days=7 | выполненные задачи по дням |

Фильтры задач можно совмещать: `/api/tasks/?status=todo&priority=3&category=2&overdue=true&search=отчёт&ordering=-priority&page=2`

## Деплой на Render

Проект разворачивается по `render.yaml` (Blueprint): веб-сервис на gunicorn и база PostgreSQL. При сборке выполняется `build.sh`: установка зависимостей, сбор статики, миграции, создание администратора из переменных `DJANGO_SUPERUSER_*` и тестового пользователя, если задана `DEMO_PASSWORD`.

## Автор

Эмиль Бадаев · t.me/badaychonok
