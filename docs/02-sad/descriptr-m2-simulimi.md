# DeSCRIPTR - M2 Simulimi dhe riprodhimi

**Anetari:** Donat Mustafa
**Paketa:** `simulation`

Moduli M2 merr nje skenar READY nga M1, e kthen ne skedare per SUMO, e ekzekuton simulimin ne sfond dhe ruan rezultatet. Pastaj perdoruesi mund ta shohe levizjen e automjeteve ne harten 3D. M2 eshte i vetmi modul qe punon direkt me SUMO.

## De - Dekompozimi

- Prezantimi. Faqja e simulimit dhe `SimulationController`.
- Logjika e biznesit. `SimulationService`, `RunExecutor`, integrimi me SUMO dhe njoftimi i M3.
- Qasja ne te dhena. `RunRepository` ruan gjendjen e simulimit ne SQLite. SUMO shkruan rezultatet ne dosjen e simulimit.


## S - Gjendjet

| Gjendja | Kuptimi |
|---|---|
| QUEUED | Simulimi pret radhen |
| PREPARING | Po krijohen skedaret per SUMO |
| RUNNING | SUMO po ekzekutohet, progresi rritet |
| COMPLETED | Simulimi mbaroi, rezultatet jane gati |
| FAILED | Ndodhi nje gabim (p.sh. SUMO u rrezua) |
| CANCELLED | Perdoruesi e anuloi simulimin |

## C - Bashkepunimet

- Kur perdoruesi klikon "Ekzekuto", `SimulationController` therret `SimulationService.start_run()`. Sherbimi merr skenarin nga M1 me `get_snapshot()` dhe e dergon te `RunExecutor`.
- `RunExecutor` krijon skedaret me `SumoInputBuilder`, nis SUMO me `SumoTraciEngine` dhe e ekzekuton hap pas hapi.
- Kur simulimi mbaron, `RunEventPublisher` njofton degjuesit. M3 eshte nje nga degjuesit dhe fillon analizen.
- Per riprodhim, faqja web kerkon pozicionet e automjeteve per nje interval kohe.

![M2 - diagrami i sekuences](../diagrams/20-m2-sekuenca.drawio.svg)

## R - Pergjegjesite

**Te dhenat:** simulimet (statusi, progresi, kohet), kopja e skenarit te perdorur, skedaret hyres dhe dales te SUMO-s.

**Sjellja:**
- kthimi i skenarit ne skedare SUMO (rruget, kufizimet, konfigurimi)
- ekzekutimi i SUMO-s ne sfond, me progres dhe anulim
- leximi i rezultateve (udhetimet dhe pozicionet e automjeteve)
- njoftimi i moduleve te tjera kur mbaron simulimi
- dhenia e pozicioneve per riprodhimin ne harte

## I - Nderfaqja

### Sherbimet e ofruara

**Per M3 (nderfaqja `SimulationResultsProvider` dhe njoftimi):**

| Sherbimi | | |
|---|---|---|
| Jep te dhenat e simulimit | *Sintaksa:* | `get_run_info( run_id : str ) : RunInfo` |
| | *Para:* | Simulimi me `run_id` ekziston. |
| | *Pas:* | Kthehen statusi, skenari dhe koha e fillimit/mbarimit. Per krahasimin ne M3, RunInfo permban edhe network_id, duration_s, random_seed dhe flows_hash nga kopja e skenarit te ekzekutuar. |
| Jep udhetimet | *Sintaksa:* | `iter_trip_records( run_id : str ) : Iterator[TripRecord]` |
| | *Para:* | Simulimi eshte COMPLETED. |
| | *Pas:* | Kthehet nje TripRecord per cdo automjet, perfshire ato qe nuk e perfunduan udhetimin. Fusha segment_times mban ciftet e ID-se se segmentit dhe sekondave te kaluara ne te. |
| Regjistro degjues | *Sintaksa:* | `subscribe( listener : SimulationRunListener )` |
| | *Para:* | `listener` nuk eshte null. |
| | *Pas:* | Degjuesi do te marre `on_run_finished( run : RunInfo )` sa here qe mbaron nje simulim. |

**Per nderfaqen e perdoruesit (`SimulationService`):**

