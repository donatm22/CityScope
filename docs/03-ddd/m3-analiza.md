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
| SegmentTimeCollector | business | E llogarit kohen mesatare te kalimit per cdo segment rrugor |
| KpiReport | business | Vlerat e KPI-ve edhe kohet e segmenteve per nje simulim |
| AnalysisStatus | business | Enumeracion: PENDING, COMPUTING, AVAILABLE, FAILED |
| ComparisonService | business | I krahason dy simulime |
| ScenarioComparison | business | Rezultati i krahasimit |
| Comparability | business | Enumeracion: FULL, WITH_WARNINGS, NOT_COMPARABLE |
| AnalysisRepository | data | I ruan edhe i lexon raportet dhe krahasimet |

**S - Gjendjet dhe kalimet:** analiza e nje simulimi esht PENDING, COMPUTING, AVAILABLE ose FAILED (diagrami ne SAD). AnalysisService e vendos COMPUTING ne fillim, AVAILABLE kur ruhet raporti edhe FAILED kur ka gabim.

**C - Bashkepunimet:** shih diagramin e sekuences ne [DeSCRIPTR-in e SAD-it](../02-sad/descriptr-m3-analiza.md). AnalysisService i merr udhetimet prej M2 edhe ia jep secilit KpiCalculator edhe SegmentTimeCollector-it nje nga nje. ComparisonService i merr raportet prej AnalysisService edhe `RunInfo` te dy simulimeve prej M2.

**R - Pergjegjesite**

| Klasa | Pergjegjesite |
|---|---|
| AnalysisTrigger | E nis analizen vetem kur simulimi esht COMPLETED |
| KpiCalculator | I merr udhetimet me `accept(trip)` edhe e jep rezultatin me `result()` |
| SegmentTimeCollector | I merr udhetimet me `accept(trip)` edhe e kthen kohen mesatare per cdo segment me `result()`. S'esht KpiCalculator, sepse kthen nje vlere per cdo segment e jo nje numer te vetem |
| ComparisonService | Kontrollon a mundet me u krahasu dy simulimet (`check_comparability`), i llogarit ndryshimet edhe e eksporton krahasimin |
| ScenarioComparison | I gjen segmentet ma te prekura (`most_affected_segments`) prej `segment_deltas` |

**I - Nderfaqet:** metodat publike me tipet jane ne diagramin e klasave; ma te rendesishmet pershkruhen ne op-specs ma poshte.

**P - Vetite:** Udhetimet lexohen nje here. Synimi QS-C2 eshte qe raporti te jete gati brenda 10 sekondave pas simulimit.

**R - Marredheniet:** AnalysisTrigger e implementon SimulationRunListener te M2. AnalysisService e perdor SimulationResultsProvider te M2 (`iter_trip_records`). ComparisonService e perdor SimulationResultsProvider te M2 (`get_run_info`) edhe ScenarioProvider te M1 (`get_summary`). Kalkulatoret e implementojne KpiCalculator. ScenarioComparison i agregon 2 KpiReport (baza edhe varianti).

**P - Paketimi dhe implementimi**

- Klasat jane ne `cityscope/business/analysis/`; kontrolleri ne `presentation/analysis/`, repository ne `data/analysis/`.
- Jashte paketes duken vetem `AnalysisService`, `ComparisonService`, `KpiReport` edhe `ScenarioComparison`. `AnalysisTrigger` regjistrohet vete te M2 kur niset aplikacioni.
- Kalkulatoret regjistrohen ne nje liste ne `AnalysisService`; KPI i ri = klase e re + nje rresht ne liste.
- Vlerat e KPI-ve ruhen si `dict[str, float]` (emri i KPI -> vlera), qe me shtu KPI te ri pa ndryshu tabelen ne baze. Njesoj ruhen edhe `segment_times` edhe `segment_deltas` (ID e segmentit -> sekonda).

**A - Algoritmet**

Analiza ne nje kalim:

1. Krijo nje objekt per cdo kalkulator (`AverageSpeedCalculator`, `AverageTravelTimeCalculator`, ...) edhe nje `SegmentTimeCollector`.
2. Per cdo `trip` prej `iter_trip_records(run_id)`: thirr `calc.accept(trip)` per cdo kalkulator edhe `collector.accept(trip)`.
3. Ne fund `values[calc.name()] = calc.result()`, `segment_times = collector.result()` edhe ruaje raportin.

SegmentTimeCollector: per cdo `(segment_id, sekonda)` ne `trip.segment_times` e rrit `total_s[segment_id]` edhe `count[segment_id]`; `result()` e kthen `total_s / count` per cdo segment.

Krahasueshmeria (`check_comparability(base, variant)`):

1. Nese `network_id` ose `duration_s` ndryshojne: NOT_COMPARABLE.
2. Perndryshe, nese `random_seed` ose `flows_hash` ndryshojne: WITH_WARNINGS.
3. Perndryshe: FULL.

Krahasimi: per cdo KPI `delta = variant - baze` edhe `perqindja = 100 x delta / baze` (nese `baze = 0`, percent_change kthen None dhe fusha delta_percent mbetet bosh ne CSV).

Segmentet ma te prekura: per cdo segment qe esht ne te dy raportet, `segment_deltas[id] = koha ne variant - koha ne baze`. `most_affected_segments(n)` i rendit prej ndryshimit ma te madh edhe i kthen `n` te paret qe jane ngadalsu (`delta > 0`). Segmenti qe s'ka kalime ne njerin simulim (p.sh. i mbyllun gjate gjithe kohes) nuk hyn ne liste.

## 3. Op-specs

### AnalysisService.analyze_run(run_id : str) : KpiReport

| | |
|---|---|
| Klasa | AnalysisService |
| Pershkrimi | I llogarit edhe i ruan KPI-te e nje simulimi |
| Para-kushti | Simulimi esht COMPLETED |
| Pas-kushti | Raporti KPI esht ruajt me nje vlere per cdo kalkulator edhe me kohen mesatare per cdo segment; gjendja esht AVAILABLE. Nese ndodh gabim, gjendja esht FAILED |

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
| Pas-kushti | Ruhet ScenarioComparison me ndryshimin per cdo KPI (`varianti - baza` edhe ne perqindje), `segment_deltas` edhe `comparability` FULL ose WITH_WARNINGS. Nese rezultati esht NOT_COMPARABLE hidhet `ValueError` edhe s'ruhet asgje |

### ComparisonService.export(comparison_id : int, format : str) : bytes

| | |
|---|---|
| Klasa | ComparisonService |
| Pershkrimi | E eksporton nje krahasim te ruajtun |
| Para-kushti | `find_comparison(comparison_id)` e gjen krahasimin edhe `format` esht "csv" |
| Pas-kushti | Kthehet skedari CSV me nje rresht per cdo KPI; krahasimi ne baze s'ndryshon |

### AnalysisRepository.find_comparison(comparison_id : int) : ScenarioComparison

| | |
|---|---|
| Klasa | AnalysisRepository |
| Pershkrimi | E lexon nje krahasim prej bazes |
| Para-kushti | - |
| Pas-kushti | Kthehet krahasimi me ate ID; nese s'ekziston kthehet null |
