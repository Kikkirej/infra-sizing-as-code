# Feature Specification: Deployment Composer UI

**Feature Branch**: `005-deployment-composer-ui`

**Created**: 2026-05-31

**Status**: Draft

**Input**: User description: "add another app besides the webeditor. The new UI has the following features: combining components defined in the infra structure as a deployment definition. Flow is 1.(Selection) import selected flavours (can be imported later as well) 2. (Finetuning) Update the data for the specific scenario, update the formulas (do not allow export before all formulars are done) 3. (Export) Creating a new json definition in /deployments containing the information. When the status is export in the json, the CI (GitHub/GitLab) will build PDFs, based on the theme. Also support prefix and suffix texts. The ingress should be done via a gateway (traefik) so only one port is allocated. Also add a dashboard with heimdall as a starting point."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Compose a Deployment from Infra Flavours (Priority: P1)

A sizing engineer selects specific flavours from the infra catalogue and combines them into a named deployment definition. Each flavour becomes a component in the deployment, inheriting the base specification from `infra/`.

**Why this priority**: This is the core value of the feature — without the ability to assemble a deployment, none of the other phases are reachable. It establishes the fundamental data model.

**Independent Test**: Can be tested fully by opening the Deployment Composer, selecting flavours from two different products and sizes, naming the deployment, and verifying a draft entry is saved under `deployments/`.

**Acceptance Scenarios**:

1. **Given** flavours exist in the infra catalogue, **When** a user opens the Deployment Composer and browses by product → size → flavour, **Then** each available flavour is listed and can be added to the active deployment.
2. **Given** a flavour has already been added, **When** the user adds the same flavour again, **Then** a second component is created with the same default `label`; the user can edit the label to distinguish the two (e.g., "App Server — Region A" vs "App Server — Region B").
3. **Given** a deployment is in progress, **When** the user navigates away and returns, **Then** the draft state is preserved and the user can continue.
4. **Given** a deployment has at least one flavour, **When** the user saves the draft, **Then** a JSON file is written to `deployments/<name>.json` with `"status": "draft"`.

---

### User Story 2 - Fine-tune Component Specifications (Priority: P2)

Within a deployment, the sizing engineer adjusts the values for each component to match the specific customer scenario. Dynamic formula fields (e.g., CPU or memory calculated from user counts) are evaluated and must all be resolved before the deployment can be exported.

**Why this priority**: Raw flavour values are baselines; real deployments always require scenario-specific adjustment. The formula-resolution gate prevents incomplete sizing documents from being published.

**Independent Test**: Can be tested by opening a draft deployment that contains at least one component with a dynamic formula field, editing the field inputs, and verifying the resolved value is shown and the export action becomes available only when all formulas are resolved.

**Acceptance Scenarios**:

1. **Given** a component has a dynamic formula field (e.g., `formula: "{users} * 0.5"`), **When** the user opens the fine-tuning view, **Then** an input is shown for each `{variable}` placeholder extracted from the formula string, and the resolved arithmetic value is displayed in real time.
2. **Given** at least one formula variable is empty, **When** the user attempts to export, **Then** the export action is disabled and a clear message identifies which components have unresolved formulas.
3. **Given** all formula variables are filled in, **When** the user changes a static value on any component, **Then** the change is reflected in the deployment JSON immediately and persisted on save.
4. **Given** a component has both static and dynamic fields, **When** the user modifies a static field, **Then** the dynamic fields remain unaffected.
5. **Given** prefix or suffix text has been added to a component or to the deployment, **When** fine-tuning is saved, **Then** the prefix/suffix content is preserved in the JSON and will appear in the generated document.

---

### User Story 3 - Export Deployment and Trigger CI Build (Priority: P3)

When all formulas are resolved and the deployment is ready, the sizing engineer marks it for export. The export flow prompts for author and optional notes, appends a version history entry, then commits the JSON. The CI pipeline detects `"status": "export"` and builds a themed PDF including a version history table.

**Why this priority**: Export closes the loop between the composition tool and the document output. It depends on P1 and P2 being complete, making it a natural third priority.

**Independent Test**: Can be tested by setting `"status": "export"` in a deployment JSON (manually or via the UI) and verifying that the CI pipeline produces a PDF in the output directory using the configured theme.

