#!/usr/bin/env python3
"""
물 섭취 페이스 차트 생성기 (시간대 페이스형)
- 입력: ~/.claude/health/daily/<YYYY-MM-DD>.md 의 '## 수분' 섹션
        (라인 형식: "- HH:MM 물 NNNml" / "물" 외 음료도 NNNml 있으면 합산)
- 출력: ~/.claude/health/assets/water_<YYYY-MM-DD>.png
- 요소: 실제 누적 막대(시간대) + 시간 기준 권장 가이드 막대 + 목표선

사용:
  water_chart.py [YYYY-MM-DD] [--goal 2000] [--wake 7] [--last 21] [--now HH:MM]
기본 날짜=오늘, 목표=2000ml, 기상=7시, 마지막권장=21시.
"""
import sys, os, re, datetime, argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import FancyBboxPatch

HEALTH = os.path.expanduser("~/.claude/health")
DAILY = os.path.join(HEALTH, "daily")
ASSETS = os.path.join(HEALTH, "assets")

# 한글 폰트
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

# 식사·수면 반영 권장 누적 곡선 (routine-architect 설계, 2026-06-17)
# (시각(소수 시), 누적 권장 ml). 프론트로딩+식전 물 펄스+21시 야간 컷오프.
WATER_CURVE = [
    (7.0,   0),    # 기상 — 야간 탈수, 아직 0
    (7.5,  350),   # 기상 직후 1잔(프론트로딩) — 야간 수분손실 보충
    (8.0,  500),   # 아침(07:10) 식중·식후 — 완만(식중 과량 지양)
    (9.0,  650),   # 오전 대사활성 — 꾸준한 보급
    (10.5, 850),   # 오전 피크 — 갈증 전 선제
    (12.5, 1200),  # 점심(13:00) 식전 펄스 ~350ml — 포만 선점
    (13.5, 1300),  # 점심 식중·식후 — 완만
    (15.0, 1450),  # 오후 안정 보급
    (16.0, 1650),  # 간식·수분체크(16:00) 동기화 펄스
    (17.5, 1800),  # 이른 저녁(18:00) 식전 펄스 — 야간 총량 선확보
    (18.5, 1900),  # 저녁 식중·식후 — 완만
    (19.5, 2000),  # 저녁 마무리로 목표 조기 도달
    (21.0, 2000),  # 컷오프 — 이후 권장 증가 0(야뇨·수면 방해 방지)
]


def curve_at(h, goal):
    """권장 누적 곡선 선형보간. goal이 2000이 아니면 비례 스케일."""
    pts = WATER_CURVE
    scale = goal / 2000.0
    if h <= pts[0][0]:
        return pts[0][1] * scale
    if h >= pts[-1][0]:
        return pts[-1][1] * scale
    for (h0, v0), (h1, v1) in zip(pts, pts[1:]):
        if h0 <= h <= h1:
            return (v0 + (v1 - v0) * (h - h0) / (h1 - h0)) * scale
    return pts[-1][1] * scale


def parse_water(date_str):
    """오늘 md의 수분 섹션에서 (시각h(float), ml) 리스트 추출"""
    path = os.path.join(DAILY, f"{date_str}.md")
    events = []
    if not os.path.exists(path):
        return events
    in_water = False
    for line in open(path, encoding="utf-8"):
        s = line.strip()
        if s.startswith("## "):
            in_water = s.startswith("## 수분")
            continue
        if not in_water:
            continue
        m = WATER_LINE.search(s)
        if m:
            h, mi, ml = int(m.group(1)), int(m.group(2)), int(m.group(3))
            events.append((h + mi / 60.0, ml))
    return events


def day_total(date_str):
    """해당 날짜의 수분 총 ml (없으면 None)."""
    ev = parse_water(date_str)
    return sum(ml for _, ml in ev) if os.path.exists(
        os.path.join(DAILY, f"{date_str}.md")) else None


def weekly_avg(date_str, days=7):
    """오늘 제외, 직전 days일 중 기록된 날의 일일 총량 평균 (없으면 None)."""
    base = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
    vals = []
    for i in range(1, days + 1):
        t = day_total((base - datetime.timedelta(days=i)).strftime("%Y-%m-%d"))
        if t is not None:
            vals.append(t)
    return (sum(vals) / len(vals), len(vals)) if vals else (None, 0)


