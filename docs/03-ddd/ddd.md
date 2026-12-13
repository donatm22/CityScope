# Kërkesa 3 - Dokumenti i dizajnit të detajuar (DDD)

**CityScope**
Bledar Terbunja (M1), Donat Mustafa (M2), Jon Kovaci (M3)

Secili anëtar dokumenton diagramin e klasave, DeSCRIPTR-in dhe specifikimet e operacioneve për modulin e vet.

- [M1 - Dizajni i skenarëve](m1-skenaret.md) (Bledar Terbunja)
- [M2 - Simulimi dhe riprodhimi](m2-simulimi.md) (Donat Mustafa)
- [M3 - Analiza dhe krahasimi](m3-analiza.md) (Jon Kovaci)

## 1. Niveli i mesëm

Secili modul dokumentohet me diagramin e klasave dhe DeSCRIPTR-in.

## 2. Niveli i ulët

### 2.1 Paketat

![Shtresat dhe paketat e CityScope](../diagrams/05-ddd-paketat.drawio.svg)

[Skedari Draw.io](../diagrams/05-ddd-paketat.drawio)

Faqet web ndahen në `scenarios`, `simulation`, `analysis` dhe `shared`.


### 2.2 Specifikimet e operacioneve

Secili modul dokumenton para-kushtet dhe pas-kushtet e operacioneve për të paktën një klasë.

### 2.3 Modelet e projektimit

| Modeli | Moduli | Klasat | Pse e përdorim |
|---|---|---|---|
| Factory | M1 | RestrictionFactory | Krijon llojin e duhur të kufizimit (DirectionClosure ose SpeedReduction) |
| Observer | M2, M3 | RunEventPublisher, SimulationRunListener, AnalysisTrigger | M2 njofton M3 kur mbaron simulimi, pa e njohur M3 direkt |
| Strategy | M3 | KpiCalculator, AverageSpeedCalculator, AverageTravelTimeCalculator | Çdo KPI llogaritet nga një klasë e veçantë, me të njëjtën ndërfaqe |
| Facade | M1, M2, M3 | ScenarioService, SimulationService, AnalysisService | Secili modul ka një klasë kryesore që e përdorin të tjerët |
| Adapter | M2 | SumoTraciEngine | Përshtat TraCI-n e SUMO-s në ndërfaqen tonë SimulationEngine |

## 3. Hartimi ndërmjet modeleve

### Nga modeli konceptual te klasat

Modeli konceptual i përmban klasat e të tre moduleve në një diagram, prandaj çdo klasë e modelit ka klasën me të njëjtin emër në dizajn. Në DDD u shtohen vetëm detajet: tipet, metodat private dhe paketa ku vendoset klasa.

| Klasat e modelit konceptual | Paketa |
|---|---|
| ScenarioController | presentation.scenarios |
| ScenarioProvider, ScenarioService, Scenario, ScenarioStatus, TrafficFlow, Restriction, DirectionClosure, SpeedReduction, RestrictionFactory, ScenarioValidator | business.scenarios |
| ScenarioRepository | data.scenarios |
| SimulationController | presentation.simulation |
| SimulationResultsProvider, SimulationService, SimulationRun, RunStatus, RunExecutor, SumoInputBuilder, SimulationEngine, SumoTraciEngine, RunEventPublisher, SimulationRunListener | business.simulation |
| RunRepository | data.simulation |
| AnalysisController | presentation.analysis |
| AnalysisTrigger, AnalysisService, KpiCalculator, AverageSpeedCalculator, AverageTravelTimeCalculator, SegmentTimeCollector, KpiReport, AnalysisStatus, ComparisonService, ScenarioComparison, Comparability | business.analysis |
| AnalysisRepository | data.analysis |

Dy koncepte nuk janë klasa më vete në model:

| Koncepti | Ku është në dizajn |
|---|---|
| RoadSegment | Vjen nga rrjeti rrugor (`RoadNetworkService` në business.common). Klasat ruajnë vetëm ID-në e segmentit (`origin_edge_id`, `destination_edge_id`, `segment_id`) |
| VehicleTrip | `TripRecord`, që M2 e jep me `iter_trip_records()` |

## 4. Arsyetimi

- Modulet komunikojnë përmes `ScenarioProvider` dhe `SimulationResultsProvider`.
- Simulimi punon me kopjen e skenarit që është ruajtur kur është nisur.
- M2 i kthen kufizimet në skedarë për SUMO.
- Me Observer, M2 njofton M3 kur përfundon simulimi.
- SQLite mjafton për ruajtjen e të dhënave të projektit.
- Python ka bibliotekat TraCI dhe sumolib për SUMO.


## 5. Fjalori

| Termi | Kuptimi |
|---|---|
| Skenar (Scenario) | Rrjedhat e trafikut, kufizimet dhe kohëzgjatja e simulimit |
| Skenari bazë | Skenari me trafik normal, me të cilin krahasohen të tjerët |
| Variant | Skenar i krijuar nga skenari bazë, me ndryshime (p.sh. mbyllje) |
| Rrjedhë trafiku (TrafficFlow) | Automjete në orë nga një origjinë te një destinacion |
| Kufizim (Restriction) | Mbyllje ose ulje shpejtësie në një segment për një kohë |
| Segment rrugor (RoadSegment) | Pjesë e rrugës me një drejtim ndërmjet dy kryqëzimeve |
| Simulim (SimulationRun) | Një ekzekutim i skenarit në SUMO |
| KPI | Tregues i trafikut, p.sh. shpejtësia mesatare |
| Koha e humbur (time loss) | Sa më shumë zgjati udhëtimi për shkak të trafikut |
| Snapshot | Kopje e skenarit që nuk ndryshon më |
| Fara e rastësisë (seed) | Numër që bën që simulimi të japë të njëjtat rezultate |
| SUMO | Program falas për simulimin e trafikut |
| TraCI | Mënyra si programi ynë komunikon me SUMO gjatë simulimit |
| OSM (OpenStreetMap) | Hartë falas nga e cila marrim rrugët |
| DeSCRIPTR | Dekompozimi, Gjendjet, Bashkëpunimet, Përgjegjësitë, Ndërfaqja, Vetitë, Kalimet, Marrëdhëniet |
