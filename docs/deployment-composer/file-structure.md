# Deployment Composer — File Structure Reference

## `deployments/` Directory

All deployment documents are stored here as JSON files, one per deployment:

```
deployments/
├── .gitkeep               # ensures the directory is tracked by Git
└── <name>.json            # deployment document
```

### `<name>.json` Schema

The root object is a `Deployment`:

| Field | Type | Notes |
|-------|------|-------|
| `name` | string | Matches filename (sans `.json`); pattern: `^[A-Za-z0-9._-]+$` |
| `status` | `"draft"` \| `"export"` | CI builds PDF only for `"export"` |
| `export_version` | integer | Monotonically incremented per export; preserved on revert |
| `created` | ISO 8601 date | Set once at creation |
| `last_modified` | ISO 8601 date | Updated on every write |
| `prefix_text` | string | AsciiDoc rendered before first component |
| `suffix_text` | string | AsciiDoc rendered after last component |
| `version_history` | array | `DeploymentVersionEntry` objects, appended on export |
| `components` | array | `DeploymentComponent` objects, ordered by `position` |

## `infra/heimdall/config/`

Pre-seeded Heimdall configuration directory, committed to the repository and bind-mounted to `/config` inside the Heimdall container. Contains the SQLite database with tile definitions for Web Editor (`/editor`) and Deployment Composer (`/composer`).

This directory is bootstrapped once via the Heimdall UI (see `runbook.md`) and should not be modified manually.

## `scripts/build-deployment-pdfs.sh`

CI script that iterates all `deployments/*.json` files, filters those with `status: "export"`, and calls `python3 build_deployment.py <name>` for each. Exits 0 even if no export-status deployments exist.

## `src/deployment_renderer.py`

Standalone AsciiDoc renderer for deployment documents. Defines plain dataclasses (`DeploymentDoc`, `DeploymentComponentDoc`, `DeploymentVersionEntryDoc`) and exposes `render_deployment_document(doc: DeploymentDoc) -> str`. No Pydantic dependency; safe to import from `build_deployment.py` without the FastAPI environment.

## `build_deployment.py`

CLI script at the repository root. Accepts `<deployment-name>` as argument, reads `deployments/<name>.json`, calls `deployment_renderer.render_deployment_document()`, writes `output/<name>.adoc`, and invokes `asciidoctor-pdf` to produce `output/<name>-v<export_version>.pdf`.
