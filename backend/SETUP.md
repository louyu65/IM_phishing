# 飞书开放平台配置

## 1. 创建应用
- 登录 https://open.feishu.cn
- 创建「企业自建应用」

## 2. 启用能力
- 机器人：发送/接收消息
- 网页应用：承载钓鱼页面

## 3. 安全设置
- 重定向 URL：`{BASE_URL}/phish/callback`
- H5 可信域名：你的钓鱼服务器域名

## 4. 权限开通
- `contact:user.base:readonly` — 获取用户基本信息
- `im:message:send_as_bot` — 以机器人发送消息
- `im:message` — 消息读写

## 5. 发布应用
- 创建版本 → 申请线上发布 → 管理员审核

## 环境变量 (.env)
```env
FEISHU_APP_ID=cli_xxxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxxxxxx
BASE_URL=https://your-domain.com
```
