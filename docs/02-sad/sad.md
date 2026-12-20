# Kerkesa 2 - Dokumenti i arkitektures (SAD)

**Projekti:** CityScope
**Grupi:** Bledar Terbunja (M1), Donat Mustafa (M2), Jon Kovaci (M3)

## 0. Modulet

Sistemi i ka tre module, nje per secilin anetar te grupit:

| Moduli | Anetari | Cka ben |
|---|---|---|
| M1 - Dizajni i skenareve (`scenarios`) | Bledar Terbunja | Krijimi i skenareve: rrjedhat e trafikut, mbylljet edhe uljet e shpejtesise, validimi |
| M2 - Simulimi dhe riprodhimi (`simulation`) | Donat Mustafa | Ekzekutimi i skenarit ne SUMO edhe shfaqja e levizjes se automjeteve ne harten 3D |
| M3 - Analiza dhe krahasimi (`analysis`) | Jon Kovaci | Llogaritja e treguesve (shpejtesia, koha e udhetimit) edhe krahasimi i skenareve |

Rrjeti rrugor, autentifikimi dhe lidhja me bazen perdoren nga aplikacioni si sherbime te perbashketa. Rrjeti gjendet ne `business.common`, autentifikimi ne paketat `auth`, ndersa lidhjen me SQLite e hap `data.database`.

## 1. Permbledhja e produktit

### Vizioni

CityScope esht nje aplikacion web qe e simulon trafikun ne qender te Prishtines. Perdoruesi mundet me pa ne harte 3D cka ndodh me trafikun nese mbyllet nje rruge ose ulet shpejtesia, para se kjo me ndodh ne realitet. Rrjetin rrugor e marrim prej OpenStreetMap dhe simulimin e bon SUMO.

Shembulli jone kryesor: e krahasojme trafikun normal me rastin kur nje drejtim i Rruges Agim Ramadani mbyllet prej sekondes 60 deri te sekonda 540 e simulimit.

### Palet e interesuara

- **Planifikuesit e trafikut ne komune** - duan me dite ndikimin e mbylljeve para se me i miratu.
- **Studentet dhe studiuesit** e inxhinierise se trafikut - e perdorin mjetin per studime.
- **Qytetaret dhe shoferet** - perfitojne prej vendimeve ma te mira.
- **Ekipi jone** - duhet me e perfundu projektin brenda semestrit.
- **Mesimdhenesja** - e vlereson dokumentimin edhe kodin.

### Tregu i synuar

CityScope u drejtohet komunave te Kosoves qe kane buxhet te kufizuar per licenca komerciale dhe universiteteve qe studiojne trafikun urban.

### Kerkesat funksionale

| ID | Kerkesa | Moduli |
|---|---|---|
| FR-01 | Shfaqja e hartes 3D me rruget edhe ndertesat | common |
| FR-02 | Zgjedhja e nje segmenti rrugor ne harte | M1 |
| FR-03 | Krijimi, editimi dhe arkivimi i skenareve | M1 |
| FR-04 | Shtimi i rrjedhave te trafikut | M1 |
| FR-05 | Shtimi i mbylljeve dhe uljeve te shpejtesise | M1 |
| FR-06 | Validimi i skenarit | M1 |
| FR-07 | Ekzekutimi i skenarit ne SUMO me progres dhe anulim | M2 |
| FR-08 | Riprodhimi i levizjes se automjeteve ne harte | M2 |
| FR-09 | Llogaritja automatike e treguesve (KPI) | M3 |
| FR-10 | Krahasimi i dy simulimeve | M3 |
| FR-11 | Eksporti i krahasimit ne CSV | M3 |
| FR-12 | Hyrja me perdorues dhe fjalekalim | common |

### Kerkesat jofunksionale

- **Performanca:** synimi eshte qe 900 sekonda simulim te perfundojne brenda 120 sekondave.
- **Besueshmeria:** nese SUMO deshton, vetem ai simulim shenohet si i deshtuar, aplikacioni vazhdon me punu.
- **Saktesia:** me te njejtin rrjet, hyrje dhe fare te rastesise priten te njejtat rezultate.
- **Modifikueshmeria:** lloje te reja kufizimesh ose treguesish shtohen lehte.
- **Perdorshmeria:** nje perdorues i ri e krijon nje skenar me mbyllje brenda 3 minutave.

### Teknologjite

