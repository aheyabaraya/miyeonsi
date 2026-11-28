# 13명 생성 배역 기록 (2026-11-28): 관계, 말투, 초상, 시드

Status: 실행 기록. 브랜치 `claude/gen-reading-review-relations`(PR #59). 앞선 기록: [2026-11-28-relation-proposals.md](2026-11-28-relation-proposals.md).

## 단계별 기록

| # | 단계 | 명령 | 결과 | 실행 · 출처 |
|---|---|---|---|---|
| 1 | 말투 프로필 제안 | `voicegen` | 13개, 두 번째 실행 통과 | run `77d42cac-dbf0-4310-ace9-ac83c4aef6b6` (grok-4.6 xhigh, 보고 `grok-4.6-build`, 603.9 s). 첫 실행 `8286c35e`는 객체 뒤 「]}」 두 글자로 탈락 |
| 2 | 말투 프로필 적용 | `voicegen --apply 77d42cac-…` | 프로필 13개(status draft, origin generated), 말투 문서 13개 | 로더 13개 통과 |
| 3 | 말투 읽기 검토 (Grok 경로) | `voicegen --review` | 세 번 실패: `incomplete`, `cancelled` | 원인: 헤드리스 실행이 도우미 스크립트 쓰기를 시도해 거부됨 |
| 4 | 말투 읽기 검토 (Claude 경로, 도구 없음) | `--route claude:claude-opus-5-5:xhigh voicegen --review` | pass 4 · revise 9 · reject 0 | run `c241f4cd-9101-4a36-99a1-25a74830f92a`, `reportedModelIDs` claude-opus-5-5, 146.1 s, 입력 해시 `d963693b…` |
| 5 | 초상 파생 | `cwebp -q 88 -resize 816 1088` | 13개, 합계 1.3 MB (원본 약 26 MB) | `docs/design/actor-portraits/derivation.json` (원본·파생 sha256, 변환, 권리 근거) |
| 6 | 시드 행 | `relgen --seed` | cast 13, 배정 13, 초상 자산 13(current_revision 2), speaker 13, 배우 배치 13, 초기 호감 39 | 시드 파일 |
| 7 | 내보내기 | `yeardb export` | `year.json`, `story.json`, `text.ko.json`, `actors.json`, 배우 파일 13 추가 | 내보내기 목록에 배우 파일 13개 등록 |
| 8 | 검사 | `yeardb check` · `relations --check` · Ren'Py lint | 모두 exit 0 | 내보내기 시험 OK |

## 말투 읽기 검토 결과 (Claude 경로)

- **pass (4)**: ENTJ, ESTP, INTJ, ISFP. 버릇 근거가 유형 문서 10절에 있고 말투 수준 설정이 맞다.
- **revise (9)**: 근거와 말투는 맞지만 문장을 고칠 곳이 있다. 예를 들어 ENTP와 INTP의 「왜나」는 깨진 표기라 「「왜?」」로 고친다. ESFP와 INFJ의 「멈」은 「멂」으로, ESFJ의 「안부과」는 「안부와」로 고친다. ISFJ의 7번 버릇은 상대에게 바라는 것이라 자기 버릇이 아니다. ENFJ는 「되돌려」를 「돌려」로 고친다.
- **reject (0)**.

이 검토는 기록만 했다. 9개 revise는 아직 프로필과 문서에 반영하지 않았다. 다음 편집에서 고친다.

## 초상과 권리

- 원본: `storage/highlight/identity/final/M##/M##-portrait.png` (1086×1448, 배경 흰색, 알파 없음). 읽기만 했다.
- 파생: 816×1088 WebP(`cwebp -q 88`), 배경 흰색 그대로(키 처리하지 않음). 게임 폴더에는 파생 파일만 복사했다.
- 권리: AGENTS.md 2026-10-10 예외(기존 창작 멤버 이미지를 이 게임 초안에 쓰는 것). 권리 상태는 `private_only`, 릴리스용이 아니다.
- 확인 필요: 흰 배경이 게임 배경 위에서 흰 상자처럼 보일 수 있다. 기존 M04 게임판은 키 처리되어 있다. 키 처리는 흰 옷도 지울 수 있어서 이번에 하지 않았다.

## 시드와 내보내기에서 바뀐 것

- 시드에 배역 13명이 생겼다(`cast.02`, `03`, `05`, `06`, `07`, `09`–`16`). 배정은 같은 번호의 멤버다. 배정 상태는 기존 프로토타입 배역과 같은 `pilot_provisional`이다. 배정 종류는 `null`이다.
- 초기 호감 행은 개발용 QA 값 0(`qa.initial.0/30/40`)으로 넣었다. 승인된 MBTI 궁합 값은 시드에 아직 없다.
- 배우 배치 13개는 기존 패턴과 같다. 기준 초상 하나를 유일한 중립 프레임으로 쓴다(표정은 F70에 따라 나중에).
- 내보내기 목록(`paths.ACTOR_RUNTIME_FILES`)에 배우 파일 13개를 더했다. 빼면 내보내기 시험이 깨진다.
- 게임 데이터 파일이 바뀌었다. 달력, 경로, 사건은 바뀌지 않았다. 새 배역은 어느 달력 칸에도 없다.

## 한계

1. **사건 주기 한 바퀴를 하지 않았다.** 관문은 `p3.common.m*` 설계 사건만 받는다. 새 배역의 사건은 달력에 배치해야 하는데, 지시는 배치를 금했다. 기존 배역으로 바꾸거나 배치를 허용할지 정해야 한다.
2. **Ren'Py 한 걸음과 캐시 기록 시험은 하지 않았다.** 사건 주기가 먼저다. Ren'Py lint만 통과했다.
3. **말투 프로필 9개 수정이 남았다.** 읽기 검토 결과를 반영하지 않았다.
4. **관계 분포는 동기 10명 쏠림**이다(앞선 기록).
5. **모델 식별은 alias다.** 보고 모델은 `grok-4.6-build`다. 말투 검토는 `claude-opus-5-5`로 보고되었다.
