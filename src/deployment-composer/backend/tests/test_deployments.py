from __future__ import annotations

import json


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _appserver_component():
    return {
        "position": 1,
        "label": "Application Servers",
        "source_product": "acme-crm",
        "source_size": "small",
        "source_flavour": "appserver",
        "system": "Application Server",
        "count": 2,
        "cpu": {"type": "static", "unit": "vCPU", "value": 8.0},
        "cpu_clocking": "3.0 GHz",
        "memory": {"type": "static", "unit": "GB", "value": 32.0},
        "disk": [
            {"size": {"type": "static", "unit": "GB", "value": 100.0}, "performance": "NVMe SSD", "comment": "OS"},
        ],
        "network": ["2× 10GbE"],
        "software": ["OpenJDK 17"],
        "comment": "",
        "formula_variables": {},
    }


def _create_deployment(client, name="test-deploy"):
    return client.post("/api/deployments", json={"name": name})


# ---------------------------------------------------------------------------
# CRUD tests
# ---------------------------------------------------------------------------

def test_create_deployment(client):
    r = _create_deployment(client)
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "test-deploy"
    assert data["status"] == "draft"
    assert data["export_version"] == 0
    assert data["components"] == []


def test_create_deployment_conflict(client):
    _create_deployment(client)
    r = _create_deployment(client)
    assert r.status_code == 409
    assert "already exists" in r.json()["detail"]


def test_get_deployment(client):
    _create_deployment(client)
    r = client.get("/api/deployments/test-deploy")
    assert r.status_code == 200
    assert r.json()["name"] == "test-deploy"


def test_get_deployment_not_found(client):
    r = client.get("/api/deployments/does-not-exist")
    assert r.status_code == 404


def test_list_deployments(client):
    _create_deployment(client, "alpha")
    _create_deployment(client, "beta")
    r = client.get("/api/deployments")
    assert r.status_code == 200
    names = [d["name"] for d in r.json()]
    assert "alpha" in names
    assert "beta" in names


def test_update_draft_deployment(client):
    _create_deployment(client)
    r = client.get("/api/deployments/test-deploy")
    deployment = r.json()
    deployment["prefix_text"] = "Hello"
    r2 = client.put("/api/deployments/test-deploy", json=deployment)
    assert r2.status_code == 200
    assert r2.json()["prefix_text"] == "Hello"


def test_update_deployment_with_component_fields(client):
    _create_deployment(client)
    r = client.get("/api/deployments/test-deploy")
    deployment = r.json()
    comp = _appserver_component()
    comp["formula_variables"] = {}
    deployment["components"] = [comp]
    r2 = client.put("/api/deployments/test-deploy", json=deployment)
    assert r2.status_code == 200
    assert r2.json()["components"][0]["label"] == "Application Servers"


def test_delete_draft_deployment(client):
    _create_deployment(client)
    r = client.delete("/api/deployments/test-deploy")
    assert r.status_code == 204
    assert client.get("/api/deployments/test-deploy").status_code == 404


def test_delete_exported_deployment_fails(client, repo_root):
    _create_deployment(client)
    # add a component to enable export
    r = client.get("/api/deployments/test-deploy")
    deployment = r.json()
    deployment["components"] = [_appserver_component()]
    client.put("/api/deployments/test-deploy", json=deployment)

    client.post("/api/deployments/test-deploy/export", json={"author": "Doe, John", "notes": ""})
    r = client.delete("/api/deployments/test-deploy")
    assert r.status_code == 409
    assert "exported" in r.json()["detail"]


# ---------------------------------------------------------------------------
# Export / Revert tests
# ---------------------------------------------------------------------------

def _setup_exportable(client, name="exp-deploy"):
    _create_deployment(client, name)
    r = client.get(f"/api/deployments/{name}")
    deployment = r.json()
    deployment["components"] = [_appserver_component()]
    client.put(f"/api/deployments/{name}", json=deployment)
    return name


def test_export_all_formulas_resolved(client, repo_root):
    name = _setup_exportable(client)
    r = client.post(f"/api/deployments/{name}/export", json={"author": "Doe, John", "notes": "First"})
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "export"
    assert data["export_version"] == 1
    assert len(data["version_history"]) == 1


def test_export_missing_formula_variable_returns_409(client):
    _create_deployment(client, "dyn-deploy")
    r = client.get("/api/deployments/dyn-deploy")
    deployment = r.json()
    comp = _appserver_component()
    comp["memory"] = {"type": "dynamic", "unit": "GB", "formula": "{users} * 0.5"}
    comp["formula_variables"] = {}  # missing 'users'
    deployment["components"] = [comp]
    client.put("/api/deployments/dyn-deploy", json=deployment)

    r = client.post("/api/deployments/dyn-deploy/export", json={"author": "Doe, John", "notes": ""})
    assert r.status_code == 409
    detail = r.json()["detail"]
    assert detail["unresolved"][0]["variable"] == "users"


def test_export_formula_variable_zero_returns_409(client):
    _create_deployment(client, "zero-deploy")
    r = client.get("/api/deployments/zero-deploy")
    deployment = r.json()
    comp = _appserver_component()
    comp["memory"] = {"type": "dynamic", "unit": "GB", "formula": "{users} * 0"}
    comp["formula_variables"] = {"users": 10.0}
    deployment["components"] = [comp]
    client.put("/api/deployments/zero-deploy", json=deployment)

    r = client.post("/api/deployments/zero-deploy/export", json={"author": "Doe, John", "notes": ""})
    assert r.status_code == 409


def test_export_formula_variable_negative_returns_409(client):
    _create_deployment(client, "neg-deploy")
    r = client.get("/api/deployments/neg-deploy")
    deployment = r.json()
    comp = _appserver_component()
    comp["memory"] = {"type": "dynamic", "unit": "GB", "formula": "{users} * -1"}
    comp["formula_variables"] = {"users": 10.0}
    deployment["components"] = [comp]
    client.put("/api/deployments/neg-deploy", json=deployment)

    r = client.post("/api/deployments/neg-deploy/export", json={"author": "Doe, John", "notes": ""})
    assert r.status_code == 409


def test_export_empty_components_returns_409(client):
    _create_deployment(client, "empty-deploy")
    r = client.post("/api/deployments/empty-deploy/export", json={"author": "Doe, John", "notes": ""})
    assert r.status_code == 409
    assert "no components" in r.json()["detail"]


def test_export_already_exported_returns_409(client, repo_root):
    name = _setup_exportable(client, "exp2-deploy")
    client.post(f"/api/deployments/{name}/export", json={"author": "Doe, John", "notes": ""})
    r = client.post(f"/api/deployments/{name}/export", json={"author": "Doe, John", "notes": ""})
    assert r.status_code == 409


def test_revert_exported_to_draft(client, repo_root):
    name = _setup_exportable(client, "rev-deploy")
    client.post(f"/api/deployments/{name}/export", json={"author": "Doe, John", "notes": ""})
    r = client.post(f"/api/deployments/{name}/revert")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "draft"
    assert data["export_version"] == 1  # preserved


def test_revert_already_draft_returns_409(client):
    _create_deployment(client, "draft-rev")
    r = client.post("/api/deployments/draft-rev/revert")
    assert r.status_code == 409
