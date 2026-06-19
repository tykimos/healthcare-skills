#!/usr/bin/env python3
"""
물 섭취 주간 집계 차트 — 일자별 총량 막대 + 7일 평균선 + 목표선
- 입력: ~/.claude/health/daily/<YYYY-MM-DD>.md 들의 '## 수분' 섹션
- 출력: ~/.claude/health/assets/water_weekly_<끝날짜>.png
사용: water_weekly.py [끝날짜 YYYY-MM-DD] [--goal 2000] [--days 7]
끝날짜 기본=오늘. 끝날짜로부터 과거 N일(기본7) 집계.
"""
import sys, os, re, glob, datetime, argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

HEALTH = os.path.expanduser("~/.claude/health")
DAILY = os.path.join(HEALTH, "daily")
ASSETS = os.path.join(HEALTH, "assets")

for fp in ["/System/Library/Fonts/AppleSDGothicNeo.ttc",
           "/System/Library/Fonts/Supplemental/AppleGothic.ttf"]:
    if os.path.exists(fp):
        fm.fontManager.addfont(fp)
        try:
            matplotlib.rcParams["font.family"] = fm.FontProperties(fname=fp).get_name()
        except Exception:
            pass
        break
matplotlib.rcParams["axes.unicode_minus"] = False

WATER_LINE = re.compile(r"-\s*(\d{1,2}):(\d{2})\s+.*?(\d{2,4})\s*ml", re.I)


def day_total(date_str):
    """해당 날짜 md의 수분 섹션 총 ml. 파일 없으면 None."""
    path = os.path.join(DAILY, f"{date_str}.md")
    if not os.path.exists(path):
        return None
    total, in_water = 0, False
    for line in open(path, encoding="utf-8"):
        s = line.strip()
        if s.startswith("## "):
            in_water = s.startswith("## 수분")
            continue
        if in_water:
            m = WATER_LINE.search(s)
            if m:
                total += int(m.group(3))
    return total


def make(end_str, goal, days):
    end = datetime.datetime.strptime(end_str, "%Y-%m-%d").date()
    dates = [(end - datetime.timedelta(days=i)) for i in range(days - 1, -1, -1)]
    totals = [day_total(d.strftime("%Y-%m-%d")) for d in dates]
    have = [t for t in totals if t is not None]
    avg = sum(have) / len(have) if have else 0

    os.makedirs(ASSETS, exist_ok=True)
    out = os.path.join(ASSETS, f"water_weekly_{end_str}.png")

    BLUE, BHIT, LIGHT = "#2f74c0", "#2f9e5e", "#dbe8f5"
    GOAL, AVG, GRID, TXT = "#e05a5a", "#7a59c0", "#e8eef4", "#2b2b2b"

    fig, ax = plt.subplots(figsize=(6.6, 4.0), dpi=170)
    fig.patch.set_facecolor("white"); ax.set_facecolor("white")
    x = list(range(days))
    ymax = max([goal] + have) * 1.2 if have else goal * 1.2
    ax.set_ylim(0, ymax); ax.set_xlim(-0.6, days - 0.4)

    # 목표선
    ax.axhline(goal, color=GOAL, lw=1.8, ls=(0, (5, 3)), zorder=2)
    ax.text(days - 0.5, goal + ymax * 0.01, f"목표 {goal/1000:.1f}L",
            color=GOAL, ha="right", va="bottom", fontsize=10, fontweight="bold")
    # 평균선
    if have:
        ax.axhline(avg, color=AVG, lw=1.6, ls=(0, (2, 2)), zorder=2)
        ax.text(-0.5, avg + ymax * 0.01, f"7일 평균 {avg:.0f}ml",
                color=AVG, ha="left", va="bottom", fontsize=10, fontweight="bold")

    for xi, (d, t) in enumerate(zip(dates, totals)):
        if t is None:
            ax.bar(xi, ymax, width=0.6, color="#f4f6f8", zorder=1)
            ax.text(xi, ymax * 0.04, "미기록", color="#b9c2cc", ha="center",
                    va="bottom", fontsize=8, rotation=90)
        else:
            c = BHIT if t >= goal else BLUE
            ax.bar(xi, t, width=0.6, color=c, edgecolor="white",
                   linewidth=0.8, zorder=3)
            ax.text(xi, t + ymax * 0.012, f"{t/1000:.2f}L" if t >= 1000 else f"{t}",
                    color=c, ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    wd = ["월", "화", "수", "목", "금", "토", "일"]
    ax.set_xticks(x)
    ax.set_xticklabels([f"{d.month}/{d.day}\n{wd[d.weekday()]}" for d in dates],
                       fontsize=8.5, color=TXT)
    yt = [i for i in range(0, int(ymax) + 1, 500)]
    ax.set_yticks(yt)
    ax.set_yticklabels([f"{v//1000:.1f}L" if v % 1000 == 0 else f"{v}" for v in yt],
                       fontsize=9, color=TXT)
    ax.grid(axis="y", color=GRID, lw=1, zorder=0)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color("#cfd8e0")

    hit = sum(1 for t in have if t >= goal)
    sub = f"기록 {len(have)}일 · 평균 {avg:.0f}ml ({avg/goal*100:.0f}%) · 목표달성 {hit}일"
    ax.set_title(f"주간 수분 섭취  ({dates[0].month}/{dates[0].day}~{end.month}/{end.day})",
                 fontsize=14, fontweight="bold", color=TXT, pad=24, loc="left")
    ax.text(0.0, 1.04, sub, transform=ax.transAxes, fontsize=10,
            color="#5a6672", ha="left", va="bottom")

    fig.tight_layout()
    fig.savefig(out, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(out)
    print(sub)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("end", nargs="?", default=None)
    ap.add_argument("--goal", type=int, default=2000)
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    end_str = a.end or datetime.datetime.now().strftime("%Y-%m-%d")
    make(end_str, a.goal, a.days)


if __name__ == "__main__":
    main()
