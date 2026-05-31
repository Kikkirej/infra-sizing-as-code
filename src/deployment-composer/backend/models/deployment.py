from __future__ import annotations

import re
from enum import Enum
from typing import Literal, Union

from pydantic import BaseModel, Field, field_validator

_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_AUTHOR_TOKEN = re.compile(r"^[A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' -]*, [A-Za-zÀ-ÿ][A-Za-zÀ-ÿ' -]*$")


class DeploymentStatus(str, Enum):
    draft = "draft"
    export = "export"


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


class DeploymentSummary(BaseModel):
    name: str
    status: DeploymentStatus
    export_version: int
    last_modified: str
    component_count: int


class CreateDeploymentRequest(BaseModel):
    name: str
    prefix_text: str = ""
    suffix_text: str = ""

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not _NAME_RE.match(v):
            raise ValueError(f"Invalid deployment name: {v!r}")
        return v


class ExportRequest(BaseModel):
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
