from backend.services.experience_alignment import requirement,compare

def test_numeric_experience_comparison():
    text='Minimum 2+ years of professional experience in backend development.'
    assert requirement(text)['minimum_years']==2
    assert compare(text,{})['status']=='needs_clarification'
    assert compare(text,{'Relevant experience years':'0'})['status']=='below_stated_minimum'
    assert compare(text,{'Relevant experience years':'2'})['status']=='meets_stated_minimum'
    assert compare(text,{'Relevant experience years':'-1'})['status']=='needs_clarification'

def test_ranges_preferences_and_non_experience():
    assert requirement('3-5 years of experience')['minimum_years']==3
    assert requirement('2+ years experience preferred')['kind']=='preferred'
    assert requirement('Bachelor degree; Python required') is None
    assert requirement('Up to 2 years experience') is None
