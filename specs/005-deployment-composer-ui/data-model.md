# Data Model: Deployment Composer UI

**Feature**: `005-deployment-composer-ui` | **Date**: 2026-05-31

## Entities

### Deployment

The top-level document stored at `deployments/<name>.json`.

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `name` | string | yes | — | `^[A-Za-z0-9._-]+$`; matches the filename (sans `.json`) |
| `status` | `"draft"` \| `"export"` | yes | `"draft"` | CI builds PDF only when `"export"` |
| `export_version` | integer | yes | `0` | Monotonically increments by 1 on each export; preserved on revert |
| `created` | string (ISO 8601) | yes | — | Set once at creation time |
| `last_modified` | string (ISO 8601) | yes | — | Updated on every save/export/revert |
| `prefix_text` | string | no | `""` | Deployment-level AsciiDoc prefix rendered before first component section |
| `suffix_text` | string | no | `""` | Deployment-level AsciiDoc suffix rendered after last component section |
| `version_history` | `DeploymentVersionEntry[]` | yes | `[]` | Appended on each export |
| `components` | `DeploymentComponent[]` | yes | `[]` | Ordered by `position` ascending in the PDF |

**Validation**:
- Export is blocked when `components` is empty.
- Export is blocked when any `DeploymentComponent` has a dynamic field with unresolved or invalid formula variables.
- Name uniqueness is enforced at creation time; overwrite requires explicit confirmation.

---

### DeploymentComponent

A self-contained copy of a flavour's sizing data, bound to a deployment. Copied from the infra catalogue at import time; subsequent changes to `infra/` do not affect existing components.

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `position` | integer | yes | — | Ascending render order in the PDF; up/down controls in the UI |
| `label` | string | yes | — | Defaults to source flavour's `display_name`; user-editable; used as section heading |
| `source_product` | string | yes | — | Shortname of the originating product (reference only; no live link) |
| `source_size` | string | yes | — | Shortname of the originating size |
| `source_flavour` | string | yes | — | Shortname of the originating flavour |
| `prefix_text` | string | no | `""` | Component-level AsciiDoc prefix |
| `suffix_text` | string | no | `""` | Component-level AsciiDoc suffix |
| `system` | string | yes | — | Copied from `Server.system` |
| `count` | integer | no | `1` | Number of instances |
| `cpu` | `TypedValue` | yes | — | Static or dynamic; discriminator: `type` field |
| `cpu_clocking` | string | no | `""` | Free-text clocking description |
| `memory` | `TypedValue` | yes | — | Static or dynamic |
| `disk` | `Partition[]` | yes | — | List of storage partitions |
| `network` | `string[]` | no | `[]` | Network interface descriptors |
| `software` | `string[]` | no | `[]` | Software stack items |
| `comment` | string | no | `""` | Free-text comment |
| `formula_variables` | `{ [variable: string]: number }` | no | `{}` | User-supplied values for `{variable}` placeholders in dynamic fields |

**Notes**:
- A flavour may define multiple `Server` objects. Each `Server` in the original flavour becomes a separate `DeploymentComponent` upon import, so one flavour import can produce multiple components. Alternatively, the UI may import the whole flavour as a single component containing multiple servers — this is a UI design decision captured in the contracts.
- `formula_variables` is a flat map of all variables across all dynamic fields in this component. Variable names are extracted by scanning formula strings for `{identifier}` tokens.

---

### TypedValue (reused from infra model)

Identical to the existing infra `TypedValue` union. Stored inline in `DeploymentComponent`.

```json
{ "type": "static", "unit": "vCPU", "value": 8.0 }
{ "type": "dynamic", "unit": "GB", "formula": "{users} * 0.5" }
```

---

### Partition (reused from infra model)

Identical to the existing infra `Partition`. Stored inline in `DeploymentComponent.disk`.

```json
{ "size": { "type": "static", "unit": "GB", "value": 100 }, "performance": "NVMe SSD", "comment": "OS" }
```

---

### DeploymentVersionEntry

Appended to `version_history` on each export.

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `export_version` | integer | yes | — | Snapshot of `export_version` at the time of export |
| `date` | string (ISO 8601) | yes | — | Date of export (server-side) |
| `author` | string | yes | — | Semicolon-separated `Surname, Firstname` tokens; same validation as product version entries |
| `notes` | string | no | `""` | Optional free-text export notes |

---

## JSON Schema Example

`deployments/acme-crm-prod.json`:

