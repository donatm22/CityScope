# Initial project setup

This retrospective reconstructs the layout at `d28646a`. The November 15-21 author dates organize the reconstruction. The original snapshot records the files on November 14, 2026.

## Layout

The repository root contained the license and README. The frontend scaffold lived under `frontend/`, alongside a reserved `backend/` directory.

## Running the frontend

From `frontend/`, run `npm ci` to install the locked dependencies and `npm run dev` to start Vite. To check the production build locally, run `npm run build` followed by `npm run preview`.

## Starter screen

The initial React screen in `src/App.jsx` displayed a hero image with the React and Vite logos. Clicking the counter incremented local state. The page also linked to the framework documentation.

## Lint checks

Run `npm run lint` in `frontend/` to invoke Oxlint. The configuration in `.oxlintrc.json` enabled the React and Oxc plugins. A hook rule violation was an error, while the component-export rule emitted a warning and allowed constant exports.

## Backend status

The only tracked file under `backend/` was `.gitkeep`, which kept the directory in Git. This snapshot contains no backend entry point, API routes or database setup.
