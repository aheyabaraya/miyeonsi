# 한마디 실행 기록 (2026-11-30)

Status: 실행 기록(생성 틀 PR 8 · 생성 `heroine_aside.v1` · 맥락 `aside_context.v1` · 출력 판 6 · 검토 `manuscript_gate.v4` · 읽기 `editor_reading.v8`). 브랜치 `claude/gen-frame-pr8-aside`(기준 `claude/gen-frame-pr5-gates`). 설계도 장: [frame-aside](../design-book/parts/frame-aside.md). 설계도 아티팩트: https://claude.ai/artifact/SYnb3qv42MC3V7Bzkzubhf#frame-aside. 앞 기록: [같은 맥락의 관문](2026-11-30-gate-context.md).

## 먼저 알 것

- **한 히로인, 한 번.** 새얀(cast.01, ENFP, 동기)의 한마디 전부를 한 호출로 썼다. 새얀은 모든 단계에서 반말(F35)이라 판은 반말 하나다.
- **실행은 시험 사본에서.** `ab-pr8/agent.db`(PR 5 사본의 복사본)에 후보가 들어갔다. 실제 대기열은 열지 않았다: 카드 9장은 대기 그대로이고 한마디 실행은 0건이다. 한마디는 카드를 읽지 않는다.
- **같은 길.** 생성 뒤 말투 검사, 검토 v4(그녀의 한마디 1회), 읽기 v8(후보마다 6칸 + 그녀의 한마디 1회)을 PR 5와 같은 명령(`gate review` · `gate read`)으로 돌렸다.
- 길: grok-4.6 xhigh(`bin/loom-agent` 등록 프로필). 대체 경로 없음.
- **품질 판단은 Founder가 한다.**

## 실행

| 실행 | 명령 | 호출 | 칸 |
|---|---|---|---|
| 생성 | `aside --cast cast.01` | 1 | 53(감정 35 · 기억 3 · 단계 15) |
| 검토 v4 | `gate review --ids <53칸>` | 1(+ 답이 깨진 1) | 53 |
| 읽기 v8 후보마다 | `gate read --ids <6칸> --unit candidate --workers 6` | 6 | 6(감정 2 · 기억 2 · 단계 2) |
| 읽기 v8 한마디 1회 | `gate read --ids <53칸> --unit event` | 1 | 53 |

## 결과

### 생성 · 검토 · 읽기의 contextHash

| 생성 | 검토 v4 | 읽기 후보마다 | 읽기 한마디 1회 |
|---|---|---|---|
| `e4b20c23fc07` | `e4b20c23fc07` | `e4b20c23fc07` | `e4b20c23fc07` |

### 요약

| | 결과 |
|---|---|
| 한마디 칸 | 53 (감정 35 · 기억 3 · 단계 15) |
| 말투 검사 | fail 10, pass 42, warn 1 |
| 검토 v4 모델 판정 | fail 2, pass 51 · 점수 5·4·3·2·1 = 23·23·5·2·0 |
| 검토 자동 상태 | fail 12, needs_human 4, pass 37 |
| 읽기 후보마다(6칸) | pass 4, revise 2 |
| 읽기 한마디 1회(53칸) | pass 42, revise 11 |

### 한마디 전부

