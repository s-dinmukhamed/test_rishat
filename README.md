# Stripe shop

Небольшой бэкенд на Django, который отдаёт HTML-страницу товара с кнопкой Buy и
создаёт платёжные формы Stripe (Checkout Session и Payment Intent).

Стек: Django 4.2, Stripe Python SDK, PostgreSQL (SQLite локально), gunicorn + WhiteNoise.

## Эндпоинты

| Метод | URL | Что делает |
|-------|-----|-----------|
| GET | `/item/<id>` | Страница товара с кнопкой Buy |
| GET | `/buy/<id>` | Создаёт Checkout Session, отдаёт `{"id": session_id}` |
| GET | `/order/<id>` | Страница заказа (несколько товаров, скидка, налог) |
| GET | `/buy/order/<id>` | Checkout Session для заказа |
| GET | `/item/<id>/intent` | Оплата товара через Payment Intent (Stripe Elements) |
| GET | `/buy/<id>/intent` | Создаёт Payment Intent, отдаёт `{"clientSecret": ...}` |
| GET | `/admin/` | Django Admin |

## Запуск локально

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # вписать свои Stripe-ключи
python manage.py migrate
python manage.py seed_demo    # пара товаров, заказ, скидка, налог
python manage.py createsuperuser
python manage.py runserver
```

Открыть http://127.0.0.1:8000/item/1

Без реального Stripe-ключа страница откроется, но при клике на Buy `/buy/<id>`
вернёт 502 с текстом ошибки — это ожидаемо. Тестовые ключи берутся в
[дашборде Stripe](https://dashboard.stripe.com/test/apikeys) (режим Test).

## Переменные окружения

Все настройки читаются из окружения (или `.env`), список — в `.env.example`.
Ключевые:

- `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`
- `DATABASE_URL` — если пусто, используется локальный SQLite
- `STRIPE_SECRET_KEY_USD` / `STRIPE_PUBLISHABLE_KEY_USD` — обязательные
- `STRIPE_SECRET_KEY_EUR` / `STRIPE_PUBLISHABLE_KEY_EUR` — второй кипейр под евро.
  Если не заданы, используются ключи USD.

Валюта берётся из товара (`Item.currency`), и под неё подбирается нужный кипейр —
так товар в EUR уходит на оплату через евро-аккаунт Stripe.

## Docker

```bash
docker compose up --build
```

Поднимает Postgres и приложение на http://localhost:8000. Миграции применяются
автоматически. Stripe-ключи можно передать через окружение или `.env`.

## Тесты

```bash
python manage.py test
```

Обращения к Stripe в тестах замоканы, реальные ключи не нужны.

## Деплой на Vercel + Supabase

1. **Supabase** — создать проект, взять две строки подключения из Project Settings → Database:
   - pooler (порт 6543) — для приложения в рантайме;
   - direct (порт 5432) — для миграций.

2. **Миграции** прогнать локально по прямому подключению (на serverless их не запустить):
   ```bash
   DATABASE_URL="<direct-url-5432>" python manage.py migrate
   DATABASE_URL="<direct-url-5432>" python manage.py createsuperuser
   DATABASE_URL="<direct-url-5432>" python manage.py seed_demo
   ```

3. **Vercel** — в переменные окружения проекта добавить `SECRET_KEY`, `DEBUG=False`,
   `DATABASE_URL` (pooler-строка, порт 6543) и Stripe-ключи. Конфиг сборки
   (`vercel.json` + `build_files.sh`) уже в репозитории: Python-функция обслуживает
   Django, отдельный шаг собирает статику для админки.

Деплой: `vercel --prod` (или через привязку GitHub-репозитория в дашборде Vercel).

## Модели

- `Item` — name, description, price, currency (usd/eur)
- `Order` + `OrderItem` — заказ из нескольких товаров с количеством
- `Discount` — процентная скидка, синхронизируется со Stripe Coupon
- `Tax` — налоговая ставка, синхронизируется со Stripe TaxRate

Скидка и налог привязываются к заказу и попадают в Checkout как `discounts`
и `tax_rates`, поэтому корректно отображаются в форме оплаты Stripe.
