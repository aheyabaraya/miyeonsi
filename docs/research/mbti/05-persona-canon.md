# 히로인 페르소나 정본 (후보)

Status: supporting · 후보 정본 (2026-11-25). 함정 목록(4절)과 감정 조정(5절)은 Founder 확인 전이다.
Domain: research · Type: reference

히로인 에이전트(마스터 플랜 F3, A안: 제작할 때만 실행)와 작가가 읽는 히로인별 상세 설정이다. 이 문서는 구조와 검증, 함정·감정 선정을 적는다. 히로인별 본문은 [personas/](personas/) 아래 JSON 16개다.

## 1. 층 구조

```
원본 멤버 설정 (IDOL 레지스트리)   ← 부딪히면 이쪽이 이긴다
  └ MBTI 유형 층 (02 기준표 + 나무위키 분석)
      └ 게임 각색 ([extension] 표시)
```

- **원본 멤버 설정:** `aheyabaraya/idol` `assets/member-registry.yaml`이다. 2026-11-25에 `main`을 커밋 `5e3dedb0`으로 고정해 읽었다. 파일 SHA-256은 `cf83008e…`이고, 각 JSON `meta.sources`에 적었다. 이전 게임 작업이 쓴 레지스트리 커밋과 같다. 쓰는 필드는 이름, MBTI, `personality_rhythm`, 취미, 특기, 매력 포인트, 아끼는 물건이다. 13명의 MBTI는 게임 배역표(`content.json`)와 모두 같다.
- **모르는 것은 만들지 않는다:** 나이, 생일, 전공, 가족, 지난 연애는 레지스트리에 없다. 페르소나도 비워 둔다.
- **무대 브랜드 카드**(`MEMBER-BRANDS.md`)는 무대 위 인상이다. 평소 말투나 사생활의 근거가 아니다. 분위기 참고로만 썼고 `[brand]`로 표시했다.
- 빈 배역 3자리(INTP, ESTJ, ESFJ)는 멤버가 없다. 그래서 유형 층만 있다(`type-INTP.json` 등).

## 2. JSON 한 개의 내용

| 필드 | 내용 |
|---|---|
| `memberAnchors` | 레지스트리 값과, 그 값이 캠퍼스 생활에서 어떻게 보이는지 |
| `memberConflicts` | 유형 설명과 멤버 설정이 부딪힌 곳, 그리고 멤버 설정을 따른 결과 |
| `personality` | 핵심, 가치, 에너지, 스트레스 아래의 모습 |
| `romance` | 다가가는 법, 애정 표현, 질투(계기·행동·회복), 갈등, 화해(통하는 것·안 통하는 것) |
| `dramaticScenes` | 고백을 받을 때와 할 때, 거절할 때와 거절당할 때, 위기, 스트레스 정점 |
| `emotions` | 감정 7개 각각의 계기, 겉으로 보이는 신호, 회복, 길이 |
| `crossAxisExamples` | 교차 주의 예시 5~6개. 새 캠퍼스 상황 씨앗, 힌트 아이디어, 함정 적합도 |
| `withOtherHeroines` | 다른 15자리와 얽힐 때의 역학(마찰·친화·혼합)과 극적 활용 |
| `openGaps` | 자료로 정해지지 않는 것 |

말투 근거는 페르소나에서 빼서 [voice-evidence.json](voice-evidence.json)에 모았다. 말투 규칙은 voice-rules 세션(F11)이 만든다. 이 파일은 그 세션이 쓸 원재료이고 규칙이 아니다.

## 3. 만든 방법과 검증

- 조사: native Grok 4.6 xhigh로 4회 실행했다(NF·NT·SJ·SP 그룹). 입력은 레지스트리, 브랜드 카드, 나무위키 17개 문서, 이전에 검증한 유형 분석, 02·03 문서, 기획서다. 입력은 읽기 전용 폴더에 두었다. 프롬프트는 `loom_hq/.work/miyeonsi-command-chat/mbti/20-*.md`에 있다.
- Claude 검증(2026-11-25):
  - 16개 파일 모두 JSON 형식이 맞았다.
  - 나무위키 근거 줄 2,574개가 모두 파일 범위 안에 있었다.
  - `memberAnchors` 값이 모두 레지스트리에 실제로 있었다.
  - 한국어 원문 인용이 없었다(연속 한국어 최대 1어절).
  - 16개 파일 모두 다른 15자리를 다 다뤘다.
  - 함정 적합도 "good" 항목은 근거 줄을 원문과 대조했다. 근거가 약하거나 다른 유형 문서를 가리킨 3개를 뺐다: M08 J/P, M10 S/N, M05 S/N의 ESTP 대비.
