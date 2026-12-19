# Kerkesa 3 - Dokumenti i dizajnit te detajuar (DDD)

**CityScope**
Bledar Terbunja (M1), Donat Mustafa (M2), Jon Kovaci (M3)

Secili anetar dokumenton diagramin e klasave, DeSCRIPTR-in dhe specifikimet e operacioneve per modulin e vet.

- M1 - Dizajni i skenareve (Bledar Terbunja)
- M2 - Simulimi dhe riprodhimi (Donat Mustafa)
- M3 - Analiza dhe krahasimi (Jon Kovaci)

## 1. Niveli i mesem

Secili modul dokumentohet me diagramin e klasave dhe DeSCRIPTR-in.

## 2. Niveli i ulet

### 2.1 Paketat

![Shtresat dhe paketat e CityScope](../diagrams/05-ddd-paketat.png)

Ne backend, M1 dhe M3 kane paketat scenarios dhe analysis ne secilen shtrese. M2 perdor presentation/simulation_controller.py, business/simulation dhe data/simulation.

[7.2 Modeli i te dhenave (ERD)](erd.md)

Faqet web ndahen ne `scenarios`, `simulation`, `analysis` dhe `shared`.


### 2.2 Specifikimet e operacioneve

Secili modul dokumenton para-kushtet dhe pas-kushtet e operacioneve per te pakten nje klase.

### 2.3 Modelet e projektimit

| Modeli | Moduli | Klasat | Pse e perdorim |
|---|---|---|---|
| Factory | M1 | RestrictionFactory | Krijon llojin e duhur te kufizimit (DirectionClosure ose SpeedReduction) |
| Observer | M2, M3 | RunEventPublisher, SimulationRunListener, AnalysisTrigger | M2 njofton M3 kur mbaron simulimi, pa e njohur M3 direkt |
| Strategy | M3 | KpiCalculator, AverageSpeedCalculator, AverageTravelTimeCalculator | Cdo KPI llogaritet nga nje klase e vecante, me te njejten nderfaqe |
| Facade | M1, M2, M3 | ScenarioService, SimulationService, AnalysisService | Secili modul ka nje klase kryesore qe e perdorin te tjeret |
| Adapter | M2 | SumoTraciEngine | Pershtat TraCI-n e SUMO-s ne nderfaqen tone SimulationEngine |

## 3. Hartimi ndermjet modeleve

### Nga modeli konceptual te klasat

| Koncepti | Klasa ne dizajn | Paketa |
|---|---|---|
| RoadSegment | RoadNetworkService | business.common |
| Scenario | Scenario | business.scenarios |
| TrafficFlow | TrafficFlow | business.scenarios |
| Restriction, DirectionClosure, SpeedReduction | te njejtat klasa | business.scenarios |
| SimulationRun | SimulationRun | business.simulation |
| VehicleTrip | rezultatet nga `iter_trip_records()` | business.simulation |
| KpiReport | KpiReport | business.analysis |
| ScenarioComparison | ScenarioComparison | business.analysis |

Figura 1 dallon tete konceptet e analizes nga klasat e dizajnit. RoadSegment dhe VehicleTrip ne kete tabele tregojne si lidhen te dhenat e rrjetit dhe udhetimet me implementimin.

## 4. Arsyetimi

- Modulet komunikojne permes `ScenarioProvider` dhe `SimulationResultsProvider`.
- Simulimi punon me kopjen e skenarit qe eshte ruajtur kur eshte nisur.
- M2 i kthen kufizimet ne skedare per SUMO.
- Me Observer, M2 njofton M3 kur perfundon simulimi.
- SQLite mjafton per ruajtjen e te dhenave te projektit.
- Python ka bibliotekat TraCI dhe sumolib per SUMO.


## 5. Fjalori

| Termi | Kuptimi |
|---|---|
| Skenar (Scenario) | Rrjedhat e trafikut, kufizimet dhe kohezgjatja e simulimit |
| Skenari baze | Skenari me trafik normal, me te cilin krahasohen te tjeret |
| Variant | Skenar i krijuar nga skenari baze, me ndryshime (p.sh. mbyllje) |
| Rrjedhe trafiku (TrafficFlow) | Automjete ne ore nga nje origjine te nje destinacion |
| Kufizim (Restriction) | Mbyllje ose ulje shpejtesie ne nje segment per nje kohe |
| Segment rrugor (RoadSegment) | Pjese e rruges me nje drejtim ndermjet dy kryqezimeve |
| Simulim (SimulationRun) | Nje ekzekutim i skenarit ne SUMO |
| KPI | Tregues i trafikut, p.sh. shpejtesia mesatare |
| Koha e humbur (time loss) | Sa me shume zgjati udhetimi per shkak te trafikut |
| Snapshot | Kopje e skenarit qe nuk ndryshon me |
| Fara e rastesise (seed) | Numer qe ben qe simulimi te jape te njejtat rezultate |
| SUMO | Program falas per simulimin e trafikut |
| TraCI | Menyra si programi yne komunikon me SUMO gjate simulimit |
| OSM (OpenStreetMap) | Harte falas nga e cila marrim rruget |
| DeSCRIPTR | Dekompozimi, Gjendjet, Bashkepunimet, Pergjegjesite, Nderfaqja, Vetite, Kalimet, Marredheniet |
