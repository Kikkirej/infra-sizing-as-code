# Tasks: Deployment Composer UI

**Input**: Design documents from `specs/005-deployment-composer-ui/`

**Prerequisites**: plan.md ✅, spec.md ✅, research.md ✅, data-model.md ✅, contracts/deployment-api.md ✅

**Tests**: Backend tests included (standard practice; CI pipeline requires them). Frontend unit tests not included (not explicitly requested in spec).

**Organization**: Tasks grouped by user story for independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on current phase's incomplete tasks)
- **[Story]**: User story label (US1–US4)
- All file paths are relative to repository root

## Path Conventions

- **App logic**: `src/` at repository root
- **New app**: `src/deployment-composer/backend/` and `src/deployment-composer/frontend/`
- **Deployment data**: `deployments/` at repository root (new top-level directory)
- **Infrastructure**: `infra/` (existing); `infra/heimdall/config/` (new)
- **Documentation**: `docs/deployment-composer/`
- **CI/CD**: `.gitlab-ci.yml` and `.github/workflows/build.yml` — both REQUIRED (Principle IV)
- **Scripts**: `scripts/` at repository root

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create all new directories, skeleton files, and project scaffolding so Phase 2 work can proceed in parallel.

- [X] T001 Create directory structure: `src/deployment-composer/backend/models/`, `src/deployment-composer/backend/routers/`, `src/deployment-composer/backend/services/`, `src/deployment-composer/backend/tests/`, `src/deployment-composer/frontend/src/router/`, `src/deployment-composer/frontend/src/stores/`, `src/deployment-composer/frontend/src/views/`, `src/deployment-composer/frontend/src/components/`, `deployments/`, `infra/heimdall/config/`, `scripts/`, `docs/deployment-composer/`
- [X] T002 [P] Create `src/deployment-composer/backend/requirements.txt` (fastapi==0.111.0, uvicorn[standard]==0.29.0, gitpython==3.1.50, python-multipart==0.0.27, pydantic>=2.7.2,<3.0.0, pytest==9.0.3, httpx==0.27.0), `src/deployment-composer/backend/Dockerfile` (include `ENV PYTHONPATH=/repo` so `src/loader.py` at the repo root is importable), and `src/deployment-composer/backend/.dockerignore` mirroring web-editor backend equivalents
- [X] T003 [P] Create `src/deployment-composer/frontend/package.json` with dependencies: vue@^3.4, pinia@^2.1, vue-router@^4.3, axios@^1.7, mathjs@^13 and devDependencies: @vitejs/plugin-vue, vite@^5, vitest@^1, jsdom, @vue/test-utils, typescript, vue-tsc; add scripts: dev, build, test:unit, lint
- [X] T004 [P] Add `deployments/.gitkeep` so the directory is tracked by Git; confirm `.gitignore` does not exclude `deployments/*.json`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core backend models, services, and frontend scaffolding that MUST be complete before any user story can be implemented.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Create Pydantic models `StaticTypedValue`, `DynamicTypedValue`, `TypedValue`, `Partition`, `DeploymentStatus`, `DeploymentVersionEntry`, `DeploymentComponent`, `Deployment`, `DeploymentSummary`, `CreateDeploymentRequest`, `ExportRequest` with all field validators (name pattern, author tokens) in `src/deployment-composer/backend/models/deployment.py`
- [X] T006 [P] Implement `DeploymentStore` service: `list_deployments()`, `get_deployment(name)`, `save_deployment(deployment)`, `delete_deployment(name)` reading/writing `deployments/<name>.json` with Pydantic serialization in `src/deployment-composer/backend/services/deployment_store.py`
- [X] T007 [P] Implement `GitService` with `commit_file(path, message)` using GitPython (pattern from `src/web-editor/backend/routers/git.py`) in `src/deployment-composer/backend/services/git_service.py`
- [X] T008 [P] Implement `catalogue.py` router: `GET /api/catalogue` (lightweight product→size→flavour tree, no server data) and `GET /api/catalogue/{product}/{size}/{flavour}` (full flavour with servers) by reusing `src/loader.py` and `src/web-editor/backend/services/loader.py` patterns; register router in `src/deployment-composer/backend/main.py`
- [X] T009 Create `src/deployment-composer/backend/main.py`: FastAPI app with lifespan (validate `REPO_ROOT`/`infra/products.json`), CORS middleware allowing `http://localhost:5174` and `http://localhost:${GATEWAY_PORT:-8080}`, include `deployments` and `catalogue` routers under `/api` prefix; create `src/deployment-composer/backend/entrypoint.sh` mirroring web-editor
- [X] T010 Create `src/deployment-composer/backend/tests/conftest.py`: pytest fixtures for a `tmp_path`-based `REPO_ROOT` with a minimal `infra/` structure copied from `infra/acme-crm/` for testing
- [X] T011 [P] Create `src/deployment-composer/frontend/src/router/index.js`: Vue Router 4 with `createWebHistory('/composer')` base and routes for `/` (DeploymentListView), `/new` (SelectionView), `/:name/add` (SelectionView — adds flavours to *existing* deployment, resolves FR-004), `/:name/finetune` (FinetuneView), `/:name/export` (ExportView)
- [X] T012 [P] Create `src/deployment-composer/frontend/vite.config.js`: `base: '/composer/'`, `@vitejs/plugin-vue`, dev server proxy `/api` → `http://localhost:8001/api`, test config (jsdom, @vue/test-utils)

