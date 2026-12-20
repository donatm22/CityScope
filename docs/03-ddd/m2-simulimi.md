# DDD - M2 Simulimi dhe riprodhimi

**Anetari:** Donat Mustafa
**Paketat:** `presentation/simulation_controller.py`, `business.simulation`, `data.simulation`
**Modelet e projektimit:** Observer (RunEventPublisher), Adapter (SumoTraciEngine), Facade (SimulationService)

## 1. Diagrami i klasave

![M2 - diagrami i klasave](../diagrams/22-m2-klasat.drawio.svg)

## 2. DeSCRIPTR

**De - Dekompozimi**

| Klasa | Shtresa | Detyra |
|---|---|---|
| SimulationController | presentation | Merr kerkesat nga faqja web (nis, anulo, riprodho) |
| SimulationService | business | Klasa kryesore e modulit, implementon SimulationResultsProvider |
| SimulationRun | business | Nje simulim me statusin dhe progresin |
| RunExecutor | business | Ekzekuton simulimin ne sfond |
| SumoInputBuilder | business | Krijon skedaret per SUMO nga skenari |
| SimulationEngine | business | Nderfaqe per motorin e simulimit |
| SumoTraciEngine | business | Implementimi i SimulationEngine me TraCI |
| RunEventPublisher | business | Njofton degjuesit kur mbaron simulimi |
| SimulationRunListener | business | Nderfaqe per degjuesit (M3 e implementon) |
| RunRepository | data | Ruan simulimet ne baze |

**S - Gjendjet:** `SimulationRun` ka statusin QUEUED, PREPARING, RUNNING, COMPLETED, FAILED ose CANCELLED (si ne SAD).

**C - Bashkepunimet:** shih diagramin e sekuences ne [DeSCRIPTR-in e SAD-it](../02-sad/descriptr-m2-simulimi.md). RunExecutor perdor SumoInputBuilder per skedaret, SumoTraciEngine per simulimin dhe RunEventPublisher per njoftimin ne fund.

**R - Pergjegjesite**

- `SimulationRun` - mban statusin dhe lejon vetem kalimet e sakta (p.sh. nga COMPLETED nuk kthehet ne RUNNING).
- `RunExecutor` - nis SUMO, e ekzekuton hap pas hapi, kontrollon anulimin dhe e mbyll SUMO ne fund edhe kur ka gabim.
- `SumoInputBuilder` - shkruan skedaret e rrugeve, kufizimeve dhe konfigurimit.
- `RunEventPublisher` - mban listen e degjuesve dhe i njofton.

**I - Nderfaqja:** metodat publike jane ne diagramin e klasave; me te rendesishmet pershkruhen ne op-specs me poshte.

**P - Vetite:** simulimi ekzekutohet ne sfond, keshtu faqja web nuk bllokohet. Nese nje degjues ka gabim, simulimi nuk ndikohet.

**T - Kalimet:** SimulationRun kalon nga QUEUED ne PREPARING me prepare() dhe ne RUNNING me start_running(). Gjendjet perfundimtare vendosen me complete(), cancel() ose fail(reason).

**R - Marredheniet:** SimulationService implementon SimulationResultsProvider dhe perdor ScenarioProvider te M1. SumoTraciEngine implementon SimulationEngine. AnalysisTrigger i M3 implementon SimulationRunListener.

## 3. Op-specs

### SimulationService.start_run(scenario_id)

| | |
|---|---|
| Klasa | SimulationService |
| Pershkrimi | Nis nje simulim te ri per skenarin |
| Para-kushti | Skenari eshte READY (`get_snapshot` i M1 ka sukses) |
| Pas-kushti | Krijohet SimulationRun i ri ne QUEUED me kopjen e skenarit, ruhet dhe i dergohet RunExecutor-it |

### SimulationService.cancel_run(run_id) -> RunInfo

| | |
|---|---|
| Klasa | SimulationService |
| Pershkrimi | Ndal nje simulim qe po pret ose po ekzekutohet |
| Para-kushti | Simulimi ekziston dhe eshte QUEUED ose RUNNING |
| Pas-kushti | Kthehet RunInfo me gjendjen aktuale. Per QUEUED, anulimi ruhet menjehere. Per RUNNING, RunExecutor merr sinjalin e ndaljes dhe regjistron CANCELLED pasi ndalet simulimi. Klienti kontrollon statusin me get_run_info. |

### SimulationService.iter_trip_records(run_id) -> Iterator[TripRecord]

| Elementi | Specifikimi |
|---|---|
| Para-kushti | Ekzekutimi ekziston dhe eshte COMPLETED. |
| Pas-kushti | Kthehet nje TripRecord per cdo automjet, perfshire udhetimet e paperfunduara. |

M2 bashkon `tripinfo.xml` me `routes.xml` sipas `vehicle_id`. SUMO shkruan
listen e segmenteve `edges` dhe kohet `exitTimes` me opsionin
`--vehroute-output.exit-times`. Per cdo kalim, `segment_times` permban
`(segment_id: str, seconds: float)`. Koha llogaritet nga nisja ose dalja
prej segmentit paraprak. Nje segment i perseritur jep nje matje per cdo kalim.
Per udhetimet e paperfunduara, dalja e pare `-1` matet deri ne fund te
simulimit. Segmentet pas saj nuk japin matje. M3 merr mesataren per kalim
dhe krahason vetem segmentet e matura ne te dy simulimet.

### SumoInputBuilder.build()

| | |
|---|---|
| Klasa | SumoInputBuilder |
| Pershkrimi | Krijon skedaret qe i duhen SUMO-s |
| Para-kushti | Jane dhene rrjedhat (`with_demand`) dhe kufizimet (`with_restrictions`) |
| Pas-kushti | Ne dosjen e simulimit ekzistojne skedari i rrugeve, i kufizimeve dhe i konfigurimit |

### RunEventPublisher.publish_finished(run)

| | |
|---|---|
| Klasa | RunEventPublisher |
| Pershkrimi | Njofton te gjithe degjuesit qe simulimi mbaroi |
| Para-kushti | Simulimi eshte COMPLETED, FAILED ose CANCELLED |
| Pas-kushti | Cdo degjues i regjistruar e ka marre thirrjen `on_run_finished(run)` nje here |
