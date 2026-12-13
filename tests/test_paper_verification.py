"""Synthetic decision-branch and published worked-example regression checks."""
import pytest
from backend.routers.job import _build_readiness


def readiness(**kwargs):
    base=dict(required=[{'name':'Python'}],preferred=[],user_skills=[],resume_text='',coding_stats={})
    base.update(kwargs)
    return _build_readiness(**base)


def test_manual_only_is_partial():
    result=readiness(user_skills=[{'name':'Python','level':'moderate'}])
    item=result['findings'][0]
    assert (item['candidate_status'],item['status'],result['score'])==('Partially Supported','weak',50)


def test_no_familiarity_clears_external_evidence():
    result=readiness(resume_text='Python',github_evidence='Python',project_evidence='Python',proficiency_answers={'Python proficiency':'Not familiar'})
    item=result['findings'][0]
    assert (item['candidate_status'],item['status'],item['evidence'],result['score'])==('Unverified','missing',[],0)


def test_weak_level_blocks_supported():
    result=readiness(resume_text='Python',github_evidence='Python',proficiency_answers={'Python proficiency':'Beginner'})
    item=result['findings'][0]
    assert item['candidate_status']=='Partially Supported'
    assert item['status']=='weak'
    assert 'GitHub repositories' in item['evidence']
    assert result['score']==50


def worked(skill,correct=None,total=4):
    assessment=None if correct is None else {'results':[{'skill':skill,'correct':i<correct} for i in range(total)]}
    result=_build_readiness([{'name':'Python'},{'name':'SQL'}],[{'name':'Docker'}],[],'Python',{},github_evidence='Python',project_evidence='Python',interview_answers={'SQL project':'I built a database project using SQL.'},jd_text='Python Python Python Python Python SQL SQL Docker',job_title='Python developer',assessment=assessment)
    assert result['score']==33
    return next(f for f in result['findings'] if f['skill']==skill)


@pytest.mark.parametrize('correct,discounted',[(74,False),(75,True),(76,True)])
def test_matched_discount_boundary(correct,discounted):
    item=worked('Python',correct,100)
    a=correct/100
    raw=round(100*(.4+.2+.15+.25*(.65*.1+.35*(1-a))),1)
    assert item['candidate_status']=='Supported'
    assert item['priority_components']['assessment_fraction']==a
    assert item['priority_score']==(round(raw*.35,1) if discounted else raw)


@pytest.mark.parametrize('skill,correct,expected,priority',[
    ('Python',None,27.1,'Low'),('Python',3,27.6,'Low'),('Python',2,81.0,'High'),
    ('SQL',None,83.5,'High'),('Docker',None,59.5,'Medium'),('Docker',2,55.1,'Medium')])
def test_table_ii_rows(skill,correct,expected,priority):
    item=worked(skill,correct)
    assert item['priority_score']==expected
    assert item['priority']==priority