| slot | 붙는 때 | 줄 | form | 말투 | 검토 v4 | 읽기 한마디 1회 |
|---|---|---|---|---|---|---|
| `emotion.disappointment.s0` | 실망 · 처음 보는 사이 | 아... 그렇구나. | hesitation | fail | pass 4 | pass |
| `emotion.disappointment.s20` | 실망 · 얼굴과 이름을 아는 사이 | 음, 아쉽긴 하네... | hesitation | fail | pass 4 | pass |
| `emotion.disappointment.s40` | 실망 · 편한 친구 | 에이, 그건 좀 아쉬운데... | hesitation | fail | pass 4 | pass |
| `emotion.disappointment.s60` | 실망 · 호감 있는 친구 | 하, 기대했는데 말이야... | hesitation | fail | pass 5 | pass |
| `emotion.disappointment.s80` | 실망 · 썸 | 나 지금 좀 아쉽거든... | hesitation | fail | pass 4 | pass |
| `emotion.flutter.s0` | 설렘 · 처음 보는 사이 | 어, 나 지금 좀 설레는데? |  | warn | fail 2 · relation:misfit | revise · 어, 나 지금 좀 신나는데? |
| `emotion.flutter.s20` | 설렘 · 얼굴과 이름을 아는 사이 | 와, 갑자기 기분 좋은데? |  | pass | pass 5 | pass |
| `emotion.flutter.s40` | 설렘 · 편한 친구 | 아 진짜, 이거 너무 좋지? |  | pass | pass 5 | pass |
| `emotion.flutter.s60` | 설렘 · 호감 있는 친구 | 와, 나 지금 마음이 막 뛰어. |  | pass | pass 3 · natural:weak | pass |
| `emotion.flutter.s80` | 설렘 · 썸 | 하, 너랑 있으면 자꾸 웃어. |  | pass | pass 5 | pass |
| `emotion.hurt.s0` | 서운함 · 처음 보는 사이 | 아냐, 난 괜찮은데! |  | fail | pass 3 · relation:weak | revise · 아, 난 괜찮은데. |
| `emotion.hurt.s20` | 서운함 · 얼굴과 이름을 아는 사이 | 에이, 이 정도는 괜찮아. |  | pass | pass 4 | pass |
| `emotion.hurt.s40` | 서운함 · 편한 친구 | 아 뭐, 그냥 넘기면 되지! |  | fail | pass 4 | revise · 아 뭐, 그냥 넘기면 되지. |
| `emotion.hurt.s60` | 서운함 · 호감 있는 친구 | 하하, 난 진짜 괜찮은데? |  | pass | pass 5 | pass |
| `emotion.hurt.s80` | 서운함 · 썸 | 괜찮아, 그냥 웃고 넘길게. |  | pass | pass 5 | pass |
| `emotion.jealousy.s0` | 질투 · 처음 보는 사이 | 어, 다른 데 눈이 가나? | comparison | pass | pass 4 | revise · 어, 그쪽이 더 재밌나 봐. |
| `emotion.jealousy.s20` | 질투 · 얼굴과 이름을 아는 사이 | 오, 그쪽이 더 좋은가 봐. | comparison | pass | pass 5 | pass |
| `emotion.jealousy.s40` | 질투 · 편한 친구 | 야, 나만 놓고 가면 서운해. | comparison | pass | pass 4 | revise · 야, 나보다 그쪽이 더 좋아? |
| `emotion.jealousy.s60` | 질투 · 호감 있는 친구 | 흥, 나만 보면 안 돼? | comparison | pass | pass 5 | pass |
| `emotion.jealousy.s80` | 질투 · 썸 | 나보다 그쪽이 더 눈에 들어와. | comparison | pass | pass 4 | revise · 하, 나보다 그쪽이 더 끌려? |
| `emotion.moved.s0` | 감동 · 처음 보는 사이 | 어... 고마워, 진짜. |  | fail | pass 4 | pass |
| `emotion.moved.s20` | 감동 · 얼굴과 이름을 아는 사이 | 와, 나 지금 감동했어. |  | pass | pass 3 · tone:weak | pass |
| `emotion.moved.s40` | 감동 · 편한 친구 | 진짜 고마워, 마음이 찡해. |  | pass | pass 5 | pass |
| `emotion.moved.s60` | 감동 · 호감 있는 친구 | 하, 너 때문에 울 뻔했어. |  | pass | pass 5 | pass |
| `emotion.moved.s80` | 감동 · 썸 | 고마워, 너라서 더 큰 마음이야. |  | pass | fail 2 · natural:misfit | revise · 고마워, 너라서 더 울컥해. |
| `emotion.sulk.s0` | 삐짐 · 처음 보는 사이 | ……응. | silence | pass | pass 5 | pass |
| `emotion.sulk.s20` | 삐짐 · 얼굴과 이름을 아는 사이 | 그래. | silence | pass | pass 5 | pass |
| `emotion.sulk.s40` | 삐짐 · 편한 친구 | 됐어. | silence | pass | pass 5 | pass |
| `emotion.sulk.s60` | 삐짐 · 호감 있는 친구 | 하, 몰라. | silence | pass | pass 5 | pass |
| `emotion.sulk.s80` | 삐짐 · 썸 | 지금 말 섞기 싫어. | withdrawal | pass | pass 4 | revise · 지금 말하기 싫어. |
| `emotion.wariness.s0` | 경계 · 처음 보는 사이 | 아, 오늘 날씨 좋지? |  | pass | pass 5 | pass |
| `emotion.wariness.s20` | 경계 · 얼굴과 이름을 아는 사이 | 오, 그거 괜찮은 이야기네. |  | pass | pass 5 | pass |
| `emotion.wariness.s40` | 경계 · 편한 친구 | 아하, 그래서 어떻게 됐어? |  | pass | pass 5 | pass |
| `emotion.wariness.s60` | 경계 · 호감 있는 친구 | 응응, 너는 어때? |  | fail | pass 4 | revise · 아, 그래서 너는 어때? |
| `emotion.wariness.s80` | 경계 · 썸 | 그래, 난 그냥 그랬어. |  | pass | pass 4 | pass |
| `memory.mem.m03_walk` | 기억 mem.m03_walk (개강총회 날) | 같이 걷자던 그 길, 기억나. |  | pass | pass 4 | pass |
| `memory.mem.m05_concert` | 기억 mem.m05_concert (5월 축제) | 축제 때 옆에서 본 거, 생생해. |  | pass | pass 4 | pass |
| `memory.mem.m10_study` | 기억 mem.m10_study (10월 시험 전) | 시험 전에 노트 같이 봤지. |  | pass | pass 5 | pass |
| `stage.s0.r5` | 처음 보는 사이 · 결과 +5 | 와, 너 좀 괜찮은데? |  | pass | pass 4 | pass |
| `stage.s0.r0` | 처음 보는 사이 · 결과 0 | 아, 그래 그래. |  | pass | pass 4 | pass |
| `stage.s0.r-5` | 처음 보는 사이 · 결과 −5 | 어... 그건 좀 아닌 거 같아. | hesitation | fail | pass 4 | pass |
| `stage.s20.r5` | 얼굴과 이름을 아는 사이 · 결과 +5 | 오, 너랑 얘기하면 신나. |  | pass | pass 5 | pass |
| `stage.s20.r0` | 얼굴과 이름을 아는 사이 · 결과 0 | 응, 뭐 그렇지. |  | pass | pass 4 | pass |
| `stage.s20.r-5` | 얼굴과 이름을 아는 사이 · 결과 −5 | 하, 그냥 됐어. | withdrawal | pass | pass 5 | pass |
| `stage.s40.r5` | 편한 친구 · 결과 +5 | 아 진짜, 너 최고야! |  | pass | pass 4 | pass |
| `stage.s40.r0` | 편한 친구 · 결과 0 | 그래, 알겠어. |  | pass | pass 4 | pass |
| `stage.s40.r-5` | 편한 친구 · 결과 −5 | 야, 그건 아니지. | small_rebuttal | pass | pass 5 | pass |
| `stage.s60.r5` | 호감 있는 친구 · 결과 +5 | 와, 다음에 뭐 할까? | alternative | pass | pass 5 | pass |
| `stage.s60.r0` | 호감 있는 친구 · 결과 0 | 음, 그냥 그런가. |  | pass | pass 4 | pass |
| `stage.s60.r-5` | 호감 있는 친구 · 결과 −5 | 하, 오늘은 다른 거 하자. | changed_plan | pass | pass 5 | pass |
| `stage.s80.r5` | 썸 · 결과 +5 | 하, 너만 보면 마음이 커져. |  | pass | pass 3 · natural:weak | revise · 하, 너만 보면 더 좋아져. |
| `stage.s80.r0` | 썸 · 결과 0 | 응, 오늘은 이 정도네. |  | pass | pass 4 | pass |
| `stage.s80.r-5` | 썸 · 결과 −5 | 나 오늘은 좀 물러날게. | withdrawal | pass | pass 3 · natural:weak | revise · 나 오늘은 좀 혼자 있을게. |

