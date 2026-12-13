"""Deterministic, dependency-free Word resume from explicitly confirmed facts."""
import base64,hashlib,re
from io import BytesIO
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
from xml.sax.saxutils import escape
MIME='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
def clean(value):return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]','',str(value))
def build_resume(master,email,skills):
    paragraphs=[];plain=[]
    def paragraph(value,style=None):
        value=clean(value);plain.append(value)
        props=f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ''
        paragraphs.append('<w:p>'+props+'<w:r><w:t xml:space="preserve">'+escape(value)+'</w:t></w:r></w:p>')
    paragraph(master['name'],'Title')
    # Demo placeholders must never become application contact addresses.
    if email and not email.endswith('@guest.invalid'):paragraph(email)
    paragraph('Education','Heading1')
    for line in master['education'].splitlines():paragraph(line)
    if skills:
        paragraph('Skills','Heading1');paragraph(', '.join(skills))
    if master.get('projects'):
        paragraph('Projects','Heading1')
        for project in master['projects']:
            for line in project.splitlines():paragraph(line)
    document='<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'+''.join(paragraphs)+'<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080"/></w:sectPr></w:body></w:document>'
    styles='''<?xml version="1.0" encoding="UTF-8"?><w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri"/><w:sz w:val="22"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="100"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style><w:style w:type="paragraph" w:styleId="Title"><w:name w:val="Title"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/><w:color w:val="000000"/></w:rPr></w:style><w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/><w:basedOn w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="100"/></w:pPr><w:rPr><w:b/><w:sz w:val="24"/><w:color w:val="000000"/></w:rPr></w:style></w:styles>'''
    parts={'[Content_Types].xml':'<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/></Types>', '_rels/.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>', 'word/document.xml':document,'word/styles.xml':styles,'word/_rels/document.xml.rels':'<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>'}
    stream=BytesIO()
    with ZipFile(stream,'w') as archive:
        for path,value in parts.items():
            info=ZipInfo(path,date_time=(2026,1,1,0,0,0));info.compress_type=ZIP_DEFLATED;archive.writestr(info,value.encode('utf-8'))
    raw=stream.getvalue()
    return {'filename':'Drive2Hire-resume.docx','content':'\n'.join(plain),'mime_type':MIME,'bytes_base64':base64.b64encode(raw).decode(),'sha256':hashlib.sha256(raw).hexdigest(),'format_version':1}
