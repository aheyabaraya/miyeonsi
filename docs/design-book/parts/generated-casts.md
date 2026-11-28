# 13명 생성 배역 · 말투 프로필 · 초상 파생 · 시드

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#generated-casts
실행 기록: [docs/portfolio/2026-11-28-generated-casts.md](../../portfolio/2026-11-28-generated-casts.md)

## 한눈에

Founder 결정(2026-11-28): 「16명 전부 처리」. 관계 미정 13명을 모델 제안과 검토로 채우고, 말투 프로필과 배우 배치와 시드 행을 같은 방식으로 만든다. 숫자(어미 비율, 문장부호, 길이, 애교)는 모델이 쓰지 않는다. ENFP 승인 템플릿에서 옮긴다(F43).

## 흐름

```mermaid
flowchart LR
  REL["관계 제안<br/>relations.json generated"] --> CAST["시드 배역 13<br/>cast · 배정 · 배우 · speaker"]
  VP["말투 프로필 제안<br/>유형 문서 + 말투 규칙"] --> PROF["프로필 13 · 말투 문서 13<br/>status draft, origin generated"]
  VP --> RV["읽기 검토 (Claude, 도구 없음)<br/>pass 4 · revise 9"]
  PH["초상 13 (외부 원본)<br/>cwebp 816×1088 WebP"] --> PD["게임 폴더 파생 파일 13<br/>권리 private_only"]
  PD --> CAST
  CAST --> EX["yeardb export → check"]
  EX -.-> CYC["사건 주기 한 바퀴 (대기: 달력 배치 결정)"]
```

## 바뀐 것

| 파일 | 바뀜 |
|---|---|
| `db/tools/agentq/voicegen.py` | 말투 프로필 제안·적용·읽기 검토. 검토는 전역 `--route`를 따른다 |
| `db/prompts/voice_profile_proposal.v1.md`, `voice_profile_review.v1.md` | 제안과 검토 프롬프트 |
| `db/tools/agentq/relgen.py` | `--seed`: 생성 배역의 시드 행 13세트, 초상 개정 13개 |
| `db/tools/yeardb/paths.py` | 배우 파일 13개를 내보내기 목록에 등록 |
| `db/voice/profiles/type.<MBTI>.voice.json`, `docs/design/voice/types/<MBTI>.voice.md` | 13개씩 생성(draft) |
| `docs/design/actor-portraits/derivation.json` | 초상 원본·파생 sha256, 변환, 권리 근거 |
| `renpy/phase3-year-runtime/game/images/portraits/M##-portrait.webp` | 초상 파생 13개(1.3 MB) |
| `db/seed/*.jsonl`(cast, 배정, 초상 자산·개정, speaker, 배우 배치, 초기 호감) | 13명 행 |

## 알아야 할 것

- **말투 검토 9개는 아직 반영하지 않았다.** 검토가 든 문장 고침(깨진 「왜나」, 조사, 한 버릇이 자기 것이 아님)은 다음 편집에서 한다.
- **초상의 흰 배경은 그대로다.** 게임 배경 위에서 흰 상자처럼 보일 수 있다. 키 처리는 흰 옷까지 지울 수 있어서 하지 않았다. 확인이 필요하다.
- **권리는 초안용이다.** `private_only`. 릴리스나 사이트 공개에는 쓸 수 없다.
- **사건 주기는 아직이다.** 관문은 설계 사건만 받는다. 새 배역을 달력에 올릴지 Founder가 정한다.
- **초기 호감은 개발용 0이다.** 승인된 MBTI 궁합 값은 시드에 없다.
- **관계 분포는 동기 10명 쏠림이다.** Founder가 확인한다.
