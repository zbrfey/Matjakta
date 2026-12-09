from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import re
import requests

root=Path(__file__).resolve().parent
(root/'research').mkdir(parents=True,exist_ok=True)
(root/'pdfs').mkdir(exist_ok=True)
sources={
    'rema':'https://www.rema.no/kampanjer/',
    'kiwi':'https://kiwi.no/',
    'extra':'https://kundeavis.coop.no/aviser/extra/ost/ost-50.pdf',
    'kiwi-pdf':'https://kiwi.no/filer/567cc56322a6d58bbd1742874f8b9422e2e6d9b6',
    'spar':'https://spar.no/spar-kundeavis',
    'meny':'https://meny.no/kampanjer',
    'mattilbud':'https://apps.apple.com/no/app/mattilbud/id702243892',
}
def inspect(item):
    name,url=item
    try:
        response=requests.get(url,timeout=35)
        lines=[f'{name}: {response.status_code} {response.headers.get("content-type")} {len(response.content)} bytes']
        if response.content.startswith(b'%PDF'):
            path=root/'pdfs'/f'{name}.pdf';path.write_bytes(response.content)
            from pypdf import PdfReader
            doc=PdfReader(path)
            lines.append(f'{len(doc.pages)} pages; '+doc.pages[0].extract_text()[:1300])
        else:
            text=response.text
            (root/'research'/f'{name}.html').write_text(text,encoding='utf-8')
            hits=list(dict.fromkeys(re.findall(r'(?:https?:)?//[^\s<>"\x27\\]+',text)))
            lines.extend(u[:400] for u in hits if any(term in u.lower() for term in ['pdf','incito','tjek','etilbud','kundeavis','screenshot','mosaurus','ipaper']))
            if name!='mattilbud':
                for match in list(re.finditer(r'(?i)pdf|incito|etilbud|kundeavis',text))[:7]:lines.append(text[max(0,match.start()-100):match.end()+180])
        return '\n'.join(lines[:28])
    except Exception as error:return f'{name}: {error}'
with ThreadPoolExecutor(max_workers=5) as pool:
    for output in pool.map(inspect,sources.items()):print(output+'\n')
