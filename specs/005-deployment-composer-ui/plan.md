# Implementation Plan: Deployment Composer UI

**Branch**: `005-deployment-composer-ui` | **Date**: 2026-05-31 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/005-deployment-composer-ui/spec.md`

## Summary

Add a Deployment Composer application — a new Vue 3 frontend + FastAPI backend pair — that enables sizing engineers to compose named deployment documents from existing infra flavours, fine-tune component values and formula variables for a specific customer scenario, and export them as versioned, CI-generated PDFs. All deployment state is stored as JSON files in a new `deployments/` directory at the repository root and committed to Git. A Traefik reverse proxy consolidates all services (Web Editor, Deployment Composer, and a Heimdall dashboard landing page) onto a single host port using path-based routing.

## Technical Context

**Language/Version**: Python 3.11 (backend); JavaScript / Vue 3.4 (frontend)

**Primary Dependencies**:
- Backend: FastAPI 0.111, Pydantic ≥2.7, GitPython 3.1.50, uvicorn 0.29 (all reused from web-editor; no new Python packages)
- Frontend: Vue 3, Pinia 2, Vue Router 4 (new), Vite 5, Vitest, axios (Vue Router is the only new JS dependency relative to the web-editor)
- Infrastructure: Traefik v3 (new container), Heimdall linuxserver/heimdall (new container)
- CI: asciidoctor-pdf (already in the build Docker image)

**Storage**: JSON files in `deployments/` at repository root, tracked in Git. No database.

**Testing**: pytest + httpx (backend); vitest (frontend)

**Target Platform**: Linux (Docker Compose); single host port via Traefik

**Project Type**: New standalone web-service pair (deployment-composer backend + frontend) + gateway (Traefik) + dashboard (Heimdall)

**Performance Goals**: Formula variable resolution displayed within 1 second (SC-006, client-side computation); Heimdall visible within 3 seconds of the stack being healthy (SC-005)

**Constraints**:
- Single host port exposed externally (FR-017)
- No authentication or multi-tenancy scope in v1
- Formula syntax: `{variable_name}` placeholders within arithmetic expressions using `+`, `-`, `*`, `/`, and parentheses; all variable inputs are numeric; non-positive or non-numeric result is an error state (FR-009)
- Deployment name validation: `^[A-Za-z0-9._-]+$` (FR-001)
- Author validation: same regex as versioning — semicolon-separated `Surname, Firstname` tokens (FR-012)

**Scale/Scope**: Single-team internal tool; typical deployment has 5–15 components

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Status | Notes |
|-----------|--------|-------|
| I. Git as Single Source of Truth | ✅ Pass | All deployment state in `deployments/*.json` committed to Git. CI reads the committed state; no ephemeral stores. |
| II. File-First Architecture | ⚠️ Deviation (justified) | `deployments/` is a 4th top-level directory alongside `src/`, `infra/`, `docs/`. See Complexity Tracking. |
| III. Infrastructure as Code | ✅ Pass | Traefik, Heimdall, and all new services declared in `docker-compose.yml`; no manual provisioning. |
| IV. CI/CD Portability | ✅ Pass | Both GitHub Actions and GitLab CI extended with a `deployment-pdf` job. Shared logic extracted to `scripts/build-deployment-pdfs.sh`. |
| V. Documentation-Driven Development | ✅ Pass | `docs/deployment-composer/` created with overview, file-structure, and runbook before merge. |
| VI. JSON Schema Backward Compatibility | ✅ Pass | Deployment schema is wholly new — no `infra/` schema modifications. Deployment reader code uses `.get(field, default)` for all optional fields. |

**Post-Phase-1 re-check**: All principles remain satisfied. Deviation II unchanged and justified.

## Project Structure

### Documentation (this feature)

```text
specs/005-deployment-composer-ui/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   └── deployment-api.md  # Phase 1 output — REST API contracts
└── tasks.md             # Phase 2 output (/speckit-tasks command)
```

### Source Code (repository root)

```text
# New application: Deployment Composer
src/
└── deployment-composer/
    ├── backend/
    │   ├── Dockerfile
    │   ├── .dockerignore
    │   ├── requirements.txt
    │   ├── entrypoint.sh
    │   ├── main.py
    │   ├── models/
    │   │   └── deployment.py        # Pydantic: Deployment, DeploymentComponent, DeploymentVersionEntry
    │   ├── routers/
    │   │   ├── deployments.py       # CRUD + export + revert endpoints
    │   │   └── catalogue.py         # Infra catalogue read endpoints
    │   ├── services/
    │   │   ├── deployment_store.py  # Read/write deployments/*.json
    │   │   └── git_service.py       # Git commit for export/revert
    │   └── tests/
    │       ├── conftest.py
    │       ├── test_deployments.py
    │       └── test_catalogue.py
    └── frontend/
        ├── Dockerfile
        ├── package.json
        ├── index.html
        ├── vite.config.js
        └── src/
            ├── main.js
            ├── App.vue
            ├── router/
            │   └── index.js              # Vue Router 4, base: '/composer'
            ├── stores/
            │   └── deployment.js         # Pinia store
            ├── views/
            │   ├── DeploymentListView.vue
            │   ├── SelectionView.vue      # Step 1: select flavours
            │   ├── FinetuneView.vue       # Step 2: edit + formula resolution
            │   └── ExportView.vue         # Step 3: author/notes + confirm
            └── components/
                ├── ComponentCard.vue
                ├── FormulaField.vue       # {var} placeholder inputs + live result
                └── VersionHistoryTable.vue

# New top-level data directory
deployments/                               # tracked in Git; CI reads *.json with "status":"export"

# Shared CI script (both platforms)
scripts/
└── build-deployment-pdfs.sh

# Heimdall pre-seeded config (committed to repo; bind-mounted at runtime)
infra/
└── heimdall/
    └── config/            # pre-seeded Heimdall /config dir (SQLite + assets)

# New docs
docs/
└── deployment-composer/
    ├── overview.md
    ├── file-structure.md
    └── runbook.md

# Modified: Docker Compose (add traefik, heimdall, composer-backend, composer-frontend)
docker-compose.yml

# Modified: CI pipelines — add deployment-pdf job
.github/workflows/build.yml
.gitlab-ci.yml
```

**Structure Decision**: The Deployment Composer is a fully separate application under `src/deployment-composer/`, mirroring the `src/web-editor/` layout. This minimises cross-contamination between the two apps and allows independent scaling and deployment. The `deployments/` directory sits at the repo root as a first-class data directory, semantically distinct from `infra/` (component definitions) and `src/` (application code). Shared CI script logic is extracted to `scripts/` to maintain CI/CD portability (Principle IV).

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|--------------------------------------|
| Principle II: `deployments/` as 4th top-level directory | Deployment JSON files are user-composed output documents: not infra definitions, not code, not documentation prose. Placing them under `infra/` would conflate sizing component definitions with assembled deployment documents. Placing under `docs/` is semantically incorrect (they drive CI builds, not explain features). Placing under `src/` is incorrect (they are data files, not application logic). | No existing top-level directory is a correct semantic home for machine-read, CI-triggering, user-authored JSON data files. |

## Implementation Notes

### Export Flow

`POST /deployments/{name}/export` with body `{ "author": "...", "notes": "..." }`:

1. Load `deployments/{name}.json` — error if not found or already in `"export"` status (prompt user to revert first).
2. Validate all formula variables across all components are set and produce a positive numeric result — error if any are unresolved (FR-010).
3. Validate `author` using the same regex as versioning: semicolon-separated `Surname, Firstname` tokens.
4. Increment `export_version` by 1.
5. Append `DeploymentVersionEntry { export_version, date: today, author, notes }` to `version_history`.
6. Set `status = "export"`, update `last_modified`.
7. Write `deployments/{name}.json`.
8. `git add deployments/{name}.json` + `git commit -m "export({name}): v{export_version}"`.
9. Return updated `Deployment` object.

### Revert Flow

`POST /deployments/{name}/revert`:

1. Load `deployments/{name}.json` — error if not found or already `"draft"`.
2. Set `status = "draft"`, update `last_modified`. `export_version` is preserved (not decremented).
3. Write and commit: `git commit -m "revert({name}): back to draft"`.
4. Return updated `Deployment` object.

### Formula Resolution (Client-Side)

Formula fields (`type: "dynamic"`) contain a `formula` string such as `{users} * 0.5`. The `FormulaField.vue` component:
1. Scans the formula string for `{variable_name}` tokens with a simple regex.
2. Renders one numeric `<input>` per unique variable, pre-populated from `formula_variables` in the component JSON.
3. On input change, substitutes all variable values into the formula string and evaluates it using `math.js` `evaluate()`.
4. Displays the resolved number in real time; marks the field as error state if the result is non-positive, NaN, or Infinity.
5. Stores the updated `formula_variables` map in the Pinia store and persists on save.

The export gate checks that every dynamic field in every component has a `formula_variables` map entry for all variables and that all resolved values are positive and finite.

### CI PDF Generation

A new `scripts/build-deployment-pdfs.sh` script:
1. Finds all `deployments/*.json` files where `.status == "export"`.
2. For each, invokes `python3 build_deployment.py <name>` (new build script analogous to `build.py`).
3. `build_deployment.py` renders a deployment-specific AsciiDoc document using `src/deployment_renderer.py` and calls asciidoctor-pdf.
4. Output: `output/<name>-v<export_version>.pdf` (does not overwrite previous versions).

Both `build.yml` and `.gitlab-ci.yml` gain a `deployment-pdf` job that runs this script using the same Docker image as the existing `build` job.

### Traefik Path Routing

Four routing rules in `docker-compose.yml` labels:

| Path prefix | Strip prefix | Routes to | Service port |
|------------|-------------|-----------|-------------|
| `/` | No | Heimdall | 80 |
| `/editor` | `/editor` | web-editor frontend | 5173 |
| `/editor/api` | `/editor/api` | web-editor backend | 8000 |
| `/composer` | `/composer` | deployment-composer frontend | 5174 |
| `/composer/api` | `/composer/api` | deployment-composer backend | 8001 |

**Priority ordering**: longer-prefix rules (`/editor/api`, `/composer/api`) must have higher Traefik priority than their parent prefixes to avoid mis-routing API calls to the frontend. Heimdall catches the root `/` after all prefixed rules.

### Web Editor Adaptation

The existing web-editor services require two changes for Traefik compatibility:
1. **Backend CORS**: Allow origins `http://localhost:<gateway-port>` in addition to `http://localhost:5173`.
2. **Frontend API base URL**: Vite dev proxy and production build must target `/editor/api` rather than `http://localhost:8000/api`.

These are minimal, backward-compatible changes.

### Heimdall Pre-Configuration

The `linuxserver/heimdall` image stores all configuration (tiles, icons) in an SQLite database inside its `/config` volume. There is no environment-variable or YAML-based tile injection; however, a pre-seeded config directory can be committed to the repository and bind-mounted to achieve reproducible, version-controlled dashboard configuration.

**Approach**: Bootstrap a reference Heimdall instance once, add tiles for Web Editor (`/editor`) and Deployment Composer (`/composer`) via the UI, then copy the resulting `/config` directory into `infra/heimdall/config/` and commit it. The `docker-compose.yml` bind-mounts this directory to `/config` inside the Heimdall container. All subsequent stack starts use the committed configuration with no manual setup required.
