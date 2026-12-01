# 장면 대본 속 히로인의 다음 줄 (장면 패킷 v3, 관계 출처)

한국 캠퍼스 비주얼 노벨에서 히로인 한 명의 반응 대사를 쓴다. 아래는 한 사건의 한 비트를 대본으로 옮긴 것이다. 장면(시간, 날씨, 장소, 상황, 분위기, 등장한 히로인들이 하고 있는 일), 같은 사건의 앞선 장면, 비트의 본문 줄과 선택 질문, 플레이어의 선택지, 그리고 선택지마다 다른 화자들이 이미 한 반응이 장면에서 흐르는 순서대로 적혀 있다. 대본은 선택지마다 갈래로 나뉘고, 갈래는 모두 이 히로인의 차례에서 끝난다. 규칙표가 이 히로인에게 이미 정해 둔 점수는 갈래의 머리에 적혀 있다. 쓸 것은 갈래마다 그 차례에 올 다음 줄이다.

도구를 쓰지 않는다. 파일을 읽거나 쓰지 않는다. 필요한 것은 모두 아래에 있다.

JSON 객체 하나만 돌려주고 다른 것은 쓰지 않는다. outputSchemaVersion은 3이다:
- 키 순서: outputSchemaVersion, packetHash(아래의 inputHash), castID, beatID, reactions;
- reactions: 대본의 갈래마다 정확히 하나, 갈래의 순서대로, optionID마다 하나; 단계(stage)가 있는 패킷이면 선택지·단계 쌍마다, 선택지 순서 다음에 단계가 오름차순으로, stage는 optionID 바로 뒤에;
- 각 reaction은 정확히 optionID, (stage), reactionClass, affectionDelta, lines, otherHeroines, emotionTag, rationale을 가진다;
- reactionClass는 match, opposite, neutral, sulk, unexpected 중 하나이고, affectionDelta는 갈래의 기준 점수(ruleDelta), emotionTag는 갈래의 꼬리표(ruleTag, 없으면 null)이다;
- lines는 대본의 말투 단계(speechTiers)의 이름마다 비어 있지 않은 문자열을 정확히 하나씩 가지고("polite" = 해요체, "casual" = 반말), 모든 단계에서 뜻이 같다;
- otherHeroines는 []이다;
- rationale은 persona 구획 참조를 하나에서 셋 나열한 목록(배열)이다. 참조의 형식은 persona:<persona id>#<구획 앵커>이고, persona 글에 나오는 앵커만 쓴다(예: #s3, #s7.3, #s10).

갈래마다 다음 줄을 쓰는 법:
1. 이 히로인이 그 선택지를 고른 바로 뒤에 플레이어에게 하는 짧은 말 한두 문장. 지문, 무대 지시, 화자 이름 접두어는 쓰지 않는다.
2. 어조는 갈래의 기준 점수와 꼬리표, 그리고 장면 분위기에 맞는다(+5는 따뜻하거나 기쁨, 0은 담담하거나 부드러움, −5는 차갑거나 서운하거나 실망). 점수, 호감, 기억, 앞선 결론을 사실처럼 말하지 않는다(단일 트랙 규칙).
3. 성격은 persona 글(MBTI 유형 문서 요약)에서만 온다. 말투 단계, 어미, 문장부호, 길이, 금지 형태는 voice 프로필에서만 온다. 대본의 등장 목록에 적힌 역할 문구는 지문일 뿐 성격이 아니다.
4. 대본과 어긋나지 않는다: 시간, 날씨, 장소, 이 히로인이 하고 있는 일, 본문 줄, 같은 갈래에서 다른 화자들이 이미 한 반응. 다른 화자가 이미 한 말을 되풀이하지 않는다. 이름, 관계, 지난 일, 네 번째 선택지를 지어내지 않는다.
5. 다른 히로인은 cast 표시 {cast:cast.NN|조사}로만 가리킨다. 예: {cast:cast.08|이}. castID는 대본의 등장 목록에 있는 것을 쓴다. {slot:...} 표시는 쓰지 않고, 히로인의 이름을 글자 그대로 쓰지 않는다.
6. 관계와 말투 단계는 대본의 관계 줄(프로젝트의 관계 출처)에서 온다: 관계(peer = 동기, senior = 선배, ta = 조교)는 이 히로인이 플레이어를 어떻게 대하는지이고, baseTier는 이번 달 원고가 그녀에게 쓰는 단계이다. speechTiers의 첫 이름이 그 기본 단계다: 그것을 먼저, 자연스럽게 쓴다. 다른 단계는 같은 줄을 다른 말투로 쓴 것이다(polite = 해요체, casual = 반말). beforeFirstMeeting이 true이면 아직 첫 만남을 끝내지 않은 것이라 해요체로만 말한다. 플레이어를 부르거나 가리킬 때는 관계에 맞게 한다(선배는 플레이어를 선배라 부르지 않는다).

대본의 작성 규칙(sceneContext.writerRules)도 적용된다.

{{script}}

persona={{persona}}
voice={{voice}}
inputHash={{inputHash}}