**Checkpoint**: Foundation ready — all user story phases can now proceed.

---

## Phase 3: User Story 1 — Compose a Deployment from Infra Flavours (Priority: P1) 🎯 MVP

**Goal**: Users can browse the infra catalogue, create a named deployment, add flavour-derived components, and save a draft JSON in `deployments/`.

**Independent Test**: Start composer backend (`REPO_ROOT=. uvicorn main:app --reload --port 8001`), start composer frontend (`npm run dev`), open `http://localhost:5174`, create "acme-crm-test", add Application Servers and Database Servers from acme-crm/small, save — verify `deployments/acme-crm-test.json` exists with `status: "draft"` and two components.

### Implementation for User Story 1

- [X] T013 [US1] Implement `deployments.py` router: `GET /api/deployments` (returns `list[DeploymentSummary]`), `POST /api/deployments` (create from `CreateDeploymentRequest`, 409 if exists), `GET /api/deployments/{name}` (404 if missing), `PUT /api/deployments/{name}` (full replace, 409 if exported), `DELETE /api/deployments/{name}` (204, 409 if exported) using `DeploymentStore`; wire into `main.py` in `src/deployment-composer/backend/routers/deployments.py`
- [X] T014 [P] [US1] Implement flavour-import logic in `DeploymentStore.import_flavour(deployment, product, size, flavour_detail)`: maps each `Server` in the flavour to a `DeploymentComponent` (per import mapping in `contracts/deployment-api.md`), assigns next `position`, defaults `label` to `flavour.display_name`; **always appends** — never deduplicates — so adding the same flavour twice creates two separate components (FR-003/US1-AC2); add `add_component` and `remove_component` helpers in `src/deployment-composer/backend/services/deployment_store.py`
- [X] T015 [P] [US1] Write backend tests for catalogue endpoints (list returns all products/sizes/flavours; detail returns full server data; 404 on unknown flavour) in `src/deployment-composer/backend/tests/test_catalogue.py`
- [X] T016 [US1] Write backend tests for deployment CRUD (create, conflict on duplicate name, get, list, update draft, delete draft, 409 on delete exported) in `src/deployment-composer/backend/tests/test_deployments.py`
- [X] T017 [P] [US1] Create `src/deployment-composer/frontend/src/stores/deployment.js` Pinia store: state (`deployments[]`, `current: Deployment|null`, `catalogue[]`), actions (`fetchDeployments`, `fetchDeployment(name)`, `createDeployment(name)`, `fetchCatalogue`, `importFlavour(product, size, flavour)`, `saveDeployment`, `removeComponent(position)`)
- [X] T018 [P] [US1] Create `src/deployment-composer/frontend/src/views/DeploymentListView.vue`: fetches and lists deployments (name, status, export_version, last_modified, component_count), "New Deployment" button opens a modal with name input (validates `^[A-Za-z0-9._-]+$`, shows error on invalid or duplicate), routes to SelectionView on create
- [X] T019 [US1] Create `src/deployment-composer/frontend/src/views/SelectionView.vue`: works for both new deployments (`/new` route) and adding to existing ones (`/:name/add` route — resolves FR-004); on mount, if `name` param is present, calls `fetchDeployment(name)` to load existing state, otherwise shows empty; fetches catalogue, renders product→size→flavour tree, "Add" button per flavour triggers `importFlavour` and appends component (duplicate flavour = two components — US1-AC2); shows current component count with labels; "Continue to Fine-tuning" routes to `/:name/finetune`; shows warning badge if a component's source flavour no longer exists in the catalogue (edge case from spec) in `src/deployment-composer/frontend/src/views/SelectionView.vue`
- [X] T020 [US1] Create `src/deployment-composer/frontend/src/App.vue`: top-level `<RouterView>` with step indicator (1. Select, 2. Fine-tune, 3. Export), breadcrumb showing current deployment name; create `src/deployment-composer/frontend/src/main.js` registering Pinia and router on the Vue app
- [X] T021 [P] [US1] Create `src/deployment-composer/frontend/index.html` with `<div id="app">` and script module entry; confirm `src/deployment-composer/frontend/Dockerfile` builds with `npm run build` and serves via `npm run dev` (or nginx static for production)

