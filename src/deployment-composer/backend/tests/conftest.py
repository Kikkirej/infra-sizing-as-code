from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Make the backend app importable
sys.path.insert(0, str(Path(__file__).parent.parent))

REPO_ROOT_REAL = Path(__file__).parent.parent.parent.parent.parent  # repo root


def _write_servers_json(dest: Path, servers: list) -> None:
    dest.write_text(json.dumps(servers))


def _build_minimal_infra(tmp_path: Path) -> None:
    infra_dir = tmp_path / "infra"
    infra_dir.mkdir(parents=True)

    # products.json
    products = [{"shortname": "acme-crm", "display_name": "ACME CRM Platform"}]
    (infra_dir / "products.json").write_text(json.dumps(products))

    product_dir = infra_dir / "acme-crm"
    product_dir.mkdir()
    (product_dir / "meta.json").write_text("{}")
    (product_dir / "prefix.adoc").write_text("")
    (product_dir / "suffix.adoc").write_text("")

    sizes = [{"shortname": "small", "display_name": "Small (100 Users)"}]
    (product_dir / "sizes.json").write_text(json.dumps(sizes))

    small_dir = product_dir / "small"
    small_dir.mkdir()
    (small_dir / "prefix.adoc").write_text("")
    (small_dir / "suffix.adoc").write_text("")

    flavours = [
        {"shortname": "appserver", "display_name": "Application Servers"},
        {"shortname": "dbserver", "display_name": "Database Servers"},
    ]
    (small_dir / "flavours.json").write_text(json.dumps(flavours))

    # appserver
    appserver_dir = small_dir / "appserver"
    appserver_dir.mkdir()
    appservers = [
        {
            "system": "Application Server",
            "count": 2,
            "cpu": {"type": "static", "value": 8, "unit": "vCPU"},
            "cpu_clocking": "3.0 GHz",
            "memory": {"type": "static", "value": 32, "unit": "GB"},
            "disk": [
                {"size": {"type": "static", "value": 100, "unit": "GB"}, "performance": "NVMe SSD", "comment": "OS"},
                {"size": {"type": "static", "value": 200, "unit": "GB"}, "performance": "NVMe SSD", "comment": "App data"},
            ],
            "network": ["2× 10GbE"],
            "software": ["OpenJDK 17", "NGINX 1.25"],
            "comment": "Active/active pair",
        }
    ]
    _write_servers_json(appserver_dir / "servers.json", appservers)
    (appserver_dir / "meta.json").write_text("{}")

    # dbserver
    dbserver_dir = small_dir / "dbserver"
    dbserver_dir.mkdir()
    dbservers = [
        {
            "system": "Database Server",
            "count": 1,
            "cpu": {"type": "static", "value": 16, "unit": "vCPU"},
            "cpu_clocking": "2.8 GHz",
            "memory": {"type": "static", "value": 64, "unit": "GB"},
            "disk": [
                {"size": {"type": "static", "value": 500, "unit": "GB"}, "performance": "NVMe SSD", "comment": "Data"},
            ],
            "network": [],
            "software": ["PostgreSQL 15"],
            "comment": "",
        }
    ]
    _write_servers_json(dbserver_dir / "servers.json", dbservers)
    (dbserver_dir / "meta.json").write_text("{}")


def _init_git_repo(path: Path) -> None:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "HOME": str(path)}
    subprocess.run(["git", "init", str(path)], check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", str(path), "config", "user.email", "test@test.com"], check=True, capture_output=True, env=env)
    subprocess.run(["git", "-C", str(path), "config", "user.name", "Test Runner"], check=True, capture_output=True, env=env)


@pytest.fixture
def repo_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    _build_minimal_infra(tmp_path)
    (tmp_path / "deployments").mkdir()
    _init_git_repo(tmp_path)

    monkeypatch.setenv("REPO_ROOT", str(tmp_path))
    import services.deployment_store as ds
    import routers.catalogue as cat
    import routers.deployments as dep
    import services.git_service as gs

    monkeypatch.setattr(ds, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(cat, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(dep, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(gs, "REPO_ROOT", tmp_path)

    return tmp_path


@pytest.fixture
def client(repo_root: Path) -> TestClient:
    from main import app
    return TestClient(app, raise_server_exceptions=True)
