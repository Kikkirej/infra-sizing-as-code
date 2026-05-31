from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path

from models.deployment import (
    Deployment,
    DeploymentComponent,
    DeploymentStatus,
    DeploymentSummary,
)

REPO_ROOT = Path(os.environ.get("REPO_ROOT", "."))


def _deployments_dir() -> Path:
    d = REPO_ROOT / "deployments"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _path(name: str) -> Path:
    return _deployments_dir() / f"{name}.json"


def list_deployments() -> list[DeploymentSummary]:
    result = []
    for p in sorted(_deployments_dir().glob("*.json")):
        try:
            data = json.loads(p.read_text())
            result.append(DeploymentSummary(
                name=data["name"],
                status=data["status"],
                export_version=data.get("export_version", 0),
                last_modified=data.get("last_modified", ""),
                component_count=len(data.get("components", [])),
            ))
        except Exception:
            pass
    return result


def get_deployment(name: str) -> Deployment | None:
    p = _path(name)
    if not p.exists():
        return None
    return Deployment.model_validate_json(p.read_text())


def save_deployment(deployment: Deployment) -> None:
    deployment.last_modified = date.today().isoformat()
    _path(deployment.name).write_text(
        deployment.model_dump_json(indent=2), encoding="utf-8"
    )


def delete_deployment(name: str) -> bool:
    p = _path(name)
    if not p.exists():
        return False
    p.unlink()
    return True


def import_flavour(
    deployment: Deployment,
    product: str,
    size: str,
    flavour_shortname: str,
    flavour_display_name: str,
    servers: list[dict],
) -> Deployment:
    next_position = max((c.position for c in deployment.components), default=0) + 1
    for server in servers:
        component = DeploymentComponent(
            position=next_position,
            label=flavour_display_name,
            source_product=product,
            source_size=size,
            source_flavour=flavour_shortname,
            system=server["system"],
            count=server.get("count", 1),
            cpu=server["cpu"],
            cpu_clocking=server.get("cpu_clocking", ""),
            memory=server["memory"],
            disk=server.get("disk", []),
            network=server.get("network", []),
            software=server.get("software", []),
            comment=server.get("comment", ""),
            formula_variables={},
        )
        deployment.components.append(component)
        next_position += 1
    return deployment


def add_component(deployment: Deployment, component: DeploymentComponent) -> Deployment:
    deployment.components.append(component)
    return deployment


def remove_component(deployment: Deployment, position: int) -> Deployment:
    deployment.components = [c for c in deployment.components if c.position != position]
    return deployment
