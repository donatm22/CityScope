# CityScope

## Pergjegjesite e ekipit

| Anetari | Moduli | Paketat dhe skedaret ne backend/cityscope | Klasat kryesore |
| --- | --- | --- | --- |
| Bledar Terbunja | M1 - Dizajni i skenareve | `presentation/scenarios`, `business/scenarios`, `data/scenarios` | `ScenarioService`, `ScenarioValidator`, `ScenarioRepository` |
| Donat Mustafa | M2 - Simulimi dhe riprodhimi | `presentation/simulation_controller.py`, `business/simulation`, `data/simulation` | `SimulationService`, `RunExecutor`, `SumoTraciEngine`, `RunRepository` |
| Jon Kovaci | M3 - Analiza dhe krahasimi | `presentation/analysis`, `business/analysis`, `data/analysis` | `AnalysisService`, `ComparisonService`, `AnalysisTrigger`, `AnalysisRepository` |

[Dokumentimi i projektit (PDF)](docs/CityScope.pdf) · [Diagrami ERD i SQLite](docs/03-ddd/erd.md)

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

Kur nje simulim mbaron si `COMPLETED`, analiza niset vet dhe ruan KPI-te. Kur `CITYSCOPE_AUTH_SECRET` eshte i caktuar, perdor token-in Bearer. Rezultatet shihen te paneli Rezultatet ne [harte](http://localhost:5173/app).

- `GET /api/analysis/runs` kthen simulimet e analizuara, me te rejat te parat.
- `GET /api/analysis/runs/{run_id}` kthen KPI-te e nje simulimi.
- `POST /api/analysis/comparisons` pranon JSON me `baseline_id` dhe `variant_id` dhe kthen krahasimin.
- `GET /api/analysis/comparisons/{id}/export` e shkarkon krahasimin si CSV.

### API e rrugeve dhe e skenareve

- `GET /api/road-network/segments` kthen rruget si GeoJSON, me emrin, gjatesine dhe drejtimin tjeter.
- `GET /api/road-network/traffic` kthen trafikun e vleresuar per mengjes, mesdite dhe pasdite. Shiko [Trafiku i Prishtines](#trafiku-i-prishtines).
- `GET /api/road-network/route?origin_id=...&destination_id=...` kthen rrugen me te shpejte, ose 404 nese nuk ka.
- `PUT /api/scenarios/{id}/design` e ruan krejt skenarin me nje kerkese: emrin, kohezgjatjen, trafikun dhe kufizimet.

### Rrjeti SUMO

Backend-i perdor `backend/network/prishtina.net.xml` si parazgjedhje. Rrjeti i mbulon rruget per vetura prej Rrethit te Madh dhe Bulevardit Bill Klinton deri te qendra (21.134–21.174, 42.645–42.670). Te dhenat © [OpenStreetMap contributors, ODbL](https://www.openstreetmap.org/copyright).

Per me e ndertuar prape, ekzekuto kete kerkese ne [Overpass Turbo](https://overpass-turbo.eu) dhe ruaje rezultatin si `prishtina.osm`:

```
[out:xml][timeout:120][bbox:42.6450,21.1340,42.6700,21.1740];
way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|busway)(_link)?$"]->.roads;
(.roads; .roads >; rel(bw.roads)["type"="restriction"];);
out body;
```

Pastaj, me SUMO ne `PATH`, nga `backend` ekzekuto:

```powershell
python -m cityscope.build_network prishtina.osm network/prishtina.net.xml
python -m cityscope.traffic_estimate network/prishtina.net.xml
```

Komanda e pare e nderton rrjetin dhe i rregullon semaforet:

- Nje udhekryq i madh ka nje semafor, jo nga nje per secilen pjese te vogel qe e ka OpenStreetMap.
- Koha e gjelber zgjatet kur vijne me shume vetura (6–50 s), dhe kthimi majtas e ka te gjelbren e vet.
- Shiriti i majte para semaforit eshte vetem per kthim majtas kur ka shirita tjere per drejt.
- Rruget e lagjeve e kane kufirin 30 km/h, qe veturat te mos i perdorin si rruge te shkurter.

Kohet e verteta te semaforeve ne Prishtine nuk jane publike, prandaj keto jane te vleresuara.

Offset-i i rrjetit mbetet i njejte, qe simulimet e vjetra te shfaqen ne vendin e duhur. Skenaret e vjeter perditesohen me nje klik ne harte.

### Trafiku i Prishtines

Komanda e dyte e ruan trafikun ne `backend/network/prishtina.traffic.json`. Numrat vijne nga keto burime:

| Cka | Vlera | Burimi |
| --- | --- | --- |
| Numerimet ne 13 vende, pranvere 2017, ora 06–18 | p.sh. Bill Klinton 48 000, Fehmi Lladrovci 33 000 vetura | [Plani i mobilitetit te Prishtines (2019)](https://www.mobiliseyourcity.net/sites/default/files/2020-11/sump_pristina_final_report_en_a.pdf), faqe 26 |
| Rritja prej 2017 | 1,75 here | Veturat e regjistruara: 273 862 ne 2017, 411 372 ne 2024 ([ASK](https://askapi.rks-gov.net/Custom/17b7960b-560f-4f8d-b5e1-ae287843a917.pdf), tabela 3), te vazhduara deri ne 2026 |

Vetem dy numerime jane te shkruara ne raport. Te tjerat jane mesi i nje intervali ne harten e tij.

Keto i kemi supozuar, sepse nuk ka te dhena publike:

| Koha | Trafiku krahasuar me oren mesatare | Drejt qytetit |
| --- | --- | --- |
| Mengjesi (8–9) | 125% | 65% |
| Mesdita | 60% | 50% |
| Pasditja (16–17) | 125% | 35% |

Programi i zgjedh 300 udhetime qe bashk i afrohen numerimeve. Rruget e udhetimeve i llogarit SUMO.

Sa i sakte eshte: me trafikun e vitit 2017, ne rruget e numeruara kalojne rreth tre te katertat e veturave te matura. Ne piqet e sotme kalon rreth gjysma e atyre qe duan te kalojne. Te tjerat presin ne kolone ose jashte hartes. Prandaj rezultatet perdori per krahasim mes dy skenareve, jo si numra te sakte.

### Demo e mbylljes se Agim Ramadanit

Me SUMO ne `PATH`, nga `backend` ekzekuto:

```powershell
python -m cityscope.demo network/prishtina.net.xml
```

Demoja zgjedh nje segment te Agim Ramadanit qe ka rruge alternative per vetura. Ekzekuton dy simulime prej 900 s me te njejten kerkese dhe me mbyllje 60–540 s vetem ne variant. Shfaq KPI-te dhe ruan `comparison.csv` ne `backend/runs/agim-ramadani-demo`. Trafiku i demos eshte i simuluar.

Per me i hap rezultatet edhe ne frontend, nise backend-in me `CITYSCOPE_DB` te `runs/agim-ramadani-demo/demo.db` dhe `CITYSCOPE_RUNS_DIR` te `runs/agim-ramadani-demo/simulations`. Hape [harten](http://localhost:5173/app), shko te Rezultatet > Simulimet e meparshme dhe zgjedhi dy simulimet e demos.

## Frontend

Duhet Node 22.22 ose me i ri. Nise backend-in, pastaj nga folderi kryesor i projektit ekzekuto ne nje terminal tjeter

```powershell
cd frontend
npm install
npm run dev
```

Hape [faqen](http://localhost:5173). Kerkesat me `/api` shkojne te backend-i ne portin 8000.

Per simulim duhet SUMO. Nese nuk e ke te instaluar, mund ta shtosh ne mjedisin e backend-it me

```powershell
.\backend\.venv\Scripts\python.exe -m pip install eclipse-sumo==1.28.0
```

Per me ekzekutu testet dhe lint nga folderi `frontend`, perdor

```powershell
npm test
npm run lint
```
