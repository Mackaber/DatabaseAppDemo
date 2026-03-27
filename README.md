# Database App Demo

Small demo app showing SQLAlchemy (ORM), Alembic (migrations), and Streamlit (UI) managed via Poetry.

## Prerequisites

- Python (see `pyproject.toml` for the required version)
- Poetry installed (`poetry --version`)

## Install

```bash
poetry install
```

## Database

By default, Alembic is configured to use SQLite at `./database.db` (see `alembic.ini`).

## Running migrations

1) Create/update the database schema to the latest revision:

```bash
poetry run alembic upgrade head
```

2) See current revision:

```bash
poetry run alembic current
```

3) Downgrade (example: one step):

```bash
poetry run alembic downgrade -1
```

### Create a new migration

If you changed ORM models, generate a revision (autogenerate uses `Base.metadata` from `lib.models` via `alembic/env.py`):

```bash
poetry run alembic revision --autogenerate -m "add something"
```

Then apply it:

```bash
poetry run alembic upgrade head
```

## Add new models (SQLAlchemy)

Models live in `lib/models.py` and are tracked by Alembic because `alembic/env.py` imports `Base` from there.

Typical workflow:

1) Add a new SQLAlchemy model class in `lib/models.py` (ensure it inherits from `Base`).
2) Make sure it is imported/declared so it’s registered on `Base.metadata`.
3) Run `poetry run alembic revision --autogenerate -m "add <model>"`.
4) Run `poetry run alembic upgrade head`.

If Alembic autogenerate produces an empty migration, it usually means the model wasn’t registered on `Base.metadata` (e.g., not imported/defined).

## Make custom queries

This project already has query helpers in `lib/readers.py` and UI paths in `lib/live.py` / `lib/cached.py`.

### Example: ad-hoc query with a Session

```python
from lib.database import SessionLocal
from lib.models import Customer
from sqlalchemy import select

session = SessionLocal()
try:
	rows = session.scalars(select(Customer).where(Customer.email.like("%@example.com"))).all()
	print(rows)
finally:
	session.close()
```

### Example: join / aggregation

```python
from sqlalchemy import select, func
from lib.database import SessionLocal
from lib.models import Order, Customer

session = SessionLocal()
try:
	stmt = (
		select(Customer.name, func.count(Order.id).label("order_count"))
		.join(Order, Order.customer_id == Customer.id)
		.group_by(Customer.id)
		.order_by(func.count(Order.id).desc())
	)
	for name, order_count in session.execute(stmt):
		print(name, order_count)
finally:
	session.close()
```

## Run the application (Streamlit)

Run the UI (the Streamlit entrypoint is `app.py`):

```bash
poetry run streamlit run app.py
```

If the app expects tables/data, run migrations first:

```bash
poetry run alembic upgrade head
```

## Consult the database from a Python console

You can use Poetry to open a REPL inside the project environment:

```bash
poetry run python
```

Then:

```python
from sqlalchemy import select
from lib.database import SessionLocal
from lib.models import Customer, Product, Order

session = SessionLocal()

# quick sanity check
session.execute(select(Customer).limit(5)).all()

session.close()
```

Tip: for raw SQL against SQLite (still via SQLAlchemy):

```python
from sqlalchemy import text
from lib.database import engine

with engine.connect() as conn:
	print(conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")).all())
```