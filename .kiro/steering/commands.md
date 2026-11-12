---
inclusion: always
---

# Build, Test, and Lint Commands

## Backend

```bash
# Run the server
bin/artanis -c env/conf/artanis.properties server
python -m artanis -c env/conf/artanis.properties server

# Linting / formatting
black src/ ecf/           # 100-char line length, Python 3.14 target
isort src/ ecf/           # import sorting
mypy src/                 # strict type checking (excludes fastapi/starlette/sqlalchemy/uvloop)
```

## Frontend (run from `frontend/` directory)

```bash
npm install
npm run dev        # Vite dev server on port 5173
npm run build      # Production build -> src/artanis/asgi/templates/frontend/
npm run test       # Vitest
npm run preview    # Preview production build
```

## OpenAPI Template (run from `templates/` directory)

```bash
npm install
npm run build      # Build OpenAPI client -> src/artanis/asgi/templates/openapi
```
