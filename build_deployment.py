"""CLI: build a deployment AsciiDoc + PDF.

Usage:
    python3 build_deployment.py <deployment-name>

Reads:  deployments/<name>.json
Writes: output/<name>.adoc  (and calls asciidoctor-pdf)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from src.deployment_renderer import (
    DeploymentComponentDoc,
    DeploymentDoc,
    DeploymentVersionEntryDoc,
    _PartitionDoc,
    _TypedValueDoc,
    render_deployment_document,
)


def _typed_value(raw: dict) -> _TypedValueDoc:
    return _TypedValueDoc(
        type=raw.get("type", "static"),
        unit=raw.get("unit", ""),
        value=float(raw.get("value", 0)),
        formula=raw.get("formula", ""),
    )


def _partition(raw: dict) -> _PartitionDoc:
    return _PartitionDoc(
        size=_typed_value(raw["size"]),
        performance=raw.get("performance", ""),
        comment=raw.get("comment", ""),
    )


def _component(raw: dict) -> DeploymentComponentDoc:
    return DeploymentComponentDoc(
        position=raw.get("position", 0),
        label=raw.get("label", ""),
        system=raw.get("system", ""),
        count=raw.get("count", 1),
        cpu=_typed_value(raw.get("cpu", {})),
        cpu_clocking=raw.get("cpu_clocking", ""),
        memory=_typed_value(raw.get("memory", {})),
        disk=[_partition(p) for p in raw.get("disk", [])],
        network=raw.get("network", []),
        software=raw.get("software", []),
        comment=raw.get("comment", ""),
        prefix_text=raw.get("prefix_text", ""),
        suffix_text=raw.get("suffix_text", ""),
    )


def build(name: str) -> None:
    deployment_path = Path("deployments") / f"{name}.json"
    if not deployment_path.exists():
        print(f"ERROR: {deployment_path} not found", file=sys.stderr)
        sys.exit(1)

    raw = json.loads(deployment_path.read_text())

    doc = DeploymentDoc(
        name=raw["name"],
        prefix_text=raw.get("prefix_text", ""),
        suffix_text=raw.get("suffix_text", ""),
        components=[_component(c) for c in raw.get("components", [])],
        version_history=[
            DeploymentVersionEntryDoc(
                export_version=e["export_version"],
                date=e["date"],
                author=e["author"],
                notes=e.get("notes", ""),
            )
            for e in raw.get("version_history", [])
        ],
    )

    adoc_content = render_deployment_document(doc)

    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)

    adoc_path = output_dir / f"{name}.adoc"
    adoc_path.write_text(adoc_content, encoding="utf-8")
    print(f"Wrote {adoc_path}")

    export_version = raw.get("export_version", 0)
    pdf_path = output_dir / f"{name}-v{export_version}.pdf"

    cmd = [
        "asciidoctor-pdf",
        "-a", "pdf-theme=default-with-fallback-font",
        "-a", f"pdf-themesdir={Path('theme.yml').parent}",
        "-o", str(pdf_path),
        str(adoc_path),
    ]

    # Try theme.yml if it exists
    theme_path = Path("theme.yml")
    if theme_path.exists():
        cmd = [
            "asciidoctor-pdf",
            "-a", f"pdf-theme={theme_path}",
            "-o", str(pdf_path),
            str(adoc_path),
        ]

    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"ERROR: asciidoctor-pdf failed for {name}", file=sys.stderr)
        sys.exit(result.returncode)
    print(f"PDF: {pdf_path}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python3 build_deployment.py <deployment-name>", file=sys.stderr)
        sys.exit(1)
    build(sys.argv[1])
