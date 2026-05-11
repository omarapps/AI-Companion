from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete as sqldelete
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.rules_engine import RulesEngine
from backend.database import get_session
from backend.models.rules import Rule

router = APIRouter()


@router.get("/api/rules")
async def list_rules(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Rule).where(Rule.user_id == "default_user").order_by(Rule.created_at.desc()))
    rules = result.scalars().all()
    return {
        "rules": [
            {
                "id": r.id,
                "name": r.name,
                "condition": r.condition,
                "action": r.action,
                "description": r.description,
                "trigger_type": r.trigger_type,
                "is_active": r.is_active,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rules
        ],
        "total": len(rules),
    }


@router.post("/api/rules")
async def create_rule(body: dict, session: AsyncSession = Depends(get_session)):
    engine = RulesEngine()
    if "message" in body:
        parsed = await engine.parse_rule(body["message"])
        if not parsed:
            raise HTTPException(status_code=422, detail="Could not parse rule")
        rule_data = parsed
    else:
        rule_data = body
    rule = Rule(
        user_id="default_user",
        name=rule_data.get("name", ""),
        condition=rule_data.get("condition", ""),
        action=rule_data.get("action", ""),
        description=rule_data.get("description", ""),
        trigger_type=rule_data.get("trigger_type", "scheduled"),
        trigger_config=rule_data.get("trigger_config", ""),
    )
    session.add(rule)
    await session.commit()
    await session.refresh(rule)
    return {
        "id": rule.id,
        "name": rule.name,
        "condition": rule.condition,
        "message": f"Rule created: {rule.name or rule.condition}",
    }


@router.delete("/api/rules/{rule_id}")
async def delete_rule(rule_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(sqldelete(Rule).where(Rule.id == rule_id))
    await session.commit()
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Rule not found")
    return {"deleted": True}


@router.post("/api/rules/{rule_id}/toggle")
async def toggle_rule(rule_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Rule).where(Rule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    rule.is_active = not rule.is_active
    await session.commit()
    return {"is_active": rule.is_active}
