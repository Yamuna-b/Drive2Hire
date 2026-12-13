from backend.services.job_detail_lookup import matching_facts,identity
from backend.services.job_facts import metadata
import json

def document(url,same=None):
    return '<script type="application/ld+json">'+json.dumps({'@type':'JobPosting','url':url,'sameAs':same or [],'title':'Engineer','hiringOrganization':{'name':'Fixture'},'jobLocation':{'address':{'addressLocality':'Chennai','addressCountry':'India'}},'description':'Experience: 2+ years required.'})+'</script>'
def test_same_vacancy_only():
    url='https://www.linkedin.com/jobs/view/123/'
    assert matching_facts(document(url),url,'Fixture','Engineer')['location']=='Chennai, India'
    assert matching_facts(document('https://www.linkedin.com/jobs/view/456/'),url,'Fixture','Engineer') is None
    assert matching_facts(document('https://careers.example.test/job/abc',[url]),url,'Fixture','Engineer')
    assert matching_facts(document(url),url,'Different employer','Engineer') is None
    assert matching_facts(document(url),url,'Fixture','Another title') is None

def test_job_query_identifiers_not_discarded():
    assert identity('https://careers.example.test/job?id=1')!=identity('https://careers.example.test/job?id=2')
    assert identity('https://badlinkedin.com/jobs/view/123')!=identity('https://www.linkedin.com/jobs/view/123')

def test_recover_explicit_facts_from_description():
    result=metadata('Location: Chennai\nExperience: 2+ years of experience\nFull-time, hybrid role\nSalary: INR 6-8 LPA')
    assert result['location']=='Chennai'
    assert result['experience']
    assert result['salary']=='INR 6-8 LPA'
    assert result['work_mode'].lower()=='hybrid'