Python me FastAPI (backend), SUMO me TraCI (simulimi), SQLite (baza e te dhenave), React (JavaScript) me MapLibre edhe deck.gl (harta 3D).

## 2. Stili arkitekturor

CityScope ka tri shtresa. Ne shfletues, analisti nderton skenarin, ndjek simulimin dhe krahason rezultatet. Kontrolluesit FastAPI i percjellin kerkesat te sherbimet e modulit perkates. Sherbimet perdorin depot per SQLite. M2 menaxhon edhe skedaret e SUMO-s ne dosjen e secilit simulim.

### 2.1 Pergjegjesite e shtresave

| Shtresa | Pergjegjesia ne CityScope |
|---|---|
| Prezantimi | Komponentet React ne `frontend/src` shfaqin harten, skenarin dhe rezultatet. Kontrolluesit ne `cityscope.presentation` pranojne kerkesat HTTP dhe kthejne pergjigjet. |
| Logjika e aplikacionit | Paketat ne `cityscope.business` validojne skenarin, drejtojne simulimin dhe llogaritin treguesit. Ketu percaktohen kontratat mes moduleve. |
| Ruajtja | Depot ne `cityscope.data` lexojne dhe shkruajne skenaret, gjendjen e simulimeve, raportet dhe krahasimet ne SQLite. |

## 3. Modelet arkitekturore

### 3.1 Struktura e moduleve dhe nderfaqet

Secila kuti tregon nje modul nga hyrja e perdoruesit deri te te dhenat qe ruan. Shigjetat lidhin modulin qe ben thirrjen me modulin qe i pergjigjet.

![Perberja e skenareve, simulimit dhe analizes me kater thirrjet ndermjet tyre](../diagrams/02-sad-paketat.drawio.svg)

**M1 · Nga harta te skenari i gatshem.** Analisti zgjedh nje segment ne harte dhe cakton rrjedhat e trafikut ose kufizimet. `ScenarioService` perdor `RestrictionFactory` per te krijuar kufizimet dhe `ScenarioValidator` per te kontrolluar skenarin kundrejt rrjetit rrugor. `ScenarioRepository` ruan ndryshimet. Kur skenari eshte `READY`, M2 mund te marre nje kopje te pandryshueshme te tij.

**M2 · Nga skenari te udhetimet.** `SimulationService` kerkon kopjen nga M1 dhe ia dorezon `RunExecutor`. Ne sfond, `SumoInputBuilder` pergatit hyrjet dhe `SumoTraciEngine` drejton SUMO-n permes TraCI. Ekzekutuesi ruan progresin dhe gjendjen perfundimtare ne `RunRepository`. Per riprodhimin ne harte, M2 lexon pozicionet e automjeteve per intervalin qe kerkon perdoruesi.

**M3 · Nga udhetimet te krahasimi.** Me njoftimin e perfundimit, `AnalysisTrigger` kontrollon statusin. Per nje simulim `COMPLETED`, `AnalysisService` lexon udhetimet nga M2, llogarit shpejtesine mesatare dhe kohen mesatare te udhetimit dhe ruan raportin. Kur analisti zgjedh bazen dhe variantin, `ComparisonService` kontrollon rrjetin dhe kohezgjatjen nga te dhenat e M2, merr emrat nga M1 dhe ruan diferencat mes raporteve.

| Kush therret | Kontrata dhe operacioni | efare kalon kufirin e modulit |
|---|---|---|
| M2 → M1 | `ScenarioProvider.get_snapshot(scenario_id)` | M1 kthen `ScenarioSnapshot` vetem per nje skenar te gatshem. Ndryshimet e mevonshme ne skenar nuk e prekin kete simulim. |
| M2 → M3 | `SimulationRunListener.on_run_finished(run)` | `RunEventPublisher` dergon `RunInfo` pasi ruhet gjendja perfundimtare. Per `FAILED` ose `CANCELLED`, M3 nuk nis analizen. |
| M3 → M2 | `SimulationResultsProvider.get_run_info(run_id)` dhe `iter_trip_records(run_id)` | M2 jep te dhenat e ekzekutimit dhe udhetimet. M3 perdor keto rezultate pa hapur skedaret e SUMO-s. |
| M3 → M1 | `ScenarioProvider.get_summary(scenario_id)` | M1 kthen emrin dhe statusin. M3 perdor emrat per te identifikuar bazen dhe variantin ne krahasim. |

### 3.2 Modeli dinamik - diagrami i sekuences

