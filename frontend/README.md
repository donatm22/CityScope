# CityScope - Frontend

React me Vite. Instalimi dhe nisja jane te [README kryesor](../README.md).

| Rruga | Faqja |
|---|---|
| `/` | Faqja kryesore |
| `/app` | Harta me dy panele: skenari majtas, masat dhe rezultatet djathtas |
| `/app?demo=agim-ramadani` | E krijon dhe e nis demon e Agim Ramadanit |
| `/app` > Ndihme, ose tasti `?` | Shpjegon si perdoret harta |
| `/login` | Hyrja, kur backend-i e ka `CITYSCOPE_AUTH_SECRET` |

| Folderi | Permbajtja |
|---|---|
| `src/landing` | Faqja kryesore |
| `src/dashboard` | E bashkon harten me panelet e moduleve |
| `src/scenarios` | M1: skenari, trafiku, mbylljet dhe ruajtja automatike |
| `src/simulation` | M2: nisja e simulimeve dhe luajtja e veturave |
| `src/analysis` | M3: rezultatet dhe krahasimi |
| `src/map` | Harta 3D dhe rruget |
| `src/auth` | Faqja e hyrjes |
| `src/shared` | Pjesa e perbashket: butonat, shiritat dhe klienti i API-se (`api.js`) |

## Si punon nje simulim

1. Cdo ndryshim ruhet vet me `PUT /scenarios/{id}/design` dhe pastaj validohet.
2. Butoni Simulo i nis dy simulime: skenarin dhe te njejtin trafik pa masa. Nese
   trafiku nuk ka ndryshuar, simulimi pa masa perdoret prape.
3. Kur mbarojne te dy, krahasimi hapet vet dhe veturat luhen ne harte.

Simulimet e fundit te cdo skenari mbahen mend ne `localStorage`.

## API

Backend-i thirret me `apiGet`, `apiPost` dhe `apiPut`. Rruga shkruhet pa `/api`:

```js
const report = await apiGet(`/analysis/runs/${runId}`)
```

Nese backend-i kthen gabim, hidhet `ApiError` me `status` dhe `message`. Pas hyrjes,
tokeni i dergohet vet cdo kerkese.

## Harta

MapLibre e shfaq stilin Positron nga [OpenFreeMap](https://openfreemap.org/) me ngjyrat
tona (`cityStyle.js`). deck.gl i vizaton ndertesat 3D nga i njejti burim. Rruget qe
mund te klikohen vijne nga rrjeti SUMO. Te dhenat vijne nga
[OpenStreetMap](https://www.openstreetmap.org/copyright).

`src/landing/preview.json` ka dy simulime te regjistruara me SUMO: trafiku i pasdites dhe
i njejti trafik me nje pjese te Agim Ramadanit te mbyllur.
