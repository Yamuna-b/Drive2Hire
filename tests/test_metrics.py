from evaluation.metrics import evaluate

def test_metrics_known_counts():
    r=evaluate([{'jd':'Python','gold_skills':['Python','SQL'],'predicted_skills':['Python','Docker'],'classifications':[{'gold':'Supported','predicted':'Supported'},{'gold':'Missing','predicted':'Unverified'}]}])
    assert r['extraction_micro']['precision']==.5
    assert r['extraction_micro']['recall']==.5
    assert r['accuracy']==.5
    assert r['macro_f1']==.25
    assert r['per_class']['Missing']['support']==1
    assert r['confusion_matrix']['Missing']['Unverified']==1
