"""Build the deployable static site from app/ into dist/."""
from pathlib import Path
from PIL import Image
import shutil,json

root=Path(__file__).resolve().parent
source=root/'app'
target=root/'dist'
target.mkdir(parents=True,exist_ok=True)
shutil.copy2(source/'index.html',target/'index.html')
(target/'l').mkdir(exist_ok=True)
shutil.copy2(source/'l'/'index.html',target/'l'/'index.html')  # shared-list links: /l/#liste=...
data=json.loads((source/'sources.json').read_text(encoding='utf-8'))
if (target/'assets').exists():
    shutil.rmtree(target/'assets')
for file in (source/'assets').rglob('*'):
    if file.is_file() and file.suffix.lower() in {'.jpg','.js'}:
        destination=target/'assets'/file.relative_to(source/'assets')
        destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(file,destination)
# "På nett" feed exported from Datohylla (npm run online); optional.
if (source/'online.js').exists():
    shutil.copy2(source/'online.js',target/'online.js')
    if (target/'online').exists():shutil.rmtree(target/'online')
    shutil.copytree(source/'online',target/'online')
# Shops' own catalogs (scripts/import-catalog.py); optional.
if (source/'catalogs.js').exists():
    shutil.copy2(source/'catalogs.js',target/'catalogs.js')
    if (target/'catalogs').exists():shutil.rmtree(target/'catalogs')
    shutil.copytree(source/'catalogs',target/'catalogs')
# Oda.no price matches (scripts/match-oda.py); optional.
if (source/'oda.js').exists():
    shutil.copy2(source/'oda.js',target/'oda.js')
# Regional flyer editions (scripts/fetch-regions.py); optional.
if (source/'regions.js').exists():
    shutil.copy2(source/'regions.js',target/'regions.js')
    regions_data=json.loads((source/'regions.js').read_text(encoding='utf-8').removeprefix('window.MATJAKTA_REGIONS = ').rstrip(';\r\n '))
    (target/'pdfs').mkdir(exist_ok=True)
    for ed in regions_data.get('editions',{}).values():
        pdf_src=source/ed['pdf']
        if pdf_src.exists():
            shutil.copy2(pdf_src,target/ed['pdf'])
# Official Norwegian postcode -> place table (scripts/fetch-postcodes.py); optional.
if (source/'postcodes.js').exists():
    shutil.copy2(source/'postcodes.js',target/'postcodes.js')
# Extra grocery chains (scripts/fetch-extra-chains.py); optional.
if (source/'extra-chains.js').exists():
    shutil.copy2(source/'extra-chains.js',target/'extra-chains.js')
(target/'pdfs').mkdir(exist_ok=True)
for publication in data['sources']:
    destination=target/publication['pdf']
    if publication['id']=='meny':
        # Keep the print-quality original untouched. The hosted copy uses the
        # same full pages already rendered for the reader, reducing download size.
        if not destination.exists() or destination.stat().st_mtime<(source/publication['pdf']).stat().st_mtime:
            images=[Image.open(source/f'assets/meny/{number:02d}.jpg').convert('RGB') for number in range(1,publication['pages']+1)]
            images[0].save(destination,save_all=True,append_images=images[1:],resolution=150)
            for image in images:image.close()
        publication['format']='PDF optimalisert for nett fra MENYs originale avissider.'
    else:
        shutil.copy2(source/publication['pdf'],destination)
(target/'data.js').write_text('window.MATKUPP_DATA = '+json.dumps(data,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
(target/'sources.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
files=[file for file in target.rglob('*') if file.is_file()]
print(json.dumps({'files':len(files),'bytes':sum(f.stat().st_size for f in files),'largest':max(({'name':str(f.relative_to(target)),'bytes':f.stat().st_size} for f in files),key=lambda x:x['bytes']),'flyer_pages':sum(s['pages'] for s in data['sources'])}))