**Checkpoint**: US1 complete — user can create a deployment and add flavour components saved as `deployments/<name>.json` with `status: "draft"`.

---

## Phase 4: User Story 2 — Fine-tune Component Specifications (Priority: P2)

**Goal**: Users can edit all sizing fields on each component, resolve formula variables in real time, reorder components, and add prefix/suffix text; export is gated until all formulas resolve.

**Independent Test**: Open a draft deployment in FinetuneView, modify a static field and verify JSON updates on save; add a dynamic formula field variable (simulate by editing the JSON to add a dynamic memory field), verify the input appears, enter a value, verify the resolved result updates within 1 second; leave a variable empty, verify the Export button is disabled with an explanatory message.

### Implementation for User Story 2

- [X] T022 [P] [US2] Create `src/deployment-composer/frontend/src/components/FormulaField.vue`: accepts `modelValue: TypedValue` and `formulaVariables: Record<string, number>`; for `type: "dynamic"` scans `formula` string for `{identifier}` tokens (regex `/\{(\w+)\}/g`), renders one `<input type="number">` per variable pre-populated from `formulaVariables`; on input calls `mathjs.evaluate()` after substituting variable names (strip braces), displays resolved value, sets `error` state if result is non-positive/NaN/Infinity; emits `update:formulaVariables` on change
- [X] T023 [P] [US2] Create `src/deployment-composer/frontend/src/components/ComponentCard.vue`: displays one `DeploymentComponent` in an editable card — label (editable `<input>`), system, count, cpu/memory/disk/network/software/comment fields using `FormulaField.vue` for dynamic fields and plain inputs for static; prefix/suffix `<textarea>`; emits `update:component` on any change
- [X] T024 [US2] Create `src/deployment-composer/frontend/src/views/FinetuneView.vue`: renders ordered list of `ComponentCard` per component (sorted by `position`), up/down reorder buttons that swap `position` values, **"Remove" button per component** (calls `removeComponent(position)` then `saveDeployment`, only enabled when `status === "draft"` — FR-005), deployment-level prefix/suffix text areas, "Save" button calling `saveDeployment`, "Add more flavours" link routing to `/:name/add` (FR-004), export gate status indicator (green: all resolved; red: N unresolved listed by component label and field); "Continue to Export" button disabled when gate is blocked; add `FinetuneView` route to router in `src/deployment-composer/frontend/src/router/index.js`
- [X] T025 [US2] Add formula gate computed property to `src/deployment-composer/frontend/src/stores/deployment.js`: `unresolvedFormulas` returns `[{componentLabel, field, variable}]` for every dynamic field with missing or invalid variable value; `isExportReady` = `unresolvedFormulas.length === 0 && components.length > 0`
- [X] T026 [US2] Write backend test for `PUT /api/deployments/{name}` with component field changes including `formula_variables` updates; verify JSON persisted correctly in `src/deployment-composer/backend/tests/test_deployments.py`

