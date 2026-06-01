from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.templating import Jinja2Templates

from backend.config import settings
from backend.database import get_db
from backend.models import ClickEvent, Submission
from backend.services.tracking import (
    create_campaign,
    get_campaign,
    get_campaign_clicks,
    get_campaign_stats,
    list_campaigns,
)

router = APIRouter()
templates = Jinja2Templates(directory="backend/templates")


# ── Web 页面 ──

@router.get("/", include_in_schema=False)
async def index_page(request: Request, db: AsyncSession = Depends(get_db)):
    """管理首页 - 演练列表"""
    campaigns = await list_campaigns(db)

    # 为每个演练附加统计数据
    stats_list = []
    for c in campaigns:
        clicks = await get_campaign_clicks(db, c.id)
        submitted_count = 0
        for cl in clicks:
            sub = await db.execute(
                select(Submission).where(Submission.click_event_id == cl.id)
            )
            if sub.scalar_one_or_none():
                submitted_count += 1
        stats_list.append({
            "id": c.id,
            "name": c.name,
            "status": c.status,
            "created_at": str(c.created_at)[:19],
            "click_count": len(clicks),
            "submit_count": submitted_count,
            "link": f"{settings.BASE_URL}/phish/{c.id}",
        })

    return templates.TemplateResponse(
        "index.html",
        {"request": request, "campaigns": stats_list},
    )


@router.get("/campaign/{campaign_id}", include_in_schema=False)
async def campaign_detail(
    request: Request, campaign_id: int, db: AsyncSession = Depends(get_db)
):
    """演练详情 - 点击记录 + 提交记录"""
    campaign = await get_campaign(db, campaign_id)
    if not campaign:
        return templates.TemplateResponse(
            "index.html", {"request": request, "error": "演练不存在"}
        )

    clicks = await get_campaign_clicks(db, campaign_id)

    # 为每个点击事件加载提交数据
    records = []
    for c in clicks:
        sub = await db.execute(
            select(Submission).where(Submission.click_event_id == c.id)
        )
        submission = sub.scalar_one_or_none()
        records.append({
            "tracking_id": c.tracking_id,
            "name": c.name or "未知用户",
            "open_id": c.open_id or "-",
            "ip": c.ip or "-",
            "clicked_at": str(c.captured_at)[:19],
            "has_submit": submission is not None,
            "form_data": submission.form_data if submission else None,
            "submitted_at": str(submission.submitted_at)[:19] if submission else "-",
        })

    stats = await get_campaign_stats(db, campaign_id)

    return templates.TemplateResponse(
        "detail.html",
        {
            "request": request,
            "campaign": {"id": campaign.id, "name": campaign.name, "status": campaign.status},
            "records": records,
            "stats": stats,
            "link": f"{settings.BASE_URL}/phish/{campaign.id}",
        },
    )


# ── 表单操作 ──

@router.post("/campaigns/create")
async def create_campaign_form(
    name: str = Form(...), db: AsyncSession = Depends(get_db)
):
    camp = await create_campaign(db, name)
    return RedirectResponse(url=f"/campaign/{camp.id}", status_code=302)
