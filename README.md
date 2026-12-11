# CareBridge AI
*Your Health Information, Organized and Understood.*

Educational and organizational tool. It does not diagnose, prescribe, or replace medical professionals.

## Run the backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # Windows: copy .env.example .env
alembic upgrade head                                  # creates the database tables
cd .. && python database/seed.py && cd backend        # optional: synthetic demo account
uvicorn app.main:app --reload
```
Demo login: demo@carebridge.ai / DemoPass123

API docs: http://localhost:8000/docs

## Run the tests
```bash
cd backend && python -m pytest -q
```

## PostgreSQL via Docker
```bash
docker compose up --build
```

## Run the frontend (needs Node.js 18+)
```bash
cd frontend
copy .env.example .env.local      # Mac/Linux: cp .env.example .env.local
npm install
npm run dev
```
Open http://localhost:3000 (the backend must be running on port 8000).