### 읽기 A/B: 6칸

| slot | 줄 | 후보마다 | 한마디 1회 |
|---|---|---|---|
| `emotion.hurt.s40` | 아 뭐, 그냥 넘기면 되지! | revise · 아 뭐, 그냥 넘기면 되지. — 이 줄은 한 사건이 아니라, 서운함이 켜진 편한 친구 반응 뒤에 여러 장면에서 붙는다. 괜찮은 척하며 스스로 넘기려는 결이라 서운함 방향은 맞다. 반말도 편한 친구에 맞다. 「되지!」의 느낌표가 억지로 밝히려는 말을 진짜 신난 말로 바꿔 버린다. 마침표로 두면 앞 반응 뒤에 자연스럽게 붙는다. | revise · 아 뭐, 그냥 넘기면 되지. — 서운함이 켜진 편한 친구 반응 뒤에 여러 장면에서 붙는다. 괜찮은 척하며 스스로 넘기려는 결이라 서운함 방향은 맞다. 「되지!」의 느낌표가 억지로 밝히려는 말을 진짜 신난 말로 바꿔 버린다. 마침표로 두면 앞 반응 뒤에 자연스럽게 붙는다. |
| `emotion.flutter.s80` | 하, 너랑 있으면 자꾸 웃어. | pass — 사건 대본 밖에 붙는 설렘 한마디라 앞뒤 비트는 없고, 반응 뒤에 남는 한 줄로 읽힌다. 썸에서 반말로 바로 고백하듯 웃음을 인정해서, 켜진 설렘과 그 관계에 자연스럽게 맞는다. 여는 「하」는 참지 못한 숨소리로 이어지고, 「너랑 있으면 자꾸 웃어」도 어색한 동사나 번역투 없이 입으로 떨어진다. 새얀이 표정을 숨기지 못하는 말투와도 어긋나지 않아 그대로 둬도 된다. | pass — 썸에서 반응 뒤에 남는 설렘 한마디로 읽힌다. 「하」가 참지 못한 숨소리로 이어지고, 「너랑 있으면 자꾸 웃어」가 표정을 숨기지 못하는 말투와 맞는다. |
| `memory.mem.m03_walk` | 같이 걷자던 그 길, 기억나. | pass — 개강총회가 끝난 뒤 정문에서 길이 갈라지던 때, 플레이어가 같이 걷자고 했던 일을 나중에 반응에 붙여 꺼내는 줄로 읽힌다. 갈라지던 길 가운데 같이 가자고 했던 그 길을 남기는 말이라 그날 장면과 맞물린다. 반말로 그때를 확인하는 짧은 물음이고, 작은 일에 자리를 붙여 기억하는 새얀의 결에도 맞다. 여러 사건에 다시 나와도 감정 한쪽으로 기울지 않아 그대로 붙여도 된다. | pass — 개강총회가 끝난 뒤 정문에서 길이 갈라지던 때, 같이 걷자고 했던 일을 나중에 반응에 붙여 꺼내는 줄로 읽힌다. 반말로 그때를 확인하는 짧은 말이고, 작은 일에 자리를 붙여 기억하는 결에도 맞다. |
| `memory.mem.m10_study` | 시험 전에 노트 같이 봤지. | pass — 시험 날 아침, 플레이어가 노트를 같이 보자고 한 일을 나중에 꺼내 말하는 줄로 읽힌다. 반말로 그때를 같이 확인하니 동기 새얀의 말투와 맞는다. 그날 그녀가 펼친 요약 노트가 기억에 남아, 다른 장면의 반응 뒤에 붙어도 그 아침으로 이어진다. | pass — 시험 날 아침, 노트를 같이 보자고 한 일을 나중에 꺼내 말하는 줄로 읽힌다. 반말로 그때를 같이 확인하니 말투와 맞고, 다른 장면의 반응 뒤에 붙어도 그 아침으로 이어진다. |
| `stage.s20.r0` | 응, 뭐 그렇지. | pass — 대본 밖 단계 한마디라, 0점 반응 끝에 짧게 받아 주는 말로 이어진다. 「응, 뭐 그렇지」는 반말 수긍이고, 얼굴과 이름을 아는 사이의 담백한 거리에 맞는다. 신나거나 서운한 기색이 없어 점수 0과 어긋나지 않는다. 어색한 동사나 번역투도 없고, 여러 장면에 다시 붙여도 특정 사건으로 새지 않는다. | pass — 점수 0 반응 끝에 짧게 받아 주는 말로 이어진다. 「응, 뭐 그렇지」는 반말 수긍이고, 얼굴과 이름을 아는 사이의 담백한 거리에 맞는다. 신나거나 서운한 기색이 없어 점수 0과 어긋나지 않는다. |
| `stage.s80.r-5` | 나 오늘은 좀 물러날게. | revise · 나 오늘은 좀 혼자 있을게. — 이 한 줄은 대본 안 비트가 아니라, 썸인 상태에서 반응이 −5로 끝난 뒤에 붙는 마무리로 읽힌다. 앞선 반응의 서운함을 받아 오늘만큼은 자리를 비우겠다는 뜻이라, 물러남과 given −5의 방향은 맞다. 다만 「물러날게」는 반응 형태 이름을 그대로 옮긴 동사라, 썸인 상대에게 하는 말로 어색하다. 새얀은 사람을 쉽게 밀지 못하고 상처받으면 혼자 곱씹는 쪽이라, 같은 물러남을 「혼자 있을게」로 고치면 말투와 관계에 맞게 이어진다. | revise · 나 오늘은 좀 혼자 있을게. — 썸인 상태에서 반응이 마이너스로 끝난 뒤에 붙는 마무리로 읽힌다. 오늘만큼은 자리를 비우겠다는 뜻이라 물러남과 점수 방향은 맞다. 다만 「물러날게」는 반응 형태 이름을 그대로 옮긴 동사라, 썸인 상대에게 하는 말로 어색하다. 같은 물러남을 「혼자 있을게」로 고치면 말투와 관계에 맞게 이어진다. |

