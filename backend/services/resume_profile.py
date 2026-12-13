"""Transparent grouping of detected skills and explicitly headed resume sections."""
import re

GROUPS = {
    'Programming languages': 'Python|Java|JavaScript|TypeScript|C|C++|C#|Go|Ruby|PHP|Swift|Kotlin|Rust|R|Scala|SQL',
    'Frontend': 'HTML|CSS|React|React.js|Angular|Vue|Vue.js|Next.js|Bootstrap|Tailwind CSS|Svelte',
    'Backend and APIs': 'FastAPI|Django|Flask|Node.js|Express|Spring|Spring Boot|ASP.NET|GraphQL|REST APIs|REST',
    'Databases': 'PostgreSQL|MySQL|MongoDB|SQLite|Redis|Oracle|Firebase|SQL Server',
    'Cloud and DevOps': 'AWS|Azure|Google Cloud|GCP|Docker|Kubernetes|Git|GitHub|Jenkins|Linux|Terraform|CI/CD',
    'Data and machine learning': 'Machine Learning|Deep Learning|TensorFlow|PyTorch|Pandas|NumPy|Scikit-learn|Power BI|Tableau|Data Analysis|NLP',
    'Professional skills': 'Communication|Teamwork|Leadership|Problem Solving|Collaboration|Time Management|Agile|Scrum',
}
HEADINGS = {
    'summary':'summary|profile|professional summary|career objective|objective|about me',
    'education':'education|academic qualifications|academic background|educational qualifications',
    'experience':'experience|work experience|professional experience|employment|internships|internship experience',
    'projects':'projects|academic projects|personal projects|technical projects|project experience',
    'certifications':'certifications|certificates|courses|certifications and courses',
    'achievements':'achievements|awards|awards and achievements|honors',
    'skills':'skills|technical skills|technologies|skills and technologies|core competencies',
}

def organize_resume(text, skills):
    categories={}
    lookup={name.casefold():group for group,names in GROUPS.items() for name in names.split('|')}
    for skill in skills:
        categories.setdefault(lookup.get(skill.casefold(),'Other detected skills'),[]).append(skill)
    sections={};current=None
    for line in text.splitlines():
        clean=line.strip()
        heading=re.sub(r'\s+',' ',clean.rstrip(':').strip()).casefold().replace('&','and')
        found=next((key for key,patterns in HEADINGS.items() if heading in patterns.split('|')),None)
        if found:
            current=found
            sections.setdefault(current,[])
        elif current and clean:
            sections[current].append(clean)
    return {'skill_categories':categories,'resume_sections':{key:'\n'.join(lines) for key,lines in sections.items() if lines},'grouping_scope':'Skills are detected mentions, not verified proficiency. Sections require recognizable headings; missing sections are not invented.'}
