# AI 日报 · 静态站点

这个目录用于把《AI 日报》发布成一个固定访问链接的网站。

## 目录结构

```
AI日报-site/
├── index.html                  # 当前最新一期（固定访问链接打开的就是它）
├── archive/
│   └── 2026-12-28.html         # 历史存档，按日期保留
└── README.md
```

- 访问者始终打开同一个根链接（如 `https://ai-daily.example.com/`）。
- 每天更新时：把新一期写入 `archive/YYYY-MM-DD.html`，并同步覆盖 `index.html`。
- 旧链接（`archive/2026-12-28.html`）不会失效，方便回看。

> 当前 `index.html` 与 `archive/2026-12-28.html` 均为原始 `AI日报.html` 的完整副本，内容未做任何改动。

## 方案一：Cloudflare Pages（推荐，免费、全球访问）

适合：想省事、有自定义域名、国内外都能打开。

1. 注册 Cloudflare 账号。
2. 方式 A（拖拽）：Cloudflare Dashboard → Workers & Pages → Create → Pages → Upload assets，上传本目录，得到固定链接 `https://<project-name>.pages.dev/`。
3. 方式 B（命令行）：
   ```bash
   npx wrangler pages deploy . --project-name ai-daily
   ```
4. 以后每天更新：重新执行一次部署命令，链接不变，内容更新。
5. 可选：绑定自己的域名（如 `daily.yourdomain.com`），以后换托管商也不用换链接。

## 方案二：GitHub Pages（免费、稳定、可版本管理）

适合：想保留每一天的历史版本，还能配合自动部署。

1. 在 GitHub 新建仓库，例如 `ai-daily`。
2. 把本目录内容推到仓库（`index.html` 在根目录）；或推送到 `main` 分支后，在仓库 Settings → Pages 选择 `main / (root)`。
3. 固定链接：`https://<你的用户名>.github.io/ai-daily/`。
4. 以后每天更新：替换 `index.html` 并把当天文件加入 `archive/`，提交并推送即可自动发布。
5. 可选：绑定自定义域名。

## 方案三：腾讯云 EdgeOne Pages / 阿里云 OSS + CDN（国内访问更稳）

适合：主要给国内同事、客户在微信里打开。

- 腾讯云 EdgeOne Pages：创建项目后上传本目录，或连接 Git 仓库自动部署，得到固定项目域名。
- 阿里云 OSS / 腾讯云 COS：开启静态网站托管，上传本目录，配置默认首页 `index.html`；绑定自定义域名并配置 CDN。
- 注意：国内 CDN 使用自定义域名通常需要 ICP 备案；用平台提供的默认域名可免备案，但可能有访问限制或需要实名认证。

## 每天怎么更新

1. 生成当天的新 HTML（例如 `AI日报-2026-12-29.html`）。
2. 复制到 `archive/2026-12-29.html`，再覆盖 `index.html`。
3. 重新部署/推送一次。
4. 固定链接保持不变，访问者刷新即可看到最新一期；旧一期仍在 `archive/2026-12-28.html`。

## 不想用第三方托管？

- 局域网临时分享：在 `AI日报-site/` 运行 `python3 -m http.server 8000`，同一 Wi-Fi 下的人可访问 `http://<你的局域网 IP>:8000/`（仅本机在线时有效，不是固定公网链接）。
- 内网穿透 / 隧道：可用 Cloudflare Tunnel 等，把本地服务映射到公网；需要电脑保持开机，适合临时演示，不适合作为长期日报入口。
