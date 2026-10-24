"""Read-only presentation guidance; never grants progress or predicts recoverability."""
import mvp_core as core


def choice_information(event, option, show_numeric=False, state=None):
    """Costs and essential gates are always visible; numerical outcomes are opt-in.

    An activity's slot was charged on entry, so the choice must not imply a second
    charge. Authored preview prose is not used: it can spoil subsequent dialogue.
    """
    result = ["활동 시간 1회 사용 · 이 선택의 추가 비용 없음" if event.get('cost') else "시간 비용 없음"]
    if option.get('requires'):
        # This bounded MVP has one gated choice, the explicit final revelation.
        result.append("선택 조건: 서로 다른 기록 조사 단서 세 가지")
    if show_numeric:
        changes = []
        for kind, label in (("affection", "호감"), ("bond", "유대")):
            effects = [e for e in option.get('effects', []) if e['kind'] == kind]
            if effects:
                amount = sum(e.get('amount', 0) for e in effects)
                if state is not None:
                    old = core.affection(state) if kind == 'affection' else state['buddy']['bond']
                    actual = max(0, min(100, old + amount)) - old
                    changes.append(("%s %+d" % (label, actual)) if actual else (label + (" 유지 · 이미 최대" if old == 100 and amount > 0 else " 변화 없음")))
                else:
                    changes.append(("%s 기본 %+d (0~100 범위 적용)" % (label, amount)) if amount else label + " 변화 없음")
        result.append(" · ".join(changes) if changes else "호감·유대 수치 변화 없음")
    return result


def next_date_guidance(state, route):
    """Exact current state and next boundary only, not a 'points left' solver."""
    chapter = state['calendar']['chapter']
    if chapter + 1 >= len(route['chapters']):
        return ["마지막 만남입니다. 오늘은 자유 활동 없이 결말로 이어집니다."]
    next_date = route['chapters'][chapter + 1]['date']
    if next_date.startswith('2024-10'):
        first = "다음은 10월 관계 선택 · 현재 호감 %d / 필요 %d. 본편 전에 판정하며 이후 활동으로 보완할 수 없어요." % (core.affection(state), core.ROUTE_LOCK_MIN)
        if core.affection(state) < core.ROUTE_LOCK_MIN:
            first += " 이대로 진행하면 이른 이별로 이어져요."
    elif not state['route']['locked']:
        first = "다음 주요 날 %s · 10월 본편 전 호감 %d 이상 필요 · 현재 호감 %d." % (next_date, core.ROUTE_LOCK_MIN, core.affection(state))
    else:
        first = "다음 주요 날 %s · 루아와 함께하는 계절 · 현재 호감 %d / 100." % (next_date, core.affection(state))
    if chapter + 1 == len(route['chapters']) - 1:
        second = "오늘이 마지막 활동일이에요. 다음 2월 만남에는 활동이 없어요. 확인한 조사 단서 %d / 3." % len(state['mystery']['clues'])
    else:
        second = "조사 세 번은 서로 다른 날에, 늦어도 11월 15일 시작 · 마지막 활동일은 1월 · 2월 활동 없음 · 단서 %d / 3." % len(state['mystery']['clues'])
    return [first, second]