**Checkpoint**: US2 complete — fine-tuning fully functional; export gate correctly blocks until all formula variables are resolved.

---

## Phase 5: User Story 3 — Export Deployment and Trigger CI Build (Priority: P3)

**Goal**: Users can export a fully resolved deployment (incrementing `export_version`, appending version history, committing to Git); CI builds a versioned PDF for every exported deployment.

**Independent Test**: Export "acme-crm-test" via the UI (author "Doe, John", notes "First export") — verify `deployments/acme-crm-test.json` has `status: "export"`, `export_version: 1`, `version_history` has one entry; run `bash scripts/build-deployment-pdfs.sh` locally — verify `output/acme-crm-test-v1.pdf` is produced; revert via UI, re-export (v2) — verify v1.pdf is not overwritten.

### Implementation for User Story 3

- [X] T027 [US3] Add `POST /api/deployments/{name}/export` (validate formulas server-side, increment `export_version`, append `DeploymentVersionEntry`, set `status="export"`, write JSON, git commit `export({name}): v{version}` — **no git push required**; CI reads committed state) and `POST /api/deployments/{name}/revert` (set `status="draft"`, write, git commit `revert({name}): back to draft`) to `src/deployment-composer/backend/routers/deployments.py`; implement formula resolution validation using a safe **AST-whitelist evaluator** (no new dependency): `ast.parse(expr, mode='eval')` then walk the tree accepting only `ast.Constant`/`ast.Num`, `ast.BinOp` with `Add`/`Sub`/`Mult`/`Div`, and `ast.UnaryOp` with `USub`; raise `ValueError` on any other node type; substitute `{var}` tokens before parsing using `re.sub(r'\{(\w+)\}', ...)` with values from `formula_variables`; result must be a positive finite float — if any variable is missing, unresolvable, or result ≤ 0, return the unresolved-fields list in the 409 response body
- [X] T028 [P] [US3] Create `src/deployment_renderer.py`: define **standalone plain dataclasses** `DeploymentDoc`, `DeploymentComponentDoc`, `DeploymentVersionEntryDoc` (analogous to `VersionFileData` in `src/versioning.py` — no Pydantic, no import from backend models); expose `render_deployment_document(doc: DeploymentDoc) -> str` that renders AsciiDoc: header (`= {doc.name}`), deployment `prefix_text`, then per component (sorted by `position`): `=== {component.label}`, component `prefix_text`, server table (reuse `render_server_table` logic from `src/renderer.py` by calling a new `render_server_table_from_component(component)` helper), component `suffix_text`; then deployment `suffix_text`; then `render_deployment_version_table(version_history)` using the same AsciiDoc column format as `render_version_table` in `src/renderer.py`; `build_deployment.py` (T029) and the backend router (T027) both map their data → `DeploymentDoc` before calling this function
- [X] T029 [P] [US3] Create `build_deployment.py` at repository root: CLI script accepting `<deployment-name>` argument, reads `deployments/<name>.json`, calls `deployment_renderer.render_deployment_document()`, writes `output/<name>.adoc`, calls `asciidoctor-pdf` with same theme flags as `build.py`; exits non-zero on failure
- [X] T030 [P] [US3] Create `scripts/build-deployment-pdfs.sh`: iterates all `deployments/*.json`, uses `python3 -c "import json,sys; d=json.load(open(sys.argv[1])); sys.exit(0 if d.get('status')=='export' else 1)" <file>` to filter export-status files, calls `python3 build_deployment.py <name>` for each; outputs PDF to `output/<name>-v<export_version>.pdf` (naming derived inside `build_deployment.py` from the deployment JSON); script exits 0 even if no export-status deployments exist
- [X] T031 [US3] Add `deployment-pdf` job to `.github/workflows/build.yml`: runs after checkout, builds the existing `infra-sizing-builder` Docker image, runs `docker run ... bash scripts/build-deployment-pdfs.sh`, uploads `output/*.pdf` as artifact alongside existing job; add parallel `deployment-pdf` stage to `.gitlab-ci.yml` following same pattern
- [X] T032 [P] [US3] Create `src/deployment-composer/frontend/src/components/VersionHistoryTable.vue`: renders `version_history[]` as a table (Version, Date, Author, Notes) matching the AsciiDoc table column layout; shows empty state message when list is empty
- [X] T033 [US3] Create `src/deployment-composer/frontend/src/views/ExportView.vue`: shows export gate status (green/red with unresolved formula list from store); "Export" section with `author` input (validates `Surname, Firstname` format, semicolon-separated), `notes` textarea (optional), confirm button (disabled if gate blocked or author invalid) calling `exportDeployment(author, notes)` action; "Revert to Draft" button (shown only if `status === "export"`) calling `revertDeployment()`; renders `VersionHistoryTable` with current version history; add ExportView route to router in `src/deployment-composer/frontend/src/router/index.js`
- [X] T034 [US3] Add `exportDeployment(author, notes)` and `revertDeployment()` actions to `src/deployment-composer/frontend/src/stores/deployment.js`; update router navigation: after export route to ExportView showing success state; after revert route back to FinetuneView
- [X] T035 [US3] Write backend tests for export endpoint: (1) all formulas resolved → 200 success; (2) missing formula variable → 409 with unresolved list; (3) formula variable present but result = 0 → 409 (SC-002: zero false negatives); (4) formula variable present but result < 0 → 409; (5) empty components → 409; (6) already exported → 409; and revert endpoint: (7) exported → draft 200; (8) already draft → 409 in `src/deployment-composer/backend/tests/test_deployments.py`

