# Research: Deployment Composer UI

**Feature**: `005-deployment-composer-ui` | **Date**: 2026-05-31

## R-01: Traefik v3 Path-Based Routing in Docker Compose

**Decision**: Use Traefik v3 with Docker label-based routing and `stripprefix` middleware for path-based routing on a single host port.

**Rationale**: Traefik v3 is the current stable release and provides first-class Docker Compose integration via service labels. No configuration file is needed beyond the Docker Compose labels. `stripprefix` middleware removes the path prefix before forwarding to the backend service, so the upstream services do not need to handle the prefix in their route definitions.

**Key pattern**:
```yaml
labels:
  - "traefik.enable=true"
  - "traefik.http.routers.composer-backend.rule=PathPrefix(`/composer/api`)"
  - "traefik.http.routers.composer-backend.priority=20"
  - "traefik.http.middlewares.composer-api-strip.stripprefix.prefixes=/composer/api"
  - "traefik.http.routers.composer-backend.middlewares=composer-api-strip"
  - "traefik.http.routers.composer-backend.service=composer-backend-svc"
  - "traefik.http.services.composer-backend-svc.loadbalancer.server.port=8001"
```

**Priority ordering**: Longer prefixes (`/editor/api`, `/composer/api`) must have a higher `priority` value than shorter ones (`/editor`, `/composer`) to avoid Traefik routing API calls to the frontend SPA. Heimdall at `/` has the lowest priority.

**Alternatives considered**:
- Nginx reverse proxy: more configuration overhead, no Docker-native label support
- Subdomain routing: requires DNS; not suitable for a localhost-only stack
- Caddy: viable, but Traefik is already the de facto standard for Docker Compose and has better documentation for this exact use case

---

## R-02: Heimdall Dashboard Setup and Pre-Configuration

**Decision**: Use the `lscr.io/linuxserver/heimdall` image. Pre-configure tiles by committing a seeded Heimdall `/config` directory (containing the pre-populated SQLite database) into the repository under `infra/heimdall/config/`, then bind-mounting it into the container. This gives reproducible, version-controlled dashboard configuration.

**Rationale**: Heimdall does not support environment-variable-based tile injection or YAML/JSON config files. All configuration (tiles, icons, settings) is stored in an SQLite database inside the `/config` volume. However, the `linuxserver/heimdall` image supports the `custom-cont-init.d` hooks mechanism that runs custom scripts before services start.

**Two viable pre-configuration approaches**:

1. **Pre-seeded config directory (recommended)**: Bootstrap a reference Heimdall instance, configure the two tiles (Web Editor at `/editor`, Deployment Composer at `/composer`) via the UI, then copy the resulting `/config` directory into the repo at `infra/heimdall/config/`. Bind-mount this directory in `docker-compose.yml`. The config directory is owned by the repo and updated whenever tile configuration changes. SQLite files are committed as binary blobs.

