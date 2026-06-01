import json
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.templating import Jinja2Templates

from backend.config import settings
from backend.database import get_db
from backend.services.feishu import feishu
from backend.services.tracking import (
    get_target_by_tracking_id,
    record_click,
    record_submission,
)

router = APIRouter()
templates = Jinja2Templates(directory="backend/templates")


@router.get("/phish/{tracking_id}")
async def handle_click(
    tracking_id: str,
    request: Request,
    code: str = Query(None),
    db: AsyncSession = Depends(get_db),
):
    target = await get_target_by_tracking_id(db, tracking_id)
    if not target:
        return HTMLResponse("无效的链接", status_code=404)

    user_info = None
    # 如果飞书自动注入了 code，则换取用户信息
    if code:
        try:
            token_resp = await feishu.exchange_code_for_token(code)
            if token_resp.get("code") == 0:
                access_token = token_resp.get("access_token")
                user_resp = await feishu.get_user_info(access_token)
                if user_resp.get("code") == 0:
                    user_info = user_resp.get("data")
        except Exception:
            pass

    await record_click(
        db,
        target_id=target.id,
        code=code,
        user_info=user_info,
        ip=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )

    # 渲染钓鱼页面，注入 tracking_id 供表单提交使用
    return templates.TemplateResponse(
        "phishing/generic.html",
        {
            "request": request,
            "tracking_id": tracking_id,
            "user_name": (user_info or {}).get("name", ""),
        },
    )


@router.post("/submit/{tracking_id}")
async def handle_submit(
    tracking_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    target = await get_target_by_tracking_id(db, tracking_id)
    if not target:
        return {"error": "无效的链接"}, 404

    form_data = await request.form()
    await record_submission(db, target.id, dict(form_data))

    # 提交后跳转到提醒页面
    return RedirectResponse(url=f"/phish/{tracking_id}/done", status_code=302)


@router.get("/phish/{tracking_id}/done")
async def submit_done(request: Request):
    return templates.TemplateResponse("phishing/done.html", {"request": request})
