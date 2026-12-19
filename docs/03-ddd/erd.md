# Modeli i te dhenave ne SQLite

![Tabelat dhe lidhjet e SQLite](../diagrams/erd.png)

Skema eshte ne [faqen 24 te dokumentimit, seksioni 7.2](../CityScope.pdf#page=24). Vijat e plota tregojne celesat e huaj qe kontrollon SQLite. Vijat e nderprera tregojne lidhjet qe menaxhon aplikacioni.

| Tabela | Ruajtja dhe lidhjet |
|---|---|
| [scenarios](../../backend/cityscope/data/scenarios/scenario_repository.py) | Rrjedhat dhe kufizimet ruhen si JSON ne traffic_flows dhe restrictions. |
| [simulation_runs](../../backend/cityscope/data/simulation/run_repository.py) | Nje skenar ka 0 ose me shume ekzekutime. payload ruan kopjen e skenarit me snapshot.scenario_id. |
| [kpi_reports](../../backend/cityscope/data/analysis/analysis_repository.py) | run_id eshte celesi primar. Per nje ekzekutim ka deri ne nje raport. |
| [scenario_comparisons](../../backend/cityscope/data/analysis/analysis_repository.py) | baseline_run_id dhe variant_run_id referojne kpi_reports.run_id. Nje raport mund te perdoret ne shume krahasime. |
| [auth_users](../../backend/cityscope/data/auth/user_repository.py) | username_key eshte unik. Tabela nuk ka celes te huaj drejt skenareve. |

[Database.connect](../../backend/cityscope/data/database.py) aktivizon kontrollin e celesave te huaj per cdo lidhje.
