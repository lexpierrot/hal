"""Automation API endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException

from hal.api.deps import get_automation_engine
from hal.automation.engine import AutomationEngine
from hal.models.api import AutomationCreateRequest
from hal.models.automation import Action, AutomationRule, Condition, Trigger

router = APIRouter(prefix="/automations", tags=["automations"])


@router.get("")
async def list_automations(
    engine: AutomationEngine = Depends(get_automation_engine),
) -> list[dict]:
    return [rule.model_dump() for rule in engine.list_rules()]


@router.post("")
async def create_automation(
    req: AutomationCreateRequest,
    engine: AutomationEngine = Depends(get_automation_engine),
) -> dict:
    rule = AutomationRule(
        rule_id=str(uuid.uuid4()),
        name=req.name,
        description=req.description,
        triggers=[Trigger(**t) for t in req.triggers],
        conditions=[Condition(**c) for c in req.conditions],
        actions=[Action(**a) for a in req.actions],
    )
    engine.add_rule(rule)
    return rule.model_dump()


@router.get("/{rule_id}")
async def get_automation(
    rule_id: str,
    engine: AutomationEngine = Depends(get_automation_engine),
) -> dict:
    rule = engine.get_rule(rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail=f"Rule not found: {rule_id}")
    return rule.model_dump()


@router.delete("/{rule_id}")
async def delete_automation(
    rule_id: str,
    engine: AutomationEngine = Depends(get_automation_engine),
) -> dict:
    engine.remove_rule(rule_id)
    return {"status": "deleted", "rule_id": rule_id}
