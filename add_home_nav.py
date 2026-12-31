#!/usr/bin/env python3
"""为每日日报补充“返回首页”导航与站点图标（幂等，不改变日报正文内容）。

用法:
  python3 add_home_nav.py archive/2026-12-30.html
  python3 add_home_nav.py            # 处理 archive/ 下全部日报
"""
from pathlib import Path
import re
import sys

SITE = Path(__file__).resolve().parent
ARCHIVE = SITE / "archive"

HOME_CSS = """
  .toc-inner .toc-home {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 2px 9px; border: 1px solid var(--line-2); border-radius: 999px;
    background: color-mix(in srgb, var(--ink) 4%, transparent);
    color: var(--ink); font-weight: 600; letter-spacing: .02em; white-space: nowrap;
  }
  .toc-inner .toc-home:hover {
    color: var(--cn); border-color: var(--cn);
    background: color-mix(in srgb, var(--cn) 6%, transparent);
  }
  .topline a.brand:hover { color: var(--cn); }
"""

HOME_LINK = '<a class="toc-home" href="../index.html" data-home-link="1" aria-label="返回 AI 日报首页">← 返回首页</a>\n      '
BRAND_OLD = '<span class="brand">AI DAILY</span>'
BRAND_NEW = '<a class="brand" href="../index.html" title="返回 AI 日报首页">AI DAILY</a>'
FOOTER_OLD = '<span><a href="#top">回到顶部 ↑</a></span>'
FOOTER_NEW = '<span><a href="../index.html">← 返回首页</a> · <a href="#top">回到顶部 ↑</a></span>'
FAVICON_LINKS = (
    '  <link rel="icon" href="../favicon.ico" sizes="any">\n'
    '  <link rel="icon" href="../favicon.svg" type="image/svg+xml">\n'
    '  <link rel="apple-touch-icon" href="../apple-touch-icon.png">\n'
)


def inject(path: Path) -> bool:
    html = path.read_text(encoding="utf-8")
    original = html
    changed = False

    if ".toc-home" not in html and "</style>" in html:
        html = html.replace("</style>", HOME_CSS + "</style>", 1)
        changed = True

    if BRAND_OLD in html:
        html = html.replace(BRAND_OLD, BRAND_NEW, 1)
        changed = True

    if 'class="toc-home"' not in html:
        html, n = re.subn(
            r'(<div class="toc-inner">\s*)',
            lambda m: m.group(1) + HOME_LINK,
            html,
            count=1,
        )
        if n:
            changed = True

    if "返回首页</a> · <a href=\"#top\">" not in html and FOOTER_OLD in html:
        html = html.replace(FOOTER_OLD, FOOTER_NEW, 1)
        changed = True

    if "favicon.svg" not in html and "</head>" in html:
        html = html.replace("</head>", FAVICON_LINKS + "</head>", 1)
        changed = True

    if changed and html != original:
        path.write_text(html, encoding="utf-8")
        return True
    return False


def main():
    args = [Path(a).resolve() for a in sys.argv[1:]]
    paths = args if args else sorted(ARCHIVE.glob("*.html"))
    if not paths:
        print("no report files found")
        sys.exit(1)
    for p in paths:
        try:
            did = inject(p)
            print(("updated " if did else "already ok ") + str(p.relative_to(SITE) if p.is_relative_to(SITE) else p))
        except Exception as exc:  # noqa: BLE001
            print(f"ERROR {p}: {exc}", file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
