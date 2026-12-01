"""The variant key of a line cell (F157; docs/design/generation-frame/README.md 9.1).

A cell is (unit kind, event, beat, slot, cast) + variant key. The key is the text `axis=value|axis=value` with the
axes in registry order; the default line is the empty key ''. The registry is the single list of axes: a new axis
(memory, ...) is one entry here, and every reader (queue, collab site, promotion, seed, export, runtime) keeps working
on the same text form. Speech tiers are not an axis: they are the lines inside a cell (F20).
"""
from .hashing import AgentqError

# Registry v1, in key order: (axis, allowed values). stage = the affection stage before the choice (F134 relation
# name); given = the score actually given after an emotion shift (F150).
AXES = (('stage', (0, 20, 40, 60, 80)), ('given', (-5, 0, 5)))
AXIS_NAMES = tuple(name for name, _values in AXES)
DEFAULT = ''


def parse(key):
    """{'stage': 40, 'given': 0} from 'stage=40|given=0'; {} from ''. Raises V001 on anything else."""
    if key == DEFAULT:
        return {}
    if not isinstance(key, str):
        raise AgentqError('V001', f'variant key must be text: {key!r}')
    out, last = {}, -1
    for part in key.split('|'):
        name, sep, raw = part.partition('=')
        if not sep or name not in AXIS_NAMES:
            raise AgentqError('V001', f'unknown variant axis in {key!r}')
        index = AXIS_NAMES.index(name)
        if index <= last:
            raise AgentqError('V001', f'variant axes out of registry order or repeated in {key!r}')
        last = index
        try:
            value = int(raw)
        except ValueError:
            raise AgentqError('V001', f'variant value is not a number in {key!r}') from None
        if str(value) != raw or value not in dict(AXES)[name]:
            raise AgentqError('V001', f'{name}={raw} is not an allowed value in {key!r}')
        out[name] = value
    return out


def key(axes=None, **values):
    """The key text for axis values (None values are left out). key(stage=40, given=0) == 'stage=40|given=0'."""
    merged = dict(axes or {}, **values)
    unknown = set(merged) - set(AXIS_NAMES)
    if unknown:
        raise AgentqError('V001', f'unknown variant axis {sorted(unknown)}')
    text = '|'.join(f'{name}={merged[name]}' for name in AXIS_NAMES if merged.get(name) is not None)
    parse(text)
    return text


def stage(variant_key):
    """The stage axis of a key (the candidate.stage mirror), or None."""
    return parse(variant_key).get('stage')


def validate(variant_key, declared=AXIS_NAMES):
    """Parse and check the key uses only the axes the cell declares (no stage outside a stage beat, no given where no
    emotion can reach the cell). Returns the parsed axes."""
    axes = parse(variant_key)
    extra = set(axes) - set(declared)
    if extra:
        raise AgentqError('V002', f'variant key {variant_key!r} uses axes this cell does not declare: {sorted(extra)}')
    return axes
