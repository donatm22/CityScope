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

### Hyrja ne API (FR-12)

Nga folderi `backend`, krijo nje llogari me
`.\.venv\Scripts\python.exe -m cityscope.create_user emri-perdoruesit`. Fjalekalimi
kerkohet ne terminal dhe ruhet si hash Argon2id. Emrat e perdoruesve krahasohen
pa dallim mes shkronjave te medha dhe te vogla.

Vendose `CITYSCOPE_AUTH_SECRET` ne mjedisin e serverit para se te niset.
Perdor nje celes te rastesishem prej se paku 32 bajtesh. Mund ta gjenerosh me
`python -c "import secrets; print(secrets.token_urlsafe(32))"`. Mbaje te njejtin
celes ne cdo proces te te njejtit server.

- `POST /api/auth/login` pranon JSON me `username` dhe `password`. Kthen
  `access_token` dhe `token_type`. Tokeni skadon pas 30 minutash.
- `GET /api/auth/me` pranon `Authorization: Bearer <access_token>` dhe kthen
  identifikuesin dhe emrin e perdoruesit.

Per vendosje publike, perdor HTTPS dhe kufizo tentimet e hyrjes ne proxy.

### API e simulimit (M2)

Vendose `CITYSCOPE_SUMO_NETWORK` te skedari `.net.xml` dhe sigurohu qe SUMO eshte i instaluar. Nisja kerkon nje skenar `READY` ne databaze. Skedaret per cdo simulim ruhen ne `backend/runs` ose ne dosjen e caktuar me `CITYSCOPE_RUNS_DIR`. Kur `CITYSCOPE_AUTH_SECRET` eshte i caktuar, perdor token-in Bearer.

- `POST /api/simulation/runs` pranon JSON me `scenario_id` dhe kthen `run_id`.
- `GET /api/simulation/runs/{run_id}` kthen statusin, `simulated_time_s` dhe `duration_s`.
- `POST /api/simulation/runs/{run_id}/cancel` pranon anulimin per simulimet `QUEUED` ose `RUNNING`. Perdore GET per ta konfirmuar statusin `CANCELLED`.
- `GET /api/simulation/runs/{run_id}/playback?from_s=0&to_s=30` kthen pozicionet `x` dhe `y` ne koordinata te rrjetit SUMO per intervalin `[from_s, to_s)` te nje simulimi `COMPLETED`.

### API e analizes (M3)

Kur nje simulim mbaron si `COMPLETED`, analiza niset vet dhe ruan KPI-te. Kur `CITYSCOPE_AUTH_SECRET` eshte i caktuar, perdor token-in Bearer. Rezultatet shihen te [faqja Analiza](http://localhost:5173/analysis).

- `GET /api/analysis/runs` kthen simulimet e analizuara, me te rejat te parat.
- `GET /api/analysis/runs/{run_id}` kthen KPI-te e nje simulimi.
- `POST /api/analysis/comparisons` pranon JSON me `baseline_id` dhe `variant_id` dhe kthen krahasimin.
- `GET /api/analysis/comparisons/{id}/export` e shkarkon krahasimin si CSV.

### Rrjeti SUMO

Backend-i perdor `backend/network/prishtina.net.xml` si parazgjedhje. Rrjeti eshte konvertuar me `netconvert --osm-files prishtina.osm --output.street-names --output-file prishtina.net.xml` nga [eksporti i qendres](https://api.openstreetmap.org/api/0.6/map?bbox=21.160,42.657,21.172,42.669). Te dhenat © [OpenStreetMap contributors, ODbL](https://www.openstreetmap.org/copyright).

### Demo e mbylljes se Agim Ramadanit

Me SUMO ne `PATH`, perdor nje rrjet te qendres se Prishtines me emrat e rrugeve. Nese ke eksportin [OpenStreetMap te zones](https://www.openstreetmap.org/export#map=15/42.663/21.165), mund ta kthesh ne rrjet SUMO. Nga `backend` ekzekuto:

```powershell
netconvert --osm-files prishtina.osm --output.street-names --output-file prishtina.net.xml
python -m cityscope.demo prishtina.net.xml
```

Demoja zgjedh nje segment te Agim Ramadanit qe ka rruge alternative per vetura. Ekzekuton dy simulime prej 900 s me te njejten kerkese dhe me mbyllje 60–540 s vetem ne variant. Shfaq KPI-te dhe ruan `comparison.csv` ne `backend/runs/agim-ramadani-demo`. Trafiku i demos eshte i simuluar.

Per me i hap rezultatet edhe ne frontend, nise backend-in me `CITYSCOPE_DB` te `runs/agim-ramadani-demo/demo.db` dhe `CITYSCOPE_RUNS_DIR` te `runs/agim-ramadani-demo/simulations`. Hape faqen e analizes dhe zgjedhi dy simulimet me ID-te qe shtyp demoja.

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
