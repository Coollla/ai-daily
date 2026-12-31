# AI 日报 · 静态站点

这个目录是《AI 日报》的 GitHub Pages 站点：根地址先进入首页聚合页，首页自动展示最新一期与全部往期归档入口。

## 访问地址

- 首页（固定入口）：`https://coollla.github.io/ai-daily/`
- 每日存档：`https://coollla.github.io/ai-daily/archive/YYYY-MM-DD.html`
- 仓库：`https://github.com/Coollla/ai-daily`

## 目录结构

```
AI日报-site/
├── index.html            # 首页聚合页（由 build_index.py 自动生成，不要手改）
├── issues.json           # 首页数据（扫描 archive/ 自动生成）
├── build_index.py        # 扫描 archive/ 生成首页与 issues.json
├── archive/
│   ├── 2026-12-28.html   # 第 001 期
│   ├── 2026-12-29.html   # 第 002 期
│   └── 2026-12-30.html   # 第 003 期（最新）
└── README.md
```

- 每期日报仍是独立的完整 HTML，彼此不依赖；已发布日报不会被改动。
- 首页会从每期日报中自动提取期号、日期、头条、速览、关键词与数据，生成最新一期推荐和往期封面卡片。

## 每天怎么更新

在 `/Users/colla/Documents/Pi/Mine/` 下执行：

```bash
./publish-daily.sh <新日报.html> YYYY-MM-DD
```

脚本会：

1. 把新一期复制到 `AI日报-site/archive/YYYY-MM-DD.html`（若该日期已存在且内容不同，会停止，避免覆盖旧日报）；
2. 运行 `build_index.py`，重新扫描 `archive/`，更新 `index.html` 与 `issues.json`；
3. 提交并推送到 GitHub，GitHub Pages 约 1 分钟后自动更新。

首页固定链接不变；首页顶部自动出现最新一期，往期归档区自动增加一张新卡片。

只重建首页（不改动日报）：

```bash
cd /Users/colla/Documents/Pi/Mine/AI日报-site
python3 build_index.py
```

## 首次配置（已完成的记录）

- 已创建公开仓库 `Coollla/ai-daily` 并开启 GitHub Pages（main / root）。
- 已通过 `gh auth login` 完成 GitHub CLI 授权。
- 首页使用与日报一致的视觉系统，支持桌面、手机与深色模式。
