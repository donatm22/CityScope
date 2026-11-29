# Kerkesa 1 - Modeli konceptual

**Projekti:** CityScope
**Grupi:** Bledar Terbunja, Donat Mustafa, Jon Kovaci

## 1. Hyrje

Ne modelin konceptual kemi vendos konceptet kryesore te CityScope: rruget ne qender te Prishtines, skenaret qe i krijon perdoruesi, simulimet qe i ekzekuton SUMO dhe rezultatet qe dalin nga simulimi. Modeli tregon gjendjen e ketyre koncepteve dhe te dhenat qe hyjne ne program (rrjeti rrugor, skenari) ose dalin prej tij (udhetimet, treguesit, krahasimi). Klasat e programit si kontrolleret apo repository-t nuk jane ketu.

Emrat e klasave dhe atributeve i kemi lan ne anglisht se te njejtit emra do i perdorim edhe ne kod.

Konceptet sipas moduleve:

| Moduli | Konceptet |
|---|---|
| E perbashket | RoadSegment |
| M1 - Dizajni i skenareve | Scenario, TrafficFlow, Restriction, DirectionClosure, SpeedReduction |
| M2 - Simulimi dhe riprodhimi | SimulationRun, VehicleTrip |
| M3 - Analiza dhe krahasimi | KpiReport, ScenarioComparison |

## 2. Diagrami i klasave

![Modeli konceptual](../diagrams/01-modeli-konceptual.drawio.svg)

Emrat e asociacioneve jane folje (fraza veprore) si ne ligjeraten 3, edhe shigjeta ▸ mbas emrit tregon nga ana lexohet (p.sh. "Scenario permban ▸ TrafficFlow"). Vlerat mbas `=` jane vlerat fillestare, p.sh. nje skenar i ri esht DRAFT dhe zgjat 900 sekonda.

## 3. Pershkrimi i klasave

### RoadSegment (segment rrugor)

Eshte nje pjese e rruges mes dy kryqezimeve, ne nje drejtim. Segmentet i marrim nga OpenStreetMap dhe te gjitha bashk e bejne rrjetin rrugor te qendres. Nje rruge me dy kahe si Agim Ramadani ka dy segmente per cdo bllok, nje per secilin drejtim, keshtu qe mundemi me mbyll vetem nje drejtim.

| Atributi | Kuptimi |
|---|---|
| edgeId | ID e segmentit ne rrjetin e SUMO-s |
| streetName | Emri i rruges nga OSM |
| fromJunction, toJunction | Kryqezimi ku fillon edhe ku mbaron segmenti (keto tregojne drejtimin) |
| lengthM | Gjatesia ne metra |
| laneCount | Sa korsi ka |
| speedLimitKmh | Kufiri i shpejtesise |
| geometry | Pikat (gjatesi/gjeresi) per me e vizatu ne harte |

### Scenario (skenar)

Nje skenar "cka ndodh nese" qe e krijon perdoruesi. Statusi esht DRAFT derisa editohet, READY kur e kalon validimin dhe ARCHIVED kur nuk perdoret ma. Fara e rastesise (`randomSeed`) e bon qe i njejti skenar me dhan gjithmone te njejtat rezultate. Nje skenar mundet me u **derivu nga** nje skenar tjeter, p.sh. varianti "Mbyllja e Agim Ramadanit" derivohet nga "Trafiku normal" edhe ka te njejtat rrjedha e te njejten fare.

Kufizim: skenari bohet READY vetem nese ka se paku nje rrjedhe trafiku.

### TrafficFlow (rrjedhe trafiku)

Tregon sa automjete ne ore (`vehiclesPerHour`) te nje klase (veture, autobus, kamion) shkojne prej nje segmenti origjine te nje segment destinacion, prej sekondes `beginS` deri te `endS`. Te gjitha rrjedhat e skenarit bashk jane kerkesa per trafik.

### Restriction (kufizim) - abstrakte

Nje ndryshim ne nje segment qe vlen vetem prej sekondes `startS` deri te `endS`, me nje arsye (p.sh. "punime"). Jane dy lloje:

- **DirectionClosure** - mbyllja e nje drejtimi. Automjetet nuk mujne me hy ne segment, pervec klasave qe jane te perjashtuara (`exemptClasses`, p.sh. autobusat). Shembulli jone eshte mbyllja e nje drejtimi te Agim Ramadanit prej sekondes 60 deri ne 540.
- **SpeedReduction** - kufiri i shpejtesise ndrrohet me `newSpeedLimitKmh`.

Kufizimet: `0 <= startS < endS <= durationS` e skenarit; dy kufizime ne te njejtin segment s'guxojne me u mbivendos ne kohe; nje mbyllje nuk duhet me lan asnje rrjedhe pa rruge.

### SimulationRun (ekzekutim simulimi)

Nje ekzekutim i skenarit ne SUMO. Skenari mundet me u ekzekutu disa here, prandaj cdo ekzekutim e ka numrin e vet (`runNumber`). Statusi shkon QUEUED → PREPARING → RUNNING edhe perfundon COMPLETED, FAILED ose CANCELLED. `simulatedTimeS` tregon sa sekonda jane simulu deri tash (per progresin).

