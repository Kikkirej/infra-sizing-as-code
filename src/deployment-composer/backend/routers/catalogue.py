from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException

REPO_ROOT = Path(os.environ.get("REPO_ROOT", "."))

router = APIRouter()


def _load_products() -> list[dict]:
    return json.loads((REPO_ROOT / "infra" / "products.json").read_text())


def _load_sizes(product_dir: Path) -> list[dict]:
    return json.loads((product_dir / "sizes.json").read_text())


def _load_flavours(size_dir: Path) -> list[dict]:
    return json.loads((size_dir / "flavours.json").read_text())


def _load_servers(flavour_dir: Path) -> list[dict]:
    return json.loads((flavour_dir / "servers.json").read_text())


@router.get("/catalogue")
def list_catalogue() -> list[dict]:
    products = _load_products()
    result = []
    for product_entry in products:
        product_shortname = product_entry["shortname"]
        product_dir = REPO_ROOT / "infra" / product_shortname
        if not product_dir.is_dir():
            continue
        try:
            size_entries = _load_sizes(product_dir)
        except Exception:
            continue

        sizes = []
        for size_entry in size_entries:
            size_dir = product_dir / size_entry["shortname"]
            if not size_dir.is_dir():
                continue
            try:
                flavour_entries = _load_flavours(size_dir)
            except Exception:
                continue

            flavours = [
                {"shortname": fl["shortname"], "display_name": fl["display_name"]}
                for fl in flavour_entries
                if (size_dir / fl["shortname"]).is_dir()
            ]

            sizes.append({
                "shortname": size_entry["shortname"],
                "display_name": size_entry["display_name"],
                "flavours": flavours,
            })

        result.append({
            "shortname": product_shortname,
            "display_name": product_entry["display_name"],
            "sizes": sizes,
        })

    return result


@router.get("/catalogue/{product}/{size}/{flavour}")
def get_flavour(product: str, size: str, flavour: str) -> dict:
    flavour_dir = REPO_ROOT / "infra" / product / size / flavour
    if not flavour_dir.is_dir():
        raise HTTPException(404, detail=f"Flavour '{flavour}' not found in {product}/{size}.")

    # get display name from flavours.json
    size_dir = REPO_ROOT / "infra" / product / size
    try:
        flavour_entries = _load_flavours(size_dir)
    except Exception:
        raise HTTPException(404, detail=f"Flavour '{flavour}' not found in {product}/{size}.")

    display_name = flavour
    for fl in flavour_entries:
        if fl["shortname"] == flavour:
            display_name = fl["display_name"]
            break
    else:
        raise HTTPException(404, detail=f"Flavour '{flavour}' not found in {product}/{size}.")

    try:
        servers = _load_servers(flavour_dir)
    except Exception:
        raise HTTPException(404, detail=f"Flavour '{flavour}' not found in {product}/{size}.")

    return {
        "shortname": flavour,
        "display_name": display_name,
        "servers": servers,
    }
