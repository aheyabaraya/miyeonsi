# MBTI 성격 반응 연구

Status: supporting · Domain: research · Type: index
작성: 2026-11-24 ~ 25, mbti-trait-criteria 세션. 승인 전 설계 후보다. `docs/DECISIONS.md`에는 아직 반영하지 않았다.

> **극이란:** MBTI는 네 축(E/I, S/N, T/F, J/P)으로 이뤄지고, 각 축은 서로 반대인 두 글자를 가진다. 그 한쪽 글자 하나가 **극**이다(E, I, S, N, T, F, J, P 모두 8개). 선택지 하나가 호소하는 극 하나를 **극 태그**라 한다. 히로인 MBTI에 그 글자가 있으면 "맞음"(+5), 반대 글자가 있으면 "반대"(−5)다. 예: "여럿이 축제에 가자"는 E 극 태그. ENFP 히로인에게는 맞음, INFP 히로인에게는 반대.

기획서 14–15쪽 호감 시스템의 E/I 예시를 바꾸지 않고, 16유형 전체에 쓸 수 있는 "성격 반응 규칙"으로 넓히는 작업이다.

| 문서 | 내용 |
|---|---|
| [01-framework.md](01-framework.md) | 판단 틀 비교, Founder 선택, MBTI 과학적 한계, 극별 Big Five 의미, SJT 집필 양식 |
| [02-type-criteria.md](02-type-criteria.md) | 16유형 기준표 (극별 맞음/반대 신호, 데이트·대화, 교차 주의) |
| [03-reaction-rule-design.md](03-reaction-rule-design.md) | 규칙, 선택 세트 두 종류, 불변식, 처리기 연결 비교(A/B/C), 새얀 대조, 80점 예산 영향, DB 모양, 열린 결정 |
| [04-emotions-and-traps.md](04-emotions-and-traps.md) | 감정 7개(확장)와 함정(확장) 설계. Founder 결정 E1·T1·T2·T3 |
| [types/](types/) | 유형 문서 16개 (페르소나 정본 v1, F14) |
| [registry/](registry/situation-tags.md) | 상황 태그 21개·하는 일 63개 등록부(`situation_tags.json` 정본), 생성 표 `type_traps.json`(44행)·`type_reaction_tags.json`(352행) |
| [tools/](tools/README.md) | 생성·검사 도구 |

## 정한 것 (Founder, 2026-11-24)

- 판단 틀은 4축 규칙과 보조층으로 한다. 규칙은 극 태그만 쓴다. 극의 의미는 Big Five로 정의하고, 인지기능은 대사 결 메모로만 쓴다.
- 선택지당 극 태그는 1개다. 맞으면 +5, 반대면 −5, 유지 선택은 0이다.
- 나무위키 원문은 Claude가 수집하고 Grok이 분석했다. 원문은 저장소 밖에만 둔다.
- 기획서 수치(+5/0/−5, 선택지 3개, 20점 표정 단위)와 승인된 규칙(궁합표, 80 이상, approved-narrow-B)은 바꾸지 않는다.

## 정한 것 (Founder, 2026-11-25)

- 감정은 점수를 한 칸만 옮긴다. 함정은 그 히로인에게만 두 극 선택지의 결과를 맞바꾼다. 힌트는 나인기 조언과 수첩으로 준다. 함정 수는 적게 둔다. 자세한 내용은 [04](04-emotions-and-traps.md) 4절에 있다.

## 열린 결정

[03-reaction-rule-design.md 9절](03-reaction-rule-design.md)의 D1–D7이다. 처리기 연결 방법, 새얀 장면 전환 범위, 맞음/반대 흐름 차이, 히로인 MBTI 노출, 2지선다 활동 처리, 축 파라미터 이름, 기존 approach/disclosure와의 관계를 정해야 한다. 그 밖에 04의 E2–E4·T4–T5가 남아 있다.

## 출처와 라이선스

- 기획서: `docs/sources/derived/공동기획자_창작게임_기획서_두근두근새내기.extracted.txt` 14–17쪽
- 나무위키 문서 17개 (`https://namu.wiki/w/<이름>`): MBTI, ISTJ, ISFJ, INFJ, INTJ, ISTP, ISFP, INFP, INTP, ESTP, ESFP, ENFP, ENTP, ESTJ, ESFJ, ENFJ, ENTJ. 2026-11-24 수집, 모두 HTTP 200.
  - 라이선스는 **CC BY-NC-SA 2.0 KR**이며 상업적 이용을 금지한다. 원문 HTML·텍스트·Grok 분석 JSON은 git 밖 `/Users/yuminseog/loom_hq/.work/miyeonsi-mbti/`에만 있다(`fetch-log.tsv`에 URL·SHA-256 앞 16자리).
  - 이 폴더의 문서는 원문을 인용하지 않고 우리 말로 분석했다. 게임 대사·화면 문구에 나무위키 표현을 쓰지 않는다.
- 학술 출처: McCrae & Costa (1989), Pittenger (2005). 상세는 [01-framework.md](01-framework.md) 8절에 있다.
- 분석 실행: native Grok 4.6 high, 5회. 프롬프트는 `loom_hq/.work/miyeonsi-command-chat/mbti/10-*.md`에 있다. Claude가 결과를 검증했고 그 방법은 [02-type-criteria.md](02-type-criteria.md) 「출처와 검증」에 있다.
