"""Standalone AsciiDoc renderer for deployment documents.

Uses plain dataclasses — no Pydantic, no imports from backend models.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class DeploymentVersionEntryDoc:
    export_version: int
    date: str
    author: str
    notes: str = ""


@dataclass
class _TypedValueDoc:
    type: str
    unit: str
    value: float = 0.0
    formula: str = ""

    def render(self) -> str:
        if self.type == "static":
            v = int(self.value) if self.value == int(self.value) else self.value
            return f"{v} {self.unit}"
        return f"{self.formula} {self.unit}"


@dataclass
class _PartitionDoc:
    size: _TypedValueDoc
    performance: str
    comment: str = ""


@dataclass
class DeploymentComponentDoc:
    position: int
    label: str
    system: str
    count: int = 1
    cpu: _TypedValueDoc = field(default_factory=lambda: _TypedValueDoc("static", "vCPU"))
    cpu_clocking: str = ""
    memory: _TypedValueDoc = field(default_factory=lambda: _TypedValueDoc("static", "GB"))
    disk: list[_PartitionDoc] = field(default_factory=list)
    network: list[str] = field(default_factory=list)
    software: list[str] = field(default_factory=list)
    comment: str = ""
    prefix_text: str = ""
    suffix_text: str = ""


@dataclass
class DeploymentDoc:
    name: str
    components: list[DeploymentComponentDoc] = field(default_factory=list)
    prefix_text: str = ""
    suffix_text: str = ""
    version_history: list[DeploymentVersionEntryDoc] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _render_partition_table(partitions: list[_PartitionDoc]) -> str:
    lines = [
        '[cols="3,3,3",options="header"]',
        "!===",
        "! Size ! Perform- +\nance ! Comment/ +\nUsage",
    ]
    for p in partitions:
        lines.append(f"! {p.size.render()} ! {p.performance} ! {p.comment}")
    lines.append("!===")
    return "\n".join(lines)


def render_server_table_from_component(component: DeploymentComponentDoc) -> str:
    col_spec = '[cols="15,14,13,43,33",options="header"]'
    header = "| System | CPU | Memory | Disk | Comment"
    lines = [col_spec, "|===", header]

    system_cell = (
        component.system if component.count == 1 else f"{component.system} [{component.count}]"
    )
    cpu_cell = f"{component.cpu.render()}"
    if component.cpu_clocking:
        cpu_cell += f" ({component.cpu_clocking})"
    memory_cell = component.memory.render()
    disk_cell = _render_partition_table(component.disk) if component.disk else ""

    comment_parts = []
    for item in component.software:
        comment_parts.append(f"* {item}")
    for item in component.network:
        comment_parts.append(f"* {item}")
    if component.comment:
        if comment_parts:
            comment_parts.append("")
        comment_parts.append(component.comment)
    comment_cell = "\n".join(comment_parts)

    lines += [
        "",
        f"| {system_cell}",
        f"| {cpu_cell}",
        f"| {memory_cell}",
        f"a|\n{disk_cell}",
        f"a| {comment_cell}",
    ]

    lines.append("|===")
    return "\n".join(lines) + "\n"


def render_deployment_version_table(version_history: list[DeploymentVersionEntryDoc]) -> str:
    lines = [
        "== Version History\n",
        '[cols="15,15,30,40",options="header"]',
        "|===",
        "| Version | Date | Author(s) | Notes",
    ]
    for entry in version_history:
        notes_cell = entry.notes or ""
        lines.append(f"| v{entry.export_version} | {entry.date} | {entry.author} | {notes_cell}")
    lines.append("|===")
    return "\n".join(lines) + "\n"


def render_deployment_document(doc: DeploymentDoc) -> str:
    parts = [
        f"= {doc.name}",
        ":doctype: book",
        ":toc:",
        ":title-page:",
        ":nofooter:",
        "",
    ]

    if doc.prefix_text:
        parts.append(doc.prefix_text + "\n")

    for comp in sorted(doc.components, key=lambda c: c.position):
        parts.append(f"=== {comp.label}\n")
        if comp.prefix_text:
            parts.append(comp.prefix_text + "\n")
        parts.append(render_server_table_from_component(comp))
        if comp.suffix_text:
            parts.append(comp.suffix_text + "\n")

    if doc.suffix_text:
        parts.append(doc.suffix_text + "\n")

    if doc.version_history:
        parts.append(render_deployment_version_table(doc.version_history))

    return "\n".join(parts)
