# contextHash · scriptHash (줄이 쓰인 맥락)

줄 맥락 v10의 한 호출이 읽은 상황을 두 해시로 적은 것. 생성 · 검토 · 읽기가 같은 맥락을 보았는지 이것으로 맞춘다.

- 코드 이름: `linegen.context_hash`(블록 1~5 + 생성 프롬프트) · `linegen.script_hash`(블록 6 대본), `agent.db` `candidate.context_hash`·`script_hash`(생성), `gate_review`·`gate_reading`의 같은 열(관문), 대기열 항목 `contextHash`·`scriptHash`·`currentScriptHash`
- 정본 위치: [설계서 5.3·5.4·10절](../../design/generation-frame/README.md), [관문 코드](../../../db/tools/agentq/gatectx.py)
- 결정: F141, F159
- 쓰지 않는 말: 패킷 해시(입력 해시는 캐시 키로 따로 있다)

## 설명
`contextHash`는 계약 · 성격 · 관계 · 사건 카드 · 선택지 카드(블록 1~5)와 그 줄을 쓴 프롬프트의 해시다. 카드나 페르소나가 바뀌면 달라진다. 검토 v4와 읽기 v8은 이 블록을 지금 다시 만들어 해시하고, 후보에 적힌 값과 다르면 그 히로인 × 사건을 부르지 않는다(`CONTEXT_MISMATCH`): 다른 상황에서 쓰인 줄을 지금 상황으로 판정하지 않는다.

`scriptHash`는 대본(블록 6)의 해시다. 앞 순서 히로인의 줄이 고쳐지면 뒤 히로인의 대본이 바뀐다. 관문은 이것으로는 막지 않고 「대본 바뀜」으로만 알리며(`scriptHash` ≠ `currentScriptHash`), 다시 쓸지는 사람이 정한다.

## 관련
- [relationRead](relation-read.md)
- [카드](../data/context-card.md)
- [변형 키](variant-key.md)
