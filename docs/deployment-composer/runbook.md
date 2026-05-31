# Deployment Composer — Runbook

## Full Stack Quickstart

```bash
docker compose up --build
```

Services come up behind Traefik on a single port:

| URL | Service |
|-----|---------|
| `http://localhost:8080/` | Heimdall dashboard |
| `http://localhost:8080/editor` | Web Editor frontend |
| `http://localhost:8080/composer` | Deployment Composer frontend |

## Local Development (Bypass Traefik)

Create `docker-compose.override.yml` (already git-ignored) to expose direct ports:

```yaml
services:
  backend:
    ports:
      - "8000:8000"
  frontend:
    ports:
      - "5173:5173"
  composer-backend:
    ports:
      - "8001:8001"
  composer-frontend:
    ports:
      - "5174:5174"
```

Then run individual services:

```bash
# Backend only (requires REPO_ROOT to point to repo root)
cd src/deployment-composer/backend
REPO_ROOT=$(git rev-parse --show-toplevel) uvicorn main:app --reload --port 8001

# Frontend only
cd src/deployment-composer/frontend
npm install
npm run dev   # available at http://localhost:5174/composer/
```

## Heimdall Tile Bootstrap (One-Time Setup)

Heimdall stores its configuration in an SQLite database inside the `/config` volume. To pre-seed this for a fresh repository:

1. Temporarily expose Heimdall directly:
   ```bash
   docker compose run --rm -p 8888:80 heimdall
   ```
2. Open `http://localhost:8888`, navigate to the application list, and add:
   - **Web Editor**: URL `/editor`, any icon
   - **Deployment Composer**: URL `/composer`, any icon
3. Stop the container.
4. Copy the resulting config directory:
   ```bash
   docker compose cp heimdall:/config ./infra/heimdall/config
   ```
5. Commit `infra/heimdall/config/` to the repository.

After this one-time step, all subsequent `docker compose up` runs start with the committed configuration.

## Formula Syntax Reference

Dynamic sizing fields use `{variable_name}` placeholders within arithmetic expressions:

| Syntax | Example | Description |
|--------|---------|-------------|
| `{var}` | `{users}` | Variable placeholder — prompts for numeric input |
| `+`, `-`, `*`, `/` | `{users} * 0.5` | Arithmetic operators |
| `()` | `({users} + 10) / 2` | Grouping |

**Rules**:
- All variable inputs must be numeric.
- The resolved result must be a positive, finite number.
- Zero and negative results are error states and block export.

**Frontend**: Uses `mathjs.evaluate()` for real-time resolution within 1 second.
**Backend (export validation)**: Uses a whitelisted Python AST evaluator — no `eval` of untrusted input.

## CI PDF Artifact Retrieval

After a successful export and CI run:

- **GitHub Actions**: Download from the `deployment-documents` artifact in the workflow run.
- **GitLab CI**: Download from the `deployment-pdf` job artifact.

PDFs are named `output/<deployment-name>-v<export_version>.pdf`. Previous versions are not overwritten — each export version produces a distinct file.
