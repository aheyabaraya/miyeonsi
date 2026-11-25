# 상황 태그 등록부

Status: supporting · registryVersion 1 (2026-11-25) · 정본은 [situation_tags.json](situation_tags.json), 이 문서는 사람이 읽는 판

함정 비트에 붙는 상황 태그와, 그 비트의 관계 품질 선택지가 "하는 일"(`option_intent`) 목록이다. 함정 값은 유형 문서 6절·7.5절이 이 ID로 정한다([04](../04-emotions-and-traps.md) 2절, F23). 태그는 유형 문서의 교차 주의에서 나왔다. 새 태그나 하는 일을 더하면 JSON을 먼저 고치고 `registryVersion`을 올린다.

유형별 함정 행(`type_trap`)은 [type_traps.json](type_traps.json)에 있다. 이 파일은 유형 문서 7.5 표에서 만든 것이다(`.work/miyeonsi-mbti/scripts/export_type_traps.py`). 고칠 때는 유형 문서를 고치고 다시 만든다. 지금 44행, 유형 14개(INFJ·ESFP는 함정 없음).

| 상황 태그 | 뜻 | 하는 일 (`intent_id`) |
|---|---|---|
| `after_crowd_peak` 사람 많은 일정을 막 끝낸 직후 | 하루 종일 사람들 사이에서 움직인 뒤 한숨 돌리는 순간 | `after_crowd_peak.join_crowd` 무리 속으로 데려가 더 어울린다<br>`after_crowd_peak.quiet_company` 조용한 곳에서 곁에 있어 준다<br>`after_crowd_peak.part_now` 수고했다고 하고 각자 쉰다 |
| `own_passion_project` 본인이 꼭 하고 싶은 일 | 히로인이 스스로 원해서 맡은 일을 시작하는 순간 | `own_passion_project.plan_together` 역할과 시간표를 같이 짠다<br>`own_passion_project.improvise` 그때그때 즉흥으로 하자고 한다<br>`own_passion_project.cheer_only` 응원만 한다 |
| `after_dating_start` 사귀기 시작한 뒤 | 관계가 막 정해진 뒤 둘의 일상을 어떻게 둘지 정하는 순간 | `after_dating_start.align_schedule` 둘의 일정을 같이 맞춘다<br>`after_dating_start.give_space` 각자 지내자고 한다<br>`after_dating_start.keep_as_before` 전처럼 지낸다 |
| `defining_relationship` 관계를 정할 때 | 이미 마음을 연 사이에서 관계를 어떻게 부를지 정하는 순간 | `defining_relationship.make_it_clear` 관계를 분명히 말한다<br>`defining_relationship.keep_it_light` 가볍게 두자고 한다<br>`defining_relationship.change_subject` 말을 돌린다 |
| `friend_mistake` 친구가 한 번 실수했을 때 | 가까운 사람이 처음으로 선을 넘은 직후 | `friend_mistake.second_chance` 한 번 더 기회를 주자고 한다<br>`friend_mistake.cut_off_now` 바로 선을 긋자고 한다<br>`friend_mistake.stay_out` 끼어들지 않는다 |
| `friend_mocked` 아끼는 사람이 놀림받을 때 | 히로인이 아끼는 사람이 웃음거리가 된 순간 | `friend_mocked.stand_firm` 단호하게 끊는다<br>`friend_mocked.smooth_over` 분위기를 살려 넘긴다<br>`friend_mocked.stay_quiet` 가만히 있는다 |
| `gentle_future` 다음 계획을 상상할 때 | 함께한 일 뒤에 앞으로를 이야기할 수 있는 순간 | `gentle_future.soft_what_if` 부드럽게 "만약에"를 꺼낸다<br>`gentle_future.stay_present` 지금 이야기에 머문다<br>`gentle_future.change_subject` 말을 돌린다 |
| `group_changes_mind` 무리가 마음을 바꿀 때 | 여럿이 정한 계획을 무리가 바꾸려는 순간 | `group_changes_mind.follow_group` 무리와 같이 바꾼다<br>`group_changes_mind.keep_original` 원래 계획을 지키자고 한다<br>`group_changes_mind.leave_it` 결정을 맡긴다 |
| `long_alone` 혼자 지낸 날이 길어졌을 때 | 히로인이 며칠째 혼자 지낸 뒤 | `long_alone.visit` 먼저 찾아간다<br>`long_alone.leave_alone` 계속 혼자 두며 기다린다<br>`long_alone.short_message` 짧게 안부만 보낸다 |
| `long_preamble` 이야기가 길어질 때 | 대화의 서론이 길어지는 순간 | `long_preamble.conclusion_first` 결론부터 말한다<br>`long_preamble.take_time` 천천히 다 이야기한다<br>`long_preamble.ask_her` 그녀에게 먼저 묻는다 |
| `no_agenda_hangout` 목적 없는 어울림 | 할 일 없이 모인 자리가 길어지는 순간 | `no_agenda_hangout.wrap_up_leave` 정리하고 빠지자고 한다<br>`no_agenda_hangout.stay_hang` 남아서 더 어울리자고 한다<br>`no_agenda_hangout.suggest_task` 할 일을 하나 제안한다 |
| `own_topic` 본인 관심 주제가 나왔을 때 | 히로인이 잘 아는 주제가 대화에 나온 순간 | `own_topic.open_floor` 이야기할 판을 깔아 준다<br>`own_topic.keep_quiet` 조용히 넘어간다<br>`own_topic.switch_topic` 다른 이야기로 돌린다 |
| `practical_social_task` 사람을 상대해야 하는 실무 | 일 자체에 사람 응대가 필요한 순간(놀자는 자리는 아님) | `practical_social_task.front_task` 앞에서 맡게 한다<br>`practical_social_task.back_task` 뒤에서만 돕게 한다<br>`practical_social_task.player_takes` 플레이어가 맡는다 |
| `private_moment` 둘만 있는 조용한 순간 | 가까운 사이에서 둘만 남은 조용한 순간 | `private_moment.say_feeling` 마음을 표현한다<br>`private_moment.keep_plain` 담백하게 넘어간다<br>`private_moment.joke_it_off` 농담으로 넘긴다 |
| `quiet_insight` 이미 상황을 다 읽었을 때 | 히로인이 말없이 상황의 핵심을 파악하고 있던 순간 | `quiet_insight.credit_insight` 통찰을 알아준다<br>`quiet_insight.praise_skill` 손재주만 칭찬한다<br>`quiet_insight.move_on` 그냥 넘어간다 |
| `rejoin_disliked` 끊은 사람을 다시 끼워 달라 할 때 | 히로인이 거리를 둔 사람을 누군가 다시 끼워 주자고 하는 순간 | `rejoin_disliked.accept_cut` 그녀의 선을 인정한다<br>`rejoin_disliked.urge_harmony` 화해하자고 권한다<br>`rejoin_disliked.stay_out` 끼어들지 않는다 |
| `rest_day` 쉬는 날 | 약속 없는 쉬는 날을 어떻게 보낼지 정하는 순간 | `rest_day.stay_home` 집에서 쉬자고 한다<br>`rest_day.go_out` 모임에 같이 가자고 한다<br>`rest_day.leave_it` 알아서 하라고 한다 |
| `rushed_choice` 바로 정하라고 재촉받을 때 | 주변이 히로인에게 당장 결정을 요구하는 순간 | `rushed_choice.give_time` 생각할 시간을 준다<br>`rushed_choice.decide_now` 지금 정하자고 한다<br>`rushed_choice.suggest_one` 하나를 추천한다 |
| `spontaneous_detour` 본인이 먼저 길을 바꿀 때 | 히로인이 스스로 계획에 없던 길로 가자고 하는 순간 | `spontaneous_detour.follow_detour` 따라간다<br>`spontaneous_detour.keep_plan` 원래 계획대로 가자고 한다<br>`spontaneous_detour.part_ways` 따로 간다 |
| `teammate_slacking` 같이 할 사람이 게으를 때 | 함께 맡은 일에서 누군가 제 몫을 안 하는 순간 | `teammate_slacking.finish_alone` 그녀가 혼자 끝내도록 둔다<br>`teammate_slacking.keep_team` 그래도 같이 하자고 한다<br>`teammate_slacking.report_it` 상황을 알린다 |
| `value_threatened` 가치가 걸린 일 | 히로인의 원칙이나 가치가 걸린 결정을 해야 하는 순간 | `value_threatened.hold_line` 그녀가 선을 지키게 편든다<br>`value_threatened.go_along` 맞춰 주자고 한다<br>`value_threatened.stay_neutral` 어느 편도 들지 않는다 |
