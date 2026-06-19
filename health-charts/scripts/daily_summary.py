#!/usr/bin/env python3
"""
하루 종합 '한 장' 리포트 — 3가지 레이아웃 안.
데이터는 JSON 파일로 주입. 스타일별 PNG 생성.

사용:
  daily_summary.py <data.json> --style card|timeline|grid [--out <png>]
  daily_summary.py <data.json> --all     # 3종 모두 생성
출력: ~/.claude/health/assets/summary_<style>_<date>.png
"""
import os, json, argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch, Rectangle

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

INK, SUB, GRID = "#2b2b2b", "#5a6672", "#eceff3"
RED, GREEN, AMBER, BLUE, PURPLE, ORANGE = \
    "#e05a5a", "#2f9e5e", "#e8a33d", "#2f74c0", "#7a59c0", "#e8893d"


def status_color(val, goal, more_better, ceiling=False):
    r = val / goal if goal else 0
    if ceiling:  # 칼로리: 목표=상한, 넘으면 빨강
        return GREEN if r <= 1.05 else (AMBER if r <= 1.25 else RED)
    if more_better:  # 물·운동: 많을수록 좋음
        return GREEN if r >= 1.0 else (BLUE if r >= 0.6 else AMBER)
    return GREEN


def progress_bar(ax, x, y, w, h, base, now, goal, label):
    """체중 진행 바 base→goal, now 마커."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.002,rounding_size=0.01",
                                fc="#eef2f6", ec="none", zorder=1))
    if now is not None:
        frac = max(0, min(1, (base - now) / (base - goal))) if base != goal else 0
        ax.add_patch(Rectangle((x, y), w * frac, h, fc=GREEN, ec="none", zorder=2))
        ax.plot(x + w * frac, y + h / 2, "o", color=GREEN, ms=8, zorder=3)
    ax.text(x, y + h + 0.012, f"시작 {base}kg", fontsize=8.5, color=SUB, ha="left", va="bottom")
    ax.text(x + w, y + h + 0.012, f"목표 {goal}kg", fontsize=8.5, color=RED, ha="right",
            va="bottom", fontweight="bold")
    mid = "측정 전" if now is None else f"현재 {now}kg"
    ax.text(x + w / 2, y + h / 2, label + "  ·  " + mid, fontsize=9.5, color=INK,
            ha="center", va="center", fontweight="bold")


def vgauge(ax, cx, title, val, goal, unit, color, fmt, ceiling=False):
    """축 좌표계(0~1) 위 작은 세로 게이지. cx 중심."""
    w = 0.16
    top, bot = 0.78, 0.12
    hh = top - bot
    # 트랙
    ax.add_patch(Rectangle((cx - w/2, bot), w, hh, fc="#eef2f6", ec="none"))
    r = min(val / goal, 1.0) if goal else 0
    over = val > goal
    fillh = min(hh * (val/goal if goal else 0), hh)
    ax.add_patch(Rectangle((cx - w/2, bot), w, fillh, fc=color, ec="white", lw=1))
    # 목표선
    ax.plot([cx - w/2 - 0.01, cx + w/2 + 0.01], [bot + hh, bot + hh], color=RED, lw=1.6,
            ls=(0, (4, 3)))
    ax.text(cx, top + 0.06, title, ha="center", va="bottom", fontsize=10.5,
            fontweight="bold", color=INK)
    # 값 라벨: 채움이 충분하면 막대 안(흰색), 아니면 막대 위(색)
    if fillh > hh * 0.30:
        ax.text(cx, bot + fillh - 0.03, f"{fmt(val)}{unit}", ha="center", va="top",
                fontsize=12.5, fontweight="bold", color="white")
    else:
        ax.text(cx, bot + fillh + 0.02, f"{fmt(val)}{unit}", ha="center", va="bottom",
                fontsize=12.5, fontweight="bold", color=color)
    pct = val/goal*100 if goal else 0
    ax.text(cx, bot - 0.05, f"{pct:.0f}% · 목표 {fmt(goal)}{unit}", ha="center", va="top",
            fontsize=8.5, color=SUB)


def macro_bars(ax, macros, y0, dy, w0=0.06, w1=0.62):
    for i, (name, val, goal, col) in enumerate(macros):
        y = y0 - i * dy
        ax.add_patch(Rectangle((w0, y), w1, dy*0.45, fc="#eef2f6", ec="none"))
        frac = min(val/goal, 1.2) if goal else 0
        ax.add_patch(Rectangle((w0, y), w1*min(frac,1.0), dy*0.45, fc=col, ec="white", lw=0.8))
        ax.plot([w0+w1, w0+w1], [y-0.005, y+dy*0.45+0.005], color=RED, lw=1.6)
        ax.text(w0, y+dy*0.55, name, fontsize=9.5, color=INK, fontweight="bold", va="bottom")
        ax.text(w0+w1*min(frac,1.0)+0.01, y+dy*0.22, f"{val:.0f}g", fontsize=9, color=col,
                va="center", fontweight="bold")
        ax.text(w0+w1, y+dy*0.55, f"목표 {goal:.0f}g ({val/goal*100:.0f}%)", fontsize=8,
                color=SUB, ha="right", va="bottom")


def chips(ax, items, y, x0=0.06, fs=9):
    """박스 없이 색 텍스트 토큰으로 표기(종횡비 왜곡 회피). '·'로 구분."""
    parts = "    ".join(t for t, _ in items)
    x = x0
    for i, (txt, col) in enumerate(items):
        ax.text(x, y, txt, ha="left", va="center", fontsize=fs, color=col,
                fontweight="bold", zorder=3)
        x += 0.022 * len(txt) + 0.045
        if i < len(items) - 1:
            ax.text(x - 0.028, y, "·", ha="center", va="center", fontsize=fs,
                    color="#c2cad3", zorder=3)


def net_label(net):
    if net >= 0:
        return f"순 에너지 +{net:,.0f} kcal (소폭 잉여)", (RED if net > 300 else AMBER)
    if net >= -900:
        return f"순 에너지 {net:,.0f} kcal (적정 적자)", GREEN
    return f"순 에너지 {net:,.0f} kcal (과도 적자·결식주의)", AMBER


def header(fig, d, subtitle):
    fig.text(0.035, 0.965, f"하루 건강 종합  ·  {d['day_label']}", fontsize=16,
             fontweight="bold", color=INK, ha="left", va="top")
    fig.text(0.035, 0.93, subtitle, fontsize=9.5, color=SUB, ha="left", va="top")


# ─────────────────────────── STYLE 1: 세로 인포그래픽 카드 ───────────────────────────
def render_card(d, out):
    fig = plt.figure(figsize=(6.0, 8.4), dpi=170)
    fig.patch.set_facecolor("white")
    nmsg, ncol = net_label(d["net_energy"])
    header(fig, d, f"섭취 {d['kcal']:,} / TDEE {d['tdee']:,} → {nmsg}")

    # 체중 진행 바
    axw = fig.add_axes([0.035, 0.80, 0.93, 0.07]); axw.axis("off")
    axw.set_xlim(0, 1); axw.set_ylim(0, 0.1)
    progress_bar(axw, 0.0, 0.03, 1.0, 0.045, d["weight_base"], d["weight_now"],
                 d["weight_goal"], "목표 진행률")

    # 3 게이지
    axg = fig.add_axes([0.035, 0.50, 0.93, 0.27]); axg.axis("off")
    axg.set_xlim(0, 1); axg.set_ylim(0, 1)
    vgauge(axg, 0.18, "칼로리", d["kcal"], d["kcal_goal"], "", status_color(d["kcal"], d["kcal_goal"], False, True), lambda v: f"{v:,.0f}", True)
    vgauge(axg, 0.50, "물(ml)", d["water"], d["water_goal"], "", status_color(d["water"], d["water_goal"], True), lambda v: f"{v:,.0f}")
    vgauge(axg, 0.82, "운동", d["burn"], d["burn_goal"], "", PURPLE if d["burn"]>0 else "#c2b6e0", lambda v: f"{v:,.0f}")

    # 매크로
    axm = fig.add_axes([0.035, 0.30, 0.93, 0.17]); axm.axis("off")
    axm.set_xlim(0, 1); axm.set_ylim(0, 1)
    axm.text(0.06, 0.92, "매크로 (섭취 / 목표)", fontsize=11, fontweight="bold", color=INK)
    macro_bars(axm, [("단백질", d["protein"], d["protein_goal"], BLUE),
                     ("탄수화물", d["carb"], d["carb_goal"], PURPLE),
                     ("지방", d["fat"], d["fat_goal"], ORANGE)], 0.62, 0.26)

    # 칩 + 코칭
    axc = fig.add_axes([0.035, 0.02, 0.93, 0.26]); axc.axis("off")
    axc.set_xlim(0, 1); axc.set_ylim(0, 1)
    chips(axc, [(f"알코올 {d.get('alcohol_g',0)}g", AMBER), (f"카페인 {d.get('caffeine_mg',0)}mg", ORANGE),
                (f"나트륨 {d.get('sodium','-')}", RED)], 0.86)
    axc.text(0.06, 0.74, f"[잘한 점]  {d.get('good','')}", fontsize=9, color=GREEN, va="top", wrap=True)
    axc.text(0.06, 0.62, f"[개선점]  {d.get('improve','')}", fontsize=9, color=AMBER, va="top", wrap=True)
    axc.text(0.06, 0.48, "[내일 처방]", fontsize=10, color=INK, fontweight="bold", va="top")
    for i, r in enumerate(d.get("rx", [])):
        axc.text(0.07, 0.40 - i*0.11, f"{i+1}. {r}", fontsize=8.8, color=INK, va="top")

    fig.savefig(out, facecolor="white", bbox_inches="tight"); plt.close(fig)
    return out


# ─────────────────────────── STYLE 2: 타임라인 중심 ───────────────────────────
def _cum_panel(ax, title, pts, goal, color, unit, now, fmt, ceiling=False, wake=7, end=23):
    """pts=누적(시각,누적값). 각 이벤트 시각에 '증가분 막대'를 찍고, 누적선은 옅게 겹쳐 그린다."""
    ax.set_facecolor("white"); ax.set_xlim(wake-0.3, end+0.3)
    cur = pts[-1][1] if pts else 0
    ymax = max(goal, cur)*1.28 if max(goal, cur) > 0 else 1
    ax.set_ylim(0, ymax)
    ax.axhline(goal, color=RED, lw=1.4, ls=(0,(5,3)), zorder=3)
    ax.text(end+0.2, goal, f"{'상한' if ceiling else '목표'} {fmt(goal)}{unit}", color=RED,
            ha="right", va="bottom", fontsize=8, fontweight="bold")
    if pts:
        # 옅은 누적선 + 채움 (배경 맥락)
        xs=[wake]+[p[0] for p in pts]+[now]; ys=[0]+[p[1] for p in pts]+[pts[-1][1]]
        ax.step(xs, ys, where="post", color=color, lw=1.4, alpha=0.40, zorder=2)
        ax.fill_between(xs, 0, ys, step="post", color=color, alpha=0.07, zorder=1)
        # 이벤트 시각별 증가분 막대 (해당 시각에 그 만큼)
        prev = 0
        for (h, v) in pts:
            inc = v - prev; prev = v
            if inc <= 0:
                continue
            ax.bar(h, inc, width=0.5, color=color, edgecolor="white", lw=0.7, zorder=4)
            ax.text(h, inc + ymax*0.012, f"+{fmt(inc)}", color=color, ha="center",
                    va="bottom", fontsize=7.3, fontweight="bold")
        # 누적 현재값 라벨
        ax.text(now+0.15, cur, f"누적 {fmt(cur)}{unit}", color=color, ha="left",
                va="center", fontsize=9.5, fontweight="bold")
    else:
        ax.text((wake+end)/2, ymax*0.4, "기록 없음", color="#b9c2cc", ha="center", fontsize=10)
    pct = cur/goal*100 if goal else 0
    ax.set_title(f"{title}  {fmt(cur)}{unit}/{fmt(goal)}{unit} ({pct:.0f}%)", fontsize=11,
                 fontweight="bold", color=INK, loc="left", pad=4)
    ax.grid(axis="y", color=GRID, lw=1, zorder=0)
    for s in ["top","right"]: ax.spines[s].set_visible(False)
    for s in ["left","bottom"]: ax.spines[s].set_color("#cfd8e0")
    ax.tick_params(labelsize=8, colors=SUB)


def render_timeline(d, out):
    fig = plt.figure(figsize=(7.4, 7.6), dpi=170)
    fig.patch.set_facecolor("white")
    nmsg, ncol = net_label(d["net_energy"])
    wnow = f"현재 {d['weight_now']}kg" if d.get("weight_now") else "오늘 측정 전"
    header(fig, d, f"체중 시작 {d['weight_base']}kg → 목표 {d['weight_goal']}kg ({wnow})")
    if d.get("status_line"):  # 진행 중인 날: 순에너지 대신 상태 한 줄
        fig.text(0.035, 0.905, d["status_line"], fontsize=10, color=SUB,
                 fontweight="bold", ha="left", va="top")
    else:
        fig.text(0.035, 0.905, nmsg, fontsize=10, color=ncol, fontweight="bold",
                 ha="left", va="top")
    now = d["now_h"]
    wk, en = int(d.get("wake", 7)), int(d.get("end", 23))
    a1 = fig.add_axes([0.10, 0.62, 0.82, 0.22])
    a2 = fig.add_axes([0.10, 0.36, 0.82, 0.22])
    a3 = fig.add_axes([0.10, 0.13, 0.82, 0.18])
    _cum_panel(a1, "칼로리 섭취", d["kcal_events"], d["kcal_goal"], ORANGE, "", now, lambda v:f"{v:,.0f}", True, wake=wk, end=en)
    _cum_panel(a2, "물 섭취", d["water_events"], d["water_goal"], BLUE, "ml", now, lambda v:f"{v:,.0f}", wake=wk, end=en)
    _cum_panel(a3, "운동 소모", d.get("burn_events", []), d["burn_goal"], PURPLE, "", now, lambda v:f"{v:,.0f}", wake=wk, end=en)
    a1.tick_params(labelbottom=False); a2.tick_params(labelbottom=False)
    a3.set_xticks(list(range(wk,en+1,2))); a3.set_xticklabels([f"{t}시" for t in range(wk,en+1,2)])
    axc = fig.add_axes([0.035, 0.0, 0.93, 0.10]); axc.axis("off"); axc.set_xlim(0,1); axc.set_ylim(0,1)
    flags = []
    if d.get("alcohol_g"): flags.append((f"알코올 {d.get('alcohol_g',0)}g", AMBER))
    if d.get("caffeine_mg"): flags.append((f"카페인 {d.get('caffeine_mg',0)}mg", ORANGE))
    if d.get("sodium"): flags.append((f"나트륨 {d.get('sodium','-')}", RED))
    if d.get("flag_protein"): flags.append(("단백질부족", BLUE))
    if flags:
        chips(axc, flags, 0.58)
    note = d.get("note_line") or (f"내일: {(d.get('rx') or [''])[0]}" if d.get("rx") else "")
    if note:
        axc.text(0.06, 0.30, note, fontsize=8.6, color=INK, va="top")
    fig.savefig(out, facecolor="white", bbox_inches="tight"); plt.close(fig)
    return out


# ─────────────────────────── STYLE 3: KPI 그리드 스코어카드 ───────────────────────────
def _tile(ax, x, y, w, h, title, big, sub, color, pct=None):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.02",
                 fc="white", ec="#e3e8ee", lw=1.4, zorder=1))
    ax.add_patch(Rectangle((x, y), 0.012, h, fc=color, ec="none", zorder=2))
    ax.text(x+0.03, y+h-0.03, title, fontsize=9.5, color=SUB, va="top", fontweight="bold")
    ax.text(x+0.03, y+h*0.42, big, fontsize=17, color=color, va="center", fontweight="bold")
    ax.text(x+0.03, y+0.035, sub, fontsize=8.2, color=SUB, va="bottom")
    if pct is not None:
        ax.add_patch(Rectangle((x+0.03, y+0.02), (w-0.06), 0.012, fc="#eef2f6", ec="none", zorder=2))
        ax.add_patch(Rectangle((x+0.03, y+0.02), (w-0.06)*min(pct,1.0), 0.012, fc=color, ec="none", zorder=3))


def render_grid(d, out):
    fig = plt.figure(figsize=(7.6, 6.2), dpi=170)
    fig.patch.set_facecolor("white")
    nmsg, ncol = net_label(d["net_energy"])
    header(fig, d, f"목표 {d['weight_goal']}kg · 시작 {d['weight_base']}kg (오늘 측정 전)")
    ax = fig.add_axes([0.035, 0.06, 0.93, 0.82]); ax.axis("off")
    ax.set_xlim(0,1); ax.set_ylim(0,1)
    W, H, gx, gy = 0.30, 0.26, 0.015, 0.03
    x0, y0 = 0.02, 0.70
    cells = [
        ("체중", "측정 전", f"시작 {d['weight_base']}kg → {d['weight_goal']}kg", SUB, None),
        ("칼로리 섭취", f"{d['kcal']:,}", f"상한 {d['kcal_goal']:,} · {d['kcal']/d['kcal_goal']*100:.0f}%",
         status_color(d['kcal'], d['kcal_goal'], False, True), d['kcal']/d['kcal_goal']),
        ("단백질", f"{d['protein']}g", f"목표 {d['protein_goal']}g · {d['protein']/d['protein_goal']*100:.0f}%",
         BLUE, d['protein']/d['protein_goal']),
        ("물", f"{d['water']:,}ml", f"목표 {d['water_goal']:,} · {d['water']/d['water_goal']*100:.0f}%",
         status_color(d['water'], d['water_goal'], True), d['water']/d['water_goal']),
        ("운동 소모", f"{d['burn']}", f"목표 {d['burn_goal']}kcal · {d['burn']/d['burn_goal']*100:.0f}%",
         PURPLE if d['burn']>0 else "#c2b6e0", d['burn']/d['burn_goal']),
        ("순 에너지", f"+{d['net_energy']}", "TDEE 대비 (소폭 잉여)", ncol, None),
    ]
    for i, (t, big, sub, col, pct) in enumerate(cells):
        r, c = divmod(i, 3)
        x = x0 + c*(W+gx); y = y0 - r*(H+gy)
        _tile(ax, x, y, W, H, t, big, sub, col, pct)
    # 하단 코칭 밴드
    ax.add_patch(FancyBboxPatch((0.02, 0.0), 0.95, 0.13,
                 boxstyle="round,pad=0.006,rounding_size=0.02", fc="#f7f9fb", ec="#e3e8ee", lw=1))
    ax.text(0.04, 0.105, f"[잘한 점] {d.get('good','')}", fontsize=8.6, color=GREEN, va="top")
    ax.text(0.04, 0.07, f"[개선점] {d.get('improve','')}", fontsize=8.6, color=AMBER, va="top")
    ax.text(0.04, 0.032, f"[내일] ① {(d.get('rx') or [''])[0]}  ② {(d.get('rx') or ['',''])[1] if len(d.get('rx') or [])>1 else ''}", fontsize=8.4, color=INK, va="top")
    fig.savefig(out, facecolor="white", bbox_inches="tight"); plt.close(fig)
    return out


STYLES = {"card": render_card, "timeline": render_timeline, "grid": render_grid}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("--style", choices=list(STYLES), default="card")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    d = json.load(open(a.data, encoding="utf-8"))
    styles = list(STYLES) if a.all else [a.style]
    for s in styles:
        out = a.out or os.path.join(ASSETS, f"summary_{s}_{d['date']}.png")
        STYLES[s](d, out)
        print(out)


if __name__ == "__main__":
    main()
