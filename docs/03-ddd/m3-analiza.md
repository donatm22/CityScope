# DDD - M3 Analiza dhe krahasimi

**Anetari:** Jon Kovaci
**Paketat:** `presentation.analysis`, `business.analysis`, `data.analysis`
**Modelet e projektimit:** Strategy (KpiCalculator), Observer (AnalysisTrigger), Facade (AnalysisService)

## 1. Diagrami i klasave

![M3 - diagrami i klasave](../diagrams/32-m3-klasat.drawio.svg)

`simulation::SimulationRunListener` esht nderfaqja e M2 (emer kompozit si ne ligjeraten 3); M3 vetem e implementon.

## 2. DeSCRIPTR-PAID

**De - Dekompozimi**

| Klasa | Shtresa | Detyra |
|---|---|---|
| AnalysisController | presentation | Merr kerkesat prej faqes web (raporti, krahasimi, eksporti) |
| AnalysisTrigger | business | Degjon M2 edhe e nis analizen kur mbaron simulimi |
| AnalysisService | business | Klasa kryesore, e llogarit edhe e ruan raportin |
| KpiCalculator | business | Nderfaqe per llogaritjen e nje KPI |
| AverageSpeedCalculator, AverageTravelTimeCalculator | business | E llogarisin shpejtesine mesatare edhe kohen mesatare (ka edhe te tjere me te njejten nderfaqe) |
| KpiReport | business | Vlerat e KPI-ve per nje simulim |
| AnalysisStatus | business | Enumeracion: PENDING, COMPUTING, AVAILABLE, FAILED |
| ComparisonService | business | I krahason dy simulime |
| ScenarioComparison | business | Rezultati i krahasimit |
| Comparability | business | Enumeracion: FULL, WITH_WARNINGS, NOT_COMPARABLE |
| AnalysisRepository | data | I ruan raportet edhe krahasimet |

**S - Gjendjet dhe kalimet:** analiza e nje simulimi esht PENDING, COMPUTING, AVAILABLE ose FAILED (diagrami ne SAD). AnalysisService e vendos COMPUTING ne fillim, AVAILABLE kur ruhet raporti edhe FAILED kur ka gabim.

**C - Bashkepunimet:** shih diagramin e sekuences ne [DeSCRIPTR-in e SAD-it](../02-sad/descriptr-m3-analiza.md). AnalysisService i merr udhetimet prej M2 edhe ia jep secilit KpiCalculator nje nga nje.

**R - Pergjegjesite**

| Klasa | Pergjegjesite |
|---|---|
| AnalysisTrigger | E nis analizen vetem kur simulimi esht COMPLETED |
| KpiCalculator | I merr udhetimet me `accept(trip)` edhe e jep rezultatin me `result()` |
| ComparisonService | Kontrollon a mundet me u krahasu dy simulimet edhe i llogarit ndryshimet |
| ScenarioComparison | I gjen segmentet ma te prekura (`most_affected_segments`) |

**I - Nderfaqet:** metodat publike me tipet jane ne diagramin e klasave; ma te rendesishmet pershkruhen ne op-specs ma poshte.

**P - Vetite:** udhetimet lexohen vetem nje here edhe te gjithe kalkulatoret llogarisin njekohesisht, prandaj analiza esht e shpejte (brenda 10 s).

**R - Marredheniet:** AnalysisTrigger e implementon SimulationRunListener te M2. AnalysisService e perdor SimulationResultsProvider te M2. ComparisonService e perdor ScenarioProvider te M1. Kalkulatoret e implementojne KpiCalculator. ScenarioComparison i agregon 2 KpiReport (baza edhe varianti).

**P - Paketimi dhe implementimi**

- Klasat jane ne `cityscope/business/analysis/`; kontrolleri ne `presentation/analysis/`, repository ne `data/analysis/`.
- Jashte paketes duken vetem `AnalysisService`, `ComparisonService`, `KpiReport` edhe `ScenarioComparison`. `AnalysisTrigger` regjistrohet vete te M2 kur niset aplikacioni.
- Kalkulatoret regjistrohen ne nje liste ne `AnalysisService`; KPI i ri = klase e re + nje rresht ne liste.
- Vlerat e KPI-ve ruhen si `dict[str, float]` (emri i KPI -> vlera), qe me shtu KPI te ri pa ndryshu tabelen ne baze.

**A - Algoritmet**

Analiza ne nje kalim:

1. Krijo nje objekt per cdo kalkulator (`AverageSpeedCalculator`, `AverageTravelTimeCalculator`, ...).
2. Per cdo `trip` prej `iter_trip_records(run_id)`: thirr `calc.accept(trip)` per cdo kalkulator.
3. Ne fund `values[calc.name()] = calc.result()` edhe ruaje raportin.

Krahasimi: per cdo KPI `delta = variant - baze` edhe `perqindja = 100 x delta / baze` (nese `baze = 0`, perqindja s'llogaritet).

## 3. Op-specs

### AnalysisService.analyze_run(run_id : str) : KpiReport

| | |
|---|---|
| Klasa | AnalysisService |
| Pershkrimi | I llogarit edhe i ruan KPI-te e nje simulimi |
| Para-kushti | Simulimi esht COMPLETED |
| Pas-kushti | Raporti KPI esht ruajt me nje vlere per cdo kalkulator; gjendja esht AVAILABLE. Nese ndodh gabim, gjendja esht FAILED |

### AverageSpeedCalculator.result() : float

| | |
|---|---|
| Klasa | AverageSpeedCalculator |
| Pershkrimi | E kthen shpejtesine mesatare ne km/h |
| Para-kushti | Jane dhane udhetimet me `accept(trip)` |
| Pas-kushti | Kthehet `3.6 x gjatesia totale / koha totale` e udhetimeve te perfundume; nese s'ka udhetime kthehet 0 |

### ComparisonService.compare(baseline_id : str, variant_id : str) : ScenarioComparison

| | |
|---|---|
| Klasa | ComparisonService |
| Pershkrimi | E krahason skenarin baze me variantin, p.sh. trafikun normal me mbylljen e Agim Ramadanit |
| Para-kushti | Te dy simulimet kane raport AVAILABLE edhe perdorin te njejtin rrjet edhe kohezgjatje |
| Pas-kushti | Ruhet ScenarioComparison me ndryshimin per cdo KPI (`varianti - baza` edhe ne perqindje) |
