from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_db
from backend.models import Campaign, Target, Template
from backend.services.tracking import add_target, create_campaign, get_campaign_stats

router = APIRouter(prefix="/admin")


class CreateCampaignRequest(BaseModel):
    name: str


class AddTargetRequest(BaseModel):
    name: str
    open_id: str


class CreateTemplateRequest(BaseModel):
    name: str
    html_content: str


@router.post("/campaigns")
async def create_campaign_api(
    body: CreateCampaignRequest,
    db: AsyncSession = Depends(get_db),
):
    camp = await create_campaign(db, name=body.name)
    return {"id": camp.id, "name": camp.name, "status": camp.status}


@router.get("/campaigns")
async def list_campaigns(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Campaign))
    camps = result.scalars().all()
    return [
        {"id": c.id, "name": c.name, "status": c.status, "created_at": str(c.created_at)}
        for c in camps
    ]


@router.post("/campaigns/{campaign_id}/targets")
async def add_target_api(
    campaign_id: int,
    body: AddTargetRequest,
    db: AsyncSession = Depends(get_db),
):
    tgt = await add_target(db, campaign_id=campaign_id, name=body.name, open_id=body.open_id)
    return {
        "id": tgt.id,
        "name": tgt.name,
        "tracking_id": tgt.tracking_id,
    }


@router.get("/campaigns/{campaign_id}/stats")
async def campaign_stats(campaign_id: int, db: AsyncSession = Depends(get_db)):
    stats = await get_campaign_stats(db, campaign_id)
    if not stats:
        return {"error": "演练不存在"}, 404
    return stats


@router.get("/campaigns/{campaign_id}/targets")
async def list_targets(campaign_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Target).where(Target.campaign_id == campaign_id)
    )
    targets = result.scalars().all()
    return [
        {
            "id": t.id,
            "name": t.name,
            "tracking_id": t.tracking_id,
            "status": t.status,
        }
        for t in targets
    ]


@router.post("/templates")
async def create_template(
    body: CreateTemplateRequest,
    db: AsyncSession = Depends(get_db),
):
    tpl = Template(name=body.name, html_content=body.html_content)
    db.add(tpl)
    await db.commit()
    await db.refresh(tpl)
    return {"id": tpl.id, "name": tpl.name}