**Checkpoint**: US3 complete — export flow, git commit, and CI PDF generation all working for both GitHub Actions and GitLab CI.

---

## Phase 6: User Story 4 — Single Entry Point via Traefik + Heimdall (Priority: P4)

**Goal**: All services accessible on a single host port; Heimdall dashboard loads at root with pre-configured tiles.

**Independent Test**: Run `docker compose up --build`, navigate to `http://localhost:8080` — Heimdall loads; click Web Editor tile — Web Editor loads at `/editor`; click Deployment Composer tile — Deployment Composer loads at `/composer`; verify only one host port is bound (`docker compose ps` shows only port 8080 externally exposed).

### Implementation for User Story 4

- [X] T036 [US4] Rewrite `docker-compose.yml`: remove direct port bindings from web-editor backend (8000) and frontend (5173); add `traefik` service (image `traefik:v3`, command `--providers.docker=true --entrypoints.web.address=:80`, port `8080:80`); add `heimdall` service (`lscr.io/linuxserver/heimdall`, bind-mount `./infra/heimdall/config:/config`, Traefik labels: `PathPrefix(\`/\`)` lowest priority); add `composer-backend` service (build `src/deployment-composer/backend`, volumes: `./deployments:/repo/deployments`, `./infra:/repo/infra`, `./src:/repo/src` ← needed for `src/loader.py` import, `./theme.yml:/repo/theme.yml` ← needed for PDF theme, `./.git:/repo/.git`, `${SSH_AUTH_SOCK}:/ssh-agent`, env: `REPO_ROOT=/repo`, `PYTHONPATH=/repo`, `SSH_AUTH_SOCK=/ssh-agent`, Traefik labels strip `/composer/api`, priority 20); add `composer-frontend` service (build `src/deployment-composer/frontend`, Traefik labels strip `/composer`, priority 10); add Traefik labels to existing `backend` (strip `/editor/api`, priority 20) and `frontend` (strip `/editor`, priority 10) services; **also create `docker-compose.override.yml`** (git-ignored) with original direct port bindings (`8000:8000`, `5173:5173`, `8001:8001`, `5174:5174`) so developers can bypass Traefik during local development without modifying the main compose file
- [X] T037 [P] [US4] Update `src/web-editor/backend/main.py` CORS: add `http://localhost:8080` (and pattern `http://localhost:[0-9]+` for flexibility) to `allow_origins` alongside `http://localhost:5173`
- [X] T038 [P] [US4] Update `src/web-editor/frontend/vite.config.js`: change API proxy target so dev mode proxies `/api` → `http://localhost:8000/api` (unchanged for dev), but ensure the frontend API axios base URL uses `/editor/api` as the path prefix (update `src/web-editor/frontend/src/api/` base URL from `http://localhost:8000` to empty string with `/editor/api` prefix for production builds; keep dev proxy pointing at `localhost:8000`)
- [X] T039 [P] [US4] Add two new CI jobs to `.github/workflows/build.yml`: `deployment-composer-backend` (pytest `src/deployment-composer/backend/`) and `deployment-composer-frontend` (`npm ci && npm run test:unit` in `src/deployment-composer/frontend/`), mirroring existing `web-editor-backend` and `web-editor-frontend` jobs
- [X] T040 [P] [US4] Add equivalent `deployment-composer-backend` and `deployment-composer-frontend` stages to `.gitlab-ci.yml` (same structure as existing `web-editor-backend`/`web-editor-frontend`)
- [X] T041 [US4] Bootstrap Heimdall tile configuration: start `docker compose up heimdall` (port-forwarded temporarily), open `http://localhost:8080`, add "Web Editor" tile (URL `/editor`, icon optional) and "Deployment Composer" tile (URL `/composer`, icon optional), copy resulting `infra/heimdall/config/` to repo and commit; update `docker-compose.yml` to remove temporary port forwarding from heimdall (route only through Traefik) — tiles inserted directly via SQLite; `infra/heimdall/config/` committed