- 남은 한계:
  - 감정·극적 장면 항목은 근거 줄 범위만 자동 검사했고, 의미는 표본만 확인했다.
  - socionics(관계 이론) 근거는 원문 스스로 "검증되지 않았다"고 적는다. 그래서 관계 역학의 참고로만 쓴다. 점수 규칙에는 쓰지 않는다.
  - 출력 문장은 Grok이 쓴 영어 의역이다. 게임 대사로 쓰지 않는다.

## 4. 함정 목록 (후보, T5)

결정된 방식([04](04-emotions-and-traps.md) 2절): 함정이 걸린 비트에서는 그 히로인에게만 두 극 선택지의 결과가 맞바뀐다. 그래서 **글자 예측과 실제 반응이 정반대인 장면만** 함정이 될 수 있다. Grok이 "good"으로 표시한 후보 가운데 상당수는 글자 예측을 더 강하게 만드는 경우였다. 예를 들어 카린(ESTP)은 혼자 쉬는 것을 특히 싫어하는데, 이건 E 글자와 같은 방향이다. 이런 것은 대사 결로만 쓰고 함정에서 뺐다.

| 히로인 | 축 | 상황 태그 | 글자로는 | 실제로는 | 근거 |
|---|---|---|---|---|---|
| M01 새얀 ENFP | E/I | `after_crowd_peak` 사람 많은 일정 직후 | E 선택 +5 | 조용히 쉬자는 I 선택 +5 | ENFP.txt:190,207,241 |
| M01 새얀 ENFP | J/P | `own_passion_project` 본인이 꼭 하고 싶은 일 | P 선택 +5 | 같이 계획을 짜자는 J 선택 +5 (3차 Te) | ENFP.txt:223 |
| M02 서린 INFJ | E/I | `after_setback` 나쁜 소식 직후 | 혼자 두는 I 선택 +5 | 곁에 있어 주는 E 선택 +5 | INFJ.txt:242-243,247 |
| M02 서린 INFJ | T/F | `unfair_treatment` 누군가 부당하게 밀릴 때 | 달래는 F 선택 +5 | 문제를 정확히 짚는 T 선택 +5 | INFJ.txt:210,222-223 |
| M04 루아 INFP | J/P | `value_threatened` 가치가 걸린 일 | 맞춰 주는 P 선택 +5 | 선을 지키는 J 선택 +5 | INFP.txt:202,214 |
| M04 루아 INFP | E/I | `long_alone` 혼자 지낸 날이 길어졌을 때 | 혼자 두는 I 선택 +5 | 찾아가는 E 선택 +5 | INFP.txt:232 |
| M12 세이라 ENFJ | J/P | `spontaneous_detour` 본인이 먼저 길을 바꿀 때 | 계획대로 가는 J 선택 +5 | 따라가는 P 선택 +5 | ENFJ.txt:253 |
| M12 세이라 ENFJ | T/F | `rejoin_disliked` 끊은 사람을 다시 끼워 달라고 할 때 | 화합을 권하는 F 선택 +5 | 선을 인정하는 T 선택 +5 | ENFJ.txt:239 |
| M07 레나 ENTJ | S/N | `hands_on_detail` 손으로 맞추는 세부 작업 | 큰 그림 N 선택 +5 | 실물 맞추기 S 선택 +5 (취미, 3차 Se) | ENTJ.txt:230; 레지스트리 취미 |
| M07 레나 ENTJ | E/I | `no_agenda_hangout` 목적 없는 어울림 | 남는 E 선택 +5 | 정리하고 빠지는 I 선택 +5 | ENTJ.txt:262,321,403 |
| M11 유즈 ENTP | E/I | `after_crowd_peak` | E 선택 +5 | 혼자 시간을 주는 I 선택 +5 | ENTP.txt:190,192 |
| M11 유즈 ENTP | T/F | `after_argument` 논쟁에서 이긴 직후 | 논리를 더 대는 T 선택 +5 | 기분을 묻는 F 선택 +5 (3차 Fe) | ENTP.txt:207,229 |
| M13 시온 INTJ | J/P | `rushed_choice` 바로 정하라고 재촉받을 때 | 지금 정하는 J 선택 +5 | 시간을 주는 P 선택 +5 | INTJ.txt:107,258-260 |
| M13 시온 INTJ | E/I | `competence_spotlight` 자기 작업을 앞에서 말할 자리 | 뒤로 빠지는 I 선택 +5 | 나서게 돕는 E 선택 +5 | INTJ.txt:180,282 |
| INTP (빈 자리) | J/P | `long_preamble` 이야기가 길어질 때 | 흘러가는 P 선택 +5 | 결론부터 말하는 J 선택 +5 | INTP.txt:254 |
| INTP (빈 자리) | E/I | `own_topic` 본인 관심 주제가 나왔을 때 | 조용한 I 선택 +5 | 판을 깔아 주는 E 선택 +5 | INTP.txt:176,210 |
| M03 여울 ISFJ | T/F | `comfort_needed` 위로가 필요할 때 | 말로 달래는 F 선택 +5 | 실제 해결을 내미는 T 선택 +5 | ISFJ.txt:208 |
| M03 여울 ISFJ | T/F | `friend_mocked` 아끼는 사람이 놀림받을 때 | 분위기를 살리는 F 선택 +5 | 단호하게 끊는 T 선택 +5 | ISFJ.txt:174 |
| M06 이린 ISTJ | E/I | `after_dating_start` 사귀기 시작한 뒤 | 간섭 없는 I 선택 +5 | 일정을 같이 맞추는 E 선택 +5 | ISTJ.txt:229,232 |
| M06 이린 ISTJ | T/F | `private_moment` 둘만 있는 조용한 순간 | 담백한 T 선택 +5 | 마음을 표현하는 F 선택 +5 (3차 Fi) | ISTJ.txt:175 |
| ESTJ (빈 자리) | E/I | `rest_day` 쉬는 날 | 모임에 가는 E 선택 +5 | 집에 있는 I 선택 +5 | ESTJ.txt:241-243 |
| ESTJ (빈 자리) | E/I | `teammate_slacking` 같이 할 사람이 게으를 때 | 함께 가는 E 선택 +5 | 혼자 끝내는 I 선택 +5 | ESTJ.txt:257,268 |
| ESFJ (빈 자리) | T/F | `planning_with_data` 계획을 세울 때 | 공감하는 F 선택 +5 | 근거를 내미는 T 선택 +5 | ESFJ.txt:288-290 |
| ESFJ (빈 자리) | J/P | `group_changes_mind` 무리가 마음을 바꿀 때 | 원안을 지키는 J 선택 +5 | 같이 바꾸는 P 선택 +5 | ESFJ.txt:213,233 |
| M05 화이 ISFP | J/P | `defining_relationship` 관계를 정할 때 | 가볍게 두는 P 선택 +5 | 분명히 하는 J 선택 +5 | ISFP.txt:168,237 |
| M05 화이 ISFP | S/N | `gentle_future` 다음 계획을 상상할 때 | 지금에 머무는 S 선택 +5 | 부드러운 "만약에" N 선택 +5 | ISFP.txt:208 |
| M08 나츠 ISTP | E/I | `practical_social_task` 사람을 상대해야 하는 실무 | 빠지는 I 선택 +5 | 맡는 E 선택 +5 | ISTP.txt:227-229 |
| M08 나츠 ISTP | S/N | `quiet_insight` 이미 상황을 다 읽었을 때 | 사실만 보는 S 선택 +5 | 통찰을 알아주는 N 선택 +5 | ISTP.txt:211 |
| M09 아리아 ESFP | E/I | `after_outing_quiet` 외출 뒤 둘만 남았을 때 | 더 노는 E 선택 +5 | 옆에 조용히 있는 I 선택 +5 | ESFP.txt:224 |
| M09 아리아 ESFP | J/P | `trusted_planning` 믿는 사람이 일정을 짜 줄 때 | 자유로운 P 선택 +5 | 짜 준 계획을 받는 J 선택 +5 | ESFP.txt:270 |
| M10 카린 ESTP | T/F | `friend_mistake` 친구가 한 번 실수했을 때 | 바로 끊는 T 선택 +5 | 기회를 한 번 더 주는 F 선택 +5 | ESTP.txt:180,196 |