### 검토 메모 (표시가 있거나 점수 3 이하)

| slot | 줄 | 판정 · 점수 | 메모 |
|---|---|---|---|
| `emotion.flutter.s0` | 어, 나 지금 좀 설레는데? | fail 2 | 처음 보는 사이에 설렌다고 직접 말해 너무 가깝다. |
| `emotion.flutter.s60` | 와, 나 지금 마음이 막 뛰어. | pass 3 | 마음이 뛴다는 말은 어색하고 보통은 심장이 뛴다. |
| `emotion.hurt.s0` | 아냐, 난 괜찮은데! | pass 3 | 처음 보는 사이에 괜찮은 척이 너무 가깝다. |
| `emotion.moved.s20` | 와, 나 지금 감동했어. | pass 3 | 감동했다고 감정 이름을 말해 고마움의 결이 약하다. |
| `emotion.moved.s80` | 고마워, 너라서 더 큰 마음이야. | fail 2 | 더 큰 마음이야는 입에서 나올 말이 아니다. |
| `stage.s80.r5` | 하, 너만 보면 마음이 커져. | pass 3 | 마음이 커져는 어색하고 잘 안 쓰는 말이다. |
| `stage.s80.r-5` | 나 오늘은 좀 물러날게. | pass 3 | 물러날게는 지문 같아서 입말이 어색하다. |