**Acceptance Scenarios**:

1. **Given** all formula fields are resolved, **When** the user clicks Export, **Then** a prompt appears for author (required) and notes (optional); on confirmation the `export_version` increments, a version entry is appended to `version_history`, `status` is set to `"export"`, and the file is committed/pushed.
2. **Given** a deployment JSON with `"status": "export"` exists in `deployments/`, **When** the CI pipeline runs (GitHub Actions or GitLab CI), **Then** a PDF is generated for that deployment using the project theme.
3. **Given** the PDF build completes, **When** the pipeline finishes, **Then** a PDF named `<deployment-name>-v<export_version>.pdf` is available as a CI artifact; previous version PDFs are not overwritten.
4. **Given** a deployment has prefix and/or suffix text defined, **When** the PDF is generated, **Then** the prefix appears before the component tables and the suffix appears after, matching the behaviour of the existing document builder.
5. **Given** a deployment JSON has `"status": "draft"`, **When** the CI pipeline runs, **Then** no PDF is generated for that deployment.

---

### User Story 4 - Access All Services via Single Entry Point (Priority: P4)

All web applications (Deployment Composer, Web Editor, and the Heimdall dashboard) are reachable through a single port via a Traefik reverse proxy. The Heimdall dashboard serves as the home page / launcher for all tools.

**Why this priority**: Infrastructure wiring is a prerequisite for production use but can be validated independently of the application logic. It enables a clean, single-port deployment model.

**Independent Test**: Can be tested by starting the full stack with `docker compose up`, navigating to `http://localhost:<port>`, and verifying the Heimdall dashboard loads and provides working links to the Web Editor and Deployment Composer.

**Acceptance Scenarios**:

1. **Given** the full stack is running, **When** a user navigates to the configured gateway port, **Then** the Heimdall dashboard is shown as the default landing page.
2. **Given** the Heimdall dashboard is open, **When** the user clicks the Web Editor tile, **Then** the Web Editor loads without any port change.
3. **Given** the Heimdall dashboard is open, **When** the user clicks the Deployment Composer tile, **Then** the Deployment Composer loads without any port change.
4. **Given** all services are routed through Traefik, **When** the stack is running, **Then** only one host port is exposed externally.

---

### Edge Cases

- What happens when a flavour referenced in a deployment is deleted from the infra catalogue? The deployment JSON retains the last-known values (the deployment is self-contained), and the UI shows a warning that the source flavour no longer exists.
- What happens when a formula references a variable that cannot produce a valid positive number (e.g., user inputs zero or a negative value)? The resolved value shows an error state and the export gate blocks.
- What happens when two deployments share the same name? The system prevents overwriting an existing deployment unless the user explicitly confirms.
- What happens when the CI build fails (asciidoctor-pdf unavailable)? The pipeline reports the failure; the deployment JSON is not reverted.
- What happens when a deployment has no components? The export action is disabled and the deployment is considered incomplete.

## Requirements *(mandatory)*

### Functional Requirements

#### Deployment Management

- **FR-001**: Users MUST be able to create a new named deployment and save it as a draft in `deployments/<name>.json`. Deployment names MUST match `^[A-Za-z0-9._-]+$`; invalid names MUST be rejected with a clear error message.
- **FR-002**: A deployment JSON MUST contain a `status` field (`"draft"` or `"export"`) and an `export_version` integer that starts at `0` and increments by 1 each time the deployment is exported.
- **FR-003**: Users MUST be able to add one or more flavours from the infra catalogue to a deployment.
- **FR-004**: Users MUST be able to add additional flavours to an existing draft deployment at any time before export.
- **FR-005**: Users MUST be able to remove a component from a deployment while it is in draft status.
- **FR-005a**: Each component MUST have a user-editable `label` field that defaults to the source flavour's `display_name`. The label is used as the section heading in the UI and in the generated PDF.
- **FR-005b**: Each component MUST have a `position` integer. Users MUST be able to reorder components within a deployment via up/down controls in the fine-tuning UI. The PDF MUST render component sections in ascending `position` order.
- **FR-006**: Each component in a deployment MUST store its own copy of the sizing values (decoupled from the live infra catalogue after import).
- **FR-007**: Deployments MUST support optional prefix and suffix text at both the deployment level and per-component level.

