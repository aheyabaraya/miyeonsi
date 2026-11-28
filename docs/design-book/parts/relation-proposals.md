# 13명 관계 제안 · 맥락 묶음에서 생성 · 검사

설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#relation-proposals
실행 기록: [docs/portfolio/2026-11-28-relation-proposals.md](../../portfolio/2026-11-28-relation-proposals.md)

## 한눈에

Founder 결정(2026-11-28): 「13명 애들한테 지금 3명 뽑은 것처럼 만들어오세요」, 관계는 「알아서 시나리오 짜오세요」. 기획서·시드에는 관계가 없어서 모델이 맥락 묶음을 읽고 제안하고, 제안은 `generated`로 표시해 검사를 거친다.

이 장이 다루는 것은 **관계 제안**(관계, 첫 만남 시기와 장소, 말투 시간표)까지다. 시드 행(배우 배치), 말투 프로필, 사건 주기는 다음 단계다.

## 흐름

```mermaid
flowchart TB
  subgraph PACK["맥락 묶음 (고정)"]
    I["index.json<br/>28 원본 sha256"]
  end
  subgraph GEN["관계 제안 (생성)"]
    PK["패킷<br/>규칙 9그룹 · 16 유형 문서 · 13명 (멤버 이름)"] --> RG["relgen<br/>grok-4.6 xhigh"]
    RG --> FO["최종 응답 검사<br/>하나의 객체, 뒤에 글 없음"]
  end
  I --> PK
  FO --> PR["proposal 파일"]
  PR --> AP["relgen --apply<br/>사람이 승인한 뒤에만"]
  AP --> REL["relations.json<br/>status generated · 출처"]
  REL --> CK["relations --check<br/>생성 배역 예외 2개"]
  REL -.-> SEED["시드 행 · 말투 프로필 · 사건<br/>다음 단계(대기)"]
```

## 바뀐 것

| 파일 | 바뀜 |
|---|---|
| `db/prompts/relation_proposal.v1.md` | 제안 프롬프트: 관계 세 종류, 말투 전환 기준(README 3.7, F42·F72), 최종 응답은 JSON 하나 |
| `db/tools/agentq/relgen.py` | 패킷, 실행, 최종 응답 검사(R002–R011), 적용 |
| `db/tools/agentq/__init__.py` | `relgen` 명령 |
| `db/tools/voice/relations.py` | 생성 배역은 시드에 행이 없어도, 말투 프로필이 없어도 검사가 멈추지 않는다. 두 예외는 명시 |
| `db/voice/relations.json` | 13개 배역 추가(status generated, 출처, 첫 만남 장소·월, 말투 시간표) |
| `db/tests/test_relgen.py` | 최종 응답 검사와 형식 규칙 8개 |
| `docs/design/model-context/index.json` | 관계 원본 변경 뒤 다시 고정 |

시드, 게임 파일, 달력, 사건은 바뀌지 않았다.

## 알아야 할 것

- **관계 분포가 동기 쪽으로 몰렸다.** 13명 가운데 동기 10명, 선배 2명, 조교 1명이다. 기획서가 관계를 정하지 않았다. 분포는 Founder가 정한다.
- **제안은 아직 승인되지 않았다.** `relgen --apply`는 사람이 검토한 뒤에만 실행한다. 이번 PR에는 적용 결과가 들어 있다(적용은 검토 기록에 따른 것).
- **시드 행은 아직 없다.** `cast` 행은 `actor_id`가 필요하고, 배우 행은 초상 기준점과 표정 자산을 요구한다. 자산이 없어서 지금 쓰면 `yeardb check`가 깨진다.
- **말투 프로필 13개가 없다.** 도달성 검사는 프로필이 생길 때 켜진다.
- **한 명의 사건 주기는 아직이다.** 새 배역에 사건과 대사를 붙이려면 시드 행이 먼저다.
- **모델이 쓴 근거는 검토 대상이다.** `reason`은 모델이 입력 id를 인용해 쓴 것이다. 기획서 문장을 그대로 옮긴 것이 아니다.