Analisti e ekzekuton skenarin me mbyllje. M2 e merr skenarin prej M1, e ekzekuton ne SUMO edhe kur mbaron e njofton M3. M3 i llogarit treguesit. Mandej Analisti e kerkon krahasimin me skenarin baze.

![Diagrami i sekuences](../diagrams/03-sad-sekuenca.drawio.svg)

### 3.3 Komponentet ne ekzekutim

![Komponentet ne ekzekutim](../diagrams/05-sad-komponentet.drawio.svg)

Perdoruesi punon me Faqen web, e cila i dergon kerkesat te API REST. API ia kalon kerkesen modulit qe duhet. Skenaret (M1) e lexojne Rrjetin rrugor per me kontrollu segmentet edhe i ruajne skenaret ne Baze. Simulimi (M2) e merr skenarin prej M1, i shkruan Skedaret e simulimit edhe e kontrollon procesin SUMO permes TraCI. SUMO e lexon Rrjetin rrugor edhe i shkruan rezultatet ne Skedaret e simulimit. Kur mbaron, M2 e njofton Analizen (M3), e cila i lexon rezultatet edhe i ruan raportet ne Baze.

## 4. DeSCRIPTR

Per secilin modul perdorim DeSCRIPTR si ne ligjeraten 4: **De** Dekompozimi, **S** Gjendjet dhe kalimet, **C** Bashkepunimet, **R** Pergjegjesite, **I** Nderfaqet, **P** Vetite, **R** Marredheniet.

**De - Dekompozimi:** sistemi ndahet ne tre module (shih pjesen 0) dhe sherbimet e perbashketa te pershkruara ne pjesen 0.

| Moduli | Pergjegjesite |
|---|---|
| M1 Skenaret | Mban skenaret, rrjedhat edhe kufizimet. I validon skenaret edhe ua jep kopjen e skenarit moduleve tjera. |
| M2 Simulimi | E kthen skenarin ne skedare SUMO, e ekzekuton simulimin ne sfond, i ruan rezultatet edhe i njofton degjuesit kur mbaron. |
| M3 Analiza | I llogarit KPI-te pas cdo simulimi, i krahason dy simulime edhe e eksporton krahasimin. |
| Sherbimet e perbashketa | Rrjeti rrugor prej OSM, hyrja e perdoruesit, lidhja me bazen, konfigurimi. |

Secili modul pershkruhet ne skedarin e vet:

- [M1 - Dizajni i skenareve](descriptr-m1-skenaret.md) (Bledar Terbunja)
- [M2 - Simulimi dhe riprodhimi](descriptr-m2-simulimi.md) (Donat Mustafa)
- [M3 - Analiza dhe krahasimi](descriptr-m3-analiza.md) (Jon Kovaci)

## 5. Atributet e cilesise - pema e dobise

Skenaret jane te grupum sipas atributit te cilesise (profilit), si te AquaLush. Vleresimi esht (Rendesia, Veshtiresia), ku H = e larte, M = e mesme, L = e ulet.

![Pema e dobise](../diagrams/04-pema-e-dobise.drawio.svg)

| ID | Anetari | Atributi | Skenari | Vleresimi |
|---|---|---|---|---|
| QS-A1 | Bledar | Perdorshmeria | Nje perdorues i ri e krijon variantin me mbyllje brenda 3 minutash | (H, M) |
| QS-A2 | Bledar | Modifikueshmeria | Shtimi i nje lloji te ri kufizimi (p.sh. mbyllje korsie) brenda 1 dite pune | (M, M) |
| QS-A3 | Bledar | Saktesia | Nje skenar i pavlefshem nuk mundet kurre me u ekzekutu | (H, M) |
| QS-B1 | Donat | Performanca | Simulimi 900 s perfundon brenda 120 s | (H, M) |
| QS-B2 | Donat | Performanca | Riprodhimi ne harte punon me se paku 30 fps | (H, H) |
| QS-B3 | Donat | Besueshmeria | Nese SUMO rrezohet, simulimi shenohet FAILED brenda 5 s edhe te tjeret vazhdojne | (H, M) |
| QS-C1 | Jon | Saktesia | I njejti skenar i ekzekutum dy here jep te njejtat KPI | (H, M) |
| QS-C2 | Jon | Performanca | KPI-te jane gati brenda 10 s mbas simulimit | (M, L) |
| QS-C3 | Jon | Modifikueshmeria | Nje KPI i ri shtohet me nje klase te re | (M, L) |

