# DeSCRIPTR - M1 Dizajni i skenareve

**Anetari:** Bledar Terbunja
**Paketa:** `scenarios`

Moduli M1 e lejon perdoruesin me kriju skenare trafiku: i zgjedh segmentet ne harte, i shton rrjedhat e trafikut edhe kufizimet (mbyllje ose ulje shpejtesie). M1 e kontrollon a esht skenari i sakte para se me shku ne simulim.

## De - Dekompozimi

M1 ndahet ne keto pjese (klasat jane ne [DDD - M1](../03-ddd/m1-skenaret.md)):

- **presentation:** `ScenarioController` edhe faqja e editimit te skenarit
- **business:** `ScenarioService` (fasada e modulit), `Scenario`, `TrafficFlow`, `Restriction` me llojet e veta, `RestrictionFactory`, `ScenarioValidator`
- **data:** `ScenarioRepository`

## S - Gjendjet dhe kalimet

| Gjendja | Kuptimi |
|---|---|
| DRAFT | Skenari po editohet, s'mundet me u ekzekutu |
| READY | Skenari u validu edhe mundet me u ekzekutu |
| ARCHIVED | Skenari nuk perdoret ma, vetem lexohet |

![M1 - diagrami i gjendjeve](../diagrams/11-m1-gjendjet.drawio.svg)

| Prej | Ngjarja | Te |
|---|---|---|
| - | krijo ose derivo | DRAFT |
| DRAFT | valido pa gabime | READY |
| READY | cdo editim | DRAFT |
| DRAFT / READY | arkivo | ARCHIVED |

## C - Bashkepunimet

- Kur perdoruesi e shton nje mbyllje, `ScenarioController` e thirr `ScenarioService`, i cili e krijon kufizimin me `RestrictionFactory` edhe e ruan me `ScenarioRepository`.
- Kur perdoruesi e shtyp "Valido", `ScenarioService` e thirr `ScenarioValidator`. Validuesi e perdor `RoadNetworkService` (common) per me kontrollu segmentet edhe rruget.
- Kur M2 e nis nje simulim, e thirr `get_snapshot()` edhe e merr nje kopje te skenarit.
- M3 e thirr `get_summary()` per emrin e skenarit gjate krahasimit.

![M1 - diagrami i sekuences](../diagrams/10-m1-sekuenca.drawio.svg)

## R - Pergjegjesite

**Te dhenat:** skenaret, rrjedhat e trafikut edhe kufizimet.

| Pjesa | Pergjegjesite |
|---|---|
| ScenarioController | Merr kerkesat prej faqes web edhe ia jep `ScenarioService`-it. |
| ScenarioService | Krijimi, editimi, arkivimi edhe derivimi i skenareve; shtimi e heqja e rrjedhave dhe kufizimeve; i jep kopjen e skenarit modulit M2 edhe M3. |
| ScenarioValidator | Kontrollon: kohezgjatja 60-3600 s; se paku nje rrjedhe; segmentet ekzistojne; koha e kufizimit brenda skenarit; kufizimet ne te njejtin segment s'mbivendosen; mbas mbylljes cdo rrjedhe ka hala rruge. |
| RestrictionFactory | E krijon llojin e duhur te kufizimit (mbyllje ose ulje shpejtesie). |
| ScenarioRepository | I ruan edhe i lexon skenaret ne baze. |

## I - Nderfaqet

Nese nje para-kusht nuk plotesohet, metoda e hedh `ValueError` (perjashtim i Python-it).

### Sherbimet e ofruara

**Per M2 dhe M3 (nderfaqja `ScenarioProvider`):**

| Sherbimi | | |
|---|---|---|
| Jep kopjen e skenarit | *Sintaksa:* | `get_snapshot( scenario_id : int ) : ScenarioSnapshot` |
| | *Para:* | Skenari me `scenario_id` ekziston edhe esht READY. |
| | *Pas:* | Kthehet nje kopje e skenarit qe s'ndryshon ma. Skenari nuk ndryshon. |
| Jep permbledhjen e skenarit | *Sintaksa:* | `get_summary( scenario_id : int ) : ScenarioSummary` |
| | *Para:* | Skenari me `scenario_id` ekziston. |
| | *Pas:* | Kthehen emri edhe statusi i skenarit. |

**Per nderfaqen e perdoruesit (`ScenarioService`):**

