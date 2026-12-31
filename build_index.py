#!/usr/bin/env python3
"""扫描 archive/ 下的每日 AI 日报，生成首页 index.html 与 issues.json。"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from html import escape
import json
import re
import sys

from bs4 import BeautifulSoup

SITE = Path(__file__).resolve().parent
ARCHIVE = SITE / "archive"
WEEKDAYS = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
CST = timezone(timedelta(hours=8))


def clean_text(raw: str) -> str:
    t = re.sub(r"\s+", " ", raw or "").strip()
    t = re.sub(r"(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])", "", t)
    t = re.sub(r"\s+([，。：；！？、）】》”’])", r"\1", t)
    t = re.sub(r"([，。：；！？、（【《“‘）】》”’])\s+", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def parse_report(path: Path):
    date = path.stem  # YYYY-MM-DD
    try:
        d = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        return None
    html = path.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    try:
        lead = soup.select_one(".lead")
        title = clean_text(lead.select_one("h2").get_text(" ", strip=True))
        sub = clean_text(lead.select_one(".sub").get_text(" ", strip=True))
        kicker_raw = clean_text(lead.select_one(".kicker").get_text(" ", strip=True))
        kicker = re.sub(r"^今日头条\s*", "", kicker_raw)
    except Exception as exc:  # noqa: BLE001
        print(f"skip {path.name}: missing lead block ({exc})", file=sys.stderr)
        return None

    accent = "cn" if "国内" in kicker else "intl"
    vol_el = soup.select_one(".issue")
    vol_text = clean_text(vol_el.get_text(" ", strip=True)) if vol_el else ""
    m = re.search(r"VOL\.\s*(\d+)", vol_text)
    issue_no = int(m.group(1)) if m else None
    keywords = [clean_text(x.get_text(" ", strip=True)) for x in soup.select(".keywords .kw")]
    keywords = [k for k in keywords if k]

    glance = []
    for li in soup.select(".glance li"):
        a = li.select_one("a")
        if not a:
            continue
        href = (a.get("href") or "").strip()
        anchor = href[1:] if href.startswith("#") else ""
        link = f"archive/{date}.html" + (f"#{anchor}" if anchor else "")
        sub_el = li.select_one(".glance-sub")
        glance.append({
            "title": clean_text(a.get_text(" ", strip=True)),
            "sub": clean_text(sub_el.get_text(" ", strip=True)) if sub_el else "",
            "link": link,
        })

    datelines = " ".join(clean_text(x.get_text(" ", strip=True)) for x in soup.select(".dateline"))
    m = re.search(r"(\d+)\s*条\s*·\s*(\d+)\s*个信源", datelines)
    items = int(m.group(1)) if m else 0
    sources = int(m.group(2)) if m else 0

    return {
        "date": date,
        "date_dot": date.replace("-", "."),
        "weekday": WEEKDAYS[d.weekday()],
        "issue_no": issue_no,
        "issue_label": f"第 {issue_no:03d} 期" if issue_no else "第 — 期",
        "vol": f"VOL. {issue_no:03d}" if issue_no else "VOL. —",
        "accent": accent,
        "kicker": kicker,
        "title": title,
        "sub": sub,
        "keywords": keywords,
        "glance": glance,
        "items": items,
        "sources": sources,
        "url": f"archive/{date}.html",
    }


CSS = r"""
  :root {
    --f-ink: #191815;
    --f-ink-2: #59564e;
    --f-ink-3: #89857a;
    --f-paper: #fbfaf5;
    --f-panel: #f5f3ec;
    --f-line: #e2ded3;
    --f-line-2: #c8c2b3;
    --f-cn: #c43c2b;
    --f-intl: #2b5bc4;
    --f-gold: #a17323;
    --sans: -apple-system, BlinkMacSystemFont, "SF Pro Text", "PingFang SC", "Hiragino Sans GB", "Noto Sans CJK SC", "Microsoft YaHei", "Segoe UI", sans-serif;
    --serif: "Songti SC", "STSong", "Noto Serif CJK SC", "Source Han Serif SC", "SimSun", Georgia, "Times New Roman", serif;
    --mono: "SF Mono", "JetBrains Mono", ui-monospace, Menlo, Consolas, "Liberation Mono", monospace;
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --f-ink: #f0eee8;
      --f-ink-2: #b9b5aa;
      --f-ink-3: #8a867c;
      --f-paper: #121310;
      --f-panel: #1a1b18;
      --f-line: #2e302a;
      --f-line-2: #45473e;
      --f-cn: #ff7b67;
      --f-intl: #8faaff;
      --f-gold: #ddb163;
    }
  }
  :root {
    --ink: var(--color-text-primary, var(--f-ink));
    --ink-2: var(--color-text-secondary, var(--f-ink-2));
    --ink-3: var(--color-text-tertiary, var(--f-ink-3));
    --paper: var(--color-background-primary, var(--f-paper));
    --panel: var(--color-background-secondary, var(--f-panel));
    --line: var(--color-border-tertiary, var(--f-line));
    --line-2: var(--color-border-secondary, var(--f-line-2));
    --cn: var(--color-text-danger, var(--f-cn));
    --intl: var(--color-text-info, var(--f-intl));
    --gold: var(--color-text-warning, var(--f-gold));
  }
  * { box-sizing: border-box; }
  html { scroll-behavior: smooth; scroll-padding-top: 74px; }
  @media (prefers-reduced-motion: reduce) {
    html { scroll-behavior: auto; }
    *, *::before, *::after { transition: none !important; animation: none !important; }
  }
  body {
    margin: 0;
    font-family: var(--sans);
    font-size: 15px;
    line-height: 1.7;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
  }
  a { color: inherit; text-decoration: none; }
  a:focus-visible { outline: 2px solid var(--intl); outline-offset: 3px; border-radius: 2px; }
  ::selection { background: color-mix(in srgb, var(--cn) 22%, transparent); }
  .page { max-width: 1180px; margin: 0 auto; padding: 0 32px 56px; color: var(--ink); }
  .accent-cn { --accent: var(--cn); }
  .accent-intl { --accent: var(--intl); }

  /* ---------- Masthead ---------- */
  .site-header {
    position: relative;
    margin-top: 22px;
    padding: 0 0 22px;
    border-top: 4px solid var(--ink);
    border-bottom: 1px solid var(--line-2);
  }
  .site-header::after {
    content: "";
    position: absolute; right: 0; bottom: 0; width: 38%; height: 1px;
    background: linear-gradient(90deg, transparent, var(--cn));
    opacity: .7;
  }
  .topline {
    display: flex; justify-content: space-between; align-items: center; gap: 16px;
    padding-top: 11px;
    font-family: var(--mono); font-size: 10.5px; letter-spacing: .12em;
    text-transform: uppercase; color: var(--ink-2);
  }
  .topline .brand { display: inline-flex; align-items: center; gap: 8px; white-space: nowrap; }
  .topline .brand::before { content: ""; width: 7px; height: 7px; background: var(--cn); display: inline-block; }
  .topline .mid { color: var(--ink-3); }
  .masthead {
    display: flex; justify-content: space-between; align-items: flex-end;
    gap: 28px; flex-wrap: wrap; margin-top: 12px;
  }
  .title {
    margin: 0; display: flex; align-items: baseline; gap: .08em;
    font-family: var(--serif); font-weight: 900;
    font-size: clamp(64px, 11.5vw, 148px); line-height: .86; letter-spacing: -.045em;
    white-space: nowrap;
  }
  .title .ai {
    font-family: var(--sans); font-weight: 900; font-size: .8em; letter-spacing: -.07em;
    background: var(--ink); color: var(--paper);
    padding: 0 .07em .05em; border-radius: 3px;
    transform: translateY(-.055em); line-height: 1;
  }
  .title .dot {
    display: inline-block; width: .13em; height: .13em; border-radius: 50%;
    background: var(--cn); margin-left: .05em; transform: translateY(-.06em);
  }
  .tagline {
    margin: 12px 0 0; font-family: var(--serif); font-weight: 700;
    font-size: clamp(16px, 1.7vw, 21px); line-height: 1.45; letter-spacing: .01em;
  }
  .head-side { text-align: right; padding-bottom: 4px; }
  .update-pill {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 5px 11px; border: 1px solid var(--line-2); border-radius: 999px;
    background: var(--panel); font-family: var(--mono); font-size: 10px;
    letter-spacing: .05em; color: var(--ink-2);
  }
  .live-dot {
    width: 7px; height: 7px; border-radius: 50%; background: var(--cn);
    box-shadow: 0 0 0 3px color-mix(in srgb, var(--cn) 14%, transparent);
    flex: none;
  }
  .head-url {
    margin: 11px 0 0 auto; font-family: var(--mono); font-size: 11px;
    letter-spacing: .03em; color: var(--ink); border-bottom: 1px solid var(--line-2);
    display: block; width: fit-content; padding-bottom: 2px;
  }
  .head-latest { margin: 8px 0 0; font-size: 11.5px; color: var(--ink-2); }

  /* ---------- Home nav ---------- */
  .home-nav {
    position: sticky; top: 0; z-index: 60;
    margin: 0 -32px; padding: 0 32px;
    background: color-mix(in srgb, var(--paper) 90%, transparent);
    -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px);
    border-bottom: 1px solid var(--line);
  }
  .home-nav-inner {
    display: flex; align-items: center; gap: 24px;
    height: 46px; overflow-x: auto; scrollbar-width: none;
    font-family: var(--mono); font-size: 10.5px; letter-spacing: .06em;
    color: var(--ink-2); white-space: nowrap;
  }
  .home-nav-inner::-webkit-scrollbar { display: none; }
  .home-nav-inner a { padding: 4px 0; border-bottom: 1px solid transparent; transition: color .15s, border-color .15s; }
  .home-nav-inner a:hover { color: var(--cn); border-color: var(--cn); }
  .home-nav-inner .nav-brand { color: var(--ink); font-weight: 700; letter-spacing: .1em; }
  .home-nav-inner .nav-ext { color: var(--ink-2); }
  .home-nav-inner .nav-date { margin-left: auto; color: var(--ink-3); }

  /* ---------- Latest ---------- */
  .latest { padding: 30px 0 26px; }
  .latest-head {
    display: flex; justify-content: space-between; align-items: center; gap: 12px 18px;
    flex-wrap: wrap; margin-bottom: 14px;
    font-family: var(--mono); font-size: 10.5px; letter-spacing: .08em;
    text-transform: uppercase; color: var(--ink-2);
  }
  .latest-head-left { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
  .live-tag {
    display: inline-flex; align-items: center; gap: 7px;
    color: var(--cn); font-weight: 700; letter-spacing: .08em;
  }
  .latest-head-left .sep { color: var(--ink-3); }
  .latest-head-right { display: flex; align-items: center; gap: 12px; color: var(--ink-3); }
  .latest-head-right a { color: var(--cn); border-bottom: 1px solid transparent; }
  .latest-head-right a:hover { border-color: var(--cn); }
  .latest-grid {
    display: grid; grid-template-columns: minmax(0, 1.52fr) minmax(300px, .85fr);
    gap: 22px;
  }
  .latest-main {
    position: relative; overflow: hidden; display: flex; flex-direction: column;
    padding: 30px 34px 24px;
    border: 1px solid var(--line); border-top: 3px solid var(--accent);
    border-radius: 3px;
    background: linear-gradient(155deg, color-mix(in srgb, var(--accent) 7%, var(--panel)), var(--panel) 58%);
  }
  .latest-main::after {
    content: ""; position: absolute; right: -70px; top: -70px;
    width: 230px; height: 230px; border-radius: 50%;
    border: 1px solid color-mix(in srgb, var(--accent) 22%, transparent);
    box-shadow: 0 0 0 28px color-mix(in srgb, var(--accent) 4%, transparent),
                0 0 0 58px color-mix(in srgb, var(--accent) 3%, transparent);
    pointer-events: none;
  }
  .ghost-no {
    position: absolute; right: 10px; top: -16px; z-index: 0;
    font-family: var(--serif); font-weight: 900;
    font-size: clamp(150px, 17vw, 235px); line-height: 1;
    letter-spacing: -.07em; color: color-mix(in srgb, var(--accent) 9%, transparent);
    pointer-events: none; user-select: none;
  }
  .latest-main > *:not(.ghost-no) { position: relative; z-index: 1; }
  .latest-kicker {
    display: flex; align-items: center; flex-wrap: wrap; gap: 8px;
    font-family: var(--mono); font-size: 10.5px; letter-spacing: .1em;
    text-transform: uppercase; color: var(--ink-2);
  }
  .latest-kicker .badge {
    display: inline-flex; align-items: center; gap: 6px;
    padding: 3px 8px; border-radius: 2px;
    background: var(--accent); color: var(--paper);
    font-weight: 700; letter-spacing: .08em;
  }
  .latest-kicker .badge::before { content: ""; width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
  .latest-main h2 {
    margin: 16px 0 8px; max-width: 15em;
    font-family: var(--serif); font-weight: 900;
    font-size: clamp(32px, 3.9vw, 48px); line-height: 1.2; letter-spacing: -.02em;
    text-wrap: balance;
  }
  .latest-main h2 a:hover { color: var(--accent); }
  .latest-sub {
    margin: 0 0 16px; font-size: clamp(15px, 1.5vw, 18px); font-weight: 600;
    color: var(--ink-2); line-height: 1.65; letter-spacing: .01em;
  }
  .latest-points { list-style: none; margin: 2px 0 18px; padding: 0; border-top: 1px solid var(--line); }
  .latest-points li {
    display: flex; gap: 10px; align-items: baseline;
    padding: 9px 0; border-bottom: 1px dashed var(--line);
    font-size: 13.2px; line-height: 1.65;
  }
  .latest-points li span {
    flex: none; font-family: var(--mono); font-size: 9.5px; letter-spacing: .04em; color: var(--accent);
  }
  .latest-points li a { font-weight: 600; color: var(--ink); }
  .latest-points li a:hover { color: var(--accent); }
  .latest-tags { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 18px; }
  .latest-tags span {
    font-family: var(--mono); font-size: 9.5px; line-height: 1.45;
    padding: 3px 7px; border: 1px solid var(--line); border-radius: 2px;
    background: color-mix(in srgb, var(--paper) 55%, transparent);
    color: var(--ink-2); white-space: nowrap;
  }
  .latest-actions { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; margin-top: auto; }
  .btn-primary {
    display: inline-flex; align-items: center; gap: 8px;
    padding: 10px 16px; border-radius: 2px;
    background: var(--ink); color: var(--paper);
    font-size: 12.5px; font-weight: 600; letter-spacing: .02em;
    transition: transform .15s ease, background .15s ease;
  }
  .btn-primary span { font-family: var(--mono); }
  .btn-primary:hover { transform: translateY(-1px); background: color-mix(in srgb, var(--ink) 86%, var(--accent)); }
  .latest-meta { font-family: var(--mono); font-size: 10px; letter-spacing: .03em; color: var(--ink-3); }

  .latest-side {
    display: flex; flex-direction: column; min-width: 0;
    padding: 22px 22px 14px;
    border: 1px solid var(--line); border-top: 3px solid var(--ink);
    border-radius: 3px; background: var(--panel);
  }
  .side-head {
    display: flex; align-items: baseline; justify-content: space-between; gap: 12px;
    padding-bottom: 11px; border-bottom: 1px solid var(--line-2);
  }
  .side-head h3 { margin: 0; font-family: var(--serif); font-size: 22px; font-weight: 800; letter-spacing: -.01em; }
  .side-head span { font-family: var(--mono); font-size: 9px; letter-spacing: .15em; color: var(--ink-3); }
  .side-list { list-style: none; margin: 0; padding: 0; flex: 1; }
  .side-list li { display: flex; gap: 10px; padding: 10px 0; border-bottom: 1px dashed var(--line); }
  .side-list li:last-child { border-bottom: none; }
  .side-list .n { flex: none; padding-top: 3px; font-family: var(--mono); font-size: 9.5px; letter-spacing: .04em; color: var(--cn); }
  .side-list a { display: block; font-size: 13px; font-weight: 600; line-height: 1.55; color: var(--ink); }
  .side-list a:hover { color: var(--cn); }
  .side-list .sub { display: block; margin-top: 2px; font-size: 11.2px; line-height: 1.5; color: var(--ink-3); }
  .side-foot {
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding-top: 11px; border-top: 1px solid var(--line);
    font-family: var(--mono); font-size: 9.5px; letter-spacing: .03em; color: var(--ink-3);
  }
  .side-foot a { color: var(--cn); white-space: nowrap; }

  /* ---------- Stats band ---------- */
  .home-stats {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
    border-top: 1px solid var(--line-2); border-bottom: 1px solid var(--line-2);
  }
  .stat-cell { padding: 18px 16px 16px; min-width: 0; border-right: 1px solid var(--line); }
  .stat-cell:first-child { padding-left: 0; }
  .stat-cell:last-child { border-right: none; padding-right: 0; }
  .stat-cell b {
    display: block; font-family: var(--serif); font-weight: 800;
    font-size: clamp(28px, 3vw, 38px); line-height: 1; letter-spacing: -.02em;
    font-variant-numeric: tabular-nums; white-space: nowrap;
  }
  .stat-cell b em {
    font-style: normal; font-family: var(--sans); font-weight: 600;
    font-size: .42em; letter-spacing: 0; color: var(--cn); margin-left: 2px;
  }
  .stat-cell span { display: block; margin-top: 8px; font-size: 11.5px; line-height: 1.5; color: var(--ink-2); }

  /* ---------- Archive ---------- */
  .archive-section { padding-top: 42px; }
  .section-head {
    display: flex; align-items: flex-end; gap: 16px;
    padding-bottom: 14px; margin-bottom: 20px;
    border-bottom: 2px solid var(--ink);
  }
  .section-tag {
    flex: none; font-family: var(--mono); font-size: 10.5px; letter-spacing: .08em;
    color: var(--gold); border: 1px solid currentColor; padding: 4px 7px;
    border-radius: 2px; transform: translateY(-4px); line-height: 1;
  }
  .section-title-wrap { min-width: 0; }
  .section-title {
    margin: 0; display: flex; align-items: baseline; flex-wrap: wrap; gap: 10px;
    font-family: var(--serif); font-weight: 900;
    font-size: clamp(30px, 3.7vw, 42px); line-height: 1.05; letter-spacing: -.02em;
  }
  .section-title small {
    font-family: var(--mono); font-size: 11px; font-weight: 400;
    letter-spacing: .16em; color: var(--ink-3);
  }
  .section-desc { margin: 7px 0 0; font-size: 12px; line-height: 1.5; color: var(--ink-2); letter-spacing: .02em; }
  .section-count {
    margin-left: auto; flex: none; padding-bottom: 3px;
    font-family: var(--mono); font-size: 10.5px; letter-spacing: .05em; color: var(--ink-3);
    white-space: nowrap;
  }

  .issues-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; }
  .issue-card {
    display: flex; flex-direction: column; overflow: hidden;
    border: 1px solid var(--line); border-radius: 3px; background: var(--panel);
    transition: transform .18s ease, border-color .18s ease, box-shadow .18s ease;
  }
  .issue-card:hover { transform: translateY(-3px); border-color: var(--line-2); box-shadow: 0 24px 44px -32px rgba(0,0,0,.4); }
  .cover-link { display: block; padding: 14px 14px 0; }
  .cover {
    position: relative; overflow: hidden; display: flex; flex-direction: column;
    aspect-ratio: 1.08 / 1; padding: 15px 16px 11px;
    border: 1px solid var(--line-2); border-radius: 2px;
    background: color-mix(in srgb, var(--paper) 84%, var(--panel));
  }
  .cover::before { content: ""; position: absolute; left: 0; top: 0; width: 100%; height: 3px; background: var(--accent); }
  .cover::after {
    content: ""; position: absolute; right: -34px; top: -34px; width: 120px; height: 120px;
    border-radius: 50%; border: 1px solid color-mix(in srgb, var(--accent) 24%, transparent);
    box-shadow: 0 0 0 18px color-mix(in srgb, var(--accent) 5%, transparent),
                0 0 0 36px color-mix(in srgb, var(--accent) 3%, transparent);
    pointer-events: none;
  }
  .cover > * { position: relative; z-index: 1; }
  .cover-top {
    display: flex; justify-content: space-between; align-items: baseline; gap: 10px;
    padding-bottom: 6px; border-bottom: 1px solid var(--line-2);
    font-family: var(--mono); font-size: 8px; letter-spacing: .1em; color: var(--ink-3);
  }
  .cover-top .logo { font-family: var(--serif); font-weight: 900; font-size: 14px; letter-spacing: -.03em; color: var(--ink); }
  .cover-kicker {
    margin-top: 10px; font-family: var(--mono); font-size: 8px; letter-spacing: .08em;
    text-transform: uppercase; color: var(--accent);
  }
  .cover-title {
    margin-top: 6px; font-family: var(--serif); font-weight: 900;
    font-size: clamp(17px, 1.55vw, 21px); line-height: 1.34; letter-spacing: -.01em;
    display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;
    text-wrap: balance;
  }
  .cover-lines { margin-top: auto; padding-top: 12px; display: flex; flex-direction: column; gap: 5px; }
  .cover-lines i { display: block; height: 3px; border-radius: 1px; background: color-mix(in srgb, var(--ink) 12%, transparent); }
  .cover-lines i:nth-child(1) { width: 100%; }
  .cover-lines i:nth-child(2) { width: 86%; }
  .cover-lines i:nth-child(3) { width: 58%; }
  .cover-bottom {
    margin-top: 9px; padding-top: 6px; border-top: 1px solid var(--line);
    display: flex; justify-content: space-between; gap: 8px;
    font-family: var(--mono); font-size: 8px; letter-spacing: .03em; color: var(--ink-3);
  }
  .issue-info { display: flex; flex-direction: column; flex: 1; padding: 13px 18px 15px; }
  .issue-meta {
    display: flex; justify-content: space-between; gap: 10px;
    margin-bottom: 6px; font-family: var(--mono); font-size: 9.5px; letter-spacing: .04em; color: var(--ink-3);
  }
  .issue-meta .no { color: var(--accent); }
  .issue-info h3 {
    margin: 0 0 6px; font-family: var(--serif); font-weight: 800;
    font-size: clamp(18px, 1.65vw, 21px); line-height: 1.38; letter-spacing: -.005em;
    text-wrap: balance;
  }
  .issue-info h3 a:hover { color: var(--accent); }
  .issue-info .issue-sub { margin: 0 0 12px; font-size: 12.3px; line-height: 1.65; color: var(--ink-2); }
  .issue-tags { display: flex; flex-wrap: wrap; gap: 5px; margin-top: auto; margin-bottom: 11px; }
  .issue-tag {
    font-family: var(--mono); font-size: 9px; line-height: 1.4; padding: 3px 6px;
    border: 1px solid var(--line); border-radius: 2px;
    background: color-mix(in srgb, var(--ink) 3%, transparent);
    color: var(--ink-2); white-space: nowrap;
  }
  .issue-foot {
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding-top: 10px; border-top: 1px solid var(--line);
    font-family: var(--mono); font-size: 9.5px; letter-spacing: .02em; color: var(--ink-3);
  }
  .issue-foot a { color: var(--accent); white-space: nowrap; }
  .issue-foot a:hover { text-decoration: underline; }

  /* ---------- About ---------- */
  .about-section { padding-top: 42px; }
  .about-panel {
    display: grid; grid-template-columns: minmax(0, 1.32fr) minmax(290px, .68fr);
    gap: 30px; padding: 30px 30px 28px;
    border: 1px solid var(--line); border-top: 3px solid var(--gold); border-radius: 3px;
    background: var(--panel);
  }
  .about-label { font-family: var(--mono); font-size: 10px; letter-spacing: .12em; text-transform: uppercase; color: var(--gold); }
  .about-title {
    margin: 10px 0 10px; font-family: var(--serif); font-weight: 900;
    font-size: clamp(28px, 3.2vw, 38px); line-height: 1.24; letter-spacing: -.015em;
    text-wrap: balance;
  }
  .about-copy { margin: 0 0 22px; font-size: 14px; line-height: 1.82; color: var(--ink-2); max-width: 42em; }
  .about-steps { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }
  .about-step { padding-top: 11px; border-top: 1px solid var(--line-2); min-width: 0; }
  .about-step b { display: block; font-family: var(--mono); font-weight: 500; font-size: 10px; letter-spacing: .08em; color: var(--gold); }
  .about-step h3 { margin: 7px 0 5px; font-family: var(--serif); font-size: 19px; line-height: 1.35; font-weight: 800; }
  .about-step p { margin: 0; font-size: 12.5px; line-height: 1.7; color: var(--ink-2); }
  .about-card {
    display: flex; flex-direction: column;
    padding: 20px 20px 18px; border: 1px solid var(--line-2); border-radius: 2px;
    background: color-mix(in srgb, var(--paper) 62%, transparent);
  }
  .about-card-label { font-family: var(--mono); font-size: 9.5px; letter-spacing: .14em; color: var(--ink-3); }
  .about-url {
    margin: 9px 0 14px; font-family: var(--mono); font-size: 11.5px; line-height: 1.6;
    color: var(--ink); border-bottom: 1px solid var(--line-2); padding-bottom: 8px;
    overflow-wrap: anywhere;
  }
  .about-card dl { margin: 0 0 16px; padding: 0; }
  .about-card dl div { display: flex; justify-content: space-between; gap: 12px; padding: 8px 0; border-bottom: 1px dashed var(--line); font-size: 12px; line-height: 1.5; }
  .about-card dl div:last-child { border-bottom: none; }
  .about-card dt { color: var(--ink-3); flex: none; }
  .about-card dd { margin: 0; text-align: right; color: var(--ink); }
  .btn-outline {
    display: inline-flex; align-items: center; gap: 7px; align-self: flex-start;
    padding: 8px 12px; border: 1px solid var(--line-2); border-radius: 2px;
    font-family: var(--mono); font-size: 10px; letter-spacing: .03em; color: var(--ink-2);
    transition: color .15s, border-color .15s, background .15s;
  }
  .btn-outline:hover { color: var(--cn); border-color: var(--cn); background: color-mix(in srgb, var(--cn) 5%, transparent); }

  /* ---------- Footer ---------- */
  .site-footer { margin-top: 44px; padding-top: 20px; border-top: 3px solid var(--ink); }
  .footer-grid { display: grid; grid-template-columns: 1.25fr .85fr 1fr; gap: 32px; }
  .site-footer h4 { margin: 0 0 9px; font-family: var(--mono); font-weight: 500; font-size: 10px; letter-spacing: .14em; color: var(--ink-3); }
  .site-footer p { margin: 0; font-size: 12.5px; line-height: 1.8; color: var(--ink-2); }
  .footer-links { display: flex; flex-wrap: wrap; gap: 6px 12px; font-size: 12.5px; line-height: 1.8; color: var(--ink-2); }
  .footer-links a { border-bottom: 1px solid var(--line-2); }
  .footer-links a:hover { color: var(--cn); border-color: var(--cn); }
  .footer-bottom {
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px 20px;
    margin-top: 22px; padding-top: 12px; border-top: 1px solid var(--line);
    font-family: var(--mono); font-size: 10px; letter-spacing: .04em; color: var(--ink-3);
  }
  .footer-bottom a { color: var(--ink-2); border-bottom: 1px solid var(--line-2); }
  .footer-bottom a:hover { color: var(--cn); border-color: var(--cn); }

  /* ---------- Responsive ---------- */
  @media (max-width: 1000px) {
    .latest-grid { grid-template-columns: 1fr; }
    .issues-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .footer-grid { grid-template-columns: 1fr 1fr; }
    .footer-grid > div:first-child { grid-column: 1 / -1; }
  }
  @media (max-width: 900px) {
    .masthead { align-items: flex-start; }
    .head-side { text-align: left; }
    .head-url { margin-left: 0; }
    .home-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .stat-cell:nth-child(2) { border-right: none; }
    .stat-cell:nth-child(n+3) { border-top: 1px solid var(--line); }
    .stat-cell:nth-child(3) { padding-left: 0; }
    .about-panel { grid-template-columns: 1fr; gap: 22px; }
  }
  @media (max-width: 760px) {
    .page { padding: 0 18px 46px; }
    .home-nav { margin: 0 -18px; padding: 0 18px; }
    .home-nav-inner { gap: 16px; -webkit-mask-image: linear-gradient(90deg, #000 calc(100% - 26px), transparent); mask-image: linear-gradient(90deg, #000 calc(100% - 26px), transparent); }
    .home-nav-inner .nav-date { display: none; }
    .topline .mid { display: none; }
    .title { font-size: clamp(58px, 20vw, 108px); }
    .latest { padding-top: 24px; }
    .latest-main { padding: 22px 20px 18px; }
    .latest-main h2 { font-size: clamp(26px, 7vw, 34px); }
    .ghost-no { font-size: 170px; right: 4px; top: -8px; }
    .latest-side { padding: 18px 18px 12px; }
    .issues-grid { grid-template-columns: 1fr; gap: 18px; }
    .cover { aspect-ratio: 1.32 / 1; padding: 16px 18px 12px; }
    .cover-title { font-size: clamp(20px, 5.4vw, 25px); -webkit-line-clamp: 2; }
    .section-head { flex-wrap: wrap; gap: 10px; }
    .section-count { margin-left: 0; width: 100%; padding-bottom: 0; }
    .about-panel { padding: 22px 18px 20px; }
    .about-steps { grid-template-columns: 1fr; gap: 14px; }
    .footer-grid { grid-template-columns: 1fr; gap: 20px; }
    .footer-grid > div:first-child { grid-column: auto; }
  }
  @media (max-width: 460px) {
    .cover { aspect-ratio: 1.5 / 1; }
    .cover-title { font-size: 20px; -webkit-line-clamp: 2; }
    .latest-head-right { width: 100%; justify-content: space-between; }
    .stat-cell { padding: 14px 10px 13px; }
    .stat-cell:nth-child(3) { padding-left: 0; }
    .stat-cell:nth-child(4) { padding-left: 10px; }
  }
  @media print {
    .home-nav { display: none; }
    .latest-main, .latest-side, .issue-card, .about-panel { break-inside: avoid; }
    .page { max-width: none; padding: 0; }
  }
"""


def render_keywords(kws, limit=4):
    items = kws[:limit]
    return "".join(f'<span class="issue-tag">{escape(k)}</span>' for k in items)


def build_home(issues):
    latest = issues[0]
    issue_count = len(issues)
    total_items = sum(i["items"] for i in issues if i.get("items"))
    latest_sources = latest.get("sources") or 0
    accent_class = f"accent-{latest['accent']}"
    glance = latest.get("glance") or []
    highlights = glance[1:4] if len(glance) > 1 else glance[:3]

    highlights_html = ""
    for idx, g in enumerate(highlights, 1):
        highlights_html += (
            f'<li><span>{idx:02d}</span>'
            f'<a href="{escape(g["link"], quote=True)}">{escape(g["title"])}</a></li>\n'
        )
    latest_tags_html = "".join(
        f'<span>{escape(k)}</span>' for k in (latest.get("keywords") or [])[:6]
    ) + "\n"

    side_items_html = ""
    for idx, g in enumerate(glance, 1):
        side_items_html += (
            f'<li><span class="n">{idx:02d}</span><div>'
            f'<a href="{escape(g["link"], quote=True)}">{escape(g["title"])}</a>'
            + (f'<span class="sub">{escape(g["sub"])}</span>' if g.get("sub") else "")
            + '</div></li>\n'
        )

    cards_html = ""
    for issue in issues:
        class_accent = f"accent-{issue['accent']}"
        kw_html = render_keywords(issue.get("keywords") or [], 4)
        cards_html += f"""
      <article class="issue-card {class_accent}">
        <a class="cover-link" href="{escape(issue['url'], quote=True)}" aria-label="阅读{escape(issue['issue_label'])} AI 日报">
          <div class="cover">
            <div class="cover-top"><span class="logo">AI 日报</span><span>{escape(issue['vol'])}</span></div>
            <div class="cover-kicker">{escape(issue['kicker'])}</div>
            <div class="cover-title">{escape(issue['title'])}</div>
            <div class="cover-lines" aria-hidden="true"><i></i><i></i><i></i></div>
            <div class="cover-bottom"><span>{escape(issue['date_dot'])}</span><span>{issue['items']} 条 · {issue['sources']} 信源</span></div>
          </div>
        </a>
        <div class="issue-info">
          <div class="issue-meta"><span>{escape(issue['date_dot'])} · {escape(issue['weekday'])}</span><span class="no">{escape(issue['issue_label'])}</span></div>
          <h3><a href="{escape(issue['url'], quote=True)}">{escape(issue['title'])}</a></h3>
          <p class="issue-sub">{escape(issue['sub'])}</p>
          <div class="issue-tags">{kw_html}</div>
          <div class="issue-foot"><span>{issue['items']} 条 · {issue['sources']} 信源</span><a href="{escape(issue['url'], quote=True)}">阅读本期 →</a></div>
        </div>
      </article>
"""

    now = datetime.now(CST)
    build_time = now.strftime("%Y-%m-%d %H:%M")
    nav_date = latest["date_dot"]

    page = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="color-scheme" content="light dark">
<meta name="description" content="AI 日报首页：每天 10 分钟，读懂 AI 正在改变什么。最新一期与往期归档入口，每日更新。">
<title>AI 日报 · 首页</title>
<link rel="icon" href="favicon.ico" sizes="any">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<style>{CSS}</style>
</head>
<body>
<div class="page" id="top">

  <header class="site-header">
    <div class="topline">
      <span class="brand">AI DAILY · 首页</span>
      <span class="mid">每日 AI 重点与热门 · 国内 + 海外</span>
      <span class="issue">ARCHIVE / 2026</span>
    </div>
    <div class="masthead">
      <div class="brand-wrap">
        <h1 class="title"><span class="ai">AI</span><span class="cn">日报</span><span class="dot" aria-hidden="true"></span></h1>
        <p class="tagline">每天 10 分钟，读懂 AI 正在改变什么。</p>
      </div>
      <div class="head-side">
        <span class="update-pill"><i class="live-dot" aria-hidden="true"></i>每日更新 · 已发布 {issue_count} 期</span>
        <p class="head-url">coollla.github.io/ai-daily</p>
        <p class="head-latest">最新一期：{escape(latest['date'])} · {escape(latest['issue_label'])}</p>
      </div>
    </div>
  </header>

  <nav class="home-nav" aria-label="首页导航">
    <div class="home-nav-inner">
      <a class="nav-brand" href="#top">AI 日报</a>
      <a href="#latest">最新一期</a>
      <a href="#archive">往期归档</a>
      <a href="#about">关于日报</a>
      <a href="#how">更新机制</a>
      <a class="nav-ext" href="https://github.com/Coollla/ai-daily" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
      <span class="nav-date">最新 {escape(nav_date)}</span>
    </div>
  </nav>

  <main>
  <section class="latest" id="latest" aria-label="最新一期">
    <div class="latest-head">
      <div class="latest-head-left">
        <span class="live-tag"><i class="live-dot" aria-hidden="true"></i>最新一期</span>
        <span>{escape(latest['issue_label'])} / {escape(latest['vol'])}</span>
        <span class="sep">·</span>
        <span>{escape(latest['date_dot'])} · {escape(latest['weekday'])}</span>
      </div>
      <div class="latest-head-right">
        <span>{latest['items']} 条 · {latest['sources']} 个信源</span>
        <a href="{escape(latest['url'], quote=True)}">打开本期 ↗</a>
      </div>
    </div>

    <div class="latest-grid">
      <article class="latest-main {accent_class}">
        <div class="ghost-no" aria-hidden="true">{latest['issue_no']:03d}</div>
        <div class="latest-kicker">
          <span class="badge">今日头条</span>
          <span>{escape(latest['kicker'])}</span>
        </div>
        <h2><a href="{escape(latest['url'], quote=True)}">{escape(latest['title'])}</a></h2>
        <p class="latest-sub">{escape(latest['sub'])}</p>
        <ul class="latest-points">
{highlights_html}        </ul>
        <div class="latest-tags" aria-label="本期关键词">
{latest_tags_html}        </div>
        <div class="latest-actions">
          <a class="btn-primary" href="{escape(latest['url'], quote=True)}">阅读{escape(latest['issue_label'])} <span>→</span></a>
          <span class="latest-meta">{escape(latest['date_dot'])} 发布 · 约 10 分钟读完</span>
        </div>
      </article>

      <aside class="latest-side" aria-label="本期速览">
        <div class="side-head">
          <h3>本期速览</h3>
          <span>IN THIS ISSUE</span>
        </div>
        <ol class="side-list">
{side_items_html}        </ol>
        <div class="side-foot">
          <span>共 {latest['items']} 条资讯</span>
          <a href="{escape(latest['url'], quote=True)}">打开完整日报 →</a>
        </div>
      </aside>
    </div>
  </section>

  <section class="home-stats" aria-label="日报数据">
    <div class="stat-cell"><b>{issue_count:02d}<em>期</em></b><span>已发布日报</span></div>
    <div class="stat-cell"><b>{total_items}<em>条</em></b><span>累计收录资讯</span></div>
    <div class="stat-cell"><b>{latest_sources}<em>个</em></b><span>最新一期信源</span></div>
    <div class="stat-cell"><b>10<em>分钟</em></b><span>每日阅读时间</span></div>
  </section>

  <section class="archive-section" id="archive" aria-labelledby="archive-title">
    <div class="section-head">
      <div class="section-tag">ARCHIVE</div>
      <div class="section-title-wrap">
        <h2 class="section-title" id="archive-title">往期归档 <small>ALL ISSUES</small></h2>
        <p class="section-desc">每日一期，全部保留。点击封面或标题，进入当天完整日报。</p>
      </div>
      <div class="section-count">共 {issue_count} 期 · 从新到旧</div>
    </div>
    <div class="issues-grid">
{cards_html}    </div>
  </section>

  <section class="about-section" id="about" aria-labelledby="about-title">
    <div class="about-panel">
      <div class="about-copy-wrap">
        <div class="about-label">关于日报 / ABOUT</div>
        <h2 class="about-title" id="about-title">一份每天更新的 AI 行业首页。</h2>
        <p class="about-copy">《AI 日报》每日聚合国内与海外的 AI 重点与热门资讯，覆盖模型、算力、机器人、政策、安全、资本与产品。我们把它做成一张“会更新的首页”：最新一期永远在最上面，往期按日期完整归档，所有条目都附原文链接。</p>
        <div class="about-steps">
          <div class="about-step">
            <b>01 / 首页看最新</b>
            <h3>最新头条与速览</h3>
            <p>打开本页，顶部就是最新一期的封面、头条与本期速览；点击即可进入完整日报。</p>
          </div>
          <div class="about-step">
            <b>02 / 一期读完</b>
            <h3>10 分钟掌握重点</h3>
            <p>每期约 40 条资讯：头条、焦点、快讯与趋势观察，国内与海外按版块分区。</p>
          </div>
          <div class="about-step">
            <b>03 / 往期可回看</b>
            <h3>按日期永久归档</h3>
            <p>每期都有独立日期链接，收藏或转发其中一期，不会因为更新而失效。</p>
          </div>
        </div>
      </div>
      <aside class="about-card" id="how" aria-label="固定入口与更新机制">
        <div class="about-card-label">固定入口 / BOOKMARK</div>
        <p class="about-url">coollla.github.io/ai-daily</p>
        <dl>
          <div><dt>更新频率</dt><dd>每日更新</dd></div>
          <div><dt>最新一期</dt><dd>{escape(latest['date'])} · {escape(latest['issue_label'])}</dd></div>
          <div><dt>已归档</dt><dd>{issue_count} 期</dd></div>
          <div><dt>固定路径</dt><dd>/ai-daily/</dd></div>
          <div><dt>内容来源</dt><dd>公开报道，原文可查</dd></div>
        </dl>
        <a class="btn-outline" href="https://github.com/Coollla/ai-daily" target="_blank" rel="noopener noreferrer">GitHub 仓库 ↗</a>
      </aside>
    </div>
  </section>
  </main>

  <footer class="site-footer">
    <div class="footer-grid">
      <div>
        <h4>AI 日报 / AI DAILY</h4>
        <p>每天 10 分钟，读懂 AI 正在改变什么。所有日报均为公开报道的编辑整理，并附原文链接；不替代原始报道，亦不构成投资建议。</p>
      </div>
      <div>
        <h4>快速入口 / LINKS</h4>
        <div class="footer-links">
          <a href="#latest">最新一期</a>
          <a href="#archive">往期归档</a>
          <a href="#about">关于日报</a>
          <a href="#how">更新机制</a>
          <a href="https://github.com/Coollla/ai-daily" target="_blank" rel="noopener noreferrer">GitHub</a>
        </div>
      </div>
      <div>
        <h4>说明 / NOTES</h4>
        <p>固定入口：coollla.github.io/ai-daily<br>
        最新一期与往期归档均在本页；每期日报另有独立日期存档链接。页面由 build_index.py 根据 archive/ 自动生成，更新于 {build_time} CST。</p>
      </div>
    </div>
    <div class="footer-bottom">
      <span>AI 日报 · 首页 · 已发布 {issue_count} 期 · 最新 {escape(latest['date_dot'])}</span>
      <span><a href="#top">回到顶部 ↑</a></span>
    </div>
  </footer>

</div>
</body>
</html>
"""
    return page, build_time


def main():
    if not ARCHIVE.is_dir():
        raise SystemExit(f"archive directory not found: {ARCHIVE}")
    issues = []
    for path in sorted(ARCHIVE.glob("*.html")):
        meta = parse_report(path)
        if meta:
            issues.append(meta)
    if not issues:
        raise SystemExit("no valid reports found in archive/")
    issues.sort(key=lambda x: x["date"], reverse=True)
    # fallback issue numbers if any are missing
    for idx, issue in enumerate(reversed(issues), 1):
        if not issue.get("issue_no"):
            issue["issue_no"] = idx
            issue["issue_label"] = f"第 {idx:03d} 期"
            issue["vol"] = f"VOL. {idx:03d}"

    page, build_time = build_home(issues)
    (SITE / "index.html").write_text(page, encoding="utf-8")
    (SITE / "issues.json").write_text(json.dumps({
        "generated_at": build_time,
        "count": len(issues),
        "latest": issues[0]["date"],
        "issues": issues,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"built index.html with {len(issues)} issues; latest {issues[0]['date']}; total items {sum(i['items'] for i in issues)}")


if __name__ == "__main__":
    main()
