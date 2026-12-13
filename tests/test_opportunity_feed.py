from datetime import datetime,timezone,timedelta
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from backend.db.database import Base
from backend.models.opportunity_index import OpportunitySource,IndexedOpportunity
from backend.opportunity_worker import apply_snapshot
from backend.services.opportunity_matching import match

def facts(id='1'):
    return {'id':id,'title':'Python Developer Intern','company':'Fixture','location':'Remote','description':'Python SQL required','url':'https://example.test/job/'+id,'mode':'handoff'}

def test_evidence_distinctions_and_unknown():
    state={'masterProfile':{'skills':['Python'],'roles':'Python developer'}}
    a=match(facts(),state);assert a['category']=='needs_clarification';assert not a['reasons']
    state['githubRepos']=[{'language':'Python'}]
    b=match(facts(),state);assert b['category']=='worth_considering';assert 'language signal' in b['reasons'][0]
    state['githubRepos']=[{'language':'Python','unavailable':True}]
    assert not match(facts(),state)['reasons']
    assert match({**facts(),'title':'Senior Python Developer'},state) is None
    state['masterProfile']['location']='Chennai'
    assert match(facts(),state) is not None

def test_snapshot_identity_revision_and_retirement():
    engine=create_engine('sqlite://');Base.metadata.create_all(engine)
    with Session(engine) as db:
        now=datetime.now(timezone.utc);source=OpportunitySource(id='greenhouse:fixture',provider='greenhouse',board='fixture',next_due=now,failures=0);db.add(source)
        apply_snapshot(db,source,[facts('1'),facts('2')],now);db.commit()
        assert db.query(IndexedOpportunity).count()==2
        old=db.get(IndexedOpportunity,'greenhouse:fixture:1').revision
        apply_snapshot(db,source,[{**facts('1'),'description':'Python React'}],now+timedelta(minutes=30));db.commit()
        assert db.get(IndexedOpportunity,'greenhouse:fixture:2').active
        assert old!=db.get(IndexedOpportunity,'greenhouse:fixture:1').revision
        apply_snapshot(db,source,[facts('1')],now+timedelta(hours=2));db.commit()
        assert not db.get(IndexedOpportunity,'greenhouse:fixture:2').active
        apply_snapshot(db,source,[facts('2')],now+timedelta(hours=3));db.commit()
        assert db.get(IndexedOpportunity,'greenhouse:fixture:2').active
        assert db.query(IndexedOpportunity).count()==2


def test_saved_filters_match_only_requested_jobs():
    state={'masterProfile':{'skills':['Python']},'jobFilters':{'job_type':'internship','work_mode':'remote','experience':'entry'}}
    assert match(facts(),state) is not None
    assert match({**facts(),'title':'Python Developer','employment_type':'Full-time'},state) is None
    assert match({**facts(),'location':'Chennai','description':'Python SQL required'},state) is None
    state['jobFilters']={'experience':'senior'}
    assert match({**facts(),'title':'Senior Python Developer'},state) is not None
    assert match(facts(),state) is None


def test_feed_uses_existing_resume_profile_without_application_confirmation():
    for item in ['Python',{'name':'Python'},{'skill_name':'Python'}]:
        state={'userSkills':[item]}
        result=match(facts(),state)
        assert result is not None
        assert result['matched_skills']==['Python']
    assert match({**facts(),'title':'Sales Representative','description':'Sales experience'}, {'userSkills':['Python']}) is None

def test_confirmed_project_descriptions_are_used_in_discovery():
    result=match(facts(),{'masterProfile':{'skills':['Python'],'projects':['Python data tool']}})
    assert result and any('saved project description' in reason for reason in result['reasons'])


def test_multiple_city_choices_and_indian_city_aliases():
    state={'userSkills':['Python'],'jobFilters':{'location':'Bengaluru, Chennai'}}
    assert match({**facts(),'location':'Bangalore, India'},state)
    assert match({**facts(),'location':'Chennai, India'},state)
    assert match({**facts(),'location':'Pune, India'},state) is None
    assert match(facts(),state) is None
    state['jobFilters']['location']='Delhi NCR'
    assert match({**facts(),'location':'Gurgaon, India'},state)
    state['jobFilters']['location']='Remote'
    assert match(facts(),state)
    state={'userSkills':['Python'],'masterProfile':{'location':'Chennai'},'jobFilters':{'location':''}}
    assert match({**facts(),'location':'Pune'},state)


def test_role_checklist_is_or_matching_without_generic_developer_leak():
    state={'userSkills':['Python'],'jobFilters':{'roles':'Frontend Developer, Python Developer'}}
    assert match({**facts(),'title':'Front-end Engineer'},state)
    assert match(facts(),state)
    assert match({**facts(),'title':'Java Developer'},state) is None


def test_fast_catalog_prefilter_preserves_boundary_matching():
    from backend.services.opportunity_matching import requirements,SKILL_PATTERNS
    for description in ['Python SQL JavaScript required','JavaScript does not contain a Java word','C++ and React, PostgreSQL with AWS','Not a JavaScriptDeveloper token; Pythonista is different','python Python PYTHON']:
        expected=sorted({canonical for _,pattern,canonical in SKILL_PATTERNS if pattern.search(description)})
        assert requirements(description)==expected
