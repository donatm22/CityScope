# DeSCRIPTR - M3 Analiza dhe krahasimi

**Anetari:** Jon Kovaci
**Paketa:** `analysis`

Moduli M3 i llogarit treguesit e trafikut (KPI) mbas cdo simulimi edhe i krahason dy simulime, p.sh. trafikun normal me trafikun kur mbyllet Rruga Agim Ramadani.

## De - Dekompozimi

M3 ndahet ne keto pjese (klasat jane ne [DDD - M3](../03-ddd/m3-analiza.md)):

- **presentation:** `AnalysisController` edhe faqja e krahasimit
- **business:** `AnalysisTrigger`, `AnalysisService` (fasada e modulit), `KpiCalculator` me kalkulatoret, `SegmentTimeCollector`, `KpiReport`, `ComparisonService`, `ScenarioComparison`
- **data:** `AnalysisRepository`

## S - Gjendjet dhe kalimet

| Gjendja | Kuptimi |
|---|---|
| PENDING | Simulimi hala s'ka mbaru |
| COMPUTING | Po llogariten treguesit |
| AVAILABLE | Raporti esht gati |
| FAILED | Ndodhi gabim gjate llogaritjes |

![M3 - diagrami i gjendjeve](../diagrams/31-m3-gjendjet.drawio.svg)

| Prej | Ngjarja | Te |
|---|---|---|
| PENDING | simulimi mbaroi (COMPLETED) | COMPUTING |
| COMPUTING | raporti u ruajt | AVAILABLE |
| COMPUTING | gabim | FAILED |
| FAILED | provo prape | COMPUTING |

## C - Bashkepunimet

- Kur M2 e mbaron nje simulim, e thirr `on_run_finished()` te `AnalysisTrigger`. Ky e thirr `AnalysisService.analyze_run()`.
- `AnalysisService` i merr udhetimet prej M2 me `iter_trip_records()` edhe ia jep secilit `KpiCalculator` edhe `SegmentTimeCollector`-it. Raporti ruhet me `AnalysisRepository`.
- Kur perdoruesi e kerkon krahasimin, `ComparisonService` i merr dy raportet prej `AnalysisService` edhe te dhenat e dy simulimeve prej M2 me `get_run_info()`. Mandej e kontrollon krahasueshmerine edhe i llogarit ndryshimet. Emrat e skenareve i merr prej M1 me `get_summary()`.

![M3 - diagrami i sekuences](../diagrams/30-m3-sekuenca.drawio.svg)

Ne diagram esht vizatu vetem `KpiCalculator`; `SegmentTimeCollector` i merr udhetimet njesoj me `accept(trip)`.

## R - Pergjegjesite

**Te dhenat:** raportet KPI edhe krahasimet.

**Treguesit qe i llogarit:**

| KPI | Si llogaritet |
|---|---|
| Shpejtesia mesatare (km/h) | gjatesia totale e udhetimeve / koha totale |
| Koha mesatare e udhetimit (s) | mesatarja e kohes se udhetimeve te perfundume |
| Koha mesatare e humbur (s) | mesatarja e kohes se humbur ne trafik |
| Udhetimet e perfundume | sa automjete arriten ne destinacion |

| Pjesa | Pergjegjesite |
|---|---|
| AnalysisController | Merr kerkesat prej faqes web (raporti, krahasimi, eksporti). |
| AnalysisTrigger | Degjon M2 edhe e nis analizen vetem kur simulimi esht COMPLETED. |
| AnalysisService | I llogarit KPI-te automatikisht mbas cdo simulimi edhe e ruan raportin. |
| KpiCalculator (dhe kalkulatoret) | Secili llogarit nje KPI prej udhetimeve. |
| SegmentTimeCollector | E llogarit kohen mesatare te kalimit neper secilin segment rrugor. |
| ComparisonService | Kontrollon a mundet me u krahasu dy simulime (tabela "Krahasueshmeria" ma poshte), i llogarit ndryshimet (vlera edhe perqindja), i gjen segmentet ku trafiku u rendu ma shume edhe e eksporton krahasimin ne CSV. |
| AnalysisRepository | I ruan edhe i lexon raportet dhe krahasimet ne baze. |

**Krahasueshmeria:** `ComparisonService` i krahason fushat e `RunInfo` te dy simulimeve:

| Rasti | Comparability | Cka ndodh |
|---|---|---|
| I njejti rrjet, kohezgjatje, fare edhe rrjedha | FULL | Krahasimi ruhet |
| I njejti rrjet edhe kohezgjatje, por fara ose rrjedhat ndryshojne | WITH_WARNINGS | Krahasimi ruhet edhe faqja e shfaq nje verejtje |
| Rrjeti ose kohezgjatja ndryshojne | NOT_COMPARABLE | Hidhet `ValueError`, krahasimi nuk ruhet |

## I - Nderfaqet

Nese nje para-kusht nuk plotesohet, metoda e hedh `ValueError`.

### Sherbimet e ofruara

**Per M2 (`AnalysisTrigger` e implementon `SimulationRunListener`):**

