from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.templating import Jinja2Templates

from backend.database import get_db
from backend.services.feishu import feishu
from backend.services.tracking import (
    get_campaign,
    get_click_event_by_tracking_id,
    record_click,
    record_submission,
)

router = APIRouter()
templates = Jinja2Templates(directory="backend/templates")


@router.get("/phish/{campaign_id}")
async def handle_click(
    campaign_id: int,
    request: Request,
    code: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    """用户点击钓鱼链接 → 飞书自动注入 code → 获取用户身份 → 记录 → 渲染钓鱼页面"""
    campaign = await get_campaign(db, campaign_id)
    if not campaign:
        return HTMLResponse("无效的链接", status_code=404)

    # 如果飞书自动注入了 code，则换取用户信息
    open_id = None
    user_name = ""
    user_info = None
    if code:
        try:
            token_resp = await feishu.exchange_code_for_token(code)
            if token_resp.get("code") == 0:
                access_token = token_resp.get("access_token")
                user_resp = await feishu.get_user_info(access_token)
                if user_resp.get("code") == 0:
                    user_info = user_resp.get("data") or {}
                    open_id = user_info.get("open_id")
                    user_name = user_info.get("name", "")
        except Exception:
            pass

    # 记录点击事件
    event = await record_click(
        db,
        campaign_id=campaign.id,
        open_id=open_id,
        name=user_name,
        user_info=user_info,
        code=code,
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )

    # 渲染钓鱼页面，tracking_id 嵌入隐藏表单用于提交时关联
    return templates.TemplateResponse(
        "phishing/generic.html",
        {
            "request": request,
            "tracking_id": event.tracking_id,
            "user_name": user_name,
        },
    )


@router.post("/submit/{tracking_id}")
async def handle_submit(
    tracking_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """用户提交敏感信息 - 通过 tracking_id 关联到点击事件"""
    event = await get_click_event_by_tracking_id(db, tracking_id)
    if not event:
        return {"error": "无效的链接"}, 404

    form_data = await request.form()
    await record_submission(db, event.id, dict(form_data))

    return RedirectResponse(url="/phish/done", status_code=302)


@router.get("/phish/done")
async def submit_done(request: Request):
    """提交成功后的提醒页面"""
    return templates.TemplateResponse("phishing/done.html", {"request": request})