- 카린(ESTP)은 글자와 반대로 가는 근거가 가장 적다. 그래서 함정이 1개뿐이다. "예측하기 쉬운 히로인"이라는 것 자체를 개성으로 쓸 수 있다.
- 상황 태그는 위 표에서 27개가 나왔다. `after_crowd_peak`처럼 여러 히로인이 같이 쓰는 태그가 있다. 한 비트에 그 태그가 붙으면 같이 있는 히로인마다 반응이 갈린다. 극적인 장면에 쓰기 좋다.
- 기존 새얀 데이터의 `entry.plan`과 `a07.parallel`은 새얀 함정 2개(J/P, E/I)의 실제 사례다.

## 5. 감정 조정 (후보, E4)

[04](04-emotions-and-traps.md) 1.4절의 기본값에서 히로인별로 바꿀 곳만 적는다. 근거는 각 JSON의 `emotions.*.typicalLength`다. 바꾸는 값도 정해진 지속 종류 안에서만 고른다.

| 감정 | 조정 | 히로인 |
|---|---|---|
| 삐짐 | 짧게(`beat`) | M09 아리아, M10 카린 |
| 삐짐 | 길게(달래도 그 사건이 끝날 때까지는 남음) | M03 여울, M06 이린 |
| 질투 | 길게(`nextMeeting`) | M03 여울, M06 이린, M13 시온 |
| 서운함 | 길게(`nextMeeting`) | M13 시온, INTP |
| 실망 | 길게(`nextMeeting`) | M04 루아 |
| 경계 | 호감 40까지 | M02 서린, M04 루아 |

