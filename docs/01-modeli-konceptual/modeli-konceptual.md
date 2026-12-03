# Kerkesa 1 - Modeli konceptual

**Projekti:** CityScope
**Grupi:** Bledar Terbunja, Donat Mustafa, Jon Kovaci

## 1. Hyrje

Modeli konceptual e tregon krejt sistemin CityScope ne nje diagram te vetem. Ne te jane klasat e te tre moduleve edhe lidhjet ndermjet tyre: si krijohet nje skenar (M1), si ekzekutohet ne SUMO (M2) edhe si analizohen e krahasohen rezultatet (M3).

Emrat e klasave dhe atributeve i kemi lan ne anglisht se te njejtit emra do i perdorim edhe ne kod.

| Moduli | Cka ben | Klasat kryesore |
|---|---|---|
| M1 - Dizajni i skenareve | Krijimi edhe validimi i skenareve | Scenario, TrafficFlow, Restriction |
| M2 - Simulimi dhe riprodhimi | Ekzekutimi i skenarit ne SUMO | SimulationRun, RunExecutor, SimulationEngine |
| M3 - Analiza dhe krahasimi | Llogaritja e treguesve edhe krahasimi | KpiReport, KpiCalculator, ScenarioComparison |

## 2. Diagrami i klasave

![Modeli konceptual](../diagrams/01-modeli-konceptual.drawio.svg)

Diagrami lexohet prej majtas djathtas edhe mandej poshte: skenari krijohet, ekzekutohet si simulim, simulimi permblidhet ne raport edhe raportet krahasohen. Te gjitha klasat jane pjese e te njejtit model; ndarja sipas moduleve esht vetem ne tabelat ma poshte.

| Shenimi | Kuptimi |
|---|---|
| `+` / `-` | publik / privat |
| vlera mbas `=` | vlera fillestare, p.sh. nje skenar i ri esht DRAFT edhe zgjat 900 sekonda |
| vije e plote | asociacion; ▸ ose ▾ mbas emrit tregon kah lexohet |
| romb i mbushun / i zbrazet | kompozim / agregim |
| vije e plote me trekendesh | trashegimi |
| vije e nderpreme me trekendesh | klasa e implementon nderfaqen |
| vije e nderpreme me shigjete | klasa e perdor klasen tjeter (`«create»` - e krijon) |

## 3. Pershkrimi i klasave

### 3.1 M1 - Dizajni i skenareve

| Klasa | Pershkrimi |
|---|---|
| ScenarioController | I merr kerkesat prej faqes web |
| ScenarioProvider (nderfaqe) | E jep kopjen edhe permbledhjen e skenarit per M2 dhe M3 |
| ScenarioService | Klasa kryesore e modulit: krijon, ndryshon, validon edhe derivon skenare |
| Scenario | Nje skenar "cka ndodh nese" me kohezgjatje, fare te rastesise edhe status |
| TrafficFlow | Sa automjete ne ore shkojne prej nje segmenti te nje segment tjeter |
| Restriction (abstrakte) | Nje ndryshim ne nje segment prej `start_s` deri te `end_s` |
| DirectionClosure | Mbyllja e nje drejtimi, pervec klasave te perjashtuara (p.sh. autobusat) |
| SpeedReduction | Ulja e kufirit te shpejtesise |
| RestrictionFactory | E krijon llojin e duhur te kufizimit |
| ScenarioValidator | Kontrollon a esht skenari i sakte |
| ScenarioRepository | I ruan edhe i lexon skenaret |
| ScenarioStatus | DRAFT, READY, ARCHIVED |

Kufizimet:

- skenari bohet READY vetem nese ka se paku nje rrjedhe trafiku edhe s'ka gabime
- `0 <= start_s < end_s <= duration_s` per cdo kufizim
- dy kufizime ne te njejtin segment s'guxojne me u mbivendos ne kohe
- nje mbyllje nuk duhet me lan asnje rrjedhe pa rruge

Shembulli jone esht mbyllja e nje drejtimi te Agim Ramadanit prej sekondes 60 deri ne 540.

### 3.2 M2 - Simulimi dhe riprodhimi

| Klasa | Pershkrimi |
|---|---|
| SimulationController | I merr kerkesat prej faqes web (nis, anulo, riprodho) |
| SimulationResultsProvider (nderfaqe) | I jep rezultatet e simulimit per M3 |
| SimulationService | Klasa kryesore e modulit: nis edhe anulon simulime, i jep rezultatet |
| SimulationRun | Nje ekzekutim i skenarit, me status edhe progres |
| RunExecutor | E ekzekuton simulimin ne sfond, maksimum 2 njekohesisht |
| SumoInputBuilder | E kthen skenarin ne skedare per SUMO |
| SimulationEngine (nderfaqe) | Motori i simulimit |
| SumoTraciEngine | Motori i vertete, flet me SUMO permes TraCI |
| RunEventPublisher | I njofton degjuesit kur mbaron simulimi |
| SimulationRunListener (nderfaqe) | Degjuesi qe njoftohet kur mbaron simulimi |
| RunRepository | I ruan edhe i lexon simulimet |
| RunStatus | QUEUED, PREPARING, RUNNING, COMPLETED, FAILED, CANCELLED |

