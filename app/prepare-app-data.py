from pathlib import Path
from PIL import Image
from pypdf import PdfReader
import json,logging
logging.getLogger('pypdf').setLevel(logging.ERROR)
root=Path(__file__).resolve().parent
sources=[
 {'id':'rema','name':'REMA 1000','label':'REMA 1000','region':'Nasjonal avis','dates':'7.–12. des.','ends':'2026-12-12','source':'https://www.rema.no/kampanjer/','publication':'https://api.etilbudsavis.dk/v2/catalogs/-ISC4rOd','pdf':'pdfs/rema.pdf','format':'PDF satt sammen av 27 originale avissider fra kjedens publiseringsleverandør.','color':'#0649a4'},
 {'id':'kiwi','name':'KIWI','label':'KIWI','region':'Hentet med postnummer 0150','dates':'Uke 50','ends':'2026-12-13','source':'https://kiwi.no/filer/c294abb031caf4c610912ada1924aabfb61485b1','pdf':'pdfs/kiwi.pdf','format':'Original PDF fra KIWI.','color':'#278300'},
 {'id':'extra','name':'Extra','label':'Extra','region':'Regional utgave: Øst','dates':'7.–13. des.','ends':'2026-12-13','source':'https://kundeavis.coop.no/aviser/extra/ost/ost-50.pdf','pdf':'pdfs/extra.pdf','format':'Original PDF fra Coop.','color':'#e41233'},
 {'id':'meny','name':'MENY','label':'MENY','region':'Publisert standardutgave','dates':'6.–12. des.','ends':'2026-12-12','source':'https://kundeavis.meny.no/','pdf':'pdfs/meny.pdf','format':'Original PDF lastet ned fra MENYs avisleser.','color':'#a61925'},
 {'id':'spar','name':'SPAR / EUROSPAR','label':'SPAR','region':'Riksutgave · hentet med 0150','dates':'Uke 50','ends':'2026-12-13','source':'https://spar.no/filer/24a4c13a961a5e78459cdb7343801ca885f46adf','pdf':'pdfs/spar.pdf','format':'Original PDF fra SPAR.','color':'#d30d20'},
]
for source in sources:
    source['pages']=len(PdfReader(root/source['pdf']).pages)
    source['cover']=f"assets/{source['id']}/cover.jpg"
    source['pageDimensions']=[]
    for number in range(1,source['pages']+1):
        page_file=root/f"assets/{source['id']}/{number:02d}.jpg"
        if not page_file.exists():raise ValueError(f'Missing page {source["id"]} {number}')
        with Image.open(page_file) as page_image:source['pageDimensions'].append(list(page_image.size))

# Rectangles are documented extracts from original flyer pages, not generated images.
# Coordinates are fractions of the page. Prices and conditions are checked visually.
offers=[
 {'id':'chicken','chain':'rema','name':'Kyllingfilet','brand':'Solvinge','pack':'750 g','price':109.90,'unitPrice':'146,53 kr/kg','category':'dinner','page':15,'box':[.045,.135,.505,.387],'ends':'12. des.','note':'Førpris 138,00 kr.','amount':'kr/pk'},
 {'id':'salmon','chain':'kiwi','name':'Laksefilet','brand':'Lerøy, med skinn','pack':'650 g','price':149.00,'unitPrice':'229,23 kr/kg','category':'dinner','page':13,'box':[.61,.243,.975,.584],'ends':'31. des.','note':'Ekstra presset pris til 31. desember, ifølge avisen.','amount':'kr/pk'},
 {'id':'pork','chain':'rema','name':'Ytrefilet av svin','brand':'Urtemarinert','pack':'400 g','price':69.90,'unitPrice':'174,75 kr/kg','category':'dinner','page':4,'box':[.055,.30,.365,.565],'ends':'12. des.','note':'Førpris 79,90 kr.','amount':'kr/pk'},
 {'id':'fishcakes','chain':'rema','name':'Hjertefiskekaker','brand':'Gode hav','pack':'700 g','price':59.90,'unitPrice':'85,57 kr/kg','category':'dinner','page':15,'box':[.055,.65,.505,.927],'ends':'12. des.','note':'Pris fra ukens kundeavis.','amount':'kr/pk'},
 {'id':'pinne','chain':'kiwi','name':'Pinnekjøtt','brand':'First Price, urøkt lam','pack':'Ca. 1,2 kg','price':199.00,'unitPrice':'199,00 kr/kg','category':'dinner','page':2,'box':[.028,.244,.48,.58],'ends':'Uke 50','note':'Kilopris. Pakkeprisen avhenger av faktisk vekt.','amount':'kr/kg'},
 {'id':'pizza','chain':'rema','name':'Grandiosa Original','brand':'Orkla Foods Norge','pack':'575 g','price':29.90,'unitPrice':'52,00 kr/kg','category':'dinner','page':1,'box':[.025,.575,.355,.925],'ends':'12. des.','note':'Førpris 39,90 kr.','amount':'kr/pk'},
 {'id':'clementines','chain':'extra','name':'Klementiner','brand':'Løsvekt','pack':'Pr. kg','price':19.90,'unitPrice':'19,90 kr/kg','category':'produce','page':2,'box':[.03,.55,.975,.953],'ends':'13. des.','note':'Regional avis: Øst. Førpris 39,90 kr.','amount':'kr/kg'},
 {'id':'cabbage','chain':'kiwi','name':'Rød- og hodekål','brand':'Gartner','pack':'Pr. kg','price':9.90,'unitPrice':'9,90 kr/kg','category':'produce','page':1,'box':[.655,.645,.975,.935],'ends':'Uke 50','note':'Pris fra ukens kundeavis.','amount':'kr/kg'},
 {'id':'bread','chain':'rema','name':'Håndverkbrød','brand':'Mesterbakeren','pack':'600–680 g','price':39.90,'unitPrice':'58,68–66,50 kr/kg','category':'basics','page':1,'box':[.645,.575,.97,.925],'ends':'12. des.','note':'Utvalgte brød. Førpris 42,90–58,90 kr.','amount':'kr/stk'},
 {'id':'coffee','chain':'rema','name':'Friele Frokostkaffe','brand':'Friele','pack':'250 g','price':39.90,'unitPrice':'159,60 kr/kg','category':'other','page':1,'box':[.385,.59,.63,.925],'ends':'12. des.','note':'Pris fra ukens kundeavis.','amount':'kr/pk'},
]
target=root/'assets'/'offers';target.mkdir(exist_ok=True)
for offer in offers:
    image=Image.open(root/f"assets/{offer['chain']}/{offer['page']:02d}.jpg")
    offer['bounds']=offer.pop('box')
    w,h=image.size;box=tuple(round(v*(w if i%2==0 else h)) for i,v in enumerate(offer['bounds']))
    crop=image.crop(box);crop.thumbnail((600,600));crop.save(target/f"{offer['id']}.jpg",quality=90)
    offer['image']=f"assets/offers/{offer['id']}.jpg"