2. **SQLite init script via `custom-cont-init.d`**: Place a shell script in `infra/heimdall/custom-cont-init.d/` that runs `sqlite3` to INSERT tile records if the apps table is empty. More fragile (depends on Heimdall's internal schema), but fully code-driven.

**Recommended approach**: Option 1 (pre-seeded config directory). It is more reliable, self-documenting (the config is in Git), and does not require knowledge of Heimdall's internal database schema.

**Config volume path**: `infra/heimdall/config/` → `/config` inside the container (bind mount in `docker-compose.yml`).

**Routing**: Heimdall sits at the Traefik root (`/`). No `stripprefix` middleware required for Heimdall's traffic.

**Alternatives considered**:
- Homer dashboard: supports YAML configuration (native infrastructure-as-code). Viable alternative, but Heimdall is specified by name in the feature spec.
- Named Docker volume (no pre-configuration): simplest setup, but requires manual one-time UI configuration after each clean stack start — not reproducible.

---

## R-03: Formula Parser — Client-Side Arithmetic Evaluation

**Decision**: Use `math.js` for client-side formula evaluation. The `evaluate(expr, scope)` function handles named variables, arithmetic operators, and parentheses with no security concerns in a controlled internal tool.

**Rationale**: `math.js` is a well-maintained, widely-used library that supports exactly the required formula syntax: named variable substitution in arithmetic expressions. Unlike `eval()`, `math.js` parses to a safe AST and does not execute arbitrary JavaScript. The scope parameter accepts a plain object of variable name → number mappings.

**Usage pattern in `FormulaField.vue`**:
```javascript
import { evaluate } from 'mathjs'

const resolve = (formula, variables) => {
  const expr = formula.replace(/\{(\w+)\}/g, '$1')
  return evaluate(expr, variables)  // variables: { users: 1000, ... }
}
```

**Error states**: `evaluate()` throws on syntax errors; results that are `NaN`, `Infinity`, `<= 0`, or non-numeric (e.g., imaginary) are caught and displayed as error states.

**Alternatives considered**:
- Custom tokenizer/parser: unnecessary complexity; formula syntax is simple arithmetic, not a domain-specific language
- `expr-eval` (npm): lighter, but less maintained and less feature-complete than math.js
- Server-side evaluation (API call): too slow for real-time feedback (SC-006 requires <1s)

---

## R-04: Vue Router 4 Base Path for `/composer`

**Decision**: Use `createWebHistory('/composer')` as the Vue Router history mode base. Set `base: '/composer/'` in `vite.config.js` for asset path resolution.

**Rationale**: Vue Router 4 supports a `base` option in `createWebHistory()` that prefixes all generated URLs and strips the base from matched routes. This allows the SPA to be served at `/composer` through Traefik without any changes to the in-app routing logic.

**Key configuration**:
```javascript
// router/index.js
import { createRouter, createWebHistory } from 'vue-router'
const router = createRouter({
  history: createWebHistory('/composer'),
  routes: [ ... ]
})
```

```javascript
// vite.config.js
export default defineConfig({
  base: '/composer/',
  ...
})
```

**Alternatives considered**:
- Hash routing (`createWebHashHistory`): avoids base-path issues but produces ugly URLs and breaks direct linking
- Server-side rewrite rules in Traefik: possible but more complex than Vue Router's built-in base support

---

## R-05: FastAPI Path Prefix for `/composer/api`

**Decision**: Mount all routers under an `/api` prefix inside the FastAPI app (matching the existing web-editor pattern), and let Traefik strip `/composer/api` before forwarding. The backend app does not need to know about the `/composer` prefix.

**Rationale**: The Traefik `stripprefix` middleware removes `/composer/api` from the path before it reaches the backend container. The backend sees `/api/...` routes, which is exactly the pattern used in the existing web-editor backend. This avoids any need to reconfigure FastAPI's `root_path` or add custom ASGI middleware.

**CORS**: The deployment-composer backend allows the gateway origin (`http://localhost:<port>`) as well as `http://localhost:5174` for direct-dev access.

**Alternatives considered**:
- `uvicorn --root-path /composer/api`: affects OpenAPI schema URLs but not route matching; does not help with path stripping
- A top-level `/composer/api` prefix router in FastAPI: would require double-prefixing when running behind Traefik

---

## R-06: Web Editor Path Adaptation

**Decision**: Make two targeted changes to the existing web-editor to work correctly behind Traefik:
1. In `src/web-editor/backend/main.py`: add the gateway origin to the CORS allow-origins list (or use `allow_origins=["*"]` for a purely internal tool).
2. In `src/web-editor/frontend/vite.config.js`: change the API proxy target to use a relative path or update the base URL to `/editor/api`.

**Rationale**: The existing backend CORS middleware only allows `http://localhost:5173`. After Traefik, the frontend origin becomes `http://localhost:<gateway-port>`. The frontend API calls currently hardcode `http://localhost:8000`; they need to use the relative path `/editor/api` so they work both in development (via Vite proxy) and production (via Traefik).

These changes are minimal and do not alter the web-editor's functionality.

---

## R-07: Deployment PDF Renderer

**Decision**: Create a new `src/deployment_renderer.py` module (analogous to `src/renderer.py`) that renders a `Deployment` object to AsciiDoc. The existing `render_server_table()` function from `src/renderer.py` is reused directly, as the `DeploymentComponent` carries the same field structure as an infra `Flavour`.

**Rationale**: Deployment documents follow the same AsciiDoc structure as product documents (header, prefix, component sections with server tables, suffix, version history table). Reusing the existing renderer functions avoids code duplication and guarantees visual consistency with the existing output (FR-014).

**Output structure**:
```
= <deployment name>
<header>

<deployment prefix_text (if any)>

=== <component.label>  (repeated per component in ascending position order)
<component prefix_text (if any)>
<server table>
<component suffix_text (if any)>

<deployment suffix_text (if any)>

== Version History
<version history table>
```

**New build entry point**: `build_deployment.py` at repo root (analogous to `build.py`) accepts a deployment name, loads `deployments/<name>.json`, calls `deployment_renderer.render_deployment_document()`, writes the `.adoc`, and runs asciidoctor-pdf.
