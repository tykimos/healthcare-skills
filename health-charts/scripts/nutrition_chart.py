#!/usr/bin/env python3
"""
칼로리·영양소(매크로) 차트 — 섭취 vs 목표
- 왼쪽: 칼로리 게이지(섭취/목표, 적자/초과 표시)
- 오른쪽: 매크로 3종(단백질/탄수/지방) 섭취 vs 목표 가로 막대
값은 인자로 직접 주입(원장 파싱 불안정 회피).

사용:
  nutrition_chart.py --date 2026-06-17 \
    --kcal 237 --p 9.3 --c 22 --f 11.3 \
    --kcal-goal 1700 --p-goal 120 --c-goal 160 --f-goal 55 \
    [--note "아침 결식 · 점심만"]
출력: ~/.claude/health/assets/nutrition_<date>.png
"""
import os, argparse, datetime
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm

HEALTH = os.path.expanduser("~/.claude/health")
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


def make(date_str, kcal, p, c, f, kg, pg, cg, fg, note):
    os.makedirs(ASSETS, exist_ok=True)
    out = os.path.join(ASSETS, f"nutrition_{date_str}.png")

    INK, SUB, GRID = "#2b2b2b", "#5a6672", "#e8eef4"
    GREEN, RED, AMBER = "#2f9e5e", "#e05a5a", "#e8a33d"
    PCOL, CCOL, FCOL = "#2f74c0", "#7a59c0", "#e8893d"  # 단백질/탄수/지방

    fig, (axL, axR) = plt.subplots(1, 2, figsize=(7.4, 4.2), dpi=170,
                                   gridspec_kw={"width_ratios": [1, 1.5]})
    fig.patch.set_facecolor("white")

    # ── 왼쪽: 칼로리 게이지(세로 막대) ──
    axL.set_facecolor("white")
    axL.set_xlim(-0.7, 0.7); ymax = max(kg, kcal) * 1.2
    axL.set_ylim(0, ymax)
    # 목표 배경 막대
    axL.bar(0, kg, width=0.8, color="#eef2f6", zorder=1)
    # 섭취 막대 (목표 대비 색)
    ratio = kcal / kg if kg else 0
    bcol = AMBER if ratio < 0.6 else (GREEN if ratio <= 1.05 else RED)
    axL.bar(0, kcal, width=0.8, color=bcol, edgecolor="white", lw=1, zorder=3)
    # 목표선
    axL.axhline(kg, color=RED, lw=1.6, ls=(0, (5, 3)), zorder=4)
    axL.text(0, kg + ymax * 0.015, f"목표 {kg:,.0f}", color=RED, ha="center",
             va="bottom", fontsize=9.5, fontweight="bold")
    axL.text(0, kcal + ymax * 0.015 if kcal < kg * 0.85 else kcal - ymax * 0.05,
             f"{kcal:,.0f}", color=bcol if kcal < kg * 0.85 else "white",
             ha="center", va="bottom" if kcal < kg * 0.85 else "top",
             fontsize=13, fontweight="bold")
    deficit = kg - kcal
    msg = (f"목표까지 {deficit:,.0f}kcal 더" if deficit > 0
           else f"목표 +{-deficit:,.0f}kcal 초과")
    axL.text(0, -ymax * 0.07, msg, color=SUB, ha="center", va="top", fontsize=9.5)
    axL.set_title("칼로리 섭취", fontsize=12, fontweight="bold", color=INK, pad=10)
    axL.set_xticks([]);
    yt = list(range(0, int(ymax) + 1, 500))
    axL.set_yticks(yt); axL.set_yticklabels([f"{v:,}" for v in yt], fontsize=8, color=SUB)
    axL.grid(axis="y", color=GRID, lw=1, zorder=0)
    for s in ["top", "right", "bottom"]:
        axL.spines[s].set_visible(False)
    axL.spines["left"].set_color("#cfd8e0")

    # ── 오른쪽: 매크로 가로 막대 ──
    axR.set_facecolor("white")
    macros = [("단백질", p, pg, PCOL), ("탄수화물", c, cg, CCOL), ("지방", f, fg, FCOL)]
    y = list(range(len(macros)))[::-1]
    gmax = max([m[2] for m in macros] + [m[1] for m in macros]) * 1.25
    for yi, (name, val, goal, col) in zip(y, macros):
        axR.barh(yi, goal, height=0.55, color="#eef2f6", zorder=1)  # 목표 트랙
        axR.barh(yi, val, height=0.55, color=col, edgecolor="white", lw=1, zorder=3)
        axR.plot([goal, goal], [yi - 0.32, yi + 0.32], color=RED, lw=1.8, zorder=4)
        pctv = val / goal * 100 if goal else 0
        axR.text(gmax * 0.005, yi + 0.42, name, color=INK, ha="left", va="center",
                 fontsize=10, fontweight="bold")
        axR.text(val + gmax * 0.01, yi, f"{val:.0f}g", color=col, ha="left",
                 va="center", fontsize=9.5, fontweight="bold")
        axR.text(gmax * 0.995, yi + 0.42, f"목표 {goal:.0f}g ({pctv:.0f}%)",
                 color=SUB, ha="right", va="center", fontsize=8.5)
    axR.set_xlim(0, gmax); axR.set_ylim(-0.6, len(macros) - 0.2)
    axR.set_yticks([]); axR.set_xticks([])
    axR.set_title("매크로 (섭취 / 목표)", fontsize=12, fontweight="bold",
                  color=INK, pad=10)
    for s in ["top", "right", "left", "bottom"]:
        axR.spines[s].set_visible(False)

    title = f"오늘 영양 섭취  ·  {date_str}"
    fig.suptitle(title, fontsize=14, fontweight="bold", color=INK, x=0.02,
                 ha="left", y=0.995)
    if note:
        fig.text(0.02, 0.93, note, fontsize=9.5, color=AMBER, ha="left",
                 fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.88])
    fig.savefig(out, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(out)
    print(f"칼로리 {kcal:.0f}/{kg:.0f} · 단백질 {p:.0f}/{pg:.0f}g · "
          f"탄수 {c:.0f}/{cg:.0f}g · 지방 {f:.0f}/{fg:.0f}g")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.datetime.now().strftime("%Y-%m-%d"))
    ap.add_argument("--kcal", type=float, required=True)
    ap.add_argument("--p", type=float, required=True)
    ap.add_argument("--c", type=float, required=True)
    ap.add_argument("--f", type=float, required=True)
    ap.add_argument("--kcal-goal", type=float, required=True)
    ap.add_argument("--p-goal", type=float, required=True)
    ap.add_argument("--c-goal", type=float, required=True)
    ap.add_argument("--f-goal", type=float, required=True)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    make(a.date, a.kcal, a.p, a.c, a.f,
         a.kcal_goal, a.p_goal, a.c_goal, a.f_goal, a.note)


if __name__ == "__main__":
    main()
