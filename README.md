# CityScope

## Backend

Per instalim perdor Python 3.12 ose me te ri. Nga folderi kryesor i projektit ekzekuto ne PowerShell

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn cityscope.main:app --reload
```

Hape [kontrollin e API-se](http://127.0.0.1:8000/health). Kur API-ja punon, pergjigjja eshte `{"status":"ok"}`.
Dokumentacioni i API-se gjendet te [Swagger UI](http://127.0.0.1:8000/docs).

Per me ekzekutu testet nga folderi `backend`, perdor

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Te dhenat ruhen ne `backend/cityscope.db`. Per nje skedar tjeter, vendose rrugen ne variablen `CITYSCOPE_DB`.

## Frontend

Duhet Node 22.22 ose me i ri. Nise backend-in, pastaj nga folderi kryesor i projektit ekzekuto ne nje terminal tjeter

```powershell
cd frontend
npm install
npm run dev
```

Hape [faqen](http://localhost:5173). Kerkesat me `/api` shkojne te backend-i ne portin 8000.

Per me ekzekutu testet dhe lint nga folderi `frontend`, perdor

```powershell
npm test
npm run lint
```
