# 배포 가드 · −5 반응 두 검토 경로 · 낡은 명세 문장 고침

## 한눈에

세 가지를 한 PR에 묶은 작은 후속이다. ① 공개 Supabase 설정이 빈 채로 협업 사이트를 배포하지 못하게 막는다(실제 사고가 있었다). ② 규칙 점수 −5 반응은 Grok 검토와 Claude 검토가 **둘 다** 통과해야 자동 통과로 센다(F127). ③ 이미 병합된 결정(F83·F93~F107)과 어긋난 명세 문장을 고친다. 새 결정(F행)은 없다.

```mermaid
flowchart LR
  A["① 빈 설정 배포 사고<br/>.env.local 없는 작업 폴더에서 재배포"] --> A2["빌드가 SITE_CONFIG_EMPTY로 멈춤<br/>배포 뒤 라이브 config.js도 확인"]
  B["② F127: 코드는 검토 하나만 읽음"] --> B2["gate.review_state 한 곳이<br/>−5는 두 경로를 합쳐 판정"]
  C["③ 낡은 명세 문장"] --> C2["F83·F93~F107에 맞춤<br/>(history 폴더는 그대로)"]
```

## ① 협업 사이트 배포 가드

**무슨 일이 있었나.** 사이트 만들기(`collab site`)는 환경 변수나 저장소 루트 `.env.local`에서 공개 Supabase 주소와 anon 키를 읽는다. 둘 다 없으면 예전에는 빈 값(`""`)을 그대로 `config.js`에 써서, `.env.local`이 없는 작업 폴더(Git에 없는 파일)에서 재배포한 사이트가 변경을 보낼 수 없었다.

```mermaid
flowchart LR
  ENV["환경 변수 · .env.local"] --> CFG["site.public_config"]
  CFG -->|"주소나 키가 비어 있음"| STOP["SITE_CONFIG_EMPTY<br/>출력 폴더를 만들기 전에 멈춤"]
  CFG -->|"있음"| B["site.build → config.js"]
  B --> G["collab guard"] --> D["deploy.sh: vercel deploy"]
  D --> S["공개 주소 응답 확인<br/>(200·404)"]
  S --> L["라이브 config.js<br/>collab config-check"]
  L -->|"비었거나 https 아님"| RB["rollback"]
  L -->|"정상"| OK["공개 주소 출력"]
```

- **고르기:** 빈 설정은 기본으로 실패하고, 미리보기·시험만 `--allow-empty-config`로 연다. 「배포 스크립트만 막기」보다 기본이 안전하다(플래그를 깜빡한 호출이 조용히 고장난 사이트를 만들지 못한다). `deploy.sh`는 이 플래그를 쓰지 않는다.
- 오류 메시지는 비어 있는 이름(`SUPABASE_URL`, `SUPABASE_ANON_KEY`)과 값이 있어야 할 곳(환경 변수 이름, 저장소 루트 `.env.local`)을 한국어로 알린다. **값은 어디에도 출력하지 않는다.**
- `deploy.sh`는 배포 뒤 `collab config-check`로 라이브 `config.js`를 본다: 주소가 비었거나 https가 아니거나 키가 비면 종료 1 → 기존 되돌림(rollback)이 돈다. 출력은 문제 이름뿐이다.

## ② −5 반응 두 검토 경로 (F127)

F127: 판정이 갈리기 쉬운 −5 반응은 Grok 4.6 xhigh와 Claude 경로(`claude -p`)를 모두 돌려 둘 다 통과해야 자동 통과다. 이제 자동 상태는 `gate.review_state` 한 곳이 계산하고, `gate list`·`gate export`(협업 사이트)·`gate decide`·`gate promote`·`review verify`가 같은 값을 읽는다.

```mermaid
flowchart TB
  C["후보"] --> Q{"규칙 점수 −5?"}
  Q -->|"아니오"| ONE["최신 검토 하나 → pass / fail<br/>(지금까지와 같음)"]
  Q -->|"예"| R["현재 줄의 검토<br/>Grok 계열 · Claude 계열, 계열마다 최신"]
  R --> F{"하나라도 fail?"}
  F -->|"예"| FAIL["fail"]
  F -->|"아니오"| M{"두 계열이 다 있나?"}
  M -->|"아니오"| NS["needs_second_review<br/>통과 결정 G036 · 승격 G046"]
  M -->|"예"| P["pass"]
  NS -.->|"gate review --needs-second<br/>--route claude:모델:노력"| R
```

