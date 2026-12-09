from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import json,re,requests,html
root=Path(__file__).resolve().parent
import sys
if '--final-assets' in sys.argv:
    from PIL import Image
    from io import BytesIO
    response=requests.get('https://kundeavis.meny.no/GetPDF.ashx',timeout=60);response.raise_for_status()
    if not response.content.startswith(b'%PDF'):raise ValueError('MENY download is not PDF')
    (root/'pdfs'/'meny.pdf').write_bytes(response.content)
    print('MENY original PDF:',len(response.content),'bytes')
    pages=json.loads((root/'research'/'rema-pages.json').read_text(encoding='utf-8'))
    target=root/'assets'/'rema';target.mkdir(parents=True,exist_ok=True)
    def download_page(item):
        index,page=item;response=requests.get(page['zoom'],timeout=35);response.raise_for_status()
        image=Image.open(BytesIO(response.content)).convert('RGB')
        image.save(target/f'{index+1:02d}.jpg',quality=88)
        return image
    with ThreadPoolExecutor(max_workers=5) as pool:images=list(pool.map(download_page,enumerate(pages)))
    images[0].save(root/'pdfs'/'rema.pdf',save_all=True,append_images=images[1:],resolution=150)
    cover=images[0].copy();cover.thumbnail((380,540));cover.save(target/'cover.jpg',quality=85)
    pdf=root/'pdfs'/'rema.pdf';(target/'source-stamp.txt').write_text(str(pdf.stat().st_size)+' '+str(pdf.stat().st_mtime_ns))
    print('REMA:',len(images),'original page images saved; assembled an image-based PDF.')
    response=requests.get('https://api.etilbudsavis.dk/v2/catalogs/-ISC4rOd/offers',params={'api_key':'00jcirhrd4ic6d13phb3ggz99suzddlu'},timeout=35)
    (root/'research'/'rema-offers.json').write_text(response.text,encoding='utf-8')
    print('REMA offers:',response.status_code,response.text[:1200])
    raise SystemExit()
if '--more' in sys.argv:
    for suffix in ['pages','?include=pages']:
        url=f'https://api.etilbudsavis.dk/v2/catalogs/-ISC4rOd/{suffix}' if suffix=='pages' else 'https://api.etilbudsavis.dk/v2/catalogs/-ISC4rOd'+suffix
        response=requests.get(url,params={'api_key':'00jcirhrd4ic6d13phb3ggz99suzddlu'},timeout=35)
        (root/'research'/f'rema-{suffix.replace("?include=", "include-")}.json').write_text(response.text,encoding='utf-8')
        print('REMA',suffix,response.status_code,response.text[:600])
    response=requests.get('https://api.etilbudsavis.dk/v2/catalogs/-ISC4rOd?api_key=00jcirhrd4ic6d13phb3ggz99suzddlu',timeout=35)
    (root/'research'/'rema-detail.json').write_text(response.text,encoding='utf-8')
    data=response.json()
    print('REMA detail:',json.dumps({k:data.get(k) for k in ['id','label','page_count','pdf_url','pages']},ensure_ascii=False)[:2200])
    response=requests.get('https://squid-api.tjek.com/v2/catalogs/-ISC4rOd/download',timeout=45)
    print('REMA PDF endpoint',response.status_code,response.headers.get('content-type'),len(response.content))
    if response.content.startswith(b'%PDF'):(root/'pdfs'/'rema.pdf').write_bytes(response.content)
    for name,url in [('meny','https://kundeavis.meny.no/DownloadPDF.ashx?iPaperId=3083618')]:
        response=requests.get(url,timeout=45)
        print(name,response.status_code,response.headers.get('content-type'),len(response.content))
        if response.content.startswith(b'%PDF'):(root/'pdfs'/f'{name}.pdf').write_bytes(response.content)
    raise SystemExit()
if '--download' in sys.argv:
    jobs=[('kiwi','https://kiwi.no'+json.loads((root/'research'/'kiwi-api.json').read_text())['url']),('spar','https://spar.no'+json.loads((root/'research'/'spar-api.json').read_text())['url'])]
    for name,url in jobs:
        response=requests.get(url,timeout=45);response.raise_for_status()
        if not response.content.startswith(b'%PDF'):raise ValueError(f'{name}: not PDF')
        (root/'pdfs'/f'{name}.pdf').write_bytes(response.content)
        print(f'Downloaded {name}: {len(response.content)} bytes from {url}')
    for name,url in [('rema-filter','https://api.etilbudsavis.dk/v2/catalogs?api_key=00jcirhrd4ic6d13phb3ggz99suzddlu&dealer_ids=faa0Ym&limit=100'),('meny-site','https://kundeavis.meny.no/')]:
        response=requests.get(url,timeout=35)
        (root/'research'/f'{name}.txt').write_text(response.text,encoding='utf-8')
        if name=='rema-filter':
            try:
                print('REMA filtered:',json.dumps([{k:c.get(k) for k in ['id','label','dealer_id','run_from','run_till','page_count','pdf_url']} for c in response.json()],ensure_ascii=False))
            except Exception:print(name,response.status_code,response.text[:400])
        else:
            urls=list(dict.fromkeys(html.unescape(u) for u in re.findall(r'(?:https?:)?//[^\s<>"\x27\\]+',response.text)))
            print(name,response.status_code,*[u for u in urls if any(s in u.lower() for s in ['pdf','ipaper','publitas','sanity','meny'])][:25],sep='\n')
    raise SystemExit()
def fetch(item):
    name,url=item
    response=requests.get(url,timeout=35)
    (root/'research'/f'{name}.json').write_text(response.text,encoding='utf-8')
    return f'{name}: {response.status_code} '+response.text[:5500]
with ThreadPoolExecutor(max_workers=4) as pool:
    for result in pool.map(fetch,[
        ('kiwi-api','https://kiwi.no/api/kundeavis?postCode=0150'),
        ('meny-api','https://meny.no/api/kundeavis?postCode=0150'),
        ('spar-api','https://spar.no/api/kundeavis?postCode=0150'),
        ('rema-catalogs','https://api.etilbudsavis.dk/v2/catalogs?api_key=00jcirhrd4ic6d13phb3ggz99suzddlu'),
    ]):print(result+'\n')
text=(root/'research'/'mattilbud.html').read_text(encoding='utf-8')
start=text.find('id="product_media_phone_')
chunk=text[start:start+65000]
urls=list(dict.fromkeys(html.unescape(url) for url in re.findall(r'https://is\d-ssl\.mzstatic\.com/image/[^\s<>"\x27]+',chunk)))
print('Apple screenshot URLs:',*urls[:8],sep='\n')
if urls:
    url=urls[0].split(' ')[0]
    response=requests.get(url,timeout=30)
    if response.ok:
        (root/'research'/'mattilbud-reference.webp').write_bytes(response.content)
