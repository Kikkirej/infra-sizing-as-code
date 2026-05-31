# API Contract: Deployment Composer

**Feature**: `005-deployment-composer-ui` | **Date**: 2026-05-31

**Base path (via Traefik)**: `http://localhost:<gateway-port>/composer/api`  
**Base path (direct dev)**: `http://localhost:8001/api`

All responses are JSON. All request bodies are JSON unless noted.

---

## Deployments

### List Deployments

```
GET /api/deployments
```

**Response 200**:
```json
[
  {
    "name": "acme-crm-prod",
    "status": "draft",
    "export_version": 0,
    "last_modified": "2026-05-31",
    "component_count": 3
  }
]
```

---

### Create Deployment

```
POST /api/deployments
```

**Request body**:
```json
{
  "name": "acme-crm-prod",
  "prefix_text": "",
  "suffix_text": ""
}
```

**Validation**:
- `name` must match `^[A-Za-z0-9._-]+$`
- `name` must not already exist in `deployments/`

**Response 201**: Full `Deployment` object (see data model).

**Response 409**: `{ "detail": "Deployment 'acme-crm-prod' already exists." }`

**Response 422**: Pydantic validation error (invalid name format).

---

### Get Deployment

```
GET /api/deployments/{name}
```

**Response 200**: Full `Deployment` object.

**Response 404**: `{ "detail": "Deployment 'acme-crm-prod' not found." }`

---

### Update Deployment

```
PUT /api/deployments/{name}
```

Replaces the full deployment payload (used for fine-tuning saves: component edits, reordering, prefix/suffix text updates).

**Request body**: Full `Deployment` object (must have `status: "draft"`).

**Validation**:
- Deployment must be in `draft` status. Cannot update an exported deployment directly; revert first.
- `name` in the body must match the path parameter.

**Response 200**: Updated `Deployment` object.

**Response 409**: `{ "detail": "Cannot update an exported deployment. Revert to draft first." }`

---

### Delete Deployment

```
DELETE /api/deployments/{name}
```

Only permitted for deployments in `draft` status.

**Response 204**: No content.

**Response 409**: `{ "detail": "Cannot delete an exported deployment. Revert to draft first." }`

---

### Export Deployment

```
POST /api/deployments/{name}/export
```

Validates formula resolution, increments `export_version`, appends a `DeploymentVersionEntry`, sets `status = "export"`, commits the file to Git.

**Request body**:
```json
{
  "author": "Doe, John",
  "notes": "Initial production sizing"
}
```

**Validation**:
- Deployment must be in `draft` status.
- At least one component must exist.
- All `DynamicTypedValue` fields across all components must have their `{variable}` placeholders resolved in `formula_variables` and must produce a positive, finite numeric result.
- `author` must match: one or more semicolon-separated `Surname, Firstname` tokens where each name part matches `^[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' -]*$`.

**Response 200**: Updated `Deployment` object (with `status: "export"`).

**Response 409**:
```json
{
  "detail": "Export blocked: unresolved formula variables.",
  "unresolved": [
    { "component_label": "App Server", "field": "memory", "variable": "users" }
  ]
}
```

---

### Revert Deployment to Draft

```
POST /api/deployments/{name}/revert
```

Sets `status = "draft"`. `export_version` is preserved.

**Request body**: None.

**Response 200**: Updated `Deployment` object (with `status: "draft"`).

**Response 409**: `{ "detail": "Deployment 'acme-crm-prod' is already in draft status." }`

---

## Catalogue

The catalogue endpoints expose the infra catalogue (read-only) so the Deployment Composer frontend can present the product → size → flavour selection tree.

### List Catalogue (Product Tree)

```
GET /api/catalogue
```

Returns a lightweight tree of products, sizes, and flavours (no server detail). Used to render the selection tree in Step 1.

**Response 200**:
```json
[
  {
    "shortname": "acme-crm",
    "display_name": "ACME CRM",
    "sizes": [
      {
        "shortname": "small",
        "display_name": "Small (100 Users)",
        "flavours": [
          { "shortname": "appserver", "display_name": "Application Servers" },
          { "shortname": "dbserver", "display_name": "Database Servers" }
        ]
      }
    ]
  }
]
```

---

### Get Flavour Detail (for Import)

```
GET /api/catalogue/{product}/{size}/{flavour}
```

Returns the full server data for a single flavour. Used when the user clicks **Add** to import a flavour into a deployment as one or more `DeploymentComponent` objects.

**Response 200**:
```json
{
  "shortname": "appserver",
  "display_name": "Application Servers",
  "servers": [
    {
      "system": "Application Server",
      "count": 2,
      "cpu": { "type": "static", "unit": "vCPU", "value": 8.0 },
      "cpu_clocking": "3.0 GHz",
      "memory": { "type": "static", "unit": "GB", "value": 32.0 },
      "disk": [
        { "size": { "type": "static", "unit": "GB", "value": 100.0 }, "performance": "NVMe SSD", "comment": "OS" }
      ],
      "network": ["2× 10GbE"],
      "software": ["OpenJDK 17"],
      "comment": ""
    }
  ]
}
```

**Response 404**: `{ "detail": "Flavour 'appserver' not found in acme-crm/small." }`

---

## Import Mapping (Flavour → DeploymentComponent)

When the user imports a flavour, each `Server` in `flavour.servers` becomes one `DeploymentComponent`. The mapping is:

| Server field | DeploymentComponent field | Notes |
|-------------|--------------------------|-------|
| `system` | `system` | direct copy |
| `count` | `count` | direct copy |
| `cpu` | `cpu` | direct copy |
| `cpu_clocking` | `cpu_clocking` | direct copy |
| `memory` | `memory` | direct copy |
| `disk` | `disk` | direct copy |
| `network` | `network` | direct copy |
| `software` | `software` | direct copy |
| `comment` | `comment` | direct copy |
| `flavour.display_name` | `label` | user-editable default |
| (auto-assigned) | `position` | next available integer |
| `product`, `size`, `flavour` shortnames | `source_*` fields | for reference |
| `{}` | `formula_variables` | empty map; user fills in after import |

If a flavour has only one `Server`, one component is created. If it has multiple servers (uncommon), each becomes a separate component. This provides granular fine-tuning per server type.

---

## Error Response Format

All error responses follow FastAPI's standard format:

```json
{ "detail": "Human-readable error message." }
```

Validation errors (422) follow Pydantic's format:

```json
{
  "detail": [
    { "loc": ["body", "author"], "msg": "Invalid author tokens: ...", "type": "value_error" }
  ]
}
```
