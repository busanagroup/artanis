---
inclusion: fileMatch
fileMatchPattern: 'frontend/**/*.{tsx,ts,css,scss}'
---

# Frontend Code Conventions

## Tech Stack

- **Framework**: React 19 with TanStack Start
- **Routing**: TanStack Router v1, file-based under `frontend/src/routes/`
- **Data fetching**: TanStack Query v5 + Axios (`frontend/src/services/http/`)
- **UI**: Kendo UI React (primary) + Ant Design (antd)
- **State**: React Query for server state, store in `frontend/src/store/`
- **Build**: Vite, output to `src/artanis/asgi/templates/frontend/` (served by StaticSubsystem)

## Commands (run from `frontend/` directory)

```bash
npm install
npm run build      # Production build
npm run test       # Vitest
npm run preview    # Preview production build
```

## Build Output

The production build outputs to `src/artanis/asgi/templates/frontend/` and is served by the backend's StaticSubsystem. Always run `npm run build` after frontend changes that need to be served by the backend.