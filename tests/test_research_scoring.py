from backend.routers.job import _build_readiness

def test_written_unverified_receives_no_coverage():
    result=_build_readiness([{'name':'Python'}],[],[],'',{},interview_answers={'Python project':'I built a Python project with tests.'})
    assert result['findings'][0]['candidate_status']=='Unverified'
    assert result['score']==0

def test_no_requirements_is_not_an_assessed_zero():
    result=_build_readiness([],[],[],'',{})
    assert result['score_defined'] is False
    assert result['score_components']['requirements']==0
    assert 'No requirements' in result['priority_actions'][0]['text']

def test_duplicate_requirements_count_once_required_wins():
    result=_build_readiness([{'name':'Python'},{'name':'Python'}],[{'name':'Python'}],[],'Python',{})
    assert len(result['findings'])==1
    assert result['findings'][0]['category']=='required'
    assert result['score_components']['requirements']==1