### 5.1 Pershkrimi i skenareve

**Profili i performances**

*Simulo 900 s brenda 120 s (QS-B1)* - Analisti e nis skenarin "Mbyllja e Agim Ramadanit" qe zgjat 900 s. Kerkesa pranohet menjehere, simulimi punon ne sfond edhe progresi shihet ne faqe. Simulimi perfundon brenda 120 sekondash.

*Riprodhimi me 30 fps (QS-B2)* - Perdoruesi e hap riprodhimin e nje simulimi te perfunduar. Automjetet levizin ne harten 3D pa u ndal, me se paku 30 korniza ne sekonde.

*KPI gati brenda 10 s (QS-C2)* - Nje simulim perfundon. Brenda 10 sekondash raporti KPI esht gati edhe perdoruesi e sheh kur e hap faqen e rezultateve.

**Profili i besueshmerise**

*SUMO rrezohet (QS-B3)* - Gjate nje simulimi procesi SUMO rrezohet. Brenda 5 sekondash ai simulim shenohet FAILED. Simulimet tjera edhe pjesa tjeter e aplikacionit vazhdojne me punu.

**Profili i saktesise**

*Skenar i pavlefshem nuk ekzekutohet (QS-A3)* - Perdoruesi e nis nje skenar qe hala esht DRAFT ose ka gabime. Simulimi nuk fillon, sepse M1 e jep kopjen e skenarit vetem kur esht READY.

*Te njejtat KPI per te njejtin skenar (QS-C1)* - I njejti skenar ekzekutohet dy here me te njejten fare. Te dy raportet KPI kane vlera te njejta.

**Profili i modifikueshmerise**

*Shto lloj te ri kufizimi (QS-A2)* - Na duhet nje kufizim i ri, p.sh. mbyllja e nje korsie. Nje student e shton brenda 1 dite pune me nje klase te re edhe nje rresht ne `RestrictionFactory`.

*Shto KPI te ri (QS-C3)* - Na duhet nje tregues i ri, p.sh. gjatesia e radhes. Shtohet nje klase e re qe implementon `KpiCalculator`, pa ndryshu klasat qe jane.

**Profili i perdorshmerise**

*Krijo variantin brenda 3 min (QS-A1)* - Nje perdorues i ri, pa trajnim, e krijon variantin "Mbyllja e Agim Ramadanit" prej skenarit baze brenda 3 minutave.

### 5.2 Skenari i detajum: QS-B1

| | |
|---|---|
| Burimi | Analisti |
| Stimuli | Kerkon ekzekutimin e skenarit "Mbyllja e Agim Ramadanit" (900 s) |
| Artefakti | Moduli M2 |
| Mjedisi | Punim normal, laptop me 8 GB RAM |
| Pergjigja | Kerkesa pranohet menjehere, simulimi ekzekutohet ne sfond edhe progresi shfaqet ne faqe |
| Masa | Simulimi perfundon brenda 120 sekondash |

Per me e arrit kete, simulimi ekzekutohet ne sfond edhe progresi perditesohet cdo 10 sekonda simulimi, jo ne cdo hap.

Nga dosja `backend`, ekzekuto `python -m cityscope.benchmark` me SUMO ne PATH.
Matja nis para kerkeses HTTP dhe mbaron kur lexohet raporti KPI. Ajo perfshin
pergatitjen, simulimin dhe analizen. Rrjeti eshte `prishtina.net.xml`, me
360 automjete/ore, fare 42 dhe mbylljen nga sekonda 60 deri ne 540.
Rezultati JSON jep kohen reale dhe programi del me kod 1 kur kalohet pragu.
Nje ekzekutim ne Windows me Intel Core i5-1334U, 16 GB RAM dhe SUMO 1.29.0
zgjati **8.096 s**. Matja ne laptopin e synuar me 8 GB RAM mbetet e hapur.

## 6. Hartimi ndermjet modeleve

### 6.1 Perdorimi ndermjet moduleve

Tabela tregon cka perdor cdo modul (rreshti) prej moduleve tjera (kolona).

| | M1 Skenaret | M2 Simulimi | M3 Analiza | Burime te perbashketa |
|---|---|---|---|---|
| **M1 Skenaret** | | | | RoadNetworkService |
| **M2 Simulimi** | ScenarioProvider | | | Skedari i rrjetit SUMO nga konfigurimi |
| **M3 Analiza** | ScenarioProvider | SimulationResultsProvider, SimulationRunListener | | |