## 6. 새얀과 얽힐 때 (ref-cast 참고)

새얀은 지금 플레이할 수 있는 유일한 히로인이다. 각 그룹 조사에서 새얀과 엮으면 극적인 상대로 나온 히로인이다. 누구를 등장시킬지는 ref-cast 세션과 Founder가 정한다.

| 상대 | 역학 | 한 줄 |
|---|---|---|
| M12 세이라 ENFJ | 마찰 (가장 강함) | 무리의 분위기를 맞추는 Fe와 자기 진심을 따르는 Fi가 부딪친다. 브랜드 카드도 "두 번째 새얀이 아니다"라고 선을 긋는다. 새얀에게 통하는 "혼자 두기"가 세이라에게는 감점이다 |
| M04 루아 INFP | 거울 | 같은 Fi-Ne 기능이고 E/I 차이만 작다. 속 날씨는 같고 크기만 다르다. 브랜드상 "문"과 "밤" |
| M13 시온 INTJ | 대비 | "여는 사람"과 "닫는 사람". 시온은 과한 배려를 모욕으로 느끼고, 새얀은 감정이 빠르다 |
| M06 이린 ISTJ | 혼합 | 같은 문서가 "보완"과 "가장 반대 가치"를 둘 다 말한다. 운명 같아 보이다가 1분 지각이나 비판 한마디에 깨진다 |
| M05 화이 ISFP | 마찰 | 둘 다 Fi다. 새 가능성을 들고 오는 새얀을, 화이는 가치 충돌로 듣는다 |
| M02 서린 INFJ | 친화 | 깊은 관계를 둘 다 원한다. 새얀이 연 이야기의 끝을 서린은 이미 보고 있다 |
| M11 유즈 ENTP | 혼합 | 같은 주기능 Ne다. 빠르게 같이 떠올리다가, 유즈의 Ti 논쟁을 새얀은 공격으로 듣는다 |

## 7. 데이터 모양 (db-schema 전달)

| 테이블 후보 | 열 | 비고 |
|---|---|---|
| `persona` | `persona_id`(M01… 또는 type-INTP), `game_cast_id`(nullable), `canonical_member_id`(nullable), `mbti`, `source_registry_commit`, `content_sha256`, `status` | 본문은 JSON 파일 그대로 두고 해시로 묶는다. 에이전트 입력 해시(F3)에 들어간다 |
| `persona_member_conflict` | `persona_id`, `type_cue`, `member_field`, `resolution` | 정합성 확인용 |
| `persona_relation` | `persona_id`, `other_persona_id`, `dynamic`(friction/affinity/mixed), `dramatic_use` | 15행 × 16 |
| `situation_tag` | `tag_id`, `label_ko` | 4절 27개 |
| `heroine_trap` | `trap_id`, `persona_id`, `axis`, `tag_id`, `evidence`, `hint_text_key`, `journal_text_key` | 4절. 히로인별 1~2행(상한 4) |
| `heroine_emotion_profile` | `persona_id`, `emotion_id`, `duration_override`, `wariness_until_stage` | 5절 |
| `voice_evidence` | `persona_id`, `cue`, `evidence`, `basis` | voice-rules 세션의 입력. 규칙 테이블이 아니다 |

## 8. 열린 것

- T5: 4절 함정 목록과 상황 태그 27개 확정 (Founder)
- E4: 5절 감정 조정 확정 (Founder)
- 빈 배역 3자리(INTP, ESTJ, ESFJ)에 멤버를 배정할지. 배정하면 멤버 층을 얹고 다시 검증한다
- 페르소나 정본으로 확정하려면 Founder 또는 작가가 히로인별 JSON을 한 번 읽어야 한다. 지금은 표본 검증만 했다
