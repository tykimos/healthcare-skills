#!/usr/bin/env python3
"""
하루 시간대별 누적 타임라인 — 칼로리 섭취 / 물 / 운동 소모 3단(공통 시간축)
각 단: 시각별 누적 계단 곡선 + 채움 + 목표선 + 현재값.
시리즈는 "시각:누적값" 쌍의 콤마목록으로 주입(시각=소수 시).

사용:
  daily_timeline.py --date 2026-06-17 --wake 7 --end 23 \
    --kcal "12.5:237,16:477,20.5:2287" --kcal-goal 1500 \
    --water "8.33:200,9.42:400,10.1:520,12.13:720,15.17:1050,16.7:1380" --water-goal 2000 \
    --burn "" --burn-goal 300 [--now 20.5]
출력: ~/.claude/health/assets/timeline_<date>.png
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


def parse_series(s):
    """'12.5:237,16:477' → [(12.5,237),(16,477)] 시각 오름차순."""
    pts = []
    for tok in (s or "").split(","):
        tok = tok.strip()
        if not tok:
            continue
        h, v = tok.split(":")
        pts.append((float(h), float(v)))
    pts.sort()
    return pts


def panel(ax, title, pts, goal, color, unit, wake, end, now, fmt,
          goal_label="목표"):
    ax.set_facecolor("white")
    ax.set_xlim(wake - 0.3, end + 0.3)
    cur = pts[-1][1] if pts else 0
    ymax = max(goal, cur) * 1.28 if max(goal, cur) > 0 else 1
    ax.set_ylim(0, ymax)

    # 목표선
    ax.axhline(goal, color=RED, lw=1.5, ls=(0, (5, 3)), zorder=3)
    ax.text(end + 0.2, goal, f"{goal_label} {fmt(goal)}{unit}", color=RED,
            ha="right", va="bottom", fontsize=8.5, fontweight="bold")

    # 누적 계단 곡선 (wake에서 0 시작, now까지 평탄 유지)
    if pts:
        xs = [wake] + [p[0] for p in pts] + [now]
        ys = [0] + [p[1] for p in pts] + [pts[-1][1]]
        ax.step(xs, ys, where="post", color=color, lw=2.2, zorder=4)
        ax.fill_between(xs, 0, ys, step="post", color=color, alpha=0.12, zorder=2)
        # 각 섭취 지점 마커
        for (h, v) in pts:
            ax.plot(h, v, "o", color=color, ms=4, zorder=5)
        # 현재값 라벨
        ax.text(now + 0.15, cur, f"{fmt(cur)}{unit}", color=color, ha="left",
                va="center", fontsize=11, fontweight="bold")
    else:
        ax.text((wake + end) / 2, ymax * 0.4, "기록 없음", color="#b9c2cc",
                ha="center", va="center", fontsize=11)

    pct = cur / goal * 100 if goal else 0
    ax.set_title(f"{title}   {fmt(cur)}{unit} / {fmt(goal)}{unit} ({pct:.0f}%)",
                 fontsize=11.5, fontweight="bold", color=INK, pad=6, loc="left")
    ax.grid(axis="y", color=GRID, lw=1, zorder=0)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    for s in ["left", "bottom"]:
        ax.spines[s].set_color("#cfd8e0")
    ax.tick_params(labelsize=8, colors=SUB)


def make(date_str, kcal, kgoal, water, wgoal, burn, bgoal, wake, end, now):
    os.makedirs(ASSETS, exist_ok=True)
    out = os.path.join(ASSETS, f"timeline_{date_str}.png")

    fig, axes = plt.subplots(3, 1, figsize=(7.2, 6.4), dpi=170, sharex=True)
    fig.patch.set_facecolor("white")

    panel(axes[0], "칼로리 섭취", kcal, kgoal, "#e8893d", "", wake, end, now,
          lambda v: f"{v:,.0f}", goal_label="상한")
    panel(axes[1], "물 섭취", water, wgoal, "#2f74c0", "ml", wake, end, now,
          lambda v: f"{v:,.0f}")
    panel(axes[2], "운동 소모", burn, bgoal, "#7a59c0", "", wake, end, now,
          lambda v: f"{v:,.0f}")

    axes[2].set_xticks(list(range(int(wake), int(end) + 1, 2)))
    axes[2].set_xticklabels([f"{t}시" for t in range(int(wake), int(end) + 1, 2)])
    fig.suptitle(f"하루 시간대별 누적  ·  {date_str}", fontsize=14,
                 fontweight="bold", color=INK, x=0.02, ha="left", y=0.998)
    fig.tight_layout(rect=[0, 0, 1, 0.97])
    fig.savefig(out, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(out)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=datetime.datetime.now().strftime("%Y-%m-%d"))
    ap.add_argument("--kcal", default=""); ap.add_argument("--kcal-goal", type=float, default=1500)
    ap.add_argument("--water", default=""); ap.add_argument("--water-goal", type=float, default=2000)
    ap.add_argument("--burn", default=""); ap.add_argument("--burn-goal", type=float, default=300)
    ap.add_argument("--wake", type=float, default=7)
    ap.add_argument("--end", type=float, default=23)
    ap.add_argument("--now", type=float, default=None)
    a = ap.parse_args()
    now = a.now if a.now is not None else (datetime.datetime.now().hour +
                                          datetime.datetime.now().minute / 60.0)
    now = min(max(now, a.wake), a.end)
    make(a.date, parse_series(a.kcal), a.kcal_goal, parse_series(a.water),
         a.water_goal, parse_series(a.burn), a.burn_goal, a.wake, a.end, now)


if __name__ == "__main__":
    main()