| Sherbimi | | |
|---|---|---|
| Merr njoftimin | *Sintaksa:* | `on_run_finished( run : RunInfo )` |
| | *Para:* | `run` s'esht null edhe simulimi ka mbaru. |
| | *Pas:* | Nese statusi esht COMPLETED fillon analiza; perndryshe s'ndodh asgje. |

**Per nderfaqen e perdoruesit (`AnalysisService`, `ComparisonService`):**

| Sherbimi | | |
|---|---|---|
| Analizo simulimin | *Sintaksa:* | `analyze_run( run_id : str ) : KpiReport` |
| | *Para:* | Simulimi esht COMPLETED. |
| | *Pas:* | Raporti KPI ruhet edhe gjendja bohet AVAILABLE; nese ka gabim gjendja bohet FAILED. |
| Jep analizen | *Sintaksa:* | `get_analysis( run_id : str ) : KpiReport` |
| | *Para:* | Simulimi ekziston. |
| | *Pas:* | Kthehet raporti nese esht AVAILABLE, perndryshe kthehet null. |
| Krahaso dy simulime | *Sintaksa:* | `compare( baseline_id : str, variant_id : str ) : ScenarioComparison` |
| | *Para:* | Te dy raportet jane AVAILABLE; simulimet kane te njejtin rrjet edhe kohezgjatje. |
| | *Pas:* | Ruhet krahasimi me ndryshimin e cdo KPI-je (vlera edhe perqindja), ndryshimin e kohes per cdo segment edhe `comparability` FULL ose WITH_WARNINGS. |
| Eksporto krahasimin | *Sintaksa:* | `export( comparison_id : int, format : str ) : bytes` |
| | *Para:* | Krahasimi ekziston edhe `format` esht "csv". |
| | *Pas:* | Kthehet skedari CSV i krahasimit. |

### Sherbimet e kerkuara

- `SimulationResultsProvider.get_run_info()` (M2) - te dhenat e simulimit. Per krahasimin, `RunInfo` duhet me i pas fushat `network_id : str`, `duration_s : int`, `random_seed : int` edhe `flows_hash : str` (hash i rrjedhave te trafikut), te marra prej kopjes se skenarit qe u ekzekutu.
- `SimulationResultsProvider.iter_trip_records()` (M2) - udhetimet. Per segmentet, `TripRecord` duhet me e pas fushen `segment_times : list[tuple[str, float]]` (ID e segmentit, sekondat qe automjeti i kaloi ne te).
- `RunEventPublisher.subscribe()` (M2) - qe `AnalysisTrigger` me u njoftu.
- `ScenarioProvider.get_summary()` (M1) - emrat e skenareve ne krahasim.

### Udhezime per perdorim

- `AnalysisTrigger` duhet me u regjistru te M2 me `subscribe` kur niset aplikacioni.
- `analyze_run` zakonisht s'thirret prej faqes, por prej `AnalysisTrigger`. Faqja e perdor `get_analysis`.
- `compare` thirret vetem kur te dy raportet jane AVAILABLE. Si "baze" jepet simulimi i trafikut normal, si "variant" ai me mbyllje.

## P - Vetite

- KPI-te jane gati brenda 10 sekondash mbas simulimit.
- I njejti simulim jep gjithmone te njejtat KPI.
- Nje KPI i ri shtohet me nje klase te re `KpiCalculator`.
- S'krahasohen simulime me rrjete te ndryshme.

## R - Marredheniet

- M3 e perdor `SimulationResultsProvider` te M2 edhe e implementon `SimulationRunListener` te M2.
- M3 e perdor `ScenarioProvider` te M1.
- Asnje modul s'varet prej M3.

## Arsyetimi

Te dhenat per krahasueshmerine i marrim prej `RunInfo` edhe jo prej `ScenarioProvider`, sepse skenari mundet me u ndryshu mbas simulimit, ndersa `RunInfo` e pershkruan ate qe vertet u ekzekutu. Rrjedhat krahasohen me hash, keshtu M3 s'ka nevoje me i njoh klasat e M1 (**fshehja e informacionit**).

Ne fillim i kishim te gjithe treguesit ne nje metode te madhe ne `AnalysisService`. Kjo do te ishte ma e shkurte, por cdo KPI i ri do te kerkonte ndryshim te asaj metode. Me modelin Strategy, cdo KPI esht nje klase qe e implementon `KpiCalculator`, edhe shtimi i nje KPI-je te ri s'i prek klasat qe jane (**ndryshueshmeria**, **modulet e vogla**).

Analizen e nisim automatikisht kur M2 njofton qe simulimi mbaroi, ne vend qe perdoruesi me shtyp nje buton. Keshtu raporti esht gati kur perdoruesi i hap rezultatet. M3 i lexon rezultatet vetem permes `SimulationResultsProvider` edhe s'i njeh skedaret e SUMO-s (**fshehja e informacionit**). Krahasimi lejohet vetem per simulime me te njejtin rrjet edhe te njejten kohezgjatje, sepse perndryshe numrat s'kane kuptim.