### 3.3 M3 - Analiza dhe krahasimi

| Klasa | Pershkrimi |
|---|---|
| AnalysisController | I merr kerkesat prej faqes web (raporti, krahasimi, eksporti) |
| AnalysisTrigger | E nis analizen kur M2 njofton qe simulimi mbaroi |
| AnalysisService | Klasa kryesore e modulit: e llogarit edhe e ruan raportin |
| KpiCalculator (nderfaqe) | Llogaritja e nje treguesi |
| AverageSpeedCalculator | Shpejtesia mesatare |
| AverageTravelTimeCalculator | Koha mesatare e udhetimit |
| SegmentTimeCollector | Koha mesatare e kalimit neper secilin segment |
| KpiReport | Treguesit e nje simulimi te perfunduar |
| ComparisonService | I krahason dy simulime edhe e eksporton krahasimin |
| ScenarioComparison | Ndryshimi ndermjet skenarit baze edhe variantit |
| AnalysisRepository | I ruan edhe i lexon raportet dhe krahasimet |
| AnalysisStatus | PENDING, COMPUTING, AVAILABLE, FAILED |
| Comparability | FULL, WITH_WARNINGS, NOT_COMPARABLE |

### 3.4 Konceptet qe s'jane klasa ne diagram

| Koncepti | Ku esht ne model |
|---|---|
| RoadSegment (segmenti rrugor) | Vjen prej rrjetit rrugor (OpenStreetMap, paketa `common`). Klasat e ruajne vetem ID-ne e tij: `origin_edge_id` edhe `destination_edge_id` te TrafficFlow, `segment_id` te Restriction |
| VehicleTrip (udhetimi i automjetit) | `TripRecord`, qe M2 e jep me `iter_trip_records()` |
| VehicleClass | Tipi i automjetit: CAR, BUS, TRUCK |

## 4. Marredheniet

### 4.1 Asociacionet, agregimet edhe kompozimet

| Marredhenia | Multipliciteti | Lexohet | Lloji |
|---|---|---|---|
| Scenario - TrafficFlow | 1 - 0..* | nje skenar permban 0 ose ma shume rrjedha | kompozim |
| Scenario - Restriction | 1 - 0..* | nje skenar permban 0 ose ma shume kufizime | kompozim |
| Scenario *ekzekutohetSi* SimulationRun | 1 - 0..* | nje skenar ekzekutohet 0 ose ma shume here | asociacion |
| RunEventPublisher - SimulationRunListener | 1 - 0..* | publikuesi i mban degjuesit e regjistrum | agregim |
| SimulationRun *permblidhetNe* KpiReport | 1 - 0..1 | simulimi i perfunduar ka nje raport | asociacion |
| ScenarioComparison - KpiReport | 0..* - 2 | krahasimi i merr dy raporte: bazen edhe variantin | agregim |

Rrjedhat edhe kufizimet nuk ekzistojne pa skenarin, prandaj i kemi bo kompozim. Raportet ekzistojne edhe pa krahasimin, edhe nje raport mundet me u perdor ne shume krahasime, prandaj krahasimi esht agregim.

### 4.2 Trashegimia edhe nderfaqet

| Klasa | Trashegon / implementon |
|---|---|
| DirectionClosure, SpeedReduction | trashegojne Restriction |
| ScenarioService | implementon ScenarioProvider |
| SimulationService | implementon SimulationResultsProvider |
| SumoTraciEngine | implementon SimulationEngine |
| AnalysisTrigger | implementon SimulationRunListener |
| AverageSpeedCalculator, AverageTravelTimeCalculator | implementojne KpiCalculator |

### 4.3 Lidhjet ndermjet moduleve

| Prej | Te | Pse |
|---|---|---|
| SimulationService (M2) | ScenarioProvider (M1) | e merr kopjen e skenarit per simulim |
| AnalysisService (M3) | SimulationResultsProvider (M2) | i merr udhetimet per me i llogarit treguesit |
| ComparisonService (M3) | SimulationResultsProvider (M2) | i merr te dhenat e dy simulimeve per krahasueshmerine |
| ComparisonService (M3) | ScenarioProvider (M1) | i merr emrat e skenareve |
| AnalysisTrigger (M3) | SimulationRunListener (M2) | njoftohet kur mbaron simulimi |

Modulet e perdorin njeri-tjetrin vetem permes nderfaqeve, edhe varesite shkojne vetem M3 → M2 → M1.

## 5. Kontrolli i kerkeses

- klasat e te tre moduleve jane ne nje diagram te vetem (37 klasa, nderfaqe edhe enumeracione)
- te gjitha asociacionet, agregimet edhe kompozimet kane multiplicitet ne te dy anet
- trashegimi (Restriction), agregim (ScenarioComparison - KpiReport) edhe kompozim (Scenario - TrafficFlow, Restriction)
- lidhjet ndermjet moduleve jane te vizatume ne diagram