coverage={}
catalogs=[]
for catalog_file in sorted((root/'expanded-catalog').glob('*.json')):
    additions=json.loads(catalog_file.read_text(encoding='utf-8'))
    if not isinstance(additions,list):raise ValueError(f'Expected an offer array in {catalog_file.name}')
    catalogs.append(additions)
for catalog_file in sorted((root/'coverage-catalog').glob('*.json')):
    catalog=json.loads(catalog_file.read_text(encoding='utf-8'))
    if not isinstance(catalog,dict) or 'offers' not in catalog:raise ValueError(f'Invalid coverage catalog: {catalog_file.name}')
    catalogs.append([dict(offer,flyerOnly=True) for offer in catalog['offers']])
    coverage[catalog_file.stem]=catalog
seen={offer['id'] for offer in offers}
for additions in catalogs:
    for offer in additions:
        if offer['id'] in seen:raise ValueError(f'Duplicate offer ID: {offer["id"]}')
        publication=next((s for s in sources if s['id']==offer['chain']),None)
        if not publication or not 1<=offer['page']<=publication['pages']:raise ValueError(f'Invalid source page: {offer["id"]}')
        if offer['category'] not in {'dinner','basics','produce','other'}:raise ValueError(f'Invalid category: {offer["id"]}')
        if offer.get('price') is None:
            if not offer.get('offerLabel'):raise ValueError(f'Missing offer terms: {offer["id"]}')
        elif not isinstance(offer['price'],(int,float)) or offer['price']<=0:raise ValueError(f'Invalid price: {offer["id"]}')
        if not (root/offer['image']).is_file():raise ValueError(f'Missing product image: {offer["id"]}')
        if (offer.get('price') is not None and not offer.get('amount')) or not offer.get('pack') or not offer.get('ends'):raise ValueError(f'Missing purchase conditions: {offer["id"]}')
        bounds=offer.get('bounds',[])
        if len(bounds)!=4 or not 0<=bounds[0]<bounds[2]<=1 or not 0<=bounds[1]<bounds[3]<=1:raise ValueError(f'Invalid flyer bounds: {offer["id"]}')
        seen.add(offer['id']);offers.append(offer)
by_id={offer['id']:offer for offer in offers}
for catalog in coverage.values():
    for ident,changes in catalog.get('overrides',{}).items():
        if ident not in by_id or set(changes)-{'bounds'}:raise ValueError(f'Invalid coverage override: {ident}')
        bounds=changes.get('bounds',[])
        if len(bounds)!=4 or not 0<=bounds[0]<bounds[2]<=1 or not 0<=bounds[1]<bounds[3]<=1:raise ValueError(f'Invalid override bounds: {ident}')
        by_id[ident].update(changes)

payload={'retrieved':'2026-12-07','area':'Oslo / Østlandet','sources':sources,'offers':offers,'coverage':{chain:{'reviewedPages':catalog.get('reviewedPages',[]),'skipped':catalog.get('skipped',[])} for chain,catalog in coverage.items()}}
(root/'data.js').write_text('window.MATKUPP_DATA = '+json.dumps(payload,ensure_ascii=False,indent=2)+';\n',encoding='utf-8')
(root/'sources.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
print(f'Prepared {len(sources)} publications, {sum(s["pages"] for s in sources)} original pages, {len(offers)} checked offers.')
