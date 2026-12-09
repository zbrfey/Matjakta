from PIL import Image, ImageOps, ImageDraw
from pathlib import Path
import json
P=Path(__file__).resolve().parents[1]
rows=[]
def add(chain,slug,name,brand,pack,price,unit,cat,page,box,ends=None,note=''):
    ident=f'expand-{chain}-{slug}'
    if ends is None: ends='12. des.' if chain=='rema' else '13. des.'
    if page in [14,15] and chain=='kiwi':
        ends='31. des.'
        note='Priskutt ut året, som oppgitt i overskriften på avissiden. Oppgitt varepris; 15 % KIWI PLUSS-bonus kommer i tillegg.'
    original=Image.open(P/'assets'/chain/f'{page:02}.jpg')
    bounds=[round(value/(original.width if i%2==0 else original.height),6) for i,value in enumerate(box)]
    image=original.crop(box)
    image.thumbnail((600,600),Image.Resampling.LANCZOS)
    image.save(P/'assets/offers'/f'{ident}.jpg',quality=85)
    rows.append(dict(id=ident,chain=chain,name=name,brand=brand,pack=pack,price=price,unitPrice=unit,category=cat,page=page,ends=ends,note=note,amount='kr/kg' if pack in ['Løsvekt','Pris per kg'] else 'kr/stk' if pack=='1 stk' else 'kr/pk',image=f'assets/offers/{ident}.jpg',bounds=bounds))
