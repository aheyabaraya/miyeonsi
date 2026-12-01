# 같은 맥락의 관문 · 검토 v4 · 읽기 v8 (생성 틀 PR 5)

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#gate-context
설계서: [docs/design/generation-frame/README.md](docs/design/generation-frame/README.md) 5.3·5.4·10·17절(PR 순서 5)
결정: F135, F141, F151, F159 · 앞 장: [line-context](line-context.md)
실행 기록: [포트폴리오 2026-11-30](docs/portfolio/2026-11-30-gate-context.md)

## 한눈에

줄 맥락 v10(`heroine_reaction.v10`)이 쓴 줄을 **그 줄이 쓰인 맥락 그대로** 검토하고 읽는다. 관문은 생성이 읽은 블록 1~5(계약 · 성격 · 관계 · 사건 카드 · 선택지 카드)를 같은 코드(`linegen.build_blocks`)로 지금 다시 만들고, 그 해시가 후보에 적힌 생성 해시(`candidate.context_hash`)와 같을 때만 모델을 부른다. 대본(블록 6)은 지금 대기열에 있는 앞 히로인의 줄로 다시 그린다. 대본이 바뀌었으면 막지 않고 「대본 바뀜」으로 알린다. 다른 후보(v5 때의 길)는 검토 v3 · 읽기 v7 그대로다.

```mermaid
flowchart TB
  CAND[("v10 후보<br/>candidate.context_hash · script_hash<br/>(생성 때 linegen이 씀)")] --> G
  CARDS[("승인 카드 · 페르소나 · 말투 · 관계 표")] --> REB["블록 1~5 다시 만들기<br/>linegen.build_blocks (생성과 같은 코드)"]
  Q[("대기열의 앞 히로인 초안<br/>사람이 고친 줄 우선")] --> SCR["블록 6 대본 다시 그리기<br/>current_drafts → script_text"]
  REB --> CH(["contextHash = 블록 1~5 + 생성 프롬프트"])
  SCR --> SH(["scriptHash"])
  CH --> G{"생성 해시와 같은가"}
  G -- "다름" --> HOLD["GATE_HOLD · READ_HOLD<br/>CONTEXT_MISMATCH (부르지 않음)"]
  G -- "같음" --> REV["검토 manuscript_gate.v4<br/>히로인 × 사건 1회 · 출력 판 4"]
  G -- "같음" --> RD["읽기 editor_reading.v8<br/>후보마다 1회 · 출력 판 8"]
  SH -. "다르면 표시만" .-> MARK["대기열 항목 scriptHash ≠ currentScriptHash<br/>사이트 「대본 바뀜」(PR 7)"]
  REV --> ROWS[("gate_review · context_hash · script_hash")]
  RD --> ROWS2[("gate_reading · context_hash · script_hash · read_unit")]
```

## 검토 v4: 무엇이 바뀌었나

- **단위**: 히로인 × 사건 1회. 생성의 단위와 같아서 한 호출이 한 맥락만 본다(v3은 사건 1회, 여러 히로인).
- **패킷**: v3의 「대사 검토 사건 패킷」 대신 생성이 읽은 블록 1~6(그 프롬프트의 같은 머리 「1 계약 … 6 대본」)과 후보 목록. 후보마다 단위 종류(반응 · 본문 줄 · 도입 첫마디 · 결론 줄), 자리, 변형 키, 판마다 줄, 생성이 적은 반응 형태(`form`), 그 호출의 `relationRead`, 그 칸의 원고 줄(`replacesText`, 빈칸이면 null), 반응이면 선택지 글 · 관계 이름 · 규칙 점수 · 실제 준 점수(`given`) · 꼬리표, 말투 검사 결과.
- **축 둘 더함**(설계서 10절): `situation`(반응이 선택지 카드가 그녀에게 묻는 것에 답하는가, 본문 줄이 차례 요지를 말하는가), `relation`(그 칸의 관계 이름과 `relationRead`에 맞는가).
- **−5 `tone`**: 「서운함이 반응으로 드러난다」의 반응 목록을 v3의 넷(주저 · 물러남 · 작은 반박 · 바뀐 계획) 대신 **블록 1의 반응 형태 목록**(「……」 · 섞인 거절 · 대안 · 비교 + 그 넷)으로 읽는다. 생성과 같은 ID 목록이다. 덧붙인 지침 문장은 없다.
- **점수 계급은 `given`**(그 칸에서 실제로 준 점수)으로 본다. v3의 다른 글(축 정의, 점수 기준, 사람 확인 문턱 3)은 그대로다. 걸러내기만 하고 고르지 않는다.
- 자동 상태(`review_state`)는 후보의 생성 프롬프트로 현재 검토 프롬프트를 고른다(`gate.current_review_prompt`: v10 → v4, 그 밖 → v3). −5는 두 경로(F127) 규칙 그대로.

## 읽기 v8: 무엇이 바뀌었나

