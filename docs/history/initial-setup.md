# Initial project setup

This retrospective reconstructs the layout at `d28646a`. The November 15-21 author dates organize the reconstruction. The original snapshot records the files on November 14, 2026.

## Layout

The repository root contained the license and README. The frontend scaffold lived under `frontend/`, alongside a reserved `backend/` directory.

## Running the frontend

From `frontend/`, run `npm ci` to install the locked dependencies and `npm run dev` to start Vite. To check the production build locally, run `npm run build` followed by `npm run preview`.

## Starter screen

The initial React screen in `src/App.jsx` displayed a hero image with the React and Vite logos. Clicking the counter incremented local state. The page also linked to the framework documentation.