def make_chart(date_str, goal, wake, last, now_h):
    events = parse_water(date_str)
    os.makedirs(ASSETS, exist_ok=True)
    out = os.path.join(ASSETS, f"water_{date_str}.png")

    BLUE = "#2f74c0"
    LIGHT = "#bcd9f2"
    GUIDE = "#f2b84b"
    GOAL = "#e05a5a"
    GRID = "#e8eef4"
    TXT = "#2b2b2b"

    fig, ax = plt.subplots(figsize=(6.4, 4.2), dpi=170)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("white")

    x0, x1 = wake - 0.5, last + 1.5
    ax.set_xlim(x0, x1)
    ax.set_ylim(0, goal * 1.18)

    AVG = "#7a59c0"

    # 목표선
    ax.axhline(goal, color=GOAL, lw=1.8, ls=(0, (5, 3)), zorder=2)
    ax.text(x1 - 0.1, goal + goal * 0.02, f"목표 {goal/1000:.1f}L",
            color=GOAL, ha="right", va="bottom", fontsize=11, fontweight="bold")

    # 주간 일일 섭취 평균선 (직전 7일). 과거 데이터 없으면 오늘 누적으로 폴백.
    wavg, wn = weekly_avg(date_str, 7)
    if wavg is not None and wavg > 0:
        wlabel = f"주간 평균 {wavg:.0f}ml/일 (최근 {wn}일)"
    else:
        wavg = sum(ml for _, ml in events)
        wlabel = "주간 평균 (데이터 쌓이는 중 · 오늘만)"
    if wavg and wavg > 0:
        ax.axhline(wavg, color=AVG, lw=1.6, ls=(0, (4, 2)), zorder=2)
        ax.text(x0 + 0.1, wavg + goal * 0.012, wlabel,
                color=AVG, ha="left", va="bottom", fontsize=9.5, fontweight="bold")

    # 식사·수면 반영 권장(가이드) 누적 곡선
    cstart, cend = WATER_CURVE[0][0], WATER_CURVE[-1][0]
    guide_at = lambda h: curve_at(h, goal)

    # 가이드 페이스 라인(옅은 영역) — 곡선 전 구간 촘촘히 샘플
    gx = [cstart + i * (cend - cstart) / 120 for i in range(121)]
    gy = [guide_at(h) for h in gx]
    ax.plot(gx, gy, color=GUIDE, lw=1.6, ls=(0, (2, 2)), zorder=2, alpha=0.9)
    ax.fill_between(gx, 0, gy, color=GUIDE, alpha=0.07, zorder=1)

    # 실제 누적 막대(매 섭취 시각에 그 시점 누적 높이의 막대)
    cum = 0
    bar_w = 0.42
    last_cum = 0
    for h, ml in events:
        cum += ml
        ax.bar(h, cum, width=bar_w, color=BLUE, edgecolor="white",
               linewidth=0.8, zorder=4)
        ax.text(h, cum + goal * 0.015, f"+{ml}", color=BLUE, ha="center",
                va="bottom", fontsize=8)
        last_cum = cum

    # 현재 권장 가이드 막대(now 시각)
    rec = guide_at(now_h)
    ax.bar(now_h, rec, width=bar_w, color=GUIDE, edgecolor="white",
           linewidth=0.8, alpha=0.85, zorder=3, hatch="//")
    ax.text(now_h, rec + goal * 0.015, "권장", color="#c98a16", ha="center",
            va="bottom", fontsize=8, fontweight="bold")

    # 현재 누적 가로 점선
    if events:
        ax.axhline(last_cum, color=BLUE, lw=0.8, ls=":", alpha=0.5, zorder=1)

    # 축
    ax.set_xticks(list(range(int(wake), int(last) + 1, 2)))
    ax.set_xticklabels([f"{t}시" for t in range(int(wake), int(last) + 1, 2)],
                       fontsize=9, color=TXT)
    yt = [i for i in range(0, int(goal * 1.18) + 1, 500)]
    ax.set_yticks(yt)
    ax.set_yticklabels([f"{v//1000:.1f}L" if v % 1000 == 0 else f"{v}" for v in yt],
                       fontsize=9, color=TXT)
    ax.grid(axis="y", color=GRID, lw=1, zorder=0)
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color("#cfd8e0")

    # 제목 + 상태 메시지
    pct = last_cum / goal * 100
    diff = last_cum - rec
    if diff >= 0:
        status = f"권장보다 +{int(diff)}ml 앞서요"
        scol = "#2f9e5e"
    elif diff > -300:
        status = f"권장과 비슷한 페이스 ({int(diff)}ml)"
        scol = "#c98a16"
    else:
        status = f"권장보다 {int(-diff)}ml 부족 — 조금만 더!"
        scol = "#d06a2c"
    ax.set_title(f"오늘 수분  {last_cum}ml / {goal}ml  ({pct:.0f}%)",
                 fontsize=14, fontweight="bold", color=TXT, pad=26, loc="left")
    ax.text(0.0, 1.045, status, transform=ax.transAxes, fontsize=10.5,
            color=scol, fontweight="bold", ha="left", va="bottom")
    ax.text(1.0, 1.045, date_str, transform=ax.transAxes, fontsize=9,
            color="#8a97a3", ha="right", va="bottom")

    fig.tight_layout()
    fig.savefig(out, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(out)
    print(f"누적 {last_cum}ml / 목표 {goal}ml ({pct:.0f}%) · 권장(현재) {int(rec)}ml · {status}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("date", nargs="?", default=None)
    ap.add_argument("--goal", type=int, default=2000)
    ap.add_argument("--wake", type=float, default=7)
    ap.add_argument("--last", type=float, default=21)
    ap.add_argument("--now", default=None, help="HH:MM (기본=현재시각)")
    a = ap.parse_args()
    now = datetime.datetime.now()
    date_str = a.date or now.strftime("%Y-%m-%d")
    if a.now:
        hh, mm = a.now.split(":")
        now_h = int(hh) + int(mm) / 60.0
    else:
        now_h = now.hour + now.minute / 60.0
    make_chart(date_str, a.goal, a.wake, a.last, now_h)


if __name__ == "__main__":
    main()
