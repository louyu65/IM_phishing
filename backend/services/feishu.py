import httpx

from backend.config import settings

FEISHU_BASE = "https://open.feishu.cn/open-apis"
TIMEOUT = 10  # seconds


class FeishuService:
    def __init__(self):
        self._tenant_access_token: str | None = None

    async def _get_tenant_access_token(self) -> str:
        if self._tenant_access_token:
            return self._tenant_access_token

        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.post(
                f"{FEISHU_BASE}/auth/v3/tenant_access_token/internal",
                json={
                    "app_id": settings.FEISHU_APP_ID,
                    "app_secret": settings.FEISHU_APP_SECRET,
                },
            )
            data = resp.json()
            self._tenant_access_token = data["tenant_access_token"]
            return self._tenant_access_token

    async def exchange_code_for_token(self, code: str) -> dict:
        """用 code 换取 user_access_token（v2 接口），超时 10s"""
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                resp = await client.post(
                    f"{FEISHU_BASE}/authen/v2/oauth/token",
                    json={
                        "grant_type": "authorization_code",
                        "code": code,
                        "client_id": settings.FEISHU_APP_ID,
                        "client_secret": settings.FEISHU_APP_SECRET,
                        "redirect_uri": f"{settings.BASE_URL}/phish/callback",
                    },
                )
                return resp.json()
        except Exception as e:
            return {"code": -1, "msg": str(e)}

    async def get_user_info(self, access_token: str) -> dict:
        """获取用户身份信息，超时 10s"""
        try:
            async with httpx.AsyncClient(timeout=TIMEOUT) as client:
                resp = await client.get(
                    f"{FEISHU_BASE}/authen/v1/user_info",
                    headers={"Authorization": f"Bearer {access_token}"},
                )
                return resp.json()
        except Exception as e:
            return {"code": -1, "msg": str(e)}

    async def send_message(self, open_id: str, content: str, msg_type: str = "text"):
        """通过机器人发送消息给用户"""
        token = await self._get_tenant_access_token()
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.post(
                f"{FEISHU_BASE}/im/v1/messages?receive_id_type=open_id",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "receive_id": open_id,
                    "msg_type": msg_type,
                    "content": content,
                },
            )
            return resp.json()


feishu = FeishuService()