#### Fine-tuning

- **FR-008**: Users MUST be able to edit all sizing fields (CPU, memory, disk, network, software, count, comment) on each component within a deployment.
- **FR-009**: For fields using dynamic formulas, the UI MUST display an input for each `{variable}` placeholder found in the formula string and show the resolved arithmetic result in real time. Supported operators are `+`, `-`, `*`, `/`, and parentheses. A non-positive or non-numeric result MUST be treated as an error state.
- **FR-010**: The export action MUST be blocked and clearly indicated as unavailable while any formula variable in any component remains unset or invalid.
- **FR-011**: Changes made during fine-tuning MUST be persisted to the deployment JSON on save, without affecting the source infra files.

#### Export and CI Integration

- **FR-012**: When a user initiates export, the UI MUST prompt for author (required, semicolon-separated "Surname, Firstname" tokens) and notes (optional). On confirmation, the `export_version` counter MUST be incremented by 1, a `DeploymentVersionEntry` MUST be appended to `version_history`, `status` MUST be set to `"export"`, and the file MUST be committed to the repository.
- **FR-012a**: A user MUST be able to revert an exported deployment back to `"draft"` status at any time via the UI. The `export_version` value is preserved unchanged during a revert; it only increments on the next export.
- **FR-013**: The CI pipeline (both GitHub Actions and GitLab CI) MUST detect all `deployments/*.json` files with `"status": "export"` and build a PDF for each using the project theme. The output file MUST be named `<deployment-name>-v<export_version>.pdf`; each export version produces a distinct file and does not overwrite previous versions.
- **FR-014**: Generated PDFs MUST use the same AsciiDoc rendering pipeline and theme as the existing product document builder.
- **FR-015**: The CI pipeline MUST skip PDF generation for deployment files with `"status": "draft"`.
- **FR-016**: Prefix and suffix text defined in a deployment MUST be included in the generated AsciiDoc document in the correct position relative to component tables.
- **FR-016a**: The generated PDF MUST include a version history table (columns: Version, Date, Author, Notes) populated from the deployment's `version_history` list, rendered after all component sections using the same AsciiDoc table format as the existing product version history.

#### Infrastructure / Gateway

- **FR-017**: All services MUST be routed through a single Traefik reverse proxy on one host port using path-based routing: `/` → Heimdall dashboard, `/editor` → Web Editor frontend, `/editor/api` → Web Editor backend, `/composer` → Deployment Composer frontend, `/composer/api` → Deployment Composer backend.
- **FR-018**: Traefik routing rules MUST be defined declaratively in the Docker Compose configuration (labels or dynamic file provider).
- **FR-019**: The Heimdall dashboard MUST be pre-configured with tiles for the Web Editor (`/editor`) and Deployment Composer (`/composer`).
- **FR-020**: The Heimdall dashboard MUST serve as the default landing page at the gateway root path (`/`).

### Key Entities

- **Deployment**: A named collection of components, with a `status` (`draft` or `export`), a monotonic `export_version` counter (starts at 0, increments on each export), a `version_history` list of export entries (see DeploymentVersionEntry), optional deployment-level prefix/suffix text, and metadata (created date, last modified date).
- **DeploymentVersionEntry**: A record appended to `version_history` on each export. Fields: `export_version` (integer), `date` (ISO 8601), `author` (semicolon-separated "Surname, Firstname" tokens, same validation as product version entries), `notes` (optional string). Rendered as a row in the PDF version history table.
- **DeploymentComponent**: A copy of a flavour's sizing data (system, CPU, memory, disk, network, software, count, comment, cpu\_clocking) bound to a deployment. Has a user-editable `label` (defaults to the source flavour's `display_name`) used as the PDF section heading, and a `position` integer controlling render order (ascending). Includes optional component-level prefix/suffix text and tracks the source product, size, and flavour shortnames for reference.
- **FormulaVariable**: A named input variable for a dynamic formula field within a component. Stores the user-supplied value used to resolve the formula to a concrete number.
- **DeploymentStatus**: An enumeration — `draft` (editable, no CI build triggered) or `export` (CI builds a PDF; user may revert to `draft` to resume editing, incrementing `export_version` again on the next export).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can compose, fine-tune, and export a deployment with at least five components in under 10 minutes from a cold start.
- **SC-002**: The export gate reliably prevents export when any formula variable is unresolved — zero false negatives in testing across all component types.
- **SC-003**: The CI pipeline produces a correctly themed PDF for every deployment with `"status": "export"` within the normal pipeline runtime.
- **SC-004**: All three web interfaces are reachable through a single host port with no additional configuration required after `docker compose up`.
- **SC-005**: A user arriving at the gateway root is presented with the Heimdall dashboard within 3 seconds of the stack being healthy.
- **SC-006**: Editing a formula variable input produces a resolved value update visible to the user within 1 second.

