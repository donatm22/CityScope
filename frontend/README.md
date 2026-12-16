# CityScope - Frontend

React me Vite. Instalimi dhe nisja jane te [README kryesor](../README.md).

| Folderi | Permbajtja |
|---|---|
| `src/scenarios` | Faqet e M1 |
| `src/simulation` | Faqet e M2 |
| `src/analysis` | Faqet e M3 |
| `src/map` | Harta 3D |
| `src/auth` | Faqja e hyrjes |
| `src/shared` | Pjesa e perbashket: `Layout`, klienti i API-se (`api.js`) |

Faqe e re shtohet me nje rresht `<Route>` ne `src/App.jsx`.

Backend-i thirret me `apiGet` dhe `apiPost`. Rruga shkruhet pa `/api`:

```js
const report = await apiGet(`/analysis/runs/${runId}`)
```

Nese backend-i kthen gabim, hidhet `ApiError` me `status` dhe `message`.

Në `/map`, MapLibre shfaq stilin Positron nga [OpenFreeMap](https://openfreemap.org/).
deck.gl përdor pllakat vektoriale OpenMapTiles të të njëjtit burim për rrugët
dhe ndërtesat 3D. Të dhënat vijnë nga [OpenStreetMap](https://www.openstreetmap.org/copyright).

Në `/login`, formulari kontrollon fushat. FastAPI ende nuk ka endpoint hyrjeje,
model përdoruesi ose mekanizëm sesioni, prandaj butoni i hyrjes është i çaktivizuar.