- **글**: `editor_reading.v7`(= v5 때의 읽기 v1의 한국어 글) 그대로. 바뀐 것은 맥락 설명(원고 전체 → 생성의 블록 1~6과 `relationRead`), 규칙 칸의 이름(`ruleDelta` → `given`), 「반응의 모양은 1 계약의 반응 형태 목록을 따른다」 한 줄(설계서 10절의 같은 목록), 답 모양(`readings[]`, 후보마다 한 칸).
- **단위 A/B**: 기본은 후보마다 1회(#66이 사건 한 번 읽기를 품질 때문에 되돌렸다). `gate read --unit event`는 **같은 프롬프트 · 같은 맥락**으로 히로인 × 사건 1회. 두 읽기가 함께 남도록 `gate_reading.read_unit`이 유일 색인에 들어가고, 사이트 · 내보내기가 보는 현재 읽기는 후보마다 읽기뿐이다.
- 수정 줄은 생성 때와 같은 말투 맥락(단계 칸은 그 단계 하나)으로 다시 검사한다(`gatectx.voice_check`). 사람이 고친 줄(`gate decide edit-pass`)도 같은 함수로 검사한다.

## 저장

| 열 | 뜻 |
|---|---|
| `candidate.context_hash` · `script_hash` | 그 줄이 쓰인 맥락 해시와 대본 해시. 생성 때 `linegen.insert_cells`가 쓰고, 열 이전의 대기열은 처음 열 때 저장된 실행 패킷으로 한 번 채운다 |
| `gate_review.context_hash` · `script_hash` | v4 검토가 읽은 맥락 · 대본 해시 |
| `gate_reading.context_hash` · `script_hash` · `read_unit` | v8 읽기가 읽은 맥락 · 대본 해시, 읽기 단위(candidate · event) |

대기열 항목(`gate list` · `gate export` · 사이트)은 v10 후보에 `unitKind` · `slot` · `variantKey` · `relationRead` · `form` · `contextHash` · `scriptHash` · `currentScriptHash`를 더한다. PR 7 사이트는 `scriptHash`와 `currentScriptHash`가 다르면 「대본 바뀜」을 보인다.

## 실제 실행

2026-11-30, grok-4.6 xhigh, PR 4와 같은 칸 · 같은 시험 승인 카드 사본(`ab-pr5/agent.db`, PR 4의 「사건 전체」 후보 103칸). 자세한 표는 [실행 기록](docs/portfolio/2026-11-30-gate-context.md).

| 실행 | 호출 | 칸 | 입력 · 캐시 읽기 · 출력 | 호출 시간 합 | 결과 |
|---|---|---|---|---|---|
| 검토 v4 (히로인 × 사건) | 4 | 103 | 139,629 · 2,560 · 92,270 | 1,401초 | 모델 pass 96 · fail 7 |
| 읽기 v8 후보마다 | 18 | 18 | 401,274 · 113,792 · 81,067 | 1,373초 | pass 15 · revise 3 |
| 읽기 v8 히로인 × 사건 | 4 | 103 | 149,069 · 12,800 · 76,195 | 1,452초 | pass 83 · revise 20 |

- **해시**: 네 히로인 모두 생성 · 검토 · 두 읽기의 `contextHash`가 같고, 대본 해시도 같다(사본의 앞 히로인 초안이 생성 때 그대로).
- **「……」 · 섞인 거절**: −5 칸의 「……」 2칸과 `mixed_refusal` 14칸은 모두 검토 통과(점수 4~5, 표시 없음). 걸린 「……」는 0점 칸 하나(나츠 b5b `given=0`, 「0점인데 침묵은 서운한 거절로 읽힌다」).
- **읽기 A/B(비교 칸 18)**: 판정이 같은 칸 15. 칸당 입력은 후보마다 약 22k, 히로인 × 사건 약 1.4k. 기본은 후보마다 그대로이고 Founder가 정한다.
- 실행 중 고침: 히로인 × 사건 읽기 답 하나가 JSON 앞에 한 문장을 붙여 F002 → 관문 답도 생성 답과 같은 파서(`cardgen.parse_reply`)로 읽게 하고 새 호출 없이 기록으로 다시 넣었다.

## 2026-12-01: 읽기는 묶어서 (F174)

Founder: 「후보마다 부르면 안되니까 모아서 처리해야지. 한 사건씩 묶어서 아니면 최소한 여러 비트들을 묶어서」, 「20000만개면 모델 2만번 부른다는거아니냐. 말이안되잖아.」 그래서 `editor_reading.v8`의 기본은 **히로인 × 사건 1회**다(위 A/B의 「히로인 × 사건」). `--unit candidate`는 다툼이 있는 한 줄을 다시 읽을 때만 쓰고, 현재 읽기는 그 줄의 가장 최근 읽기다. v5 길의 읽기 v7(후보마다)은 그대로다.

줄 맥락 길의 모델 호출 단위(후보마다인 것은 없음):

| 호출 | 단위 |
|---|---|
| 카드 단계(사건 카드 · 본문 계획 · 선택지 카드 · 카드 검토) | 사건마다 1회씩 |
| 줄 생성 `heroine_reaction.v10` | 히로인 × 사건 1회(A/B 깃발 `--unit beat` · `--stage split`은 비교용) |
| 검토 `manuscript_gate.v4` (두 번째 경로 포함) | 히로인 × 사건 1회 |
| 읽기 `editor_reading.v8` | 히로인 × 사건 1회(F174), 한 줄 다시 읽기만 후보마다 |
| 한마디 `heroine_aside.v1` | 히로인 1회 |

선택지 카드가 `option_card.v2`(F173)가 되면서 검토 · 읽기 패킷의 블록 5에도 그녀 몫의 점수와 감정이 들어간다(두 프롬프트의 블록 설명에 한 구절을 더함).

Grok 실행(새 사본, 선택지 카드 v2 · 읽기 히로인 × 사건): [2026-12-01 기록](docs/portfolio/2026-12-01-frame-v2-grok.md) — 카드 감정 51칸 모두 규칙과 같음, 줄 103칸, 검토 모델 fail 0, 읽기 4호출(고침 28).
