# Kërkesa 3 - Dokumenti i dizajnit të detajuar (DDD)

**CityScope**
Bledar Terbunja (M1), Donat Mustafa (M2), Jon Kovaci (M3)

Secili anëtar dokumenton diagramin e klasave, DeSCRIPTR-in dhe specifikimet e operacioneve për modulin e vet.

- M1 - Dizajni i skenarëve (Bledar Terbunja)
- M2 - Simulimi dhe riprodhimi (Donat Mustafa)
- M3 - Analiza dhe krahasimi (Jon Kovaci)

## 1. Niveli i mesëm

Secili modul dokumentohet me diagramin e klasave dhe DeSCRIPTR-in.

## 2. Niveli i ulët

### 2.1 Paketat

![Shtresat dhe paketat e CityScope](../diagrams/05-ddd-paketat.png)

Ne backend, M1 dhe M3 kane paketat scenarios dhe analysis ne secilen shtrese. M2 perdor presentation/simulation_controller.py, business/simulation dhe data/simulation.

[Skema e SQLite dhe diagrami ERD](erd.md)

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

| Koncepti | Klasa në dizajn | Paketa |
|---|---|---|
| RoadSegment | RoadNetworkService | business.common |
| Scenario | Scenario | business.scenarios |
| TrafficFlow | TrafficFlow | business.scenarios |
| Restriction, DirectionClosure, SpeedReduction | të njëjtat klasa | business.scenarios |
| SimulationRun | SimulationRun | business.simulation |
| VehicleTrip | rezultatet nga `iter_trip_records()` | business.simulation |
| KpiReport | KpiReport | business.analysis |
| ScenarioComparison | ScenarioComparison | business.analysis |

Figura 1 dallon tete konceptet e analizes nga klasat e dizajnit. RoadSegment dhe VehicleTrip ne kete tabele tregojne si lidhen te dhenat e rrjetit dhe udhetimet me implementimin.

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