**Checkpoint**: US4 complete — full stack accessible on single port; Heimdall pre-configured and committed.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, validation, and loose-end cleanup.

- [X] T042 [P] Write `docs/deployment-composer/overview.md`: feature purpose, user workflow (3 phases), export-to-CI loop, key entities
- [X] T043 [P] Write `docs/deployment-composer/file-structure.md`: `deployments/` schema reference, `infra/heimdall/config/` note, `scripts/build-deployment-pdfs.sh` description, new `src/deployment_renderer.py` and `build_deployment.py` entries
- [X] T044 [P] Write `docs/deployment-composer/runbook.md`: `docker compose up` quickstart, local dev setup, Heimdall tile bootstrap procedure (one-time), formula syntax reference, CI PDF artifact retrieval
- [X] T045 [P] Validate full `specs/005-deployment-composer-ui/quickstart.md` walkthrough end-to-end: run `docker compose up --build`, follow each step, confirm each command produces the expected result; fix any discrepancies found in quickstart

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: No dependencies — start immediately; all T001–T004 can run in parallel after T001 creates directories
- **Phase 2 (Foundational)**: Depends on Phase 1 — blocks all user story phases; T005 must complete before T006/T007/T008
- **Phase 3 (US1)**: Depends on Phase 2 completion — T013 depends on T005+T006; T017 depends on T011+T012; T018/T019 depend on T017
- **Phase 4 (US2)**: Depends on Phase 3 completion (FinetuneView needs existing component data from US1)
- **Phase 5 (US3)**: Depends on Phase 4 completion (export gate relies on formula resolution from US2)
- **Phase 6 (US4)**: Backend/frontend Dockerfiles and services are independent of US1–US3 logic, but full integration testing of US4 is most meaningful after US1–US3 are working; Traefik labels (T036) can be drafted in parallel
- **Phase 7 (Polish)**: Depends on all previous phases (T042–T045)

### User Story Dependencies

- **US1 (P1)**: Foundational phase complete — no story dependencies
- **US2 (P2)**: US1 complete (FinetuneView builds on components created in US1)
- **US3 (P3)**: US2 complete (export gate depends on formula resolution state from US2)
- **US4 (P4)**: US1 complete minimum (needs something running behind Traefik); full validation after US1–US3

