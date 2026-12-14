"""Pydantic mirror of the Hindsight v1.2.1 document-transfer schema (documents-only archive).

Source of truth: Hindsight 1.2.1 / hindsight-api-slim/
hindsight_api/engine/transfer/schema.py (read-only reference). Only the fields the
daily-authored pipeline writes are mirrored here; unknown extra fields are rejected so
a drift in the installed server fails loudly instead of silently dropping data.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, StrictBool, field_validator

SCHEMA_VERSION = 1
FACT_TYPES = ("experience", "world")


def _finite_utc(value: datetime | None) -> datetime | None:
    """Reject the year-1/9999 placeholder bounds the server refuses to import."""
    if value is None:
        return None
    if value.year <= 1 or value.year >= 9999:
        raise ValueError("placeholder open bound is not importable")
    return value


class CausalRelation(BaseModel):
    relation_type: str
    target_fact_index: int


class Fact(BaseModel):
    model_config = {"extra": "forbid"}

    text: str = Field(min_length=1)
    source_id: str | None = None
    fact_type: str
    context: str | None = None
    event_date: datetime | None = None
    occurred_start: datetime | None = None
    occurred_end: datetime | None = None
    mentioned_at: datetime | None = None
    metadata: dict[str, str] = Field(default_factory=dict)
    tags: list[str] = Field(default_factory=list)
    observation_scopes: object | None = None
    chunk_index: int | None = None
    entities: list[str] = Field(default_factory=list)
    # Import option only. Legacy archives omit this field.
    resolve_entities: StrictBool = True
    causal_relations: list[CausalRelation] = Field(default_factory=list)
    created_at: datetime | None = None
    consolidated_at: datetime | None = None
    consolidation_failed_at: datetime | None = None

    @field_validator("fact_type")
    @classmethod
    def _type_ok(cls, value: str) -> str:
        if value not in FACT_TYPES:
            raise ValueError(f"fact_type must be one of {FACT_TYPES}")
        return value

    @field_validator("event_date", "occurred_start", "occurred_end", "mentioned_at")
    @classmethod
    def _dates(cls, value: datetime | None) -> datetime | None:
        return _finite_utc(value)


class Chunk(BaseModel):
    model_config = {"extra": "forbid"}

    chunk_index: int
    chunk_text: str = Field(min_length=1)


class ObservationSource(BaseModel):
    model_config = {"extra": "forbid"}

    document_id: str
    fact_index: int


class Observation(BaseModel):
    model_config = {"extra": "forbid"}

    source_id: str | None = None
    text: str = Field(min_length=1)
    created_at: datetime | None = None
    tags: list[str] = Field(default_factory=list)
    event_date: datetime | None = None
    occurred_start: datetime | None = None
    occurred_end: datetime | None = None
    mentioned_at: datetime | None = None
    observation_scopes: object | None = None
    proof_count: int = 1
    sources: list[ObservationSource] = Field(default_factory=list)


class Document(BaseModel):
    model_config = {"extra": "forbid"}

    id: str = Field(min_length=1)
    original_text: str | None = None
    retain_params: dict | None = None
    tags: list[str] = Field(default_factory=list)
    created_at: datetime | None = None
    chunks: list[Chunk] = Field(default_factory=list)
    facts: list[Fact] = Field(default_factory=list)


class Manifest(BaseModel):
    model_config = {"extra": "forbid"}

    schema_version: int = SCHEMA_VERSION
    source_bank_id: str
    exported_at: datetime | None = None
    document_count: int = 0
    fact_count: int = 0
    observation_count: int = 0
    archive_type: Literal["documents", "bank"] = "documents"
    includes_history: bool = False


__all__ = ["SCHEMA_VERSION", "FACT_TYPES", "Fact", "Chunk", "Observation",
           "ObservationSource", "Document", "Manifest", "CausalRelation"]