| Sherbimi | | |
|---|---|---|
| Krijo skenar | *Sintaksa:* | `create_scenario( name : str, duration_s : int, seed : int ) : Scenario` |
| | *Para:* | `name` s'esht bosh edhe `60 <= duration_s <= 3600`. |
| | *Pas:* | Krijohet skenar i ri ne DRAFT pa rrjedha dhe pa kufizime. |
| Shto rrjedhe | *Sintaksa:* | `add_flow( scenario_id : int, spec : FlowSpec ) : TrafficFlow` |
| | *Para:* | Skenari s'esht ARCHIVED; origjina dhe destinacioni jane segmente qe ekzistojne. |
| | *Pas:* | Rrjedha shtohet ne skenar; skenari kalon ne DRAFT. |
| Shto kufizim | *Sintaksa:* | `add_restriction( scenario_id : int, spec : RestrictionSpec ) : Restriction` |
| | *Para:* | Skenari s'esht ARCHIVED; segmenti ekziston; `0 <= start_s < end_s <= duration_s`. |
| | *Pas:* | Kufizimi shtohet ne skenar; skenari kalon ne DRAFT. |
| Valido skenarin | *Sintaksa:* | `validate( scenario_id : int ) : ValidationReport` |
| | *Para:* | Skenari s'esht ARCHIVED. |
| | *Pas:* | Nese s'ka gabime skenari bohet READY; perndryshe mbetet DRAFT edhe kthehet lista e gabimeve. |
| Krijo variant | *Sintaksa:* | `derive_variant( scenario_id : int, name : str ) : Scenario` |
| | *Para:* | Skenari ekziston edhe `name` s'esht bosh. |
| | *Pas:* | Krijohet skenar i ri ne DRAFT me te njejtat rrjedha, kohezgjatje edhe fare. |

### Sherbimet e kerkuara

- `RoadNetworkService.get_segment()` (common) - kontrollon a ekziston segmenti.
- `RoadNetworkService.has_route()` (common) - kontrollon a ka rrjedha rruge edhe kur segmenti esht i mbyllun.

### Udhezime per perdorim

- Skenari duhet me u validu (`validate`) para se me u dergu ne simulim. Cdo ndryshim mbas validimit e kthen ne DRAFT, prandaj duhet me u validu prape.
- M2 edhe M3 e perdorin vetem `ScenarioProvider`. Nuk duhet me i lexu tabelat e M1 direkt.
- Varianti krijohet gjithmone me `derive_variant`, qe me pas te njejten fare si skenari baze; perndryshe krahasimi s'ka kuptim.

## P - Vetite

- Synimi eshte qe validimi i skenarit te zgjase me pak se nje sekonde.
- Skenari i pavlefshem s'arrin kurre te simulimi, sepse `get_snapshot` punon vetem per skenare READY.
- Lloj i ri kufizimi shtohet me nje klase te re edhe nje regjistrim ne `RestrictionFactory`.

## R - Marredheniet

- M1 e perdor `common` (RoadNetworkService).
- M2 dhe M3 e perdorin `ScenarioProvider` te M1.
- M1 s'varet prej M2 dhe M3, prandaj mundet me u ndertu i pari.

## Arsyetimi

Ne fillim menduam qe M2 ta lexoje skenarin direkt prej bazes. Kjo do te ishte ma e thjeshte, por atehere M2 do te varej prej tabelave te M1 edhe cdo ndryshim ne to do ta prishte M2. Prandaj M1 e jep vetem nje kopje te skenarit permes `get_snapshot()` - kjo esht **fshehja e informacionit** edhe **percim i ulet**. Kopja ka edhe nje perparesi tjeter: nese perdoruesi e ndryshon skenarin ma vone, rezultatet e simulimeve te vjetra s'ndryshojne.

Per kufizimet e perdorim `RestrictionFactory` ne vend qe `ScenarioService` me i kriju vete `DirectionClosure` ose `SpeedReduction` me `if`. Keshtu kur shtojme nje lloj te ri kufizimi (p.sh. mbyllje korsie), e ndryshojme vetem fabriken edhe shtojme nje klase te re (**ndryshueshmeria**). Validimi esht ne klase te vecante (`ScenarioValidator`) qe `ScenarioService` me mbet i vogel edhe me **kohezion te larte**.
