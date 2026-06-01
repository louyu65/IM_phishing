from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Campaign, ClickEvent, Submission


async def create_campaign(db: AsyncSession, name: str) -> Campaign:
    camp = Campaign(name=name)
    db.add(camp)
    await db.commit()
    await db.refresh(camp)
    return camp


async def get_campaign(db: AsyncSession, campaign_id: int) -> Campaign | None:
    return await db.get(Campaign, campaign_id)


async def list_campaigns(db: AsyncSession) -> list[Campaign]:
    result = await db.execute(select(Campaign).order_by(Campaign.created_at.desc()))
    return result.scalars().all()


async def record_click(
    db: AsyncSession,
    campaign_id: int,
    open_id: str | None,
    name: str | None,
    user_info: dict | None,
    code: str | None,
    ip: str | None,
    user_agent: str | None,
) -> ClickEvent:
    event = ClickEvent(
        campaign_id=campaign_id,
        open_id=open_id,
        name=name,
        user_info=user_info,
        code=code,
        ip=ip,
        user_agent=user_agent,
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return event


async def get_click_event_by_tracking_id(
    db: AsyncSession, tracking_id: str
) -> ClickEvent | None:
    result = await db.execute(
        select(ClickEvent).where(ClickEvent.tracking_id == tracking_id)
    )
    return result.scalar_one_or_none()


async def record_submission(
    db: AsyncSession, click_event_id: int, form_data: dict
) -> Submission:
    sub = Submission(click_event_id=click_event_id, form_data=form_data)
    db.add(sub)
    await db.commit()
    await db.refresh(sub)
    return sub


async def get_campaign_clicks(
    db: AsyncSession, campaign_id: int
) -> list[ClickEvent]:
    result = await db.execute(
        select(ClickEvent)
        .where(ClickEvent.campaign_id == campaign_id)
        .order_by(ClickEvent.captured_at.desc())
    )
    return result.scalars().all()


async def get_campaign_stats(db: AsyncSession, campaign_id: int) -> dict:
    camp = await db.get(Campaign, campaign_id)
    if not camp:
        return {}

    clicks = await get_campaign_clicks(db, campaign_id)

    total_clicks = len(clicks)
    total_submissions = 0
    for c in clicks:
        sub_result = await db.execute(
            select(Submission).where(Submission.click_event_id == c.id)
        )
        if sub_result.scalar_one_or_none():
            total_submissions += 1

    return {
        "campaign": camp.name,
        "campaign_id": camp.id,
        "total_clicks": total_clicks,
        "total_submissions": total_submissions,
        "unique_users": len(set(c.open_id for c in clicks if c.open_id)),
    }
