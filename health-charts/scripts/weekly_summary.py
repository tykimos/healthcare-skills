#!/usr/bin/env python3
"""
주간(최근 7일) 요약 차트 — 일자별 막대 + 목표선 + 7일 평균선
패널: 체중(추세선) / 칼로리 섭취(막대) / 물(막대) / 운동 소모(막대)
데이터원: ~/.claude/health/assets/summary_data_<YYYY-MM-DD>.json (일자별)

사용: weekly_summary.py [끝날짜 YYYY-MM-DD] [--days 7]
출력: ~/.claude/health/assets/weekly_<끝날짜>.png
"""
import os, json, glob, argparse, datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

ASSETS = os.path.expanduser("~/.claude/health/assets")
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

INK, SUB, GRID, RED = "#2b2b2b", "#5a6672", "#e8eef4", "#e05a5a"
GREEN, AMBER, BLUE, PURPLE, ORANGE = "#2f9e5e", "#e8a33d", "#2f74c0", "#7a59c0", "#e8893d"
WD = ["월", "화", "수", "목", "금", "토", "일"]


def load(date_str):
    p = os.path.join(ASSETS, f"summary_data_{date_str}.json")
    if os.path.exists(p):
        try:
            return json.load(open(p, encoding="utf-8"))
        except Exception:
            return None
    return None


def bar_panel(ax, dates, vals, goal, color, unit, fmt, ceiling=False, wlabel="목표"):
    n = len(dates)
    have = [v for v in vals if v is not None]
    avg = sum(have)/len(have) if have else 0
    ymax = max([goal]+have)*1.22 if have else goal*1.22
    ax.set_ylim(0, ymax); ax.set_xlim(-0.6, n-0.4)
    ax.axhline(goal, color=RED, lw=1.5, ls=(0,(5,3)), zorder=3)
    ax.text(n-0.5, goal+ymax*0.01, f"{wlabel} {fmt(goal)}{unit}", color=RED, ha="right",
            va="bottom", fontsize=8, fontweight="bold")
    if have:
        ax.axhline(avg, color=PURPLE, lw=1.4, ls=(0,(2,2)), zorder=3)
        ax.text(-0.5, avg+ymax*0.01, f"7일평균 {fmt(avg)}{unit}", color=PURPLE, ha="left",
                va="bottom", fontsize=8, fontweight="bold")
    for i, v in enumerate(vals):
        if v is None:
            ax.text(i, ymax*0.04, "미기록", color="#c2cad3", ha="center", va="bottom",
                    fontsize=7.5, rotation=90)
            continue
        if ceiling:
            c = GREEN if v <= goal*1.05 else (AMBER if v <= goal*1.25 else RED)
        else:
            c = GREEN if v >= goal else color
        ax.bar(i, v, width=0.62, color=c, edgecolor="white", lw=0.8, zorder=4)
        ax.text(i, v+ymax*0.012, fmt(v), color=c, ha="center", va="bottom",
                fontsize=8, fontweight="bold")
    ax.set_xticks(range(n)); ax.set_xticklabels([])
    ax.grid(axis="y", color=GRID, lw=1, zorder=0)
    for s in ["top","right"]: ax.spines[s].set_visible(False)
    for s in ["left","bottom"]: ax.spines[s].set_color("#cfd8e0")
    ax.tick_params(labelsize=8, colors=SUB)


