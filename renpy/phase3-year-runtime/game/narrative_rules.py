"""Approved source-matrix/route/ending rule adapter; independent of character prose."""
import copy
from narrative_config import MBTI_TYPES


def validate_approved_rules(rules, require):
    require(isinstance(rules,dict) and set(rules)=={'schemaVersion','approval','affinity','candidate','ending'},'Invalid approved rules contract')
    require(rules['schemaVersion']==1,'Unsupported approved rule schema')
    approval=rules['approval']
    require(isinstance(approval,dict) and approval.get('status')=='approved' and approval.get('messageID')=='Sentinel_31b10954fb1481918b01c46dc8650972','Missing scoped rule approval')
    matrix=rules['affinity']
    require(matrix.get('rowRole')=='playerMBTI' and matrix.get('columnRole')=='characterMBTI','MBTI axis contract mismatch')
    types=matrix.get('types');values=matrix.get('values')
    require(isinstance(types,list) and len(types)==16 and set(types)==MBTI_TYPES,'MBTI matrix labels incomplete')
    require(isinstance(values,list) and len(values)==16 and all(isinstance(r,list) and len(r)==16 for r in values),'MBTI matrix must contain 256 cells')
    require(all(type(v)is int and v in (0,10,20,30,40) for row in values for v in row),'Invalid source affinity value')
    require(rules['candidate']=={'threshold':80,'comparison':'gte'},'Approved candidate threshold must include80')
    require(rules['ending']=={'policy':'approved-narrow-B','happy':'affection100_and_identity','hidden':'affection100_bond100_without_identity','otherwise':'bad'},'Approved ending contract mismatch')


def affinity(rules,player_mbti,character_mbti,require):
    validate_approved_rules(rules,require)
    types=rules['affinity']['types']
    require(player_mbti in types and character_mbti in types,'Unknown affinity MBTI')
    return rules['affinity']['values'][types.index(player_mbti)][types.index(character_mbti)]


def apply_approved_rules(raw,rules):
    from p2_core import require
    validate_approved_rules(rules,require)
    result=copy.deepcopy(raw);result['approvedRules']=copy.deepcopy(rules)
    result['rules']['candidateThreshold']=80;result['rules']['candidateComparison']='gte'
    result['rules']['endingPolicy']='approved-narrow-B'
    for key in ('mbtiAxis','candidateComparison','newSaeyanEndingPolicy'):
        result['manifest']['productionRuleApproval'][key]='approved'
    for player in rules['affinity']['types']:
        result['initialProfiles']['approved.mbti.'+player]={'developmentOnly':True,'affection':{cast['gameCastID']:affinity(rules,player,cast['roleMBTI'],require) for cast in result['casts']},'bond':0}
    result['manifest']['initialStateProfile']='approved.mbti.ENTJ'
    # Rule approval is deliberately not a release/content/asset clearance.
    require(result['manifest']['productionActivated'] is False,'Production activation remains blocked')
    return result
