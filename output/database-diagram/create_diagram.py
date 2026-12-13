from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import pypdfium2 as pdfium
ROOT=Path(__file__).resolve().parent
W,H=1700,1300
PLUM='#611b4b';CORAL='#ed8878';INK='#253047';MUTED='#596478';BORDER='#d8dce5';PANEL='#faf9fc'
pdfmetrics.registerFont(TTFont('Diagram',r'C:/Windows/Fonts/arial.ttf'))
pdfmetrics.registerFont(TTFont('DiagramBold',r'C:/Windows/Fonts/arialbd.ttf'))
c=canvas.Canvas(str(ROOT/'Drive2Hire-database-design.pdf'),pagesize=(W,H))
c.setTitle('Drive2Hire — Core Database Design')
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<rect width="100%" height="100%" fill="white"/>']
def rect(x,y,w,h,fill='white',stroke=BORDER,r=10):
    from reportlab.lib.colors import toColor as HexColor
    c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(stroke));c.setLineWidth(1.2);c.roundRect(x,H-y-h,w,h,r,stroke=1,fill=1)
    svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"/>')
def text(x,y,t,size=17,bold=False,color=INK,anchor='start'):
    from reportlab.lib.colors import toColor as HexColor
    c.setFont('DiagramBold' if bold else 'Diagram',size);c.setFillColor(HexColor(color))
    if anchor=='middle':c.drawCentredString(x,H-y,t)
    elif anchor=='end':c.drawRightString(x,H-y,t)
    else:c.drawString(x,H-y,t)
    svg.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{color}">{escape(t)}</text>')
def line(points,dashed=False,color=PLUM):
    from reportlab.lib.colors import toColor as HexColor
    c.setStrokeColor(HexColor(color));c.setLineWidth(2);c.setDash(7,5) if dashed else c.setDash()
    path=c.beginPath();path.moveTo(points[0][0],H-points[0][1])
    for x,y in points[1:]:path.lineTo(x,H-y)
    c.drawPath(path);c.setDash()
    svg.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in points)+f'" fill="none" stroke="{color}" stroke-width="2"'+(' stroke-dasharray="7 5"' if dashed else '')+'/>')
def entity(x,y,title,fields,w=420):
    h=62+len(fields)*29
    rect(x,y,w,h);rect(x,y,w,47,PLUM,PLUM,8);text(x+18,y+31,title,19,True,'white')
    for i,(key,name,kind) in enumerate(fields):
        yy=y+76+i*29
        text(x+16,yy,key,13,True,PLUM);text(x+83,yy,name,16);text(x+w-18,yy,kind,13,color=MUTED,anchor='end')
    return h
text(70,58,'Drive2Hire — Core Database Design',34,True,PLUM)
text(70,91,'Implemented relational tables and account-scoped JSON storage',18,color=MUTED)
for x,title in [(70,'ACCOUNT & EVIDENCE STATE'),(650,'APPLICATION PREPARATION & TRACKING'),(1210,'DISCOVERY & SUBMISSION GUARDS')]:
    text(x,132,title,15,True,PLUM)
entity(70,165,'users',[('PK','id','Integer'),('','name','String'),('UQ','email','String'),('','created_at','Timestamp?')])
entity(70,445,'google_identities',[('PK','subject','String'),('FK/UQ','user_id','Integer')])
entity(70,635,'auth_sessions',[('PK','token_hash','String'),('FK','user_id','Integer'),('','expires_at','Timestamp')])
entity(70,855,'user_state',[('PK/FK','user_id','Integer'),('','data','JSON'),('','version','Integer')])
entity(650,165,'application_packages',[('PK','id','String'),('FK','user_id','Integer'),('','packet','JSON'),('','content_hash','String'),('','status','String'),('','approved_hash','String?'),('','approved_until','Timestamp?'),('','confirmation','JSON?')])
entity(650,620,'applications',[('PK','id','Integer'),('FK','user_id','Integer'),('','company','String'),('','job_title','String'),('','jd_url','String?'),('','status','String?'),('','application_date','Timestamp?'),('','follow_up_date','Timestamp?'),('','interview_date','Timestamp?'),('','match_score','Integer?'),('','extracted_jd','JSON?'),('','required_skills','JSON?'),('','notes','String?'),('','created_at','Timestamp?'),('','last_updated','Timestamp?')])
entity(1210,165,'employer_submissions',[('PK','key','String'),('FK','package_id','String')])
entity(1210,500,'opportunity_sources',[('PK','id','String'),('','provider','String'),('','board','String'),('','next_due','Timestamp'),('','last_success','Timestamp?'),('','failures','Integer')])
entity(1210,875,'indexed_opportunities',[('PK','key','String'),('IDX','source_id','String'),('','facts','JSON'),('','revision','String'),('','first_seen','Timestamp'),('','last_checked','Timestamp'),('','active','Boolean')])
# Shared user ownership bus. Every branch is a declared users.id foreign key.
line([(490,260),(570,260),(650,260)])
line([(570,260),(570,935)])
for yy,label in [(505,'0..1'),(710,'0..*'),(930,'0..1')]:
    line([(570,yy),(490,yy)]);text(496,yy-10,label,13,True)
line([(570,790),(650,790)]);text(597,777,'0..*',13,True)
text(505,245,'1',13,True);text(598,247,'0..*',13,True)
# Packet to durable duplicate guard.
line([(1070,235),(1210,235)]);text(1088,222,'1',13,True);text(1160,222,'0..*',13,True)
# Public source relation is logical, not an enforced FK in the current model.
line([(1420,736),(1420,770)],True);line([(1420,836),(1420,875)],True);text(1434,759,'1',13,True);text(1434,863,'0..*',13,True)
text(1410,792,'source_id association',13,color=MUTED,anchor='middle');text(1410,813,'No declared database FK',13,color=MUTED,anchor='middle')
rect(70,1060,420,106,PANEL)
for i,t in enumerate(['data JSON: profile facts, skills, projects,','coding summaries, responses and preferences.','These are JSON contents, not separate tables.']):text(86,1089+i*26,t,15,color=MUTED)
rect(1210,320,420,122,PANEL)
for i,t in enumerate(['key identifies user + employer board + job.','Prevents a second provider submission,','including when the first outcome is uncertain.']):text(1226,350+i*27,t,14,color=MUTED)
# Legend and data boundaries.
line([(70,1210),(130,1210)]);text(143,1216,'Declared foreign key',15)
line([(430,1210),(490,1210)],True);text(503,1216,'Logical association',15)
text(790,1216,'PK primary key   FK foreign key   UQ unique   IDX indexed   ? nullable',14,color=MUTED)
text(70,1250,'Core operational schema; auxiliary and developer-only tables omitted. Job references inside packet JSON are not relational foreign keys.',15,color=MUTED)
text(70,1277,'Account passwords are not collected for Google login. Drive2Hire session tokens are stored as hashes.',15,color=MUTED)
c.save();svg.append('</svg>');(ROOT/'Drive2Hire-database-design.svg').write_text('\n'.join(svg),encoding='utf-8')
pdf=pdfium.PdfDocument(str(ROOT/'Drive2Hire-database-design.pdf'));pdf[0].render(scale=2).to_pil().save(ROOT/'Drive2Hire-database-design.png')
print('Created SVG, vector PDF, and 3400 × 2600 PNG.')

