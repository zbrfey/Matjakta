import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
offers = []

def add(slug, name, brand, pack, price, unit, category, page, amount, box, note='Regional avis: Øst. Pris fra ukens kundeavis.'):
    ident = 'expand-extra-' + slug
    original = Image.open(ROOT / 'assets' / 'extra' / f'{page:02d}.jpg')
    bounds = [round(value/(original.width if i%2==0 else original.height),6) for i,value in enumerate(box)]
    image = original.crop(box)
    image.thumbnail((600, 600), Image.Resampling.LANCZOS)
    image.convert('RGB').save(ROOT / 'assets' / 'offers' / f'{ident}.jpg', quality=85)
    offers.append(dict(id=ident, chain='extra', name=name, brand=brand, pack=pack,
        price=price, unitPrice=unit, category=category, page=page, ends='13. des.',
        note=note, amount=amount, image=f'assets/offers/{ident}.jpg', bounds=bounds))

add('grot-ris', 'Geisha grøtris', 'Toro', '800 g', 14.9, '18,63 kr/kg', 'basics', 3, 'kr/pk', (50,285,540,705))
add('surkal', 'Surkål', 'Nora', '450 g', 7.9, '17,56 kr/kg', 'dinner', 3, 'kr/pk', (545,280,1005,705))
add('julebrod', 'Julebrød', 'Coop', '500 g', 19, '38,00 kr/kg', 'basics', 3, 'kr/stk', (50,710,540,1080))
add('graddost', 'Gräddost', 'Coop', '400 g', 39.9, '99,75 kr/kg', 'basics', 3, 'kr/pk', (545,710,1005,1080))
add('juleskinke', 'Røkt juleskinke', 'Xtra', 'Med svor. Pr. kg', 119, '119,00 kr/kg', 'dinner', 3, 'kr/kg', (50,1070,540,1435))
add('labans-nissefest', 'Labans nissefest', 'Nidar', '350 g', 39.9, '114,00 kr/kg', 'other', 3, 'kr/pk', (545,1080,1005,1435))
add('kokt-julepolse', 'Kokt julepølse', 'Gilde', '400 g', 29.9, '74,75 kr/kg', 'dinner', 7, 'kr/pk', (50,330,520,865))
add('rokt-julepolse', 'Røkt julepølse', 'Gilde', '400 g', 28.9, '72,25 kr/kg', 'dinner', 7, 'kr/pk', (555,330,1005,865))
add('medisterkaker', 'Medisterkaker', 'Gilde', '800 g', 73.9, '92,38 kr/kg', 'dinner', 7, 'kr/pk', (50,875,530,1400))
add('vossakorv', 'Vossakorv', 'Gilde', 'Grov og røkt. 350 g', 19.9, '56,86 kr/kg', 'dinner', 7, 'kr/pk', (550,875,1005,1400))
add('ananas', 'Ananas', 'Frukt og grønt', 'Hel. Pr. stk', 24.9, '', 'produce', 8, 'kr/stk', (70,675,350,1390))
add('appelsiner', 'Appelsiner', 'Løsvekt', 'Pr. kg', 19.9, '19,90 kr/kg', 'produce', 8, 'kr/kg', (355,870,670,1390))
add('mandelpoteter', 'Norske mandelpoteter', 'Coop', '1,5 kg', 14.9, '9,93 kr/kg', 'produce', 8, 'kr/pk', (675,780,1005,1390))
add('brokkolini', 'Brokkolini', 'Bimi', '200 g', 29.9, '149,50 kr/kg', 'produce', 9, 'kr/pk', (175,320,900,940))
add('kalrot', 'Norsk kålrot', 'Løsvekt', 'Pr. kg', 8.9, '8,90 kr/kg', 'produce', 9, 'kr/kg', (45,945,360,1390))
add('crispisalat', 'Norsk crispisalat', 'Coop', '150 g', 24.9, '166,00 kr/kg', 'produce', 9, 'kr/pk', (390,950,660,1390))
add('snackpaprika', 'Snackpaprika', 'Coop', '300 g', 24.9, '83,00 kr/kg', 'produce', 9, 'kr/pk', (685,985,1000,1390))
add('grandiosa', 'Grandiosa Original', 'Grandiosa', '575 g', 29.9, '52,00 kr/kg', 'dinner', 17, 'kr/stk', (110,90,550,565))
add('melis', 'Melis', 'DanSukker', '500 g', 13.9, '27,80 kr/kg', 'basics', 17, 'kr/pk', (560,130,895,565))
add('kremflote', 'Kremfløte', 'Tine', '3 dl', 17.9, '59,67 kr/l', 'basics', 17, 'kr/stk', (120,575,535,977))
add('meierismor', 'Meierismør', 'Tine', 'Normalsaltet. 500 g', 44.9, '89,80 kr/kg', 'basics', 17, 'kr/pk', (565,605,950,977))
add('friele-250', 'Frokostkaffe', 'Friele', 'Filtermalt. 250 g', 39.9, '159,60 kr/kg', 'basics', 17, 'kr/pk', (120,985,480,1405))
add('friele-500', 'Frokostkaffe', 'Friele', 'Filtermalt. 500 g', 77.9, '155,80 kr/kg', 'basics', 17, 'kr/pk', (560,985,915,1405))
add('lettromme', 'Lettrømme', 'Q', '17 % fett. 300 g', 20, '66,67 kr/kg', 'basics', 22, 'kr/pk', (100,80,500,685))
add('salma-small', 'Laks loin small', 'Salma', '280 g. Pris pr. kg', 554.9, '554,90 kr/kg', 'dinner', 22, 'kr/kg', (50,690,965,1375))

(ROOT / 'expanded-catalog' / 'extra.json').write_text(json.dumps(offers, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'Wrote {len(offers)} offers')
