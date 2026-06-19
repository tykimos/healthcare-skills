# healthcare-skills

건강·다이어트 코칭을 위한 **Claude Code 스킬 모음**. 두 개의 독립 스킬로 구성된다.

| 스킬 | 역할 | 핵심 |
|------|------|------|
| [`health-coach/`](./health-coach) | 코칭 오케스트레이터 | 15개 전문 에이전트 팀(head-coach 리더)이 체중·식사·운동 보고를 분석·진단·처방 |
| [`health-charts/`](./health-charts) | 시각화 | 하루 타임라인·주간 요약·수분·영양·대시보드 차트(matplotlib) 생성 |

두 스킬은 분리되어 있어 독립적으로 쓸 수 있다. 보통은 함께 사용한다 — `health-coach`가 분석을, `health-charts`가 모바일 가독 차트를 담당.

## 구성

```
healthcare-skills/
├── health-coach/
│   ├── SKILL.md                 # 오케스트레이터 스킬 정의
│   ├── references/
│   │   └── health-cron-spec.md  # 리마인드 크론 표준 사양
│   └── agents/                  # 15개 전문 에이전트(.md)
└── health-charts/
    ├── SKILL.md                 # 차트 스킬 정의
    ├── requirements.txt         # matplotlib
    └── scripts/                 # 차트 생성 파이썬 스크립트 7종
```

## 설치

```bash
# 1) 스킬을 Claude Code 스킬 디렉토리로 복사
cp -r health-coach ~/.claude/skills/
cp -r health-charts ~/.claude/skills/

# 2) 에이전트를 프로젝트(또는 ~/.claude)의 agents 디렉토리로
cp health-coach/agents/*.md ~/.claude/agents/

# 3) 차트용 파이썬 환경
python3 -m venv ~/.claude/health/scripts/.venv
~/.claude/health/scripts/.venv/bin/pip install -r health-charts/requirements.txt
cp health-charts/scripts/*.py ~/.claude/health/scripts/
```

## 데이터 위치

코칭/차트는 `~/.claude/health/`를 사용한다(개인 데이터, 레포에 **미포함**).

```
~/.claude/health/
├── profile.md            # 목표·체중계 보정·루틴
├── weight_log.csv        # date,scale,raw_kg,calibrated_kg,condition,note
├── daily/YYYY-MM-DD.md   # 일자별 원장
└── assets/               # 차트 PNG + summary_data_<date>.json
```

## 개인정보

- 이 레포에는 **스킬 코드만** 포함된다. 실제 체중·식단·프로필 등 개인 건강 데이터는 포함하지 않는다.
- 스킬 텍스트의 사용자 지칭은 일반화(`사용자`)되어 있다. 목표 체중 등 수치는 데이터(`weight_goal` 등)로 주입한다.

## 라이선스

MIT