def make(end_str, days):
    end = datetime.datetime.strptime(end_str, "%Y-%m-%d").date()
    dates = [end - datetime.timedelta(days=i) for i in range(days-1, -1, -1)]
    data = [load(d.strftime("%Y-%m-%d")) for d in dates]
    kcal  = [d.get("kcal")  if d else None for d in data]
    water = [d.get("water") if d else None for d in data]
    burn  = [d.get("burn")  if d else None for d in data]
    wt    = [d.get("weight_now") if d else None for d in data]
    wgoal = next((d.get("weight_goal") for d in data if d), 63.0)
    wbase = next((d.get("weight_base") for d in data if d), None)

    out = os.path.join(ASSETS, f"weekly_{end_str}.png")
    fig, axes = plt.subplots(4, 1, figsize=(7.0, 8.0), dpi=170, sharex=True)
    fig.patch.set_facecolor("white")

    # 1) 체중 추세 (선)
    axw = axes[0]; axw.set_facecolor("white")
    pts = [(i, v) for i, v in enumerate(wt) if v is not None]
    n = len(dates); axw.set_xlim(-0.6, n-0.4)
    if pts:
        xs=[p[0] for p in pts]; ys=[p[1] for p in pts]
        lo=min(ys+[wgoal]); hi=max(ys)
        axw.set_ylim(lo-0.6, hi+0.6)
        axw.plot(xs, ys, "-o", color=ORANGE, lw=2, ms=6, zorder=4)
        for x,y in pts:
            axw.text(x, y+0.12, f"{y:.2f}", color=ORANGE, ha="center", va="bottom",
                     fontsize=8, fontweight="bold")
        if lo-0.6 <= wgoal <= hi+0.6:
            axw.axhline(wgoal, color=RED, lw=1.4, ls=(0,(5,3)))
        else:
            axw.text(n-0.5, lo-0.45, f"목표 {wgoal}kg ↓(아래)", color=RED, ha="right",
                     va="bottom", fontsize=8, fontweight="bold")
        d0 = ys[-1]-ys[0]
        axw.text(-0.5, hi+0.35, f"7일 변화 {d0:+.2f}kg", color=SUB, ha="left",
                 va="bottom", fontsize=8.5, fontweight="bold")
    else:
        axw.set_ylim(0,1); axw.text(n/2, 0.5, "체중 미기록", color="#c2cad3", ha="center")
    axw.set_title("체중 추세 (kg)", fontsize=11, fontweight="bold", color=INK, loc="left", pad=4)
    axw.grid(axis="y", color=GRID, lw=1, zorder=0)
    for s in ["top","right"]: axw.spines[s].set_visible(False)
    for s in ["left","bottom"]: axw.spines[s].set_color("#cfd8e0")
    axw.tick_params(labelsize=8, colors=SUB)

    bar_panel(axes[1], dates, kcal, 1500, ORANGE, "", lambda v:f"{v:,.0f}", ceiling=True, wlabel="상한")
    axes[1].set_title("칼로리 섭취", fontsize=11, fontweight="bold", color=INK, loc="left", pad=4)
    bar_panel(axes[2], dates, water, 2000, BLUE, "", lambda v:f"{v:,.0f}")
    axes[2].set_title("물 섭취 (ml)", fontsize=11, fontweight="bold", color=INK, loc="left", pad=4)
    bar_panel(axes[3], dates, burn, 300, PURPLE, "", lambda v:f"{v:,.0f}")
    axes[3].set_title("운동 소모 (kcal)", fontsize=11, fontweight="bold", color=INK, loc="left", pad=4)

    axes[3].set_xticks(range(n))
    axes[3].set_xticklabels([f"{d.month}/{d.day}\n{WD[d.weekday()]}" for d in dates], fontsize=8.5, color=INK)

    nrec = sum(1 for d in data if d)
    fig.suptitle(f"주간 요약 (최근 {days}일)  ·  ~{end.month}/{end.day}", fontsize=14,
                 fontweight="bold", color=INK, x=0.02, ha="left", y=0.997)
    fig.text(0.02, 0.965, f"기록 {nrec}일 · 빨강 점선=목표/상한 · 보라 점선=7일 평균",
             fontsize=9, color=SUB, ha="left", va="top")
    fig.tight_layout(rect=[0,0,1,0.95])
    fig.savefig(out, facecolor="white", bbox_inches="tight"); plt.close(fig)
    print(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("end", nargs="?", default=datetime.datetime.now().strftime("%Y-%m-%d"))
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    make(a.end, a.days)


if __name__ == "__main__":
    main()
