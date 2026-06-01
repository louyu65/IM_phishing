# ─────────────────────────────────────────────
# IM 钓鱼演练系统 — Docker Compose 部署指南
# ─────────────────────────────────────────────

## 环境要求

- Linux 服务器（Ubuntu 22.04+ / Debian 12+ 推荐）
- Docker Engine 24+ 和 Docker Compose v2+
- 一个**域名**（如 `phish.your-company.com`）指向服务器公网 IP
- 已完成飞书开放平台的应用创建（详见 [backend/SETUP.md](backend/SETUP.md)）

---

## 快速部署

### 1. 将项目上传到服务器

```bash
# 方式一：在服务器上直接 clone（如果使用 git）
git clone <你的仓库地址> /opt/phishing-drill
cd /opt/phishing-drill

# 方式二：本地打包再 scp 到服务器
# 本地执行：
tar czf phishing.tar.gz --exclude='node_modules' --exclude='.git' --exclude='__pycache__' .
scp phishing.tar.gz root@你的服务器IP:/opt/
ssh root@你的服务器IP
cd /opt && tar xzf phishing.tar.gz
```

### 2. 配置环境变量

```bash
cd /opt/phishing-drill
cp backend/.env.example .env
vi .env
```

填入你的飞书应用凭证和域名：

```env
FEISHU_APP_ID=cli_xxxxxxxxxxxxx
FEISHU_APP_SECRET=xxxxxxxxxxxxxxxxxxxxxxxx
BASE_URL=https://phish.your-company.com
```

### 3. 配置域名

**生产部署（推荐）** — 使用 `docker-compose.prod.yml`:

编辑 `caddy/Caddyfile`，确保域名正确：

```
phish.your-company.com {
    reverse_proxy app:8000
}
```

然后在 `.env` 中添加：

```env
DOMAIN=phish.your-company.com
```

### 4. 设置 DNS

在域名 DNS 管理中添加 **A 记录**：

| 记录类型 | 主机记录 | 记录值 |
|---------|---------|--------|
| A | phish | 你的服务器公网 IP |

### 5. 启动服务

#### 方式一：生产部署（带 Caddy 自动 HTTPS）
```bash
# 启动（自动申请 SSL 证书）
docker compose -f docker-compose.prod.yml up -d

# 查看日志
docker compose -f docker-compose.prod.yml logs -f

# 检查 Caddy 证书状态（第一次需要 1-2 分钟自动申请）
docker compose -f docker-compose.prod.yml logs caddy
```

#### 方式二：开发/测试（仅后端，无 HTTPS）
```bash
docker compose up -d
# 访问 http://服务器IP:8000
```

> **注意**：飞书 OAuth 要求 HTTPS 回调地址，开发环境仅用于 API 功能测试。

### 6. 验证部署

```bash
# 检查服务状态
docker compose -f docker-compose.prod.yml ps

# 测试 API
curl -s https://phish.your-company.com/admin/campaigns
# 应返回: []

# 测试钓鱼页面
curl -s -o /dev/null -w "HTTP %{http_code}" https://phish.your-company.com/phish/test-tracking-id
# 应返回: HTTP 200
```

---

## 飞书开放平台配置

在 [https://open.feishu.cn](https://open.feishu.cn) 的应用后台中配置：

| 配置项 | 值 |
|-------|-----|
| **重定向 URL** | `https://phish.your-company.com/phish/callback` |
| **H5 可信域名** | `phish.your-company.com` |
| **IP 白名单** | 你的服务器公网 IP |
| **权限** | `contact:user.base:readonly`、`im:message:send_as_bot` |
| **应用状态** | 已发布（线上版本） |

然后将机器人拉入目标演练群。

---

## 常用运维命令

```bash
# 启动
docker compose -f docker-compose.prod.yml up -d

# 停止
docker compose -f docker-compose.prod.yml down

# 重启
docker compose -f docker-compose.prod.yml restart

# 查看实时日志
docker compose -f docker-compose.prod.yml logs -f

# 更新代码后重新构建
docker compose -f docker-compose.prod.yml up -d --build

# 查看数据库
docker exec -it phishing-app ls -la /app/data/
```

---

## 数据持久化

- SQLite 数据库文件存储在宿主机 `./data/` 目录下
- Caddy SSL 证书存储在 Docker volume `caddy_data` 中
- 备份数据库：`cp ./data/phishing.db ./backups/phishing-$(date +%Y%m%d).db`

---

## 安全注意事项

1. **必须使用 HTTPS** — 飞书 OAuth 拒绝非 HTTPS 的回调地址
2. **公网 IP 白名单** — 在飞书后台限制 API 调用来源 IP
3. **演练告知** — 合规要求，演练结束后应向参与者说明并清理数据
4. **数据清理** — 演练完成后删除 `data/phishing.db` 或定期轮换
5. **防火墙** — 服务器安全组/防火墙仅开放 80/443 端口