## Clarifications

### Session 2026-05-31 (continued)

- Q: What formula syntax is supported for dynamic fields? → A: Free-form arithmetic expressions using named `{variable}` placeholders (e.g., `{users} * 0.5`). Variable names are extracted by scanning for `{…}` tokens. Supported operators: `+`, `-`, `*`, `/`, and parentheses. Result must be a positive number; otherwise the field shows an error state and the export gate blocks.
- Q: Can an exported deployment be reverted to draft? → A: Yes — a user can revert to draft at any time via the UI (file updated and committed). Each new export increments a monotonic `export_version` counter on the deployment; CI uses the current status to decide whether to build a PDF.
- Q: What Traefik routing strategy is used? → A: Path-based routing on a single host. `/` → Heimdall dashboard, `/editor` → Web Editor frontend, `/editor/api` → Web Editor backend, `/composer` → Deployment Composer frontend, `/composer/api` → Deployment Composer backend.
- Q: What naming rules apply to deployment names? → A: Same pattern as existing shortnames — `^[A-Za-z0-9._-]+$`. Names are validated on creation; invalid names are rejected with a clear error message.
- Q: Do components get user-editable labels? → A: Yes — each component has a `label` field (defaults to the source flavour's `display_name`). The label is editable by the user and is used as the section heading in both the UI and the generated PDF.
- Q: How is version history recorded in deployment PDFs? → A: Each export appends a structured entry `{export_version, date, author, notes}` to a `version_history` list in the deployment JSON. The PDF renders a version history table (Version, Date, Author, Notes) using the same pattern as the existing product document builder. The export UI prompts the user for author and notes before confirming export.
- Q: Can components be reordered within a deployment? → A: Yes — each component has a `position` integer. Users can reorder components in the fine-tuning UI (up/down controls). The PDF renders component sections in ascending `position` order.
- Q: How are generated PDF artifacts named? → A: `<deployment-name>-v<export_version>.pdf` — each export produces a distinct file (e.g., `acme-prod-v1.pdf`, `acme-prod-v2.pdf`). Previous versions are not overwritten.

## Assumptions

- The deployment JSON schema is a new schema independent of the infra JSON schemas, stored under `deployments/` at the repository root (a new top-level directory alongside `infra/`, `src/`, and `docs/`).
- A deployment component is fully self-contained — the sizing values are copied at import time; subsequent changes to infra files do not affect existing deployments.
- Formula variables use `{variable_name}` placeholder syntax within arithmetic expressions (`+`, `-`, `*`, `/`, parentheses). All variable inputs are numeric. String-interpolation and scripting-language formulas are out of scope.
- The Heimdall dashboard is configured via its standard configuration file and does not require a custom build.
- The Deployment Composer is a new standalone application (separate frontend + backend) that runs alongside the existing Web Editor, following the same technology choices (Vue 3 frontend, FastAPI backend) to minimise new dependencies.
- Authentication and access control are out of scope for v1 — the application is intended for internal/single-team use.
- The existing theme mechanism (`theme.yml`) is reused for deployment PDFs without modification.
- PDF export is performed asynchronously by CI; the Deployment Composer UI does not wait for or display the PDF build result.
- The `deployments/` directory is tracked in Git; the CI pipeline reads from the committed state of the repository.
- Traefik uses path-based routing on a single host; no DNS configuration or subdomain setup is required. All services are accessible via path prefixes on `localhost:<port>`.
- No changes to production Kubernetes or other orchestration environments are in scope for this feature.