```json
{
  "name": "acme-crm-prod",
  "status": "draft",
  "export_version": 0,
  "created": "2026-05-31",
  "last_modified": "2026-05-31",
  "prefix_text": "",
  "suffix_text": "",
  "version_history": [],
  "components": [
    {
      "position": 1,
      "label": "Application Servers",
      "source_product": "acme-crm",
      "source_size": "small",
      "source_flavour": "appserver",
      "prefix_text": "",
      "suffix_text": "",
      "system": "Application Server",
      "count": 2,
      "cpu": { "type": "static", "unit": "vCPU", "value": 8.0 },
      "cpu_clocking": "3.0 GHz",
      "memory": { "type": "static", "unit": "GB", "value": 32.0 },
      "disk": [
        { "size": { "type": "static", "unit": "GB", "value": 100.0 }, "performance": "NVMe SSD", "comment": "OS" },
        { "size": { "type": "static", "unit": "GB", "value": 200.0 }, "performance": "NVMe SSD", "comment": "App data" }
      ],
      "network": ["2× 10GbE"],
      "software": ["OpenJDK 17", "NGINX 1.25"],
      "comment": "Active/active pair",
      "formula_variables": {}
    }
  ]
}
```

After export:

```json
{
  "name": "acme-crm-prod",
  "status": "export",
  "export_version": 1,
  "created": "2026-05-31",
  "last_modified": "2026-06-01",
  "prefix_text": "This document describes the ACME CRM production sizing.",
  "suffix_text": "",
  "version_history": [
    {
      "export_version": 1,
      "date": "2026-06-01",
      "author": "Doe, John",
      "notes": "Initial production sizing"
    }
  ],
  "components": [ ... ]
}
```

---

## Pydantic Models (Python)

Defined in `src/deployment-composer/backend/models/deployment.py`:

```python
from enum import Enum
from typing import Union, Literal
from pydantic import BaseModel, Field, field_validator
import re

_NAME_RE = re.compile(r'^[A-Za-z0-9._-]+$')
_AUTHOR_TOKEN = re.compile(r'^[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ\' -]*, [A-Za-zÀ-ÿ][A-Za-zÀ-ÿ\' -]*$')


class DeploymentStatus(str, Enum):
    draft = "draft"
    export = "export"


# TypedValue + Partition reused via import from shared src/ models or duplicated locally
class StaticTypedValue(BaseModel):
    type: Literal["static"]
    unit: str
    value: float

class DynamicTypedValue(BaseModel):
    type: Literal["dynamic"]
    unit: str
    formula: str

TypedValue = Union[StaticTypedValue, DynamicTypedValue]

class Partition(BaseModel):
    size: TypedValue = Field(discriminator="type")
    performance: str
    comment: str = ""


class DeploymentVersionEntry(BaseModel):
    export_version: int
    date: str
    author: str
    notes: str = ""

    @field_validator("author")
    @classmethod
    def validate_author(cls, v: str) -> str:
        tokens = [t.strip() for t in v.split(";")]
        invalid = [t for t in tokens if not _AUTHOR_TOKEN.match(t)]
        if invalid:
            raise ValueError(f"Invalid author tokens: {invalid}")
        return v


class DeploymentComponent(BaseModel):
    position: int
    label: str
    source_product: str
    source_size: str
    source_flavour: str
    prefix_text: str = ""
    suffix_text: str = ""
    system: str
    count: int = 1
    cpu: TypedValue = Field(discriminator="type")
    cpu_clocking: str = ""
    memory: TypedValue = Field(discriminator="type")
    disk: list[Partition]
    network: list[str] = []
    software: list[str] = []
    comment: str = ""
    formula_variables: dict[str, float] = {}


class Deployment(BaseModel):
    name: str
    status: DeploymentStatus = DeploymentStatus.draft
    export_version: int = 0
    created: str
    last_modified: str
    prefix_text: str = ""
    suffix_text: str = ""
    version_history: list[DeploymentVersionEntry] = []
    components: list[DeploymentComponent] = []

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not _NAME_RE.match(v):
            raise ValueError(f"Invalid deployment name: {v!r}")
        return v
```

---

## State Transitions

```
                    ┌──────────────────────────────────────┐
                    │                                      │
    CREATE          ▼   SAVE/EDIT         EXPORT           │
  ──────────► [draft] ──────────► [draft] ──────────► [export]
                    │                                      │
                    │               REVERT                 │
                    └──────────────────────────────────────┘
```

- `draft` → `export`: via export endpoint; requires all formula variables resolved, at least one component
- `export` → `draft`: via revert endpoint; `export_version` preserved
- `export` → `export`: only possible after first reverting to `draft`; each re-export increments `export_version`

---

## File Naming Conventions

| Artifact | Path pattern |
|---------|-------------|
| Deployment JSON | `deployments/<name>.json` |
| Generated AsciiDoc | `output/<name>.adoc` (CI-generated, not committed) |
| Generated PDF | `output/<name>-v<export_version>.pdf` (CI artifact, not committed) |
