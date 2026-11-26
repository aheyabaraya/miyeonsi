# 단계 범위

공통 사건의 장면마다, 그 순간 히로인의 호감이 어디부터 어디까지일 수 있는지와 그때 걸리는 얼굴 단계(0·20·40·60·80).

- 코드 이름: `python3 -m db.tools.eventsys ranges [--check|--json]`, 출력 `build/eventsys/stage_ranges.jsonl`(`eventsys.ranges.v1`), 사람용 `docs/design/event-system/data/stage_ranges_prototype.csv`
- 정본 위치: 규칙 [formulas.md](../../design/event-system/formulas.md) 5.2½, [stage-matching.md](../../design/event-system/stage-matching.md) 2절, 코드 `db/tools/eventsys/ranges.py`
- 결정: F18(등장 하한), F20·F22(말투 두 단계), F43(말투 검사는 이 범위를 읽는다), EV30·EV32
- 쓰지 않는 말: 달별 단계표, 어림 단계

## 설명
한 줄 = 히로인이 말하는 장면(사건 도입, 그 히로인이 설 수 있는 비트) × 히로인. 사건 시작의 위 끝은 그 히로인만 챙기는 최고 플레이(`opt`, 가장 높은 시작 호감), 아래 끝은 가장 낮은 플레이(`min`, 가장 낮은 시작 호감)를 그 달 등장 하한까지 올린 값이다. 사건 안에서는 비트마다 점수 규칙이 줄 수 있는 가장 작은·큰 점수를 더한다. 그래서 닿는 값은 빠짐없이 들어 있다(겉 범위).
말투 수준은 관계가 비어 있으면 해요체·반말 둘 다, 관계가 있으면 말투 검사기 규칙으로 정한다.
예: 5월 축제 b3 직전의 루아는 10~100, 단계 0·20·40·60·80. 선배 반말은 40 이상이라 이 장면에는 해요체·반말 판이 둘 다 필요하다.

## 관련
- [설계도 단계 범위 장](../../design-book/parts/stage-ranges.md)
- [단계 비트](stage-beat.md)
- [등장](presence.md)
- [말투 수준](../terms/speech-level.md)
- [예산 검사](budget-check.md)