| Sherbimi | | |
|---|---|---|
| Nis simulimin | *Sintaksa:* | `start_run( scenario_id : int ) : RunInfo` |
| | *Para:* | Skenari eshte READY. |
| | *Pas:* | Krijohet simulim i ri ne QUEUED dhe fillon ne sfond. |
| Anulo simulimin | *Sintaksa:* | `cancel_run( run_id : str ) : RunInfo` |
| | *Para:* | Simulimi eshte QUEUED ose RUNNING. |
| | *Pas:* | Kthehet RunInfo me gjendjen aktuale. Per QUEUED, anulimi ruhet menjehere. Per RUNNING, RunExecutor merr sinjalin e ndaljes dhe regjistron CANCELLED pasi ndalet simulimi. Klienti kontrollon statusin me get_run_info. |
| Jep riprodhimin | *Sintaksa:* | `get_playback( run_id : str, from_s : int, to_s : int ) : list[PlaybackFrame]` |
| | *Para:* | Simulimi eshte COMPLETED dhe `0 <= from_s < to_s <= kohezgjatja`. |
| | *Pas:* | Kthehen pozicionet e automjeteve ne intervalin `[from_s, to_s)`. |

### Pergjigjet e API-se

Anulimi i pranuar kthen HTTP 202. Statusi mund te jete ende RUNNING.

| Gabimi | HTTP | Shembull |
|---|---|---|
| ValueError | 400 | Intervali i riprodhimit eshte i pavlefshem |
| UnknownRun | 404 | ID-ja e ekzekutimit nuk ekziston |
| RunConflict | 409 | Gjendja nuk lejon anulimin ose riprodhimin |
| SimulationUnavailable | 503 | Rrjeti SUMO nuk mund te lexohet gjate nisjes |

### Sherbimet e kerkuara

- `ScenarioProvider.get_snapshot()` (M1) - merr kopjen e skenarit per simulim.
- Skedari i rrjetit rrugor (`.net.xml`) merret nga konfigurimi i aplikacionit.
- Programi SUMO, i kontrolluar permes TraCI.

## P - Vetite

- Synimi QS-B1 eshte qe 900 s simulim te perfundojne brenda 120 s.
- Cdo simulim ka procesin e vet SUMO, prandaj nese njeri deshton te tjeret vazhdojne.
- Lejohen maksimum 2 simulime njekohesisht.
- E njejta fare e rastesise jep te njejtat rezultate.

## T - Kalimet

![M2 - diagrami i gjendjeve](../diagrams/21-m2-gjendjet.drawio.svg)

| Nga | Ngjarja | Te |
|---|---|---|
| - | start_run | QUEUED |
| QUEUED | fillon puna | PREPARING |
| PREPARING | skedaret gati | RUNNING |
| RUNNING | koha mbaroi | COMPLETED |
| PREPARING / RUNNING | gabim | FAILED |
| QUEUED | cancel() | CANCELLED |
| PREPARING | kerkesa per anulim refuzohet (HTTP 409) | PREPARING |
| RUNNING | cancel() pasi ndalet SUMO | CANCELLED |

## R - Marredheniet

- M2 perdor `ScenarioProvider` te M1.
- M3 perdor `SimulationResultsProvider` te M2 dhe njoftohet nga M2.
- M2 perdor skedarin e rrjetit dhe kontrollon programin SUMO permes TraCI.

## Arsyetimi

Nje alternative ishte qe M2, kur mbaron simulimi, ta therrase direkt `AnalysisService` te M3. Kjo do ta bente M2 te varur nga M3, edhe pse M3 vjen pas tij. Me modelin Observer, M2 njeh vetem nderfaqen `SimulationRunListener` dhe nuk e di kush e degjon. Keshtu M2 mund te testohet edhe pa M3.

SUMO e ekzekutojme permes TraCI dhe jo si program te thjeshte qe e nisim dhe presim te mbaroje. TraCI eshte pak me i ngadalte, por na lejon te tregojme progresin dhe ta anulojme simulimin. `SumoTraciEngine` eshte i fshehur pas nderfaqes `SimulationEngine` (Adapter), keshtu ne teste mund ta zevendesojme me nje motor te rreme.
