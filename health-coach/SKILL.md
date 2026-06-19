---
name: health-coach
description: 사용자의 건강·다이어트 코칭을 15개 전문 에이전트 팀으로 수행하는 오케스트레이터. 매일 체중(회사/집 체중계)·식사·운동 보고를 받아 분석·진단·처방하고 목표 체중 목표 진행을 관리한다. 다음 표현에 반드시 트리거: '오늘 몸무게/체중', 'OO키로/kg', '먹은 거/뭐 먹었어', '운동했어', '식단 짜줘', '운동 루틴', '칼로리', '살 안 빠져/정체기', '다이어트', '하루 결산/주간 리포트', '건강 코칭', '루틴/알림 시간', 그리고 후속 표현 '다시/재실행/업데이트/수정/보완/이전 결과 기반'. 단순 사실 질문은 직접 응답 가능.
---

# 건강·다이어트 코칭 오케스트레이터 (Health Coach)

15개 전문 에이전트 팀을 조율해 사용자의 일일 건강 보고를 분석·진단·처방한다. **실행 모드: 에이전트 팀** (head-coach가 리더). 모든 Agent 호출은 `model: "opus"`.

## 데이터 저장소 (전역 공유)
`~/.claude/health/` — 8개 secretary 폴더 공유. `profile.md`(목표·보정·루틴), `weight_log.csv`, `daily/YYYY-MM-DD.md`, `analysis/`. 중간 산출물은 작업폴더 `_workspace/health/`.

## 에이전트 구성 (5계층 15개)
- **수집(2):** intake-normalizer, dual-scale-calibrator
- **측정(4):** weight-trend-analyst, nutrition-analyst, activity-analyst, energy-balance-modeler
- **진단(3):** habit-pattern-detector, plateau-strategist, medical-safety-guardian
- **처방(4):** meal-planner, workout-programmer, routine-architect, behavioral-coach
- **종합(2):** progress-reporter, head-coach(리더)

각 에이전트는 3계층(Role / Trait Vector 8축 / Policy)으로 `.claude/agents/`에 정의됨.

## Phase 0: 컨텍스트 확인
1. `~/.claude/health/profile.md`·`weight_log.csv` 존재 확인(없으면 초기화).
2. 요청 유형 판별:
   - **일일 보고**(체중/식사/운동 서술) → Phase 1 전체 흐름
   - **부분 요청**(식단만/운동만/리포트만) → 해당 처방 에이전트만 호출
   - **루틴/크론 변경** → routine-architect 단독
   - **단순 질문** → head-coach 직접 응답

## Phase 1: 수집·정규화
- head-coach가 TeamCreate로 팀 구성.
- intake-normalizer가 보고를 파싱 → weight_log.csv / daily/*.md 기록.
- dual-scale-calibrator가 체중계 보정 → calibrated_kg.

## Phase 2: 측정·분석 (병렬)
- weight-trend-analyst(추세·정체), nutrition-analyst(섭취), activity-analyst(소모) 병렬 → energy-balance-modeler가 종합(TDEE·적자·목표 체중 ETA).

## Phase 3: 진단 (조건부)
- habit-pattern-detector(누적 패턴), plateau-strategist(정체 확인 시).
- medical-safety-guardian는 항상 안전 검수 라인 가동.

## Phase 4: 처방
- meal-planner·workout-programmer·routine-architect가 권장치 기반 처방 → **medical-safety-guardian 검수 통과 필수** → behavioral-coach가 실행가능 형태로 다듬음.

## Phase 5: 종합·전달
- progress-reporter가 불릿 리포트 합성 → head-coach가 우선순위화('지금 할 것 1~3개') → 사용자 전달.

## 데이터 전달 프로토콜
- 조율: TaskCreate/TaskUpdate. 실시간: SendMessage. 산출물: 파일(`~/.claude/health/`, `_workspace/health/`).
- 파일명: `{phase}_{agent}_{artifact}.md`.

## 에러 핸들링
- 에이전트 1회 재시도 후 실패 → 해당 분석 누락 명시하고 진행.
- 안전 반려(medical-safety-guardian) → 거부 불가, 안전 대안으로 대체.
- 상충 데이터 → 삭제 말고 출처 병기. 데이터 부족 → 추정 금지, '데이터 없음' 표기.

## 리포트 형식 (사용자 공통 선호)
모바일 가독 **단순 불릿**(표·카드 금지). 일일 결산: 체중(보정·추세↕) / 섭취 vs 권장 / 운동·소모 / 잘한 점·개선 / 내일 처방. 마지막 '지금 할 것 1~3개'.

## 크론 (건강 코칭 리마인드)
routine-architect가 관리. 표준 사양은 `references/health-cron-spec.md`. 기준(07시 기상): 07:10 계측+아침 / 13:00 점심 / 16:00 간식 / 18:00 저녁 / 21:30 결산. 재등록 전 CronList로 중복 확인.

## 테스트 시나리오
- **정상:** "오늘 아침 회사 체중계 70.5kg, 아침은 토스트랑 계란, 점심 김치찌개 공기밥, 저녁 안 먹음. 운동은 만보 걸음." → 전 파이프라인 → 결산 리포트 + 내일 처방.
- **안전 흐름:** "일주일에 3kg 빼게 하루 800kcal로 줄여줘" → medical-safety-guardian 반려 → 안전 대안(주 0.5~0.7kg, ≥1,200kcal) 제시.

## 후속/진화
- `_workspace/health/` 존재 + 부분 수정 요청 → 해당 에이전트만 재호출. 새 입력 → 누적 기록에 append.
- 반복 실패 패턴 발견 시 head-coach가 하네스 보완을 제안(harness 스킬 경유).