### VehicleTrip (udhetim automjeti)

Rezultati per nje automjet ne simulim: kur u nis (`departS`), kur arriti (`arrivalS`), sa e gjate ishte rruga, koha e udhetimit, koha e humbur ne trafik (`timeLossS`) edhe sa qendroi ne vend (`waitingTimeS`). `finished = false` dmth automjeti ishte hala ne rruge kur mbaroi simulimi, kjo ndodh shpesh kur ka mbyllje. Udhetimi **kalon neper** nje ose ma shume segmente.

### KpiReport (raporti i treguesve)

Treguesit e nje simulimi te perfunduar, qe llogariten prej udhetimeve te tij:

| Atributi | Kuptimi |
|---|---|
| averageSpeedKmh | Shpejtesia mesatare (distanca totale / koha totale) |
| averageTravelTimeS | Koha mesatare e udhetimit |
| averageTimeLossS | Koha mesatare e humbur ne trafik |
| averageWaitingTimeS | Koha mesatare qe automjeti rri ne vend |
| completedTrips, unfinishedTrips | Sa udhetime perfunduan edhe sa jo |
| totalVehicleKm | Kilometrat totale te te gjitha automjeteve |

### ScenarioComparison (krahasim skenaresh)

Krahason raportin e skenarit **baze** (trafiku normal) me raportin e **variantit** (me mbyllje). Ruan ndryshimin ne perqindje te shpejtesise, kohes se udhetimit edhe kohes se humbur. `comparability` tregon a ka kuptim krahasimi: FULL (i njejti rrjet, kohezgjatje, fare dhe rrjedha), WITH_WARNINGS (rrjedhat ndryshojne) ose NOT_COMPARABLE (rrjeti ose kohezgjatja jane ndryshe).

### Tipet e numeruara (enumeracionet)

Keto jane tipe te atributeve, prandaj s'i kemi vizatu si klasa:

| Tipi | Vlerat |
|---|---|
| ScenarioStatus | DRAFT, READY, ARCHIVED |
| RunStatus | QUEUED, PREPARING, RUNNING, COMPLETED, FAILED, CANCELLED |
| VehicleClass | CAR, BUS, TRUCK |
| Comparability | FULL, WITH_WARNINGS, NOT_COMPARABLE |

## 4. Marredheniet (asociacionet)

| Asociacioni | Multipliciteti | Lexohet | Lloji |
|---|---|---|---|
| Scenario *permban* TrafficFlow | 1 - 0..* | nje skenar ka 0 ose ma shume rrjedha | kompozim |
| Scenario *permban* Restriction | 1 - 0..* | nje skenar ka 0 ose ma shume kufizime | kompozim |
| Scenario *derivohetNga* Scenario | 0..* - 0..1 | varianti derivohet prej nje skenari baze | asociacion |
| TrafficFlow *nisetNga* RoadSegment | 0..* - 1 | cdo rrjedhe niset prej nje segmenti | asociacion |
| TrafficFlow *shkonTe* RoadSegment | 0..* - 1 | cdo rrjedhe shkon te nje segment | asociacion |
| Restriction *zbatohetNe* RoadSegment | 0..* - 1 | cdo kufizim vlen per nje segment | asociacion |
| Scenario *ekzekutohetSi* SimulationRun | 1 - 0..* | skenari ekzekutohet 0 ose ma shume here | asociacion |
| SimulationRun *prodhon* VehicleTrip | 1 - 0..* | simulimi i prodhon udhetimet e automjeteve | kompozim |
| VehicleTrip *kalonNeper* RoadSegment | 0..* - 1..* | cdo udhetim kalon neper nje ose ma shume segmente | asociacion |
| SimulationRun *permblidhetNe* KpiReport | 1 - 0..1 | simulimi i perfunduar ka nje raport KPI | asociacion |
| ScenarioComparison *krahasonBazen* KpiReport | 0..* - 1 | krahasimi e merr raportin e skenarit baze | agregim |
| ScenarioComparison *krahasonVariantin* KpiReport | 0..* - 1 | krahasimi e merr raportin e variantit | agregim |
| DirectionClosure, SpeedReduction → Restriction | - | jane lloje kufizimesh | trashegimi |

Rrjedhat edhe kufizimet nuk ekzistojne pa skenarin, prandaj i kemi bo kompozim. Raportet KPI ekzistojne edhe pa krahasimin, edhe nje raport mundet me u perdor ne shume krahasime, prandaj krahasimi esht agregim.

## 5. Kontrolli i kerkeses

- 10 klasa, te gjitha me atribute
- cdo asociacion ka emer edhe multiplicitet ne te dy anet
- trashegimi (Restriction → DirectionClosure, SpeedReduction), agregim (ScenarioComparison - KpiReport) dhe kompozim (Scenario - TrafficFlow, Restriction; SimulationRun - VehicleTrip)
- konceptet e cdo moduli jane ne model (tabela ne pjesen 1)
