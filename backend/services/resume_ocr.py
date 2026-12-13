"""Local OCR: temporary render files are removed even on failures; no cloud upload."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from fastapi import HTTPException

def read_scanned_pdf(data):
    binary=os.getenv('TESSERACT_PATH') or shutil.which('tesseract')
    if not binary:
        raise HTTPException(503,'This resume needs image reading. Install Tesseract on the backend, or upload a text PDF/DOCX.')
    import pypdfium2 as pdfium
    with TemporaryDirectory(prefix='drive2hire-ocr-') as folder:
        document=pdfium.PdfDocument(data)
        try:
            if len(document)>10:raise HTTPException(413,'Scanned resumes must have at most 10 pages.')
            texts=[]
            for index in range(len(document)):
                page=document[index]
                try:
                    if page.get_width()*page.get_height()>2000000:raise HTTPException(413,'Resume page dimensions are too large.')
                    image=page.render(scale=2).to_pil()
                    path=Path(folder)/f'page-{index}.png';image.save(path);image.close()
                    try:
                        result=subprocess.run([binary,str(path),'stdout','-l',os.getenv('OCR_LANGUAGES','eng'),'--psm','3'],capture_output=True,timeout=20,check=True)
                    except (subprocess.SubprocessError,OSError):raise HTTPException(422,'Image reading failed. Try a clearer scan or a text PDF.')
                    texts.append(result.stdout.decode('utf-8',errors='replace'))
                finally:page.close()
            return '\n'.join(texts)
        finally:document.close()
