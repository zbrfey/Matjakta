import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
offers = []

def add(chain, slug, page, box, name, brand, pack, price, unit, category, amount='kr/pk', note='', ends=None):
    ident = f'expand-{chain}-{slug}'
    original = Image.open(ROOT / f'assets/{chain}/{page:02}.jpg')
    bounds = [round(value/(original.width if i%2==0 else original.height),6) for i,value in enumerate(box)]
    img = original.crop(box).convert('RGB')
    img.thumbnail((600, 600), Image.Resampling.LANCZOS)
    img.save(ROOT / f'assets/offers/{ident}.jpg', quality=85, optimize=True)
    offers.append(dict(id=ident, chain=chain, name=name, brand=brand, pack=pack, price=price,
                       unitPrice=unit, category=category, page=page,
                       ends=ends or ('12. des.' if chain == 'meny' else 'Uke 50'),
                       note=note or ('Gjelder 6.–12. desember 2026.' if chain == 'meny' else 'SPAR riksutgave, uke 50. Hentet med postnummer 0150.'),
                       amount=amount, image=f'assets/offers/{ident}.jpg', bounds=bounds))

add('meny','evergood',1,(35,1090,312,1417),'Evergood kaffe','Evergood','250 g / kapsler, stort utvalg',39.90,'159,60 kr/kg / 3,99 kr/stk','basics',note='6.–12. desember. Stort utvalg kaffe og kapsler; førpris 49,90–74,90 kr.')
add('meny','mandelpotet',2,(35,205,308,534),'Kokte mandelpoteter','Grønn & Frisk','1 kg, sous vide',29.90,'','produce')
add('meny','julepolse',2,(35,560,308,981),'Julepølse','Gilde','400 g, kokt',34.90,'87,25 kr/kg','dinner',note='6.–12. desember. Førpris 54,90 kr.')
add('meny','medisterkaker',2,(15,1015,307,1458),'Grove rå medisterkaker','MENY','6 stk / 390 g',44.90,'115,13 kr/kg','dinner',note='6.–12. desember. Førpris 61,90 kr.')
add('meny','medisterdeig',2,(323,1143,588,1458),'Nykvernet medisterdeig','Fra kjøttdisken','Pr. kg',89,'89,00 kr/kg','dinner','kr/kg','6.–12. desember. Kilopris; faktisk kjøpsbeløp avhenger av vekt. Førpris 145,00 kr.')
add('meny','ribbe-varm',2,(650,580,1137,1124),'Nystekt ribbe','Fra MENYs kjøkken','Pr. hg',29.90,'299,00 kr/kg','dinner','kr/hg','6.–12. desember. Pris per 100 g; faktisk kjøpsbeløp avhenger av vekt. Førpris 33,90 kr/hg.')
add('meny','tynnribbe',2,(842,1144,1137,1458),'Tynnribbe','Jæren Smak','Ca. 3 kg, fryst',229,'229,00 kr/kg','dinner','kr/kg','6.–12. desember. Kilopris; pakkeprisen avhenger av faktisk vekt. Førpris 279,00 kr/kg.')
add('meny','lutefisk',3,(300,340,858,1112),'Lutefisk av skrei','Fra fiskedisken','Pr. kg',269,'269,00 kr/kg','dinner','kr/kg','6.–12. desember. Kan ikke kombineres med Fisketirsdag. Kilopris; faktisk kjøpsbeløp avhenger av vekt. Førpris 349,00 kr/kg.')
add('meny','poteter-utvalg',3,(874,1060,1143,1460),'Poteter','Bjertnæs & Hoel','500–1500 g, Morene / Polka / Perlepotet',29.90,'19,93–59,80 kr/kg','produce')
add('meny','kissabel',5,(35,181,768,777),'Epler Kissabel','Cevita','650 g / 4-pk',29.90,'46,00 kr/kg','produce')
add('meny','klementiner',5,(780,180,1139,507),'Klementiner','Cevita','Løsvekt, import',19.90,'19,90 kr/kg','produce','kr/kg','6.–12. desember. Kilopris; faktisk kjøpsbeløp avhenger av vekt.')
add('meny','mango',5,(780,518,1139,779),'Mango','Cevita','Import, pr. stk',29.90,'','produce','kr/stk')
add('meny','parer',5,(410,791,773,1109),'Pærer Eden Gold','Cevita','450 g / 3-pk, import',29.90,'66,40 kr/kg','produce')
add('meny','tomater',5,(40,1130,398,1458),'Mini plommetomat','Azura','1 kg, import',49.90,'','produce')
add('meny','flotepoteter',5,(410,1130,773,1458),'Fløtepoteter med hvitløk','Grønn & Frisk','1,2 kg',59.90,'49,92 kr/kg','produce')
add('meny','kalrotstappe',5,(780,1130,1139,1458),'Kålrotstappe','Grønn & Frisk','1 kg',39.90,'','produce')

