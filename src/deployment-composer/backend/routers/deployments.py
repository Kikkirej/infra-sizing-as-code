from __future__ import annotations

import ast
import math
import os
import re
from datetime import date
from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from models.deployment import (
    CreateDeploymentRequest,
    Deployment,
    DeploymentStatus,
    DeploymentSummary,
    DeploymentVersionEntry,
    ExportRequest,
)
from services import deployment_store, git_service

REPO_ROOT = Path(os.environ.get("REPO_ROOT", "."))

router = APIRouter()

_VAR_RE = re.compile(r"\{(\w+)\}")


# ---------------------------------------------------------------------------
# Formula validation (safe AST evaluator, no new dependency)
# ---------------------------------------------------------------------------

class _SafeEval(ast.NodeVisitor):
    _ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div)
    _ALLOWED_UNARY = (ast.USub,)

    def visit_Expression(self, node):
        self.visit(node.body)

    def visit_Constant(self, node):
        pass  # numeric literals are fine

    # Python <3.8 compatibility alias
    visit_Num = visit_Constant

    def visit_BinOp(self, node):
        if not isinstance(node.op, self._ALLOWED_BINOPS):
            raise ValueError(f"Unsupported binary operator: {type(node.op).__name__}")
        self.visit(node.left)
        self.visit(node.right)

    def visit_UnaryOp(self, node):
        if not isinstance(node.op, self._ALLOWED_UNARY):
            raise ValueError(f"Unsupported unary operator: {type(node.op).__name__}")
        self.visit(node.operand)

    def generic_visit(self, node):
        raise ValueError(f"Unsupported expression node: {type(node).__name__}")


def _evaluate_formula(formula: str, variables: dict[str, float]) -> float:
    """Substitute {var} tokens and evaluate using a whitelisted AST."""
    def _replace(m):
        name = m.group(1)
        if name not in variables:
            raise KeyError(name)
        return str(variables[name])

    try:
        expr = _VAR_RE.sub(_replace, formula)
    except KeyError as e:
        raise ValueError(f"Missing variable: {e}")

    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"Formula syntax error: {e}")

    _SafeEval().visit(tree)
    result = eval(compile(tree, "<formula>", "eval"))  # noqa: S307 — AST-whitelisted
    return float(result)


def _validate_formulas(deployment: Deployment) -> list[dict]:
    unresolved = []
    for comp in deployment.components:
        for field_name in ("cpu", "memory"):
            tv = getattr(comp, field_name)
            if tv.type == "dynamic":
                try:
                    result = _evaluate_formula(tv.formula, comp.formula_variables)
                    if not math.isfinite(result) or result <= 0:
                        raise ValueError("Result is not a positive finite number")
                except Exception as exc:
                    vars_in_formula = _VAR_RE.findall(tv.formula)
                    for var in vars_in_formula:
                        unresolved.append({
                            "component_label": comp.label,
                            "field": field_name,
                            "variable": var,
                        })
        # check disk partitions
        for i, partition in enumerate(comp.disk):
            tv = partition.size
            if tv.type == "dynamic":
                try:
                    result = _evaluate_formula(tv.formula, comp.formula_variables)
                    if not math.isfinite(result) or result <= 0:
                        raise ValueError("Result is not a positive finite number")
                except Exception:
                    vars_in_formula = _VAR_RE.findall(tv.formula)
                    for var in vars_in_formula:
                        unresolved.append({
                            "component_label": comp.label,
                            "field": f"disk[{i}].size",
                            "variable": var,
                        })
    # deduplicate by (component_label, field, variable)
    seen = set()
    deduped = []
    for item in unresolved:
        key = (item["component_label"], item["field"], item["variable"])
        if key not in seen:
            seen.add(key)
            deduped.append(item)
    return deduped


# ---------------------------------------------------------------------------
# CRUD Endpoints
# ---------------------------------------------------------------------------

@router.get("/deployments", response_model=list[DeploymentSummary])
def list_deployments():
    return deployment_store.list_deployments()


@router.post("/deployments", response_model=Deployment, status_code=201)
def create_deployment(body: CreateDeploymentRequest):
    existing = deployment_store.get_deployment(body.name)
    if existing is not None:
        raise HTTPException(409, detail=f"Deployment '{body.name}' already exists.")

    today = date.today().isoformat()
    deployment = Deployment(
        name=body.name,
        status=DeploymentStatus.draft,
        export_version=0,
        created=today,
        last_modified=today,
        prefix_text=body.prefix_text,
        suffix_text=body.suffix_text,
    )
    deployment_store.save_deployment(deployment)
    return deployment


@router.get("/deployments/{name}", response_model=Deployment)
def get_deployment(name: str):
    deployment = deployment_store.get_deployment(name)
    if deployment is None:
        raise HTTPException(404, detail=f"Deployment '{name}' not found.")
    return deployment


@router.put("/deployments/{name}", response_model=Deployment)
def update_deployment(name: str, body: Deployment):
    existing = deployment_store.get_deployment(name)
    if existing is None:
        raise HTTPException(404, detail=f"Deployment '{name}' not found.")
    if existing.status == DeploymentStatus.export:
        raise HTTPException(409, detail="Cannot update an exported deployment. Revert to draft first.")
    deployment_store.save_deployment(body)
    return body


@router.delete("/deployments/{name}", status_code=204)
def delete_deployment(name: str):
    existing = deployment_store.get_deployment(name)
    if existing is None:
        raise HTTPException(404, detail=f"Deployment '{name}' not found.")
    if existing.status == DeploymentStatus.export:
        raise HTTPException(409, detail="Cannot delete an exported deployment. Revert to draft first.")
    deployment_store.delete_deployment(name)
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# Export / Revert
# ---------------------------------------------------------------------------

@router.post("/deployments/{name}/export", response_model=Deployment)
def export_deployment(name: str, body: ExportRequest):
    deployment = deployment_store.get_deployment(name)
    if deployment is None:
        raise HTTPException(404, detail=f"Deployment '{name}' not found.")
    if deployment.status == DeploymentStatus.export:
        raise HTTPException(409, detail=f"Deployment '{name}' is already exported. Revert to draft first.")
    if not deployment.components:
        raise HTTPException(409, detail="Export blocked: deployment has no components.")

    unresolved = _validate_formulas(deployment)
    if unresolved:
        raise HTTPException(
            409,
            detail={
                "message": "Export blocked: unresolved formula variables.",
                "unresolved": unresolved,
            },
        )

    deployment.export_version += 1
    entry = DeploymentVersionEntry(
        export_version=deployment.export_version,
        date=date.today().isoformat(),
        author=body.author,
        notes=body.notes,
    )
    deployment.version_history.append(entry)
    deployment.status = DeploymentStatus.export
    deployment_store.save_deployment(deployment)

    rel_path = f"deployments/{name}.json"
    git_service.commit_file(rel_path, f"export({name}): v{deployment.export_version}")

    return deployment


@router.post("/deployments/{name}/revert", response_model=Deployment)
def revert_deployment(name: str):
    deployment = deployment_store.get_deployment(name)
    if deployment is None:
        raise HTTPException(404, detail=f"Deployment '{name}' not found.")
    if deployment.status == DeploymentStatus.draft:
        raise HTTPException(409, detail=f"Deployment '{name}' is already in draft status.")

    deployment.status = DeploymentStatus.draft
    deployment_store.save_deployment(deployment)

    rel_path = f"deployments/{name}.json"
    git_service.commit_file(rel_path, f"revert({name}): back to draft")

    return deployment