Ne nisje, `create_app` lidh sherbimet dhe regjistron `AnalysisTrigger` te M3 te publikuesi i M2. Gjate ekzekutimit M2 therret degjuesin permes kontrates se vet `SimulationRunListener`. Keshtu njoftimi shkon nga M2 te M3 pa krijuar varesi te M2 nga implementimi i analizes.

### 6.2 Konceptet dhe modulet

| Koncepti (modeli konceptual) | Moduli | Komponenti |
|---|---|---|
| RoadSegment | common | RoadNetworkService |
| Scenario, TrafficFlow, Restriction | M1 | ScenarioService, Scenario |
| SimulationRun, VehicleTrip | M2 | SimulationService, SimulationRun |
| KpiReport, ScenarioComparison | M3 | AnalysisService, ComparisonService |

Konceptet e modelit konceptual ndahen ne tre grupe edhe secili grup bohet nje modul: konceptet e krijimit te skenarit shkojne te M1, konceptet e ekzekutimit te M2 edhe konceptet e rezultateve te M3. Lidhjet ndermjet koncepteve te moduleve te ndryshme bohen nderfaqe, p.sh. lidhja Scenario - SimulationRun bohet nderfaqja `ScenarioProvider`.

### 6.3 Komponentet ne ekzekutim dhe modulet

| Komponenti ne ekzekutim | Modulet edhe ruajtjet |
|---|---|
| Faqja web | Faqet React ne `frontend/src` (landing, dashboard, scenarios, simulation, analysis, map, auth, shared) |
| API REST | `presentation`: ScenarioController, SimulationController, AnalysisController, AuthController |
| Skenaret (M1) | `business.scenarios` edhe `data.scenarios` |
| Simulimi (M2) | `business.simulation` edhe `data.simulation` |
| Analiza (M3) | `business.analysis` edhe `data.analysis` |
| SUMO | Programi SUMO, i nisur prej `SumoTraciEngine` |
| Baza e te dhenave | Skedari SQLite, perdoret vetem permes shtreses `data` |
| Rrjeti rrugor | Skedari `.net.xml` i krijum prej OSM, lexohet prej `RoadNetworkService` (common) |
| Skedaret e simulimit | Dosja e cdo simulimi: skedaret hyres prej `SumoInputBuilder` edhe rezultatet e SUMO-s |

## 7. Arsyetimi

Kur perdoruesi nis nje simulim, kontrolluesi pranon ID-ne e skenarit. SimulationService merr kopjen e validuar, RunRepository ruan gjendjen ne SQLite dhe RunExecutor vazhdon punen ne sfond. Perdoruesi mund te kontrolloje progresin dhe te kerkoje anulimin pa pritur perfundimin e procesit SUMO.

Ndarja ne tri shtresa lejon ndryshimin e formatit HTTP ne presentation, te rregullave te anulimit ne business dhe te pyetjeve SQL ne data.

### Arkitektura heksagonale

RunExecutor varet nga nderfaqja SimulationEngine. Pershtatesi SumoTraciEngine e lidh me SUMO, ndersa testet mund te perdorin nje motor te kontrolluar. Per ruajtjen perdorim vetem SQLite. Sherbimet varen nga metodat konkrete te klasave te ruajtjes. Nese shtohet nje zbatim i dyte, nje porte e perbashket do te lejonte testimin e te dy zbatimeve me te njejtat kushte.

### Mikrosherbimet dhe komunikimi

Ngarkesa aktuale kufizohet ne dy simulime njekohesisht. Ndarja e M2 ne sherbim te vecante do te lejonte rritjen e kapacitetit ne servere te tjere, por do te kerkonte trajtimin e deshtimeve te rrjetit dhe te njoftimeve te perseritura. Sot RunEventPublisher njofton AnalysisTrigger brenda aplikacionit. Njoftimi ne memorie mund te humbase nese procesi ndalet.

Filtrat e njepasnjeshem i pershtaten perpunimit te udhetimeve. Per redaktimin dhe anulimin duhen edhe operacione mbi gjendjen e ruajtur. M3 merr rezultatet nga SimulationResultsProvider dhe emrat nga ScenarioProvider, pa lexuar tabelat e moduleve te tjera. Observer shmang varesine e kundert nga M2 te M3.
