from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess
import logging
logging.getLogger('pypdf').setLevel(logging.ERROR)
from pypdf import PdfReader
from PIL import Image
root=Path(__file__).resolve().parent
def render(path):
    key=path.stem.replace('-pdf','')
    target=root/'assets'/key;target.mkdir(parents=True,exist_ok=True)
    stamp=str(path.stat().st_size)+' '+str(path.stat().st_mtime_ns)
    if (target/'source-stamp.txt').exists() and (target/'source-stamp.txt').read_text()==stamp:return f'{key}: already rendered'
    subprocess.run(['pdftoppm','-jpeg','-jpegopt','quality=83','-scale-to','1500',str(path),str(target/'page')],check=True,capture_output=True)
    pages=sorted(target.glob('page-*.jpg'))
    for source in pages:
        number=int(source.stem.split('-')[-1]);destination=target/f'{number:02d}.jpg'
        if source!=destination:source.replace(destination)
    pages=sorted(target.glob('[0-9][0-9].jpg'))
    image=Image.open(pages[0]);image.thumbnail((380,540));image.save(target/'cover.jpg',quality=83)
    doc=PdfReader(path)
    text='\n\n'.join(f'=== PAGE {i+1} ===\n'+(page.extract_text() or '') for i,page in enumerate(doc.pages))
    (root/'research'/f'{key}-text.txt').write_text(text,encoding='utf-8')
    (target/'source-stamp.txt').write_text(stamp)
    return f'{key}: rendered {len(pages)} pages; cover {image.size}'
with ThreadPoolExecutor(max_workers=3) as pool:
    for result in pool.map(render,[p for p in sorted((root/'pdfs').glob('*.pdf')) if p.name!='kiwi-pdf.pdf']):print(result)
