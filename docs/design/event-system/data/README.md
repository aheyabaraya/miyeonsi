# 사건 시스템 설계 대장 (CSV)

Status: supporting (설계 단계 대장, 2026-11-25)
Domain: design · Type: reference · Audience: internal

Founder 요청으로 설계 값과 계산 결과를 CSV로 관리한다. 엑셀·구글 시트·Numbers에서 바로 열린다(UTF-8 BOM, 쉼표 구분, 여러 값은 `;`로 이음).

## 파일

| 파일 | 내용 | 정본 여부 |
|---|---|---|
| `decisions.csv` | 결정 목록(F16·F17, EV1~EV37): 주제, 내용, 상태, 날짜, 문서 위치 | 결정의 정본은 마스터 플랜·`docs/DECISIONS.md`(커맨더). 이 표는 사건 시스템 쪽 대장 |
| `stages.csv` | 호감 단계 0·20·40·60·80: 점수 구간, F134 관계 이름(`relation_ko`), 표정(기획서 14쪽), 대사 허용 거리감 | 설계 대장. 시드 `expression_stage`와 voice 프로필로 옮겨짐. `relation_ko` 열은 시드 `stage_meaning.relation_ko`가 정본이고 `python3 -m db.tools.voice relations --stages-csv`가 다시 만든다(`relations --check`가 대조). `source` 열은 표정·거리감의 출처다 |
| `emotions.csv` | 감정 7개: 꼬리표가 붙는 반응, 허용 점수, 점수 이동, 유지 범위, 풀어 주는 선택 | 정본은 mbti-criteria 04 문서. 이 표는 요약 |
| `checkpoints.csv` | 월별 등장 하한, 탈락 문턱, 유력 문턱, 10월 경계 | 설계 대장(EV29·EV32). 시드 `relationship_checkpoint`로 옮겨짐 |
| `events_prototype.csv` | 프로토타입 공통 사건 4개 × 비트: 날짜, 끼우는 곳, 장소, 자리, 선택 종류, 상황 태그, 흐름, 기억 읽기·쓰기, 핵심 비트 | 설계 대장. 시드 템플릿 표로 옮겨짐 |
| `stage_ranges_prototype.csv` | 장면(도입·비트) × 히로인이 될 수 있는 호감 범위·단계, 칸 수, 관계, 말투 수준 | **계산 결과**. 정본 아님. 계산기 `python3 -m db.tools.eventsys ranges`가 `build/eventsys/stage_ranges.jsonl`과 함께 만든다. `ranges --check`로 최신인지 본다 |
| `cell_counts.csv` | 대사 칸·에이전트 실행 수: F16판, 단계 맞춤(섞기·전부 나누기), 참고값 | 계산 결과(어림). 계산기 구현 뒤 그 출력으로 바꾼다 |
| `scenarios.csv` | 프로토타입 검증 시나리오 Q1~Q12: 플레이어 MBTI, 시작 호감, 선택 방침, 보여야 하는 것 | 시험 자료의 설계. 기대 숫자는 계산기 구현 때 채운다 |
| `speech_tiers_prototype.csv` | 사건 × 히로인이 닿을 수 있는 말투 수준(해요체·반말·애교), 관계는 가정 | 손 계산 기록(EV42 전). 장면별 말투 수준은 이제 `stage_ranges_prototype.csv`의 `speech_tiers` 칸(계산기 출력)이 대신한다 |
| `gaps.csv` | 백엔드 검토에서 찾은 문제 G1~G12: 제안, 담당, 상태 | 검토 대장([backend-review.md](../backend-review.md)) |

## 관리 규칙 (EV37, Founder 승인)

1. **설계 단계에서는 이 CSV가 대장이다.** 값을 바꾸면 같은 커밋에서 관련 md 문서를 고친다.
2. **값이 DB 시드(JSONL)에 들어가면 정본은 시드다.** 그 뒤 CSV는 시드에서 다시 만든다(db-schema가 내보내기 명령을 둔다). 두 곳을 손으로 따로 고치지 않는다.
3. 계산 결과 CSV(`stage_ranges_*`, `cell_counts`)는 손으로 고치지 않는다. 계산기 출력으로만 바꾼다.
4. 게임 런타임은 이 CSV를 읽지 않는다.