### Within Each Phase

- Models before services (T005 before T006/T007)
- Services before routers (T006/T007 before T008/T009)
- Backend wired before frontend stores can be tested against real API
- Core views before navigation wiring

### Parallel Opportunities

- T002, T003, T004 run in parallel (Phase 1)
- T006, T007, T008, T010, T011, T012 run in parallel (Phase 2, after T005)
- T014, T015 run in parallel with T013 (Phase 3)
- T017, T018, T021 run in parallel (Phase 3, after T011/T012)
- T022, T023 run in parallel (Phase 4)
- T028, T029, T030, T032 run in parallel (Phase 5)
- T037, T038, T039, T040 run in parallel (Phase 6)
- T042, T043, T044, T045 run in parallel (Phase 7)

---

## Parallel Example: User Story 1

```bash
# After Phase 2 is done, launch these US1 tasks simultaneously:
Task T013: "Implement deployments.py router in src/deployment-composer/backend/routers/deployments.py"
Task T014: "Implement flavour-import logic in src/deployment-composer/backend/services/deployment_store.py"
Task T015: "Write backend tests for catalogue endpoints in src/deployment-composer/backend/tests/test_catalogue.py"
Task T017: "Create Pinia deployment store in src/deployment-composer/frontend/src/stores/deployment.js"
Task T021: "Create index.html and Dockerfile for frontend in src/deployment-composer/frontend/"
```

## Parallel Example: User Story 3

```bash
# After Phase 4 is done, launch these US3 tasks simultaneously:
Task T028: "Create src/deployment_renderer.py"
Task T029: "Create build_deployment.py at repo root"
Task T030: "Create scripts/build-deployment-pdfs.sh"
Task T032: "Create VersionHistoryTable.vue in src/deployment-composer/frontend/src/components/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T004)
2. Complete Phase 2: Foundational (T005–T012) — **CRITICAL: blocks all stories**
3. Complete Phase 3: User Story 1 (T013–T021)
4. **STOP and VALIDATE**: Create a deployment, add two flavours, save draft — verify `deployments/<name>.json`
5. Demo to stakeholder if ready

### Incremental Delivery

1. Setup + Foundational → scaffold ready
2. US1 → deployment creation + selection UI (MVP — `deployments/*.json` created)
3. US2 → fine-tuning with formula resolution (gate for export)
4. US3 → export flow + CI PDF generation (closes the loop)
5. US4 → single-port access + Heimdall dashboard (production-ready stack)

### Parallel Team Strategy

With multiple developers (after Phase 2):
- Dev A: US1 backend (T013–T016) + US1 frontend (T017–T021)
- Dev B: US4 Docker/Traefik prep (T036 draft) while US1 is in progress
- All converge for US2 → US3 → US4 validation

---

## Notes

- [P] tasks operate on different files and have no incomplete dependencies within the phase
- Formula evaluation on the backend (T027): use `ast.parse(expr, mode='eval')` + a custom `NodeVisitor` that whitelists only `Constant`/`Num`, `BinOp` (`Add`, `Sub`, `Mult`, `Div`), `UnaryOp` (`USub`). Substitute `{var}` tokens with `re.sub` before parsing. No new dependency. Result must be a positive finite float; zero and negative results are error states (SC-002).
- `math.js` for frontend (T022): import `{ evaluate } from 'mathjs'`; transform `{var}` → `var` before passing to `evaluate(expr, scope)`
- Backend `catalogue.py` (T008) reuses `src/loader.py` directly (not the web-editor's service layer) — import `from src.loader import load_products` equivalent via `REPO_ROOT` env var
- Git operations in `GitService` (T007) need the same SSH agent socket mount as the web-editor backend; copy volume configuration from existing `docker-compose.yml`
- Heimdall config bootstrap (T041) is a one-time human-in-the-loop step; documented in runbook
- Each user story should be independently completable and testable before moving to the next
