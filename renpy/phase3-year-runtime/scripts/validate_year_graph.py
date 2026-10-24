import json
from collections import defaultdict, deque
from pathlib import Path
p = Path(__file__).resolve().parents[1] / 'data/year-graph.json'
d = json.loads(p.read_text())
def unique(rows, key):
    ids = [x[key] for x in rows]
    assert len(ids) == len(set(ids)), key + ': duplicate IDs'
    return set(ids)
nodes = unique(d['graph']['nodes'], 'nodeID')
unique(d['graph']['edges'], 'edgeID')
cast = unique(d['cast'], 'gameCastID')
routes = unique(d['routes'], 'routeID')
endings = unique(d['endings'], 'endingID')
events = unique(d['eventContracts'], 'eventID')
conditions = unique(d['conditionRules'], 'ruleID')
effects = unique(d['effectRules'], 'effectRuleID')
periods = unique(d['calendar']['periods'], 'periodID')
unique(d['calendar']['boundaries'], 'boundaryID')
decisions = unique(d['unresolvedDecisions'], 'decisionID')
assert len(cast) == len(routes) == 16 and len(endings) == 48
assert len({x['roleMBTI'] for x in d['cast']}) == 16
assert all(x['canonicalMemberID'] is None for x in d['cast'])
assert len({x['proposedCanonicalMemberID'] for x in d['cast'] if x['proposedCanonicalMemberID']}) == 13
assert {x['roleMBTI'] for x in d['cast'] if x['proposedCanonicalMemberID'] is None} == {'INTP','ESTJ','ESFJ'}
assert all(x['startDate'] is x['endDate'] is x['activityBudget'] is None for x in d['calendar']['periods'])
assert all(x['exactDate'] is x['dayIndex'] is x['timeSlotID'] is None for x in d['calendar']['boundaries'])
assert d['calendar']['totalDays'] is None
assert len(d['endingPolicy']['proposalTruthTable']) == 8
assert all(x['approvedResult'] is None for x in d['endingPolicy']['proposalTruthTable'])
adj, rev = defaultdict(list), defaultdict(list)
for e in d['graph']['edges']:
    assert e['from'] in nodes and e['to'] in nodes
    assert e['conditionRuleID'] in conditions
    assert set(e['effectRuleIDs']) <= effects
    assert set(e['decisionIDs']) <= decisions and not e['runtimeEnabled']
    adj[e['from']].append(e['to']); rev[e['to']].append(e['from'])
def reachable(start, links):
    seen, todo = set(), deque([start])
    while todo:
        n = todo.popleft()
        if n in seen: continue
        seen.add(n); todo.extend(links[n])
    return seen
assert reachable(d['graph']['entryNodeID'], adj) == nodes
assert reachable('year.postrun', rev) == nodes
for n in d['graph']['nodes']:
    assert n['periodID'] is None or n['periodID'] in periods
    assert n['routeID'] is None or n['routeID'] in routes
    assert n['eventID'] is None or n['eventID'] in events
for r in d['routes']:
    assert r['gameCastID'] in cast and len(r['milestones']) == 5
    assert r['entryNodeID'] in nodes and r['resolutionNodeID'] in nodes
    assert r['finaleEventID'] in events
    assert len(r['endingIDs']) == 3 and set(r['endingIDs']) <= endings
    assert [m['periodID'] for m in r['milestones']] == ['period.2024-10','period.2024-11','period.2024-12','period.2025-01','period.2025-02']
    for m in r['milestones']:
        assert m['nodeID'] in nodes and m['eventID'] in events
for e in d['eventContracts']:
    assert e['entryNodeID'] is e['completionNodeID'] is None
    assert not e['dialogueNodeIDs'] and set(e['calledEventIDs']) <= events
    assert e['entryConditionRuleID'] in conditions
    assert e['structuralNodeID'] is None or e['structuralNodeID'] in nodes
for e in d['endings']:
    assert e['routeID'] in routes and e['gameCastID'] in cast
    assert e['nodeID'] in nodes and e['eventID'] in events
    assert e['priority'] is e['approvedPredicate'] is None
for x in d['graph']['nodes'] + d['routes'] + d['endings'] + d['eventContracts']:
    assert x['status']['authored'] == 'unwritten'
    assert x['status']['approval'] == 'unapproved'
    assert not x['status']['runtimeEnabled']
print(f"PASS: {len(nodes)} nodes, {len(d['graph']['edges'])} edges, {len(routes)} routes, {len(endings)} route endings, {len(events)} event contracts. Structural only.")
