#!/usr/bin/env python3
"""
하루 건강 대시보드 — 한 장에 3지표(칼로리 섭취 / 물 / 운동 소모) vs 목표
각 지표를 세로 게이지 막대 + 목표선 + % 로 표기. 하단에 순(net) 적자 요약.
값은 인자로 직접 주입.

사용:
  daily_dashboard.py --date 2026-06-17 \
    --kcal-in 477 --kcal-goal 1500 \
    --water 1050 --water-goal 2000 \
    --burn 0 --burn-goal 300 \
    [--tdee 2120] [--note "..."]
출력: ~/.claude/health/assets/dashboard_<date>.png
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

INK, SUB, GRID, RED = "#2b2b2b", "#5a6672", "#e8eef4", "#e05a5a"
GREEN, AMBER = "#2f9e5e", "#e8a33d"


def gauge(ax, title, val, goal, unit, color, fmt, more_is_better, sub_extra=""):
    """세로 게이지 막대 1개."""
    ax.set_facecolor("white")
    ymax = max(goal, val) * 1.25 if max(goal, val) > 0 else 1
    ax.set_xlim(-0.8, 0.8); ax.set_ylim(0, ymax)
    # 목표 트랙
    ax.bar(0, goal, width=0.9, color="#eef2f6", zorder=1)
    # 값 막대
    ax.bar(0, val, width=0.9, color=color, edgecolor="white", lw=1.2, zorder=3)
    # 목표선
    ax.axhline(goal, color=RED, lw=1.6, ls=(0, (5, 3)), zorder=4)
    ax.text(0, goal + ymax * 0.02, f"목표 {fmt(goal)}{unit}", color=RED,
            ha="center", va="bottom", fontsize=9, fontweight="bold")
    # 값 라벨
    inside = val > goal * 0.18
    ax.text(0, (val - ymax * 0.03) if inside else (val + ymax * 0.02),
            f"{fmt(val)}{unit}", color="white" if inside else color,
            ha="center", va="top" if inside else "bottom",
            fontsize=14, fontweight="bold", zorder=5)
    # 퍼센트
    pct = val / goal * 100 if goal else 0
    ax.set_title(title, fontsize=12.5, fontweight="bold", color=INK, pad=8)
    ax.text(0, -ymax * 0.06, f"{pct:.0f}%" + (f"  ·  {sub_extra}" if sub_extra else ""),
            color=SUB, ha="center", va="top", fontsize=10, fontweight="bold")
    ax.set_xticks([]); ax.set_yticks([])
    for s in ["top", "right", "left", "bottom"]:
        ax.spines[s].set_visible(False)


def make(date_str, kin, kgoal, water, wgoal, burn, bgoal, tdee, note):
    os.makedirs(ASSETS, exist_ok=True)
    out = os.path.join(ASSETS, f"dashboard_{date_str}.png")

    fig, axes = plt.subplots(1, 3, figsize=(8.0, 4.6), dpi=170)
    fig.patch.set_facecolor("white")

    # 1) 칼로리 섭취 — 목표 이하가 정상(적자). 너무 적으면 경고색.
    r = kin / kgoal if kgoal else 0
    kcol = AMBER if r < 0.6 else (GREEN if r <= 1.05 else RED)
    krem = kgoal - kin
    gauge(axes[0], "칼로리 섭취", kin, kgoal, "", kcol, lambda v: f"{v:,.0f}",
          False, sub_extra=(f"{krem:,.0f} 남음" if krem >= 0 else f"+{-krem:,.0f} 초과"))

    # 2) 물 — 많을수록 좋음(목표까지)
    wcol = GREEN if water >= wgoal else "#2f74c0"
    gauge(axes[1], "물 섭취", water, wgoal, "ml", wcol, lambda v: f"{v:,.0f}",
          True, sub_extra=(f"{wgoal-water:,.0f}ml 더" if water < wgoal else "달성!"))

    # 3) 운동 소모 — 많을수록 좋음(목표까지)
    bcol = GREEN if burn >= bgoal else ("#7a59c0" if burn > 0 else "#c2b6e0")
    gauge(axes[2], "운동 소모", burn, bgoal, "", bcol, lambda v: f"{v:,.0f}",
          True, sub_extra=(f"{bgoal-burn:,.0f}kcal 더" if burn < bgoal else "달성!"))

    # 헤더 + 순(net) 적자 요약
    fig.suptitle(f"하루 건강 대시보드  ·  {date_str}", fontsize=15,
                 fontweight="bold", color=INK, x=0.02, ha="left", y=0.995)
    if tdee:
        net = kin - (tdee + burn)   # 섭취 - (TDEE + 추가운동) = 에너지수지
        if net >= 0:
            netmsg = f"순 에너지 +{net:,.0f} kcal (잉여 — 증량 방향)"
            ncol = RED
        elif net >= -900:
            netmsg = f"순 에너지 {net:,.0f} kcal (적정 적자 — 감량 방향)"
            ncol = GREEN
        else:
            netmsg = f"순 에너지 {net:,.0f} kcal (과도 적자 — 결식·근손실 주의)"
            ncol = AMBER
        fig.text(0.02, 0.925,
                 f"섭취 {kin:,.0f} − (TDEE {tdee:,.0f} + 운동 {burn:,.0f}) = {netmsg}",
                 fontsize=9.5, color=ncol, ha="left", fontweight="bold")
    if note:
        fig.text(0.98, 0.925, note, fontsize=9, color=AMBER, ha="right",
                 fontweight="bold")

    fig.tight_layout(rect=[0, 0.02, 1, 0.88])
    fig.savefig(out, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(out)
    print(f"섭취 {kin:.0f}/{kgoal:.0f} · 물 {water:.0f}/{wgoal:.0f}ml · "
          f"운동 {burn:.0f}/{bgoal:.0f}kcal")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.datetime.now().strftime("%Y-%m-%d"))
    ap.add_argument("--kcal-in", type=float, required=True)
    ap.add_argument("--kcal-goal", type=float, required=True)
    ap.add_argument("--water", type=float, required=True)
    ap.add_argument("--water-goal", type=float, default=2000)
    ap.add_argument("--burn", type=float, required=True)
    ap.add_argument("--burn-goal", type=float, default=300)
    ap.add_argument("--tdee", type=float, default=0)
    ap.add_argument("--note", default="")
    a = ap.parse_args()
    make(a.date, a.kcal_in, a.kcal_goal, a.water, a.water_goal,
         a.burn, a.burn_goal, a.tdee, a.note)


if __name__ == "__main__":
    main()