말투 검사 경고 · 실패 코드: CUTE_FORBIDDEN fail 1, LEN_TOO_MANY_SENTENCES fail 3, PUNCT_ASCII_ELLIPSIS fail 7, PUNCT_EXCL_OVER fail 2, STAGE_TOO_INTIMATE warn 1

### 호출 · 토큰 · 캐시 · 시간

| 실행 | 칸 | 입력 | 캐시 읽기 | 출력(추론) | 초 |
|---|---|---|---|---|---|
| 생성 heroine_aside.v1 | 53 | 11700 | 11520 | 19060(15493) | 193.431 |
| 검토 v4 (답이 깨져 버림) | 0 | 65 | 29952 | 23655(20745) | 612.067 |
| 검토 v4 | 53 | 29505 | 512 | 22672(20024) | 317.166 |
| 읽기 v8 후보마다 | 1 | 6705 | 55680 | 3135(2923) | 178.286 |
| 읽기 v8 후보마다 | 1 | 19550 | 0 | 3090(2847) | 52.466 |
| 읽기 v8 후보마다 | 1 | 342 | 104576 | 3774(3592) | 312.846 |
| 읽기 v8 후보마다 | 1 | 11221 | 103040 | 3131(2898) | 217.587 |
| 읽기 v8 후보마다 | 1 | 19033 | 512 | 5290(5013) | 92.007 |
| 읽기 v8 후보마다 | 1 | 7211 | 96512 | 789(548) | 371.595 |
| 읽기 v8 한마디 1회 | 53 | 257 | 90368 | 12037(7959) | 330.682 |

| 실행 | 호출 | 칸 | 입력 | 캐시 읽기 | 출력 | 그중 추론 | 호출 시간 합(초) |
|---|---|---|---|---|---|---|---|
| 생성 heroine_aside.v1 | 1 | 53 | 11,700 | 11,520 | 19,060 | 15,493 | 193 |
| 검토 v4 (답이 깨져 버림) | 1 | 0 | 65 | 29,952 | 23,655 | 20,745 | 612 |
| 검토 v4 | 1 | 53 | 29,505 | 512 | 22,672 | 20,024 | 317 |
| 읽기 v8 후보마다 | 6 | 6 | 64,062 | 360,320 | 19,209 | 17,821 | 1225 |
| 읽기 v8 한마디 1회 | 1 | 53 | 257 | 90,368 | 12,037 | 7,959 | 331 |