dec31 = 'Trykte priser inkluderer 30 % rabatt. Tilbudet gjelder t.o.m. 31.12.2026, ifølge siden.'
add('spar','croissanter',2,(60,780,392,1104),'Croissanter','Jacobs Utvalgte','6 × 60 g',39.13,'','basics',note=dec31,ends='31. des.')
add('spar','rokt-orret',2,(690,742,1003,1112),'Røkt ørret','Jacobs Utvalgte','100 g',53.13,'','basics',note=dec31,ends='31. des.')
add('spar','oksekraft',2,(403,1110,665,1380),'Oksekraft','Jacobs Utvalgte','250 ml',39.13,'','basics',note=dec31,ends='31. des.')
add('spar','sennep',2,(696,1120,1005,1383),'Grov sennep','Jacobs Utvalgte','180 g',27.93,'','basics',note=dec31,ends='31. des.')
add('spar','kalkun',3,(55,612,607,1365),'Kalkun lårstek','Prior','700 g, urtekrydret',99,'141,43 kr/kg','dinner',note='SPAR riks, uke 50. Førpris 159,00 kr.')
add('spar','druer',3,(624,608,1004,1365),'Druer, stenfrie','Cevita','500 g, røde / Autumn Crisp',29.90,'59,80 kr/kg','produce')
add('spar','klementiner',4,(65,108,700,738),'Klementiner','Cevita','Løsvekt, pr. kg',19.90,'19,90 kr/kg','produce','kr/kg','SPAR riks, uke 50. Kilopris; faktisk kjøpsbeløp avhenger av vekt.')
add('spar','avokado',4,(65,725,1009,1368),'Avokado','Eat Me','6-pk',49.90,'','produce')
add('spar','blabar',5,(65,77,515,649),'Blåbær','Cevita','400 g',59.90,'149,75 kr/kg','produce')
add('spar','kissabel',5,(555,91,995,651),'Epler Kissabel','Cevita','4-pk',39.90,'','produce')
add('spar','ambrosia',5,(65,687,994,1081),'Epler Ambrosia','Cevita','6-pk',39.90,'','produce')
add('spar','parer',5,(65,1085,992,1367),'Pærer Eden Gold','Cevita','3-pk',39.90,'','produce')
add('spar','gulrot',6,(90,82,980,470),'Gulrot','Gartner','750 g',19.90,'26,53 kr/kg','produce')
add('spar','tomater',6,(523,488,981,976),'Miniplommetomater','Azura','1 kg',59.90,'','produce')
add('spar','poteter',6,(60,982,998,1377),'Poteter, et utvalg','Gartner / Bjertnæs & Hoel','400–1500 g',29.90,'19,93–74,75 kr/kg','produce')
add('spar','salat',7,(60,157,1004,796),'Salat','Onna','110 g, Big Butter / Kjekkas Grønn Eikeblad',39.90,'362,73 kr/kg','produce')

(ROOT / 'expanded-catalog/meny-spar.json').write_text(json.dumps(offers, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'Wrote {len(offers)} verified offers: ' + ', '.join(f'{c}={sum(o["chain"] == c for o in offers)}' for c in ['meny','spar']))
