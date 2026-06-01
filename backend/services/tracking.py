from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import Campaign, ClickEvent, Submission, Target, Template


async def get_campaign(db: AsyncSession, campaign_id: int) -> Campaign | None:
    return await db.get(Campaign, campaign_id)


async def get_target_by_tracking_id(
    db: AsyncSession, tracking_id: str
) -> Target | None:
    result = await db.execute(
        select(Target).where(Target.tracking_id == tracking_id)
    )
    return result.scalar_one_or_none()


async def record_click(
    db: AsyncSession,
    target_id: int,
    code: str | None,
    user_info: dict | None,
    ip: str | None,
    user_agent: str | None,
) -> ClickEvent:
    event = ClickEvent(
        target_id=target_id,
        code=code,
        user_info=user_info,
        ip=ip,
        user_agent=user_agent,
    )
    db.add(event)

    target = await db.get(Target, target_id)
    if target:
        target.status = "clicked"

    await db.commit()
    await db.refresh(event)
    return event


async def record_submission(
    db: AsyncSession, target_id: int, form_data: dict
) -> Submission:
    sub = Submission(target_id=target_id, form_data=form_data)
    db.add(sub)

    target = await db.get(Target, target_id)
    if target:
        target.status = "submitted"

    await db.commit()
    await db.refresh(sub)
    return sub


async def create_campaign(
    db: AsyncSession, name: str, template_id: int | None = None
) -> Campaign:
    camp = Campaign(name=name, template_id=template_id)
    db.add(camp)
    await db.commit()
    await db.refresh(camp)
    return camp


async def add_target(
    db: AsyncSession, campaign_id: int, name: str, open_id: str
) -> Target:
    tgt = Target(campaign_id=campaign_id, name=name, open_id=open_id)
    db.add(tgt)
    await db.commit()
    await db.refresh(tgt)
    return tgt


async def get_campaign_stats(db: AsyncSession, campaign_id: int) -> dict:
    camp = await db.get(Campaign, campaign_id)
    if not camp:
        return {}
    targets = await db.execute(
        select(Target).where(Target.campaign_id == campaign_id)
    )
    targets_list = targets.scalars().all()
    total = len(targets_list)
    clicked = sum(1 for t in targets_list if t.status in ("clicked", "submitted"))
    submitted = sum(1 for t in targets_list if t.status == "submitted")
    return {
        "campaign": camp.name,
        "total": total,
        "clicked": clicked,
        "submitted": submitted,
        "click_rate": f"{(clicked / total * 100):.1f}%" if total else "0%",
        "submit_rate": f"{(submitted / total * 100):.1f}%" if total else "0%",
    }


async def get_template(db: AsyncSession, template_id: int) -> Template | None:
    result = await db.execute(select(Template).where(Template.id == template_id))
    return result.scalar_one_or_none()
