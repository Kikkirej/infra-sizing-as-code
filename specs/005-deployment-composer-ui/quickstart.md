# Quickstart: Deployment Composer UI

**Feature**: `005-deployment-composer-ui` | **Date**: 2026-05-31

## Prerequisites

- Docker and Docker Compose installed
- SSH agent running (for git push from within containers; same as web-editor)
- Repository cloned locally

## Starting the Full Stack

```bash
docker compose up --build
```

This starts all five services:
- **traefik** — reverse proxy on `http://localhost:8080`
- **heimdall** — dashboard at `http://localhost:8080/`
- **web-editor frontend** — at `http://localhost:8080/editor`
- **web-editor backend** — at `http://localhost:8080/editor/api`
- **deployment-composer frontend** — at `http://localhost:8080/composer`
- **deployment-composer backend** — at `http://localhost:8080/composer/api`

> The Heimdall dashboard arrives pre-configured with tiles for the Web Editor and Deployment Composer. No manual tile setup is needed. The configuration is stored in `infra/heimdall/config/` and committed to the repository.

## Local Development (without Docker)

### Deployment Composer Backend

```bash
cd src/deployment-composer/backend
pip install -r requirements.txt
REPO_ROOT=$(pwd)/../../.. uvicorn main:app --reload --port 8001
```

API available at `http://localhost:8001/api`.

### Deployment Composer Frontend

```bash
cd src/deployment-composer/frontend
npm install
npm run dev
```

Dev server at `http://localhost:5174` (proxies `/api` to `http://localhost:8001/api`).

## Running Tests

### Backend

```bash
cd src/deployment-composer/backend
pytest
```

### Frontend

```bash
cd src/deployment-composer/frontend
npm run test:unit
```

## Creating Your First Deployment

1. Navigate to `http://localhost:8080/composer` (or `http://localhost:5174` in dev mode).
2. Click **New Deployment**, enter a name (e.g., `acme-crm-prod`), and click **Create**.
3. **Step 1 — Selection**: Browse the infra catalogue, expand a product → size → flavour, and click **Add** to include components in your deployment. Repeat for any additional flavours.
4. Click **Continue to Fine-tuning**.
5. **Step 2 — Fine-tuning**: For each component, edit the sizing values. For dynamic formula fields, fill in the variable inputs; the resolved value updates in real time.
6. Once all formula fields are resolved (the status indicator turns green), click **Continue to Export**.
7. **Step 3 — Export**: Enter your name in `Surname, Firstname` format and optional notes. Click **Export**.
8. The deployment JSON in `deployments/acme-crm-prod.json` is updated to `"status": "export"` and committed. The next CI run will produce `output/acme-crm-prod-v1.pdf`.

## Triggering a CI PDF Build Manually

```bash
# GitHub Actions
gh workflow run build.yml

# GitLab CI
git push  # triggers the pipeline automatically
```

The `deployment-pdf` job finds all `deployments/*.json` with `"status": "export"` and builds a PDF for each.

## Reverting an Export

To return a deployment to draft (e.g., to make further edits):

1. Open the deployment in the Deployment Composer.
2. Click **Revert to Draft** in the Export view.

Or via the API:

```bash
curl -X POST http://localhost:8080/composer/api/deployments/acme-crm-prod/revert
```

The `export_version` is preserved; the next export will increment it to `2`.

## Key File Locations

| Purpose | Path |
|---------|------|
| Deployment JSON files | `deployments/` |
| Deployment Composer backend source | `src/deployment-composer/backend/` |
| Deployment Composer frontend source | `src/deployment-composer/frontend/` |
| Deployment AsciiDoc renderer | `src/deployment_renderer.py` |
| Deployment build script | `build_deployment.py` |
| CI script (shared) | `scripts/build-deployment-pdfs.sh` |
| Heimdall config volume | `infra/heimdall/config/` (bind-mounted; see runbook for bootstrap) |
| Generated PDFs (CI artifacts) | `output/<name>-v<version>.pdf` |
