import base64,hashlib
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from backend.services.application_resume import build_resume

def test_resume_is_deterministic_factual_and_unicode_safe():
    master={'name':'மாணவர் & Student','education':'B.E. <Computer Science>','projects':['SQL project\nBuilt queries & reports.']}
    first=build_resume(master,'student@example.test',['SQL','Python'])
    assert first==build_resume(master,'student@example.test',['SQL','Python'])
    raw=base64.b64decode(first['bytes_base64']);assert hashlib.sha256(raw).hexdigest()==first['sha256']
    with ZipFile(BytesIO(raw)) as package:
        for name in package.namelist():ET.fromstring(package.read(name))
        root=ET.fromstring(package.read('word/document.xml'))
        text='\n'.join(n.text or '' for n in root.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))
    assert text==first['content'];assert master['name'] in text;assert 'SQL project' in text
    assert 'student@example.test' in text;assert 'AWS' not in text
    assert master['projects']==['SQL project\nBuilt queries & reports.']
    changed=build_resume(master,'student@example.test',['Python','SQL'])
    assert changed['sha256']!=first['sha256']

def test_guest_placeholder_not_in_resume():
    document=build_resume({'name':'Local Demo','education':'Student','projects':[]},'demo-123@guest.invalid',['Python'])
    assert '@guest.invalid' not in document['content']
