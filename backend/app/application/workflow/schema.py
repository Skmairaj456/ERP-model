"""
PP ERP — Workflow definition JSON schema (validation and typing).
Stored in workflow_definition.definition (JSONB).
"""
from typing import Any, Literal

from pydantic import BaseModel, Field


# --- Transition: from_state + event → to_state, optional guard/action ---
class TransitionDef(BaseModel):
    from_state: str = Field(..., alias="from")
    to: str
    event: str
    guard: str | None = None
    action: str | None = None

    class Config:
        populate_by_name = True


# --- Guard definitions (keyed by name in "guards" dict) ---
class GuardRole(BaseModel):
    type: Literal["role"] = "role"
    roles: list[str]


class GuardExpression(BaseModel):
    type: Literal["expression"] = "expression"
    expr: str  # Safe subset: context.xxx, entity.yyy, comparisons, and/or/not


class GuardAlways(BaseModel):
    type: Literal["always"] = "always"


class GuardMinAmount(BaseModel):
    type: Literal["min_amount"] = "min_amount"
    field: str = "total_amount"
    min: float | int = 0


# --- Action definitions (keyed by name in "actions" dict) ---
class ActionNoop(BaseModel):
    type: Literal["noop"] = "noop"


class ActionEmitEvent(BaseModel):
    type: Literal["emit_event"] = "emit_event"
    topic: str = "workflow.transitioned"
    payload_extra: dict[str, Any] | None = Field(None, alias="payload_extra")


class ActionUpdateEntityStatus(BaseModel):
    type: Literal["update_entity_status"] = "update_entity_status"
    status: str  # e.g. "approved", "completed"


class ActionCreateInvoice(BaseModel):
    type: Literal["create_invoice"] = "create_invoice"
    # Mapping is in code (order_to_invoice); no config needed for V1


class ActionCompleteWorkflow(BaseModel):
    type: Literal["complete_workflow"] = "complete_workflow"


# --- Full definition schema ---
class WorkflowDefinitionSchema(BaseModel):
    """Schema for workflow_definition.definition JSONB."""

    states: list[str] = Field(..., min_length=1)
    initial_state: str
    transitions: list[TransitionDef] = Field(default_factory=list)
    guards: dict[str, dict[str, Any]] = Field(default_factory=dict)
    actions: dict[str, dict[str, Any]] = Field(default_factory=dict)

    class Config:
        extra = "allow"  # Allow future keys (e.g. metadata)


def validate_definition(data: dict) -> WorkflowDefinitionSchema:
    """Validate and return parsed definition. Raises ValidationError if invalid."""
    return WorkflowDefinitionSchema.model_validate(data)


def definition_to_json_safe(defn: WorkflowDefinitionSchema) -> dict:
    """Convert back to JSON-serializable dict for DB storage."""
    return defn.model_dump(by_alias=True, exclude_none=True)