add('rema','kremflote','Kremfløte 37 %','Tine','3 dl',17.9,'59,67 kr/l','basics',3,(60,470,455,985),note='Førpris 27,90 kr.')
add('rema','meierismor','Meierismør','Tine','500 g',44.9,'89,80 kr/kg','basics',3,(205,995,890,1370),note='Førpris 61,40 kr.')
add('rema','risgrot','Risgrøt','Fjordland','970 g',29.9,'30,82 kr/kg','dinner',3,(910,470,1345,1370),note='Førpris 54,90 kr.')
add('rema','couscous','Couscous','REMA 1000','500 g',23.9,'47,80 kr/kg','basics',4,(555,630,940,995))
add('rema','crispi-mix','Crispi Mix','BAMA','175 g',29.9,'166,11 kr/kg','produce',4,(1000,630,1375,995))
add('rema','tzatziki','Tzatziki','REMA 1000','250 g',34.9,'139,60 kr/kg','basics',4,(550,1010,940,1365))
add('rema','klasetomat','Klasetomat','BAMA','500 g',39.9,'79,80 kr/kg','produce',4,(1000,1010,1375,1365))
add('rema','mandelpotet','Mandelpotet','BAMA','1 kg',29.9,'29,90 kr/kg','produce',5,(230,605,680,995))
add('rema','bearnaisesaus','Bearnaisesaus','Toro','28 g',12.5,'446,43 kr/kg','basics',5,(100,1000,465,1370))
add('rema','brokkolini','Brokkolini','BAMA','200 g',39.9,'199,50 kr/kg','produce',5,(500,1040,895,1370))
add('rema','klementiner','Klementiner','BAMA','Løsvekt',19.9,'19,90 kr/kg','produce',6,(70,310,715,990),note='10 % Æ-bonus på fersk frukt og grønt kommer i tillegg.')
add('rema','bringebaer','Bringebær','BAMA','125 g',29.9,'239,20 kr/kg','produce',6,(750,310,1375,990),note='10 % Æ-bonus på fersk frukt og grønt kommer i tillegg.')
add('rema','avocado','Avocado moden 2-pk','BAMA','320 g',29.9,'93,44 kr/kg','produce',6,(70,1050,715,1740),note='10 % Æ-bonus på fersk frukt og grønt kommer i tillegg.')
add('rema','rosenkal','Rosenkål','BAMA','400 g',19.9,'49,75 kr/kg','produce',6,(750,1050,1375,1740),note='Vekt 400 g er synlig på pakken. 10 % Æ-bonus på fersk frukt og grønt kommer i tillegg.')
add('rema','kalrot','Kålrot','BAMA','Løsvekt',8.9,'8,90 kr/kg','produce',8,(260,265,1335,990),note='10 % Æ-bonus på fersk frukt og grønt kommer i tillegg.')
add('rema','hodekal','Hodekål','BAMA','Løsvekt',9.9,'9,90 kr/kg','produce',8,(60,1020,705,1740),note='10 % Æ-bonus på fersk frukt og grønt kommer i tillegg.')
add('rema','rodkal','Rødkål','BAMA','Løsvekt',9.9,'9,90 kr/kg','produce',8,(735,1020,1335,1740),note='10 % Æ-bonus på fersk frukt og grønt kommer i tillegg.')
add('rema','lutefisk','Lutefisk helside','REMA 1000','Pris per kg',199,'199,00 kr/kg','dinner',11,(70,310,760,1930))
add('rema','bacon','Ternet bacon 2-pk','Nordfjord','250 g',42.9,'171,60 kr/kg','dinner',11,(785,310,1375,810))
add('rema','ertestuing','Ertestuing','BAMA','600 g',34.9,'58,17 kr/kg','dinner',11,(800,825,1375,1370))
add('kiwi','kornbrod','Kornbrød','Bakerens Utvalgte','680 g',29.9,'43,97 kr/kg','basics',11,(20,345,480,880),note='Førpris 46,90 kr.')
add('kiwi','surdeigsbrod','Grovt surdeigsbrød','Bakerens Utvalgte','660 g',29.9,'45,30 kr/kg','basics',11,(505,340,970,880),note='Førpris 46,90 kr.')
add('kiwi','spelt-solsikke','Spelt- og solsikkebrød','Bakerens Utvalgte','580 g',24.9,'42,93 kr/kg','basics',11,(20,885,495,1390),note='Førpris 38,90 kr.')
add('kiwi','speltbrod','Speltbrød','Bakerens Utvalgte','530 g',22.9,'43,21 kr/kg','basics',11,(505,885,970,1390),note='Førpris 34,90 kr.')
add('kiwi','mandelpoteter','Mandelpoteter','Gartner','2 kg',19.9,'9,95 kr/kg','produce',14,(20,360,480,875))
add('kiwi','sma-poteter','Små gule poteter','Gartner','900 g',19.9,'22,11 kr/kg','produce',14,(500,360,980,875))
add('kiwi','spisskal','Rød/grønn spisskål','Gartner','1 stk',16.9,'','produce',15,(20,360,495,875))
add('kiwi','kalrot','Kålrot','Gartner','Løsvekt',8.9,'8,90 kr/kg','produce',15,(500,360,980,875))
add('kiwi','purre','Purre','Gartner','Løsvekt',27.9,'27,90 kr/kg','produce',15,(325,880,655,1390))
add('kiwi','gulrot','Gulrot','Gartner','750 g',19.9,'26,53 kr/kg','produce',15,(655,885,980,1390))
add('kiwi','kokte-mandelpoteter','Kokte mandelpoteter uten skall','Grønn&Frisk','1 kg',29.9,'','dinner',18,(20,395,330,925))
add('kiwi','ertestuing','Ertestuing','Grønn&Frisk','400 g',19.9,'49,75 kr/kg','dinner',18,(20,1000,330,1390))
add('kiwi','kalrotstappe','Kålrotstappe','Grønn&Frisk','400 g',21.9,'54,75 kr/kg','dinner',18,(655,1000,980,1390))
add('kiwi','egg','Egg','First Price','18 stk / 1,062 kg',59.9,'56,40 kr/kg','basics',24,(350,820,655,1390))
add('kiwi','brokkolitopper','Brokkolitopper, fryst','Eldorado','450 g',12.9,'28,67 kr/kg','produce',30,(320,700,650,1045),note='Prissjekk, gjelder til og med 13. desember.')
add('kiwi','erter','Erter, fryst','First Price','350 g',8.9,'25,43 kr/kg','produce',30,(645,700,980,1045),note='Prissjekk, gjelder til og med 13. desember.')
add('kiwi','aspargesbonner','Aspargesbønner, fryst','Eldorado','300 g',11.9,'39,67 kr/kg','produce',30,(320,1060,655,1375),note='Prissjekk, gjelder til og med 13. desember.')
add('kiwi','graddost','Gräddost, skivet','Arla','125 g',29.9,'239,20 kr/kg','basics',9,(645,345,980,875))
add('kiwi','julebrunost','Julebrunost, krydret','Tine','500 g',49.9,'99,80 kr/kg','basics',9,(25,900,530,1390))
add('kiwi','edamer','Edamer ost','Tine','850 g',138,'162,35 kr/kg','basics',9,(535,900,980,1390))
(P/'expanded-catalog/rema-kiwi.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# A contact sheet for visual crop QA.
for chain in ['rema','kiwi']:
    selected=[r for r in rows if r['chain']==chain]
    sheet=Image.new('RGB',(1250,1080),'#e9e9e9'); d=ImageDraw.Draw(sheet)
    for i,r in enumerate(selected):
        im=ImageOps.contain(Image.open(P/r['image']),(240,235))
        x=(i%5)*250;y=(i//5)*270
        sheet.paste(im,(x+(240-im.width)//2,y+20));d.text((x+4,y+2),r['id'].replace('expand-',''),fill='black')
    sheet.save(P/'expanded-catalog'/f'rema-kiwi-crops-{chain}.jpg',quality=90)
print({c:len([r for r in rows if r['chain']==c]) for c in ['rema','kiwi']})

