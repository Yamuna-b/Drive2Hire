"""Synthetic software fixtures only; not a research dataset or study result."""
import copy,json
from pathlib import Path
import pytest
from evaluation.study import validate,report,agreement,CONDITIONS

def fixture():
    study={'schema_version':1,'record_kind':'collected_research','build_snapshot_sha256':'a'*64,'rubric_version':'fixture-only','annotators':['r1','r2'],'cases':[{'id':'case-fixture','split':'test','profile_id':'synthetic-profile','job_id':'synthetic-job','jd':'Synthetic Python SQL posting','source_permission_record':'test-fixture-only','profile_consent_record':'test-fixture-only','items':[{'skill':'Python','evidence_refs':[],'independent_labels':{'r1':'Supported','r2':'Supported'},'adjudication':{'label':'Supported','reviewer':'test-reviewer','reason':'Synthetic test assertion'}},{'skill':'SQL','evidence_refs':[],'independent_labels':{'r1':'Missing','r2':'Missing'},'adjudication':{'label':'Missing','reviewer':'test-reviewer','reason':'Synthetic test assertion'}}]}]}
    predictions={'build_snapshot_sha256':'a'*64,'evaluation_scope':'classification_given_annotated_requirements','conditions':{c:[{'case_id':'case-fixture','skill':'Python','predicted':'Supported'},{'case_id':'case-fixture','skill':'SQL','predicted':'Missing'}] for c in CONDITIONS}}
    return study,predictions

def test_template_cannot_be_reported():
    data=json.loads(Path('evaluation/study-template.json').read_text())
    with pytest.raises(ValueError,match='collected'):validate(data)

def test_agreement_and_paired_counts():
    study,predictions=fixture();predictions['conditions']['resume_only'][0]['predicted']='Missing'
    result=report(study,predictions)
    assert result['agreement']['fleiss_kappa']==1
    assert result['conditions']['resume_only']['accuracy']==0.5
    assert result['conditions']['full_evidence']['accuracy']==1
    assert result['conditions']['full_evidence']['macro_f1']==0.5
    assert result['paired_comparisons']['full_evidence']['baseline_wrong_condition_right']==1

def test_independent_agreement_before_adjudication():
    study,_=fixture();study['cases'][0]['items'][0].pop('adjudication')
    validate(study,adjudicated=False)
    with pytest.raises(ValueError,match='adjudication'):validate(study)

def test_leakage_rejected():
    study,_=fixture();other=copy.deepcopy(study['cases'][0]);other.update(id='second-fixture',split='development');study['cases'].append(other)
    with pytest.raises(ValueError,match='leakage'):validate(study)

@pytest.mark.parametrize('mutation',['incomplete','duplicate','build'])
def test_predictions_must_be_complete_and_versioned(mutation):
    study,predictions=fixture()
    if mutation=='incomplete':predictions['conditions']['full_evidence'].pop()
    elif mutation=='duplicate':predictions['conditions']['full_evidence'].append(predictions['conditions']['full_evidence'][0])
    else:predictions['build_snapshot_sha256']='b'*64
    with pytest.raises(ValueError):report(study,predictions)

def test_missing_consent_or_independent_labels_rejected():
    study,_=fixture();study['cases'][0]['profile_consent_record']=''
    with pytest.raises(ValueError,match='consent'):validate(study)
    study,_=fixture();study['cases'][0]['items'][0]['independent_labels'].pop('r2')
    with pytest.raises(ValueError,match='incomplete'):validate(study)

def test_degenerate_agreement_is_not_one():
    study,_=fixture();case=study['cases'][0];case['items']=case['items'][:1]
    assert agreement([case],study['annotators'])['fleiss_kappa'] is None

def test_offline_ablation_withholds_external_sources(monkeypatch):
    from evaluation import ablations
    study,_=fixture();case=study['cases'][0]
    for item in case['items']:item['category']='required'
    case['candidate_evidence']={'resume_text':'Python project','project_evidence':'SQL database project','github_evidence':'SQL schema implementation','coding_stats':{}}
    monkeypatch.setattr(ablations,'verify_snapshot',lambda manifest,root:None)
    result=ablations.run(study,{'snapshot_sha256':'a'*64},Path('.'))
    def label(condition,skill):return next(i['predicted'] for i in result['conditions'][condition] if i['skill']==skill)
    assert label('resume_only','SQL')=='Missing'
    assert label('resume_projects','SQL')=='Partially Supported'
    assert label('full_evidence','SQL')=='Supported'
    assert result['model_used'] is None

def test_snapshot_change_rejected(tmp_path):
    import hashlib
    from evaluation.ablations import verify_snapshot
    file=tmp_path/'fixture.py';file.write_text('original')
    files={'fixture.py':hashlib.sha256(file.read_bytes()).hexdigest()}
    manifest={'files':files,'snapshot_sha256':hashlib.sha256(json.dumps(files,sort_keys=True,separators=(',',':')).encode()).hexdigest()}
    verify_snapshot(manifest,tmp_path)
    file.write_text('changed')
    with pytest.raises(ValueError,match='Frozen file changed'):verify_snapshot(manifest,tmp_path)