| 자리 | 하는 일 |
|---|---|
| `gate list` · `gate export` | `auto.verdict`가 `needs_second_review`(사이트는 「두 번째 검토 필요」, 통과·고쳐서 통과 버튼 없음, 거절은 됨). 점수는 두 검토 중 낮은 쪽 |
| `gate decide` | `needs_second_review`면 통과·고쳐서 통과는 G036으로 거절, 거절은 됨. `--over-auto`(CLI만, 사람의 기록된 예외)는 그대로 가능 |
| `gate promote` | `needs_second_review`면 G046. fail은 지금처럼 G042. 승격된 줄의 `reviewedBy`는 두 검토를 모두 적는다 |
| `review verify` | 승격된 −5 줄의 결정이 `--over-auto`가 아닌데 두 경로 통과가 아니면 `MISMATCH promoted_auto_not_pass` |
| 협업 `gateKey` | 두 검토의 ID를 함께 담아, 두 번째 검토가 생기면 이전 사이트 결정은 낡은 결정(G060) |
| `gate review --needs-second` | 상태가 `needs_second_review`이고 선택한 경로의 계열이 빠진 −5 후보에만 그 경로를 돌린다. 경로는 전역 `--route`로 명시하고 대체하지 않는다 |

테이블 `gate_review`·`gate_decision`은 바뀌지 않는다(읽을 때 계산). 모델 호출은 이 PR의 시험에서 하지 않았다(검토 답은 시험용 합성 값).

## ③ 낡은 명세 문장 고침 (문서만)

마스터 플랜 F표(F83, F93~F107, F108~F133)를 기준으로 맞췄다. `docs/history/**`는 건드리지 않았다.

| 문서 | 낡은 문장 | 고친 것 |
|---|---|---|
| `FUNCTIONAL_SPEC.md` FS-EVT-05 | 사다리 문턱 20·40·60 | 20·35·55, 층 비트 2·1·3, 가장 이른 날, F100 |
| `FUNCTIONAL_SPEC.md` 장면 채우기 확인 기록 | 「R3 UNKNOWN(EV10)」 | 2026-11-26 당시 기록임을 남기고, 지금은 R3 시작 0·10 PASS·20~40 정보(F83·F93~F101)라고 덧붙임 |
| `FUNCTIONAL_SPEC.md` FS-F16R-08 | 사건당 +5 기회 2개 · Founder 선택 대기 | 3·1·2·2 = 한 해 8개(F106), `rules.plan`(F102) — FR-F16R-04가 이 행을 가리켜 함께 고침 |
| `REQUIREMENTS.md` FR-CALC-02 | R3은 EV10 미정 | R3 시작 0·10에서 재고 20~40은 정보(F83·F93~F95), 상태 충족 |
| `REQUIREMENTS.md` FR-F16R-04 | 사건마다 2개 | 3·1·2·2 = 8개, 누가 받는지는 `rules.plan` 하나(F102·F106) |
| `design/event-system/prototype.md` | 문턱 20·40·60, 「새얀은 언제나 등장한다」, 「사건당 1~2개」, 「EV10을 정해야 한다」 | 20·35·55(F100), 새얀에게도 등장 하한(F86·F105), 3·1·2·2(F106), EV10은 F83으로 정해짐 |

## 이번에 바뀐 점

- 처음 만든 장. 코드: `db/tools/collab/site.py`·`__main__.py`(`--allow-empty-config`, `config-check`), `tools/collab-site/deploy.sh`, `tools/collab-site/app.js`(두 번째 검토 필요 표시), `db/tools/agentq/gate.py`·`__init__.py`(`review_state`, `--needs-second`).
- 시험: `db/tests/test_collab_pull.py`(`SiteConfigGuardTest`), `db/tests/test_review_gate.py`(`TwoRouteReview`와 기존 −5 승격 시험 갱신).

## 검토할 것

1. 빈 설정을 기본으로 막고 미리보기만 플래그로 여는 방식이 맞는가(대안: `deploy.sh`만 막기).
2. `--over-auto`가 `needs_second_review`도 풀어 주는 것이 맞는가(지금: 자동 fail과 같은 사람의 기록된 예외).
3. 협업 사이트에서 자동 fail인 후보를 통과로 보내면 `--accept-reviews`의 승격 묶음이 통째로 멈추는 기존 동작은 이번에 고치지 않았다(발견만).

## 문서

- [기능명세](docs/specs/FUNCTIONAL_SPEC.md)
- [요구사항](docs/specs/REQUIREMENTS.md)
- [아키텍처](docs/ARCHITECTURE.md)
- [DB 아키텍처](docs/DB_ARCHITECTURE.md)
- [위키: 원고 검토 관문](docs/wiki/data/review-gate.md)
- [협업 도구 설계](docs/design/collab-tool/README.md)
- [원고 검토 관문 장](docs/design-book/parts/review-gate.md) · [협업 사이트 장](docs/design-book/parts/collab-tool.md)