합계 10호출: 입력 105,589 · 출력 96,633 · 호출 시간 합 2,678초.

## 읽은 것

- **같은 길, 같은 해시.** 생성 · 검토 · 두 읽기가 모두 `contextHash` `e4b20c23fc07`을 읽었다(블록 1~5 + `heroine_aside.v1`). 한마디 후보는 줄 맥락 줄과 같은 명령(`gate review` · `gate read`)으로 지났고, 검토 · 읽기 프롬프트는 PR 5 글 그대로다.
- **말투 검사**: pass 42 · warn 1 · fail 10. 실패는 ASCII 말줄임 「...」(7칸, 집 규칙은 「…」), 두 문장(3칸), 느낌표 넘침(2칸), 애교 금지(1칸)이고 경고는 처음 보는 사이의 「설레는데?」(단계보다 가까움). 같은 검사기가 한마디 규칙(한 문장 · 문장 부호 · 단계 친밀)을 그대로 적용했다. 생성 쪽 문제로 본다.
- **검토 v4**: 모델 pass 51 · fail 2(「처음 보는 사이에 설렌다고 직접 말해 너무 가깝다」, 「더 큰 마음이야는 입에서 나올 말이 아니다」). 점수 3 이하는 감정 이름을 그대로 말한 줄(「나 지금 감동했어」), 어색한 말(「마음이 막 뛰어」 · 「마음이 커져」 · 「물러날게」)이다. 자동 상태 fail 12 = 말투 fail 10 + 모델 fail 2.
- **읽기 v8**: 후보마다 6칸 중 2칸, 한마디 1회 53칸 중 11칸을 고쳤고 고친 줄은 모두 말투 검사를 지났다. 6칸 비교에서 두 단위의 판정과 고친 말이 같다(「되지!」 → 「되지.」, 「물러날게」 → 「혼자 있을게」: 반응 형태 이름을 그대로 옮긴 동사라 어색하다는 같은 이유).
- **기억 한마디**는 사건 · 그때 상황 · 플레이어가 한 말을 데이터로 받아 그 일을 짚는다(「같이 걷자던 그 길, 기억나.」, 「시험 전에 노트 같이 봤지.」). 감정 · 단계 한마디는 특정 사건의 장소나 물건을 말하지 않았다.

## 실행 중 일

- **검토 첫 호출의 답이 깨졌다**(612초): 답 도중에 출력이 끊기고 같은 답이 처음부터 다시 나와, 「앞의 짧은 한 줄」이 아니라 깨진 객체 뒤에 온전한 객체가 붙은 모양이었다(F002). 파서를 느슨하게 하지 않고 **한 번 새로 불렀다**(317초, 통과). 깨진 호출의 사용량도 아래 표에 넣었다.

## 남은 것

- **Founder**: 한마디 줄의 결을 판단한다. 감정 · 단계 한마디가 반응 형태 이름을 동사로 옮긴 경우(「물러날게」)와 「...」 · 두 문장 같은 말투 실패가 생성에서 나왔다.
- **승격**: 승인된 한마디를 시드 `emotion_line` · `memory_line` · `stage_tail_line`에 쓰는 길(승격 슬롯 · 시드 · 내보내기 · 런타임)은 아직 없다. 감정 이동 한마디(`emotionShift`)도 범위 밖이다.
- 다른 히로인은 돌리지 않았다(한 히로인 한 번).

## 자료

- 실행 로그 · 시험 사본: `.work/miyeonsi-agent/ab-pr8/`(`agent.db`, `aside.json`, `aside.log`, `review-v4.log`(깨진 답), `review-v4-2.log`, `read-candidate.log`, `read-event.log`, `ids-all.txt`, `ids-six.txt`, `record/`).
- 호출 기록: `.work/agent-runs/<run_id>/`.
- 코드: [asidegen.py](../../db/tools/agentq/asidegen.py) · [heroine_aside.v1.md](../../db/prompts/heroine_aside.v1.md) · [gatectx.py](../../db/tools/agentq/gatectx.py) · 시험 [test_aside.py](../../db/tests/test_aside.py)
