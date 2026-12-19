# DDD - M1 Dizajni i skenareve

**Anetari:** Bledar Terbunja
**Paketat:** `presentation.scenarios`, `business.scenarios`, `data.scenarios`
**Modelet e projektimit:** Factory (RestrictionFactory), Facade (ScenarioService)

## 1. Diagrami i klasave

![M1 - diagrami i klasave](../diagrams/12-m1-klasat.drawio.svg)

## 2. DeSCRIPTR-PAID

**De - Dekompozimi**

| Klasa | Shtresa | Detyra |
|---|---|---|
| ScenarioController | presentation | Merr kerkesat prej faqes web edhe e thirr ScenarioService |
| ScenarioService | business | Klasa kryesore e modulit, e implementon ScenarioProvider |
| Scenario | business | Skenari me rrjedhat, kufizimet edhe statusin |
| ScenarioStatus | business | Enumeracion: DRAFT, READY, ARCHIVED |
| TrafficFlow | business | Nje rrjedhe trafiku |
| Restriction | business | Klase abstrakte per kufizimet |
| DirectionClosure, SpeedReduction | business | Llojet e kufizimeve |
| RestrictionFactory | business | E krijon llojin e duhur te kufizimit |
| ScenarioValidator | business | Kontrollon a esht skenari i sakte |
| ScenarioRepository | data | I ruan edhe i lexon skenaret prej bazes |

**S - Gjendjet dhe kalimet:** `Scenario` e ka statusin DRAFT, READY ose ARCHIVED (diagrami ne SAD). Cdo metode qe e ndryshon skenarin e kthen statusin ne DRAFT. Vetem `mark_ready()`, qe e thirr `validate()` kur s'ka gabime, e bon READY.

**C - Bashkepunimet:** shih diagramin e sekuences ne [DeSCRIPTR-in e SAD-it](../02-sad/descriptr-m1-skenaret.md). ScenarioService e perdor RestrictionFactory per me kriju kufizimin, ScenarioValidator per validim edhe ScenarioRepository per ruajtje.

**R - Pergjegjesite**

| Klasa | Pergjegjesite |
|---|---|
| Scenario | I mban te dhenat e skenarit edhe e kthen ne DRAFT mbas cdo ndryshimi |
| Restriction | E di a esht aktiv ne nje sekonde (`is_active_at`) |
| RestrictionFactory | E krijon `DirectionClosure` ose `SpeedReduction` sipas llojit |
| ScenarioValidator | I kontrollon rregullat edhe e kthen listen e gabimeve |

**I - Nderfaqet:** metodat publike me tipet jane ne diagramin e klasave; ma te rendesishmet pershkruhen ne op-specs ma poshte.

**P - Vetite:** ScenarioService s'mban gjendje, prandaj mundet me u perdor prej shume kerkesave njekohesisht. Synimi eshte qe validimi i skenarit te zgjase me pak se nje sekonde.

**R - Marredheniet:** ScenarioService e implementon ScenarioProvider edhe e perdor RestrictionFactory, ScenarioValidator dhe ScenarioRepository. DirectionClosure dhe SpeedReduction e trashegojne Restriction. Scenario i permban (kompozim) TrafficFlow edhe Restriction.

**P - Paketimi dhe implementimi**

- Te gjitha klasat e `business` jane ne `cityscope/business/scenarios/`; kontrolleri ne `presentation/scenarios/`, repository ne `data/scenarios/`.
- Jashte paketes duken vetem `ScenarioProvider`, `ScenarioService`, `ScenarioSnapshot` edhe `ScenarioSummary`. Klasat tjera jane te brendshme (ne Python i shenojme me `_` ose s'i eksportojme ne `__init__.py`).
- Atributet jane private (`-` ne diagram); ndryshohen vetem permes metodave.
- `ScenarioSnapshot` esht `@dataclass(frozen=True)`, qe mos me u ndryshu mbasi krijohet.

**A - Algoritmet**

Kontrolli "a ka rrjedha rruge mbas mbylljes": per cdo rrjedhe, ScenarioValidator e thirr `RoadNetworkService.has_route(origjina, destinacioni, segmentet_e_mbyllura)`, e cila bon kerkim ne gjeresi (BFS) ne grafin e rrugeve pa segmentet e mbyllura. Nese s'gjen rruge, shtohet gabimi "rrjedha X s'ka rruge".

## 3. Op-specs

### RestrictionFactory.create(spec : RestrictionSpec) : Restriction

| | |
|---|---|
| Klasa | RestrictionFactory |
| Pershkrimi | E krijon nje kufizim sipas llojit ne `spec` |
| Parametrat | `spec` - lloji (DIRECTION_CLOSURE ose SPEED_REDUCTION), segmenti, fillimi, mbarimi |
| Kthen | Restriction |
| Para-kushti | Lloji esht i njohun |
| Pas-kushti | Kthehet objekt DirectionClosure ose SpeedReduction me te dhenat prej `spec` |

### ScenarioService.add_restriction(scenario_id : int, spec : RestrictionSpec) : Restriction

| | |
|---|---|
| Klasa | ScenarioService |
| Pershkrimi | E shton nje kufizim ne skenar, p.sh. mbylljen e Agim Ramadanit prej 60 deri 540 s |
| Para-kushti | Skenari ekziston edhe s'esht ARCHIVED; segmenti ekziston; `0 <= start_s < end_s <= duration_s` |
| Pas-kushti | Skenari ka nje kufizim ma shume; statusi esht DRAFT; ndryshimi esht ruajt |

### ScenarioService.validate(scenario_id : int) : ValidationReport

| | |
|---|---|
| Klasa | ScenarioService |
| Pershkrimi | E kontrollon skenarin me ScenarioValidator |
| Para-kushti | Skenari ekziston edhe s'esht ARCHIVED |
| Pas-kushti | Nese s'ka gabime, statusi esht READY. Perndryshe statusi mbetet DRAFT edhe kthehet lista e gabimeve |

### ScenarioService.get_snapshot(scenario_id : int) : ScenarioSnapshot

| | |
|---|---|
| Klasa | ScenarioService (nderfaqja ScenarioProvider) |
| Pershkrimi | I jep M2 nje kopje te skenarit per simulim |
| Para-kushti | Skenari ekziston edhe esht READY |
| Pas-kushti | Kthehet nje kopje qe s'ndryshon; skenari origjinal s'ndryshon |
