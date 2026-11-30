# 편집자 읽기 · 사이트 원고 검토 표시 · 모델 맥락 묶음

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#editor-reading
실행 기록: [docs/portfolio/2026-11-28-editor-reading-cycle.md](../../portfolio/2026-11-28-editor-reading-cycle.md)

## 한눈에

> **2026-11-29 상태:** 기본 읽기 프롬프트는 `editor_reading.v7`다(= v5 때의 읽기 `editor_reading.v1`의 글, 답을 설명하는 줄만 말투 판마다 고친 줄로 바꿈; v6은 영어 가이드 문장을 더한 판): 후보마다 모델 1회, `revise`이면 후보가 가진 모든 판의 전체 수정 줄을 쓴다(v1의 방식을 모든 판으로). span 수정 검사(v3)와 사건 한 번 읽기(v4)는 기본이 아니다. 사이트와 `gate export`는 v7 읽기만 쓴다. [line-graph](docs/design-book/parts/line-graph.md) 참고.

Founder 결정(2026-11-28):

1. **사람이 보기 전에 모델이 직접 읽는다.** 점수 규칙과 형식 검사만으로는 「이야기가 붙는다」, 「문구가 뒤에 남네」 같은 동사 선택의 어색함을 못 잡는다. 후보마다 사건 원고 전체를 주고, 자리에 넣어 읽힌 모양을 쓰게 한다.
2. **읽기 결과는 사이트에 보인다.** 읽기가 통과하지 않은 후보는 사이트에 가지 않는다. 사이트는 판정과 읽기 글과 제안 수정을 보이고, 결정은 사람이 한다.
3. **규칙 원본은 한 묶음으로 고정한다.** 생성기가 읽는 규칙은 해시로 고정하고, 원본이 바뀌면 멈춘다.

## 흐름

```mermaid
flowchart TB
  subgraph GEN["생성·검사 (기존)"]
    P["패킷 v3"] --> G["generate"] --> K["형식 · 말투 · 점수"]
  end
  subgraph READ["편집자 읽기 (새)"]
    M["맥락 묶음 색인<br/>28 원본 sha256<br/>v3만 · 기본 v7은 읽지 않음"] -.-> RD
    K --> RD["gate read<br/>사건 원고 전체 + 자리 + 페르소나 + 관계 + 규칙 방향"]
    RD --> V{"판정"}
    V -- pass --> OK["통과"]
    V -- revise --> RV["제안 줄 → 말투·규칙 검사<br/>기본 v7: 판마다 고친 줄 전체"]
    RV -- pass·warn --> OK
    RV -- fail --> NO["내보내지 않음"]
    V -- reject --> NO
  end
  OK --> EXP["gate export"] --> SITE["사이트 원고 검토 카드<br/>읽기 글 · 제안 수정 · 말투 검사"]
  SITE --> HUM["사람: 통과 · 거절 · 고쳐서 통과"]
```

```mermaid
sequenceDiagram
  participant G as gate read
  participant M as 맥락 묶음 (v3만)
  participant Q as 모델 (grok-4.6 xhigh)
  participant V as 말투·규칙 검사
  participant S as gate_reading
  G->>M: load(groups) — 드리프트면 중단 (v3만, 기본 v7은 규칙을 읽지 않음)
  G->>Q: 패킷 (사건 원고, 자리, 페르소나, 관계, ruleDelta·tag)
  Q-->>G: {reading, verdict, edits}  (기본 v7: 판마다 고친 줄 전체 · span·to 국소 수정은 v3만, local-edit-revisions 장)
  G->>G: validate_reading (E002–E008)
  alt revise
    G->>V: 제안 줄을 기본 판에 넣어 검사
    V-->>G: pass · warn · fail
  end
  G->>S: INSERT (lines_sha256 + 실행 ID + 입력·출력 해시)
```

## 이번에 바뀐 점 (국소 수정 · 2026-11-28) (2026-11-29 되돌림)

> 아래는 v3만의 길이다. 기본 읽기 `editor_reading.v7`은 규칙 글(`editing-rules`)을 읽지 않고, `revise`이면 판마다 고친 줄 전체를 돌려준다. span 답과 `localedit` 검사는 `--reading-prompt editor_reading.v3`일 때만 쓴다.

읽기의 수정은 이제(v3만) 줄 전체가 아니라 **판마다 `{span, to, draftVerb, editedVerb, sameAction}`**이고, 한 파서가 초안에 끼워 만든 뒤 국소 수정·행동 진술 검사(`localedit`)를 거친다. 넘치면 초안을 둔다(`revise_rejected_overedit`). 모델이 지키는 규칙은 모델 맥락 묶음의 한 글(`editing-rules`)에서 읽는다. 자세한 것은 [국소 수정 장](docs/design-book/parts/local-edit-revisions.md).

## 바뀐 것

| 파일 | 바뀜 |
|---|---|
| `db/tools/agentq/gate.py` | `cmd_read`, `reading_packet`, `validate_reading`, `reading_ok`, `gate_reading` 표 |
| `db/tools/agentq/__init__.py` | `gate read` 명령 |
| `db/prompts/editor_reading.v1.md` | 읽기 프롬프트 (판정 기준, JSON 한 개) |
| `db/tools/collab/site.py` | 검토 항목에 `reading` 투영 |
| `db/tools/collab/site_guard.py` | `reviewReading` 허용 종류(판정·읽기 글·제안·검사·검토자만) |
| `tools/collab-site/app.js` | 원고 검토 카드에 읽기 글과 「제안을 고치기 칸에 넣기」 |
| `db/tools/modelctx.py`, `docs/design/model-context/` | 규칙 원본 29개 sha256 색인과 drift 검사, 패킷 블록(`modelctx.block`) |
| `db/tests/test_gate_reading.py` | 읽기 파서·사이트 조건·표 제약 10개 |
| `db/tests/test_review_gate.py` | 내보내기 시험에 통과 읽기 기록 헬퍼 |

## 알아야 할 것

- **읽기 글은 공개된다.** 사이트에 모델 산문이 나간다. 페르소나 요약이나 규칙 값이 그대로 드러나지 않는지 사람이 봐야 한다. 가드 허용은 좁게 잡았다(`reviewReading`).
- **말투 검사 warn도 내보낸다.** 제안이 warn이면 사이트에 간다. 이 기준은 Founder 확인이 필요하다.
- **제안을 넣는 것은 결정이 아니다.** 「제안을 고치기 칸에 넣기」는 편집란만 채운다. 통과는 사람이 누른다.
- **13명 관계는 아직 없다.** 시드에 3명뿐이라 새 배역의 관계 검사와 사건 주기를 돌릴 수 없다.
- **Ren'Py 확인과 캐시 기록 시험은 아직 없다.**
- **모델 식별은 alias다.** `grok-4.6-build`로 보고된다.
