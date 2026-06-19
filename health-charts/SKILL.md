---
name: health-charts
description: 건강·다이어트 데이터를 모바일 가독 차트로 시각화하는 스킬. 하루 타임라인(칼로리·물·운동을 시각별 막대+누적선), 주간 요약(최근 7일 막대+목표선+평균선+체중추세), 수분 페이스, 영양 매크로, 통합 대시보드를 matplotlib로 생성한다. '차트 보여줘', '타임라인', '주간 차트', '물 그래프', '칼로리 차트', '대시보드' 등 건강 데이터 시각화 요청에 사용. health-coach 스킬과 함께 쓰면 분석→차트로 이어진다.
---

# Health Charts — 건강 데이터 시각화

`~/.claude/health/` 데이터를 모바일 가독 차트로 렌더한다. 한국어 라벨·한글 폰트 자동(Apple SD Gothic Neo / AppleGothic). **차트 내부 텍스트에는 이모지를 쓰지 않는다**(글리프 없음 → 깨짐).

## 환경

```bash
python3 -m venv ~/.claude/health/scripts/.venv
~/.claude/health/scripts/.venv/bin/pip install -r requirements.txt   # matplotlib
```
이하 `PY=~/.claude/health/scripts/.venv/bin/python`.

## 스크립트

| 스크립트 | 용도 |
|----------|------|
| `daily_summary.py` | **하루 종합 '한 장' 리포트.** `--style timeline|card|grid`. timeline=시각별 막대+누적선 3단(칼로리·물·운동), card=세로 인포그래픽, grid=KPI 스코어카드 |
| `weekly_summary.py` | **주간(최근 7일) 요약.** 체중 추세선 + 칼로리·물·운동 일자별 막대 + 목표선 + 7일 평균선 |
| `daily_timeline.py` | 시간대별 누적 3단(칼로리·물·운동) 단독 버전 |
| `daily_dashboard.py` | 칼로리·물·운동 3게이지 + 순(net) 에너지 한 장 |
| `water_chart.py` | 일일 수분 페이스(식사·수면 반영 권장 곡선 + 주간평균선) |
| `water_weekly.py` | 주간 수분 막대 + 7일 평균 |
| `nutrition_chart.py` | 칼로리 게이지 + 매크로(단백/탄수/지방) vs 목표 |

권장 기본 조합: **`daily_summary.py --style timeline` + `weekly_summary.py`** 두 장.

## 데이터 스키마 — `assets/summary_data_<YYYY-MM-DD>.json`

`daily_summary.py`·`weekly_summary.py`가 읽는 일자별 요약(누적 이벤트는 `[시각(소수 시), 누적값]` 쌍):

```json
{
  "date": "2026-06-19", "day_label": "6/19(금)",
  "weight_now": 71.33, "weight_base": 70.73, "weight_goal": 63.0,
  "kcal": 580, "kcal_goal": 1500, "tdee": 2120,
  "burn": 262, "burn_goal": 300,
  "protein": 59, "protein_goal": 135, "carb": 238, "carb_goal": 135, "fat": 75, "fat_goal": 47,
  "water": 1140, "water_goal": 2000,
  "water_events": [[6.17,120],[7.58,320]],
  "kcal_events":  [[12.42,560],[21.0,2310]],
  "burn_events":  [[12,108],[18,228],[23,262]],
  "wake": 6, "end": 23, "now_h": 21.5,
  "net_energy": -72,
  "alcohol_g": 51, "caffeine_mg": 300, "sodium": "1100mg",
  "status_line": "진행 중 · ...", "note_line": "...",
  "good": "...", "improve": "...", "rx": ["...","..."]
}
```

- 진행 중인 날: `status_line` 지정 시 순에너지 대신 상태 한 줄 표시. `good/improve/rx`는 결산 때만 필요(없어도 안전).
- 이벤트가 비면 해당 패널은 "기록 없음". `wake/end`로 시간축 시작/끝 조정(예: 6시 기상 → `"wake":6`).
- 목표 수치(`*_goal`)는 모두 데이터로 주입 — 스크립트에 개인 목표가 하드코딩되어 있지 않다.

## 사용 예

```bash
PY=~/.claude/health/scripts/.venv/bin/python
# 하루 타임라인 (기본 권장 포맷)
$PY scripts/daily_summary.py ~/.claude/health/assets/summary_data_2026-06-19.json --style timeline
# 주간 요약 (끝날짜 기준 최근 7일)
$PY scripts/weekly_summary.py 2026-06-19
# 3종 한 번에
$PY scripts/daily_summary.py <data.json> --all
```

출력은 `~/.claude/health/assets/`에 PNG로 저장된다.

## 디자인 원칙
- 모바일 가독: 단순 막대/게이지, 표·복잡한 범례 지양.
- 목표선=빨강 점선, 7일 평균=보라 점선. 칼로리는 '상한', 물·운동은 '목표'.
- 칼로리 막대 색: 상한 이하 초록 / 약간 초과 주황 / 크게 초과 빨강.
- 차트 텍스트 이모지 금지(채팅 메시지에는 OK).
