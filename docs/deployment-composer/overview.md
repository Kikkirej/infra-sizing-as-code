# Deployment Composer — Overview

## Purpose

The Deployment Composer enables sizing engineers to assemble named deployment documents from existing infra flavours, fine-tune component specifications for a specific customer scenario, and export versioned PDFs via the CI pipeline.

## User Workflow

The feature follows a three-phase process:

1. **Select** — Browse the infra catalogue (product → size → flavour) and add flavour-derived components to a named deployment. Each server in a flavour becomes one component. Adding the same flavour twice creates two independent components (enabling distinct fine-tuning per copy).

2. **Fine-tune** — Edit all sizing fields on each component. Dynamic fields (formula-based) show per-variable numeric inputs; the resolved result displays in real time. Reorder components with up/down controls, or remove draft components. Export is gated until every dynamic formula resolves to a positive, finite number.

3. **Export** — Provide author and notes, then confirm. The backend validates formula resolution, increments `export_version`, appends a version history entry, sets status to `"export"`, writes the JSON, and commits to Git. A revert option returns the deployment to draft (preserving `export_version`).

## Export-to-CI Loop

After export:
- `deployments/<name>.json` has `status: "export"` and is committed to the repository.
- The `deployment-pdf` CI job runs `scripts/build-deployment-pdfs.sh`, which finds all `"export"` deployments and calls `build_deployment.py` for each.
- `build_deployment.py` renders the deployment to AsciiDoc using `src/deployment_renderer.py` and calls `asciidoctor-pdf`.
- Output PDF: `output/<name>-v<export_version>.pdf` — uploaded as a CI artifact.

## Key Entities

| Entity | Description |
|--------|-------------|
| `Deployment` | Top-level document stored at `deployments/<name>.json`. Tracks status, version history, and components. |
| `DeploymentComponent` | A snapshot of one server from an infra flavour, with user-editable fields and formula variables. |
| `TypedValue` | Union of `StaticTypedValue` (fixed number) and `DynamicTypedValue` (formula with `{variable}` placeholders). |
| `DeploymentVersionEntry` | Appended on each export: version, date, author, notes. |
