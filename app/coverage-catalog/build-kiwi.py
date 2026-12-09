from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
import json, re, unicodedata
P=Path(__file__).resolve().parents[1]
OUT=P/'coverage-catalog';OUT.mkdir(exist_ok=True)
rows=[];overrides={};counts={}
existing={r['id']:r for r in json.loads((P/'sources.json').read_text(encoding='utf-8-sig'))['offers'] if r['chain']=='kiwi' and not r.get('flyerOnly')}
def add(page,slug,name,brand,pack,price,unit,category,box,amount='kr/pk',ends='13. des.',note='',label=None,old=None):
    bounds=[round(box[i]/(1000 if i%2==0 else 1500),6) for i in range(4)]
    counts[page]=counts.get(page,0)+1
    if old:
        assert old in existing
        overrides[old]={'bounds':bounds};return
    if page in [14,15,16]:
        ends='31. des.';note='Priskutt ut året. '+note
    if category=='produce' and page in [1,14,15,16,17]:
        note+=' 15 % KIWI PLUSS Trumf-bonus kommer i tillegg; oppgitt varepris er før bonus.'
    ident=f'coverage-kiwi-p{page:02}-{slug}'
    im=Image.open(P/'assets/kiwi'/f'{page:02}.jpg').crop(box);im.thumbnail((600,600),Image.Resampling.LANCZOS);im.save(P/'assets/offers'/f'{ident}.jpg',quality=82)
    r=dict(id=ident,chain='kiwi',name=name,brand=brand,pack=pack,price=price,unitPrice=unit,category=category,page=page,ends=ends,note=note.strip(),amount=amount if price is not None else '',image=f'assets/offers/{ident}.jpg',bounds=bounds)
    if price is None:r['offerLabel']=label or 'Se pris i butikken'
    rows.append(r)
def grid(page,items,cols=3,top=360,mid=900,bottom=1390):
    for i,item in enumerate(items):
        row=i//cols; col=i%cols
        left=20+col*(960//cols);right=20+(col+1)*(960//cols)
        y0=top if row==0 else mid;y1=mid if row==0 else bottom
        slug,name,brand,pack,price,unit,category,*extras=item
        kw=extras[0] if extras else {}
        add(page,slug,name,brand,pack,price,unit,category,(left,y0,right,y1),**kw)
# Cover: five distinct advertised products, plus the explicit bonus promotion.
add(1,'ribbe','Tynnribbe svin','Gilde','Ca. 2,8 kg, naturell',169,'169,00 kr/kg','dinner',(25,395,365,920),'kr/kg',note='Kilopris; pakkepris avhenger av faktisk vekt.')
add(1,'klementiner','Klementiner','','Løsvekt',19.9,'19,90 kr/kg','produce',(575,640,975,950),'kr/kg')
add(1,'julebrus','Julebrus uten sukker','Unil','1,5 l',8.9,'5,93 kr/l','other',(25,945,295,1390),note='Pant kommer i tillegg.')
add(1,'pinnekjott','Pinnekjøtt urøkt fra Oppdal','Folkets','Ca. 1,8 kg',279,'279,00 kr/kg','dinner',(300,945,655,1410),'kr/kg',note='Kilopris; pakkepris avhenger av faktisk vekt.')
add(1,'cabbage','Rød-/hodekål','Gartner','Pris per kg',9.9,'9,90 kr/kg','produce',(655,1000,980,1395),'kr/kg',old='cabbage')
add(1,'bonus','Fersk frukt og grønt – KIWI PLUSS','','Utvalgte varianter',None,'','produce',(90,190,485,315),label='15 % Trumf-bonus',note='Krever KIWI PLUSS. Bonus, ikke direkte prisavslag.')
grid(2,[('firstprice','Pinnekjøtt urøkt lam','First Price','Ca. 1,2 kg',199,'199,00 kr/kg','dinner',{'old':'pinne','amount':'kr/kg'}),('folkets','Pinnekjøtt urøkt Oppdal','Folkets','Ca. 1,8 kg',279,'279,00 kr/kg','dinner',{'amount':'kr/kg'})],2,360,865)
add(2,'gilde','Pinnekjøtt røkt/urøkt','Gilde','Ca. 1,5 kg, kappet',359,'359,00 kr/kg','dinner',(30,875,975,1390),'kr/kg',note='Felles kilopris for de to viste variantene.')
# Shared price circles on page 3 apply to each vertical group of variants.
for col,data in enumerate([('gilde','Pinnekjøtt lammebog røkt/urøkt','Gilde','Ca. 1,5 kg',369),('vossakjot','Pinnekjøtt/-steik urøkt','Vossakjøt','Ca. 1,6–1,8 kg',389),('stranda','Pinnekjøtt/-bog','Stranda','Ca. 1,5 kg',399)]):
    slug,name,brand,pack,price=data;add(3,slug,name,brand,pack,price,f'{price},00 kr/kg','dinner',(20+col*320,420,340+col*320,1410),'kr/kg',note='Felles kilopris for variantene i denne kolonnen.')
grid(4,[('vilje','Tynnribbe svin','Vilje, fra Prima Jæren','Ca. 3 kg, fryst',199,'199,00 kr/kg','dinner',{'amount':'kr/kg'}),('gilde-fryst','Ribbe svin','Gilde','Ca. 3 kg, rutet svor, fryst',99,'99,00 kr/kg','dinner',{'amount':'kr/kg'}),('firstprice-fryst','Tynnribbe svin','First Price','Ca. 3,6 kg, fryst',59,'59,00 kr/kg','dinner',{'amount':'kr/kg'}),('gilde','Tynnribbe svin','Gilde','Ca. 2,8 kg, naturell',169,'169,00 kr/kg','dinner',{'amount':'kr/kg'}),('folkets','Tynnribbe svin','Folkets','Ca. 3 kg, krydret',119,'119,00 kr/kg','dinner',{'amount':'kr/kg'}),('firstprice-krydret','Tynnribbe svin','First Price','Ca. 2,3 kg, krydret',99,'99,00 kr/kg','dinner',{'amount':'kr/kg'})],top=390,mid=905,bottom=1410)
grid(5,[('ribbenstek','Ribbenstek svin','Folkets, Stekt Perfekt','Ca. 1,3 kg',149,'149,00 kr/kg','dinner',{'amount':'kr/kg'}),('medister-gilde','Medisterkaker','Gilde','800 g',73.9,'92,38 kr/kg','dinner'),('medister-folkets','Medisterkaker','Folkets','800 g',49.9,'62,38 kr/kg','dinner'),('medisterdeig','Medisterdeig','Folkets','400 g',37.9,'94,75 kr/kg','dinner'),('vossakorv','Vossakorv','Gilde','350 g',19.9,'56,86 kr/kg','dinner'),('julepolse','Julepølse kokt','Gilde','400 g',29.9,'74,75 kr/kg','dinner')],mid=900)
add(6,'hjemmelaget-kal','Hjemmelaget surkål/rødkål','Nora','450 g',17.9,'39,78 kr/kg','dinner',(20,355,490,880))
add(6,'surkal','Surkål','Nora','450 g',7.9,'17,56 kr/kg','dinner',(495,370,940,880))
for i,d in enumerate([('saus','Viltsaus/fløtesaus/sjysaus/brun saus','Toro','Utvalgte poser',6.9,'','basics'),('agurker','Pariseragurker i skiver','Nora','580 g',19.9,'71,07 kr/kg','basics'),('sennep','Grov sennep','Idun','275 g',19.9,'72,36 kr/kg','basics')]):
    add(6,*d[:1],*d[1:],(15+i*325,900,340+i*325,1390),note='Kilopris som trykt i avisen.' if i==1 else '')
grid(7,[('leroy','Lutefisk midtstykke','Lerøy','Ca. 1,25 kg',229,'229,00 kr/kg','dinner',{'amount':'kr/kg'}),('fiskemannen','Lutefisk helside','Fiskemannen','Ca. 1,2 kg',179,'179,00 kr/kg','dinner',{'amount':'kr/kg'}),('firstprice','Lutefisk i stykker','First Price','Ca. 800 g',99,'99,00 kr/kg','dinner',{'amount':'kr/kg'})],top=295,mid=880)
add(7,'bacon-folkets','Bacon ternet av bog','Folkets','2 × 125 g',49.9,'199,60 kr/kg','dinner',(35,920,535,1390))
add(7,'lutefiskbacon','Lutefiskbacon i biter','First Price','250 g',29.9,'119,60 kr/kg','dinner',(555,880,950,1390))
add(8,'julesylte','Julesylte rund','Gilde','Ca. 350 g, bit',299,'299,00 kr/kg','dinner',(25,355,870,870),'kr/kg')
add(8,'orret','Ørret røkt skivet','Fiskemannen','100 g',46.9,'469,00 kr/kg','dinner',(30,885,475,1390))
add(8,'laks','Laks røkt halvside','Fiskemannen','500 g, bit',149,'298,00 kr/kg','dinner',(495,880,930,1390))
add(9,'dovre','Camembert/Brie','Dovre, Tine','150 g',34.9,'232,67 kr/kg','basics',(20,370,325,880))
add(9,'selbu','Selbu Blå','Tine','150 g',34.9,'232,67 kr/kg','basics',(325,435,655,880))
for old in ['expand-kiwi-graddost','expand-kiwi-julebrunost','expand-kiwi-edamer']:
    r=existing[old];box=tuple(round(v*(1000 if i%2==0 else 1500)) for i,v in enumerate(r['bounds']));add(9,'',r['name'],'','',0,'','basics',box,old=old)
for i,d in enumerate([('ribberull','Ribberull','Grilstad','250 g',49.9,'199,60 kr/kg'),('julesylte','Julesylte','Grilstad','250 g',69.9,'279,60 kr/kg'),('juleskinke','Juleskinke','Grilstad','250 g',69.9,'279,60 kr/kg'),('roastbiff','Roastbiff','Gilde','200 g',59.9,'299,50 kr/kg')]):
    slug,name,brand,pack,price,unit=d;add(10,slug,name,brand,pack,price,unit,'basics',(15+i*245,350,250+i*245,900))
add(10,'delikatesse','Skinke/porchetta/krydderskinke','Folkets','100 g',29.9,'299,00 kr/kg','basics',(20,930,555,1420))
add(10,'julestek','Julestek','Gilde','180 g',49.9,'277,22 kr/kg','basics',(555,910,960,1410))
for old in ['expand-kiwi-kornbrod','expand-kiwi-surdeigsbrod','expand-kiwi-spelt-solsikke','expand-kiwi-speltbrod']:
    r=existing[old];box=tuple(round(v*(1000 if i%2==0 else 1500)) for i,v in enumerate(r['bounds']));add(11,'',r['name'],'','',0,'','basics',box,old=old)
grid(12,[('juleskinke','Juleskinke røkt på flis','Gilde','Ca. 1,1 kg',199,'199,00 kr/kg','dinner',{'amount':'kr/kg'}),('juletallerken','Juletallerken','Fersk&Ferdig','490 g',99,'202,04 kr/kg','dinner'),('peppes','Peppes Pizza Triple Meat','Peppes','570 g, fryst',39.9,'70,00 kr/kg','dinner',{'ends':'31. des.','note':'Ekstra presset pris helt fram til 31. desember.'}),('salame','Salame Milano','Folkets','80 g',39.9,'498,75 kr/kg','basics'),('serrano','Jamón Serrano','Folkets','80 g',39.9,'498,75 kr/kg','basics'),('prosciutto','Prosciutto Crudo','Folkets','70 g',39.9,'570,00 kr/kg','basics')],top=390,mid=920)
grid(13,[('majones','Ekte majones','Mills','3-pk / 495 g',39.9,'80,61 kr/kg','basics',{'note':'Billig partivare.'}),('spekeskinke','Spekeskinke','Stranda','300 g',99,'330,00 kr/kg','basics',{'note':'Billig partivare.'}),('laks','Laksefilet med skinn','Lerøy','650 g',149,'229,23 kr/kg','dinner',{'old':'salmon'}),('flatbrod','Flatbrød','Mors Hjemmebakte','520 g',38.9,'74,81 kr/kg','basics',{'ends':'31. des.','note':'Ekstra presset pris helt fram til 31. desember.'}),('risgrot','Risgrøt snarkokt','Toro','148 g',24.9,'168,24 kr/kg','basics'),('julegrot','Julegrøt','Fjordland','350 g',29.9,'85,43 kr/kg','dinner')],top=375,mid=910,bottom=1410)
# Produce pages: keep existing IDs and fill every remaining tile.
for page,ids in [(14,['expand-kiwi-mandelpoteter','expand-kiwi-sma-poteter']),(15,['expand-kiwi-spisskal','expand-kiwi-kalrot','expand-kiwi-purre','expand-kiwi-gulrot']),(18,['expand-kiwi-kokte-mandelpoteter','expand-kiwi-ertestuing','expand-kiwi-kalrotstappe']),(24,['expand-kiwi-egg']),(30,['expand-kiwi-brokkolitopper','expand-kiwi-erter','expand-kiwi-aspargesbonner'])]:
    for old in ids:
        r=existing[old];box=tuple(round(v*(1000 if i%2==0 else 1500)) for i,v in enumerate(r['bounds']));add(page,'',r['name'],'','',0,'',r['category'],box,old=old)
for i,d in enumerate([('rodbeter','Rødbeter','500 g',27.9,'55,80 kr/kg'),('betemiks','Betemiks','550 g',27.9,'50,73 kr/kg'),('rotmiks','Rotmiks','1 kg',27.9,'')]):
    slug,name,pack,price,unit=d;add(14,slug,name,'Gartner',pack,price,unit,'produce',(20+i*320,915,340+i*320,1390))
add(15,'kinakal','Kinakål','Gartner','1 stk',19.9,'','produce',(20,880,325,1390),'kr/stk')
grid(16,[('rodkal','Rødkål','Gartner','Pris per kg',9.9,'9,90 kr/kg','produce',{'amount':'kr/kg'}),('hodekal','Hodekål','Gartner','Pris per kg',9.9,'9,90 kr/kg','produce',{'amount':'kr/kg'}),('rosenkal','Rosenkål','Gartner','400 g',19.9,'49,75 kr/kg','produce'),('rodlok','Rødløk','Gartner','2 stk, strømpe',16.9,'8,45 kr/stk','produce')],2,395,880)
grid(17,[('klementiner-los','Klementiner','','Løsvekt',19.9,'19,90 kr/kg','produce',{'amount':'kr/kg'}),('klementiner-pose','Klementiner','First Price','1 kg',14.9,'','produce'),('salat','Sprø salat/blanding','Bjørtnes&Hoel','80 g',19.9,'248,75 kr/kg','produce'),('urter','Urter i minipotte','Gartner','1 stk',19.9,'','produce',{'amount':'kr/stk'})],2,350,880,bottom=1410)
for page,box in [(17,(270,75,920,285)),(18,(270,75,920,285))]:
    add(page,'bonus','Fersk frukt og grønt – KIWI PLUSS','','Utvalgte varianter',None,'','produce',box,label='15 % Trumf-bonus',note='Krever KIWI PLUSS. Bonus, ikke direkte prisavslag.')
add(18,'flotepotet-stor','Fløtepotet med hvitløk','Grønn&Frisk','1,2 kg',39.9,'33,25 kr/kg','dinner',(335,405,650,920))
add(18,'flotepotet-liten','Fløtepotet med hvitløk','Grønn&Frisk','500 g',27.9,'55,80 kr/kg','dinner',(655,435,980,920))
add(18,'kalrotstappe-stor','Kålrotstappe','Grønn&Frisk','1 kg',39.9,'','dinner',(335,925,650,1390))
add(19,'roser','Roser','','10 stk',99,'9,90 kr/stk','other',(20,340,450,835),note='Finnes i de fleste KIWI-butikker. 7 dagers rosegaranti vist.')
add(19,'bukett','Favorittbukett','','1 bukett',199,'','other',(465,350,980,835),'kr/bukett',note='Finnes i de fleste KIWI-butikker.')
for i,d in enumerate([('julestjerne','Julestjerne','12 cm, rød, flergrenet',49.9),('mosekrans','Mosekrans','1 stk',179),('barkrans','Barkrans','1 stk',199)]):
    slug,name,pack,price=d;add(19,slug,name,'',pack,price,'','other',(20+i*320,875,340+i*320,1390),'kr/stk',note='Finnes i de fleste KIWI-butikker.')
add(20,'evergood500','Evergood kaffe','Evergood','500 g, filtermalt/hele bønner',77.9,'155,80 kr/kg','basics',(110,345,875,875),ends='31. des.',note='Ekstra presset pris helt fram til 31. desember.')
add(20,'evergood250','Evergood kaffe','Evergood','250 g, filtermalt/kokmalt',39.9,'159,60 kr/kg','basics',(110,875,875,1390),ends='31. des.',note='Ekstra presset pris helt fram til 31. desember.')
grid(21,[('grandiosa','Pizza Grandiosa Original','Grandiosa','575 g, fryst',29.9,'52,00 kr/kg','dinner'),('cocacola','Coca-Cola Zero','Coca-Cola','6 × 1,5 l',89,'9,89 kr/l','other',{'note':'Pant kommer i tillegg. Billig partivare.'}),('stratos','Stratos sjokolade','Nidar','150–185 g, assortert',29.9,'161,62–199,33 kr/kg','other',{'ends':'31. des.','note':'Ekstra presset pris helt fram til 31. desember.'}),('freia','Freia sjokolade','Freia','150–200 g, assortert',29.9,'149,50–199,33 kr/kg','other',{'ends':'31. des.','note':'Ekstra presset pris helt fram til 31. desember.'})],2,385,960)
add(22,'potetgull','Potetgull','Maarud','240–250 g, assortert',24.9,'99,60–103,75 kr/kg','other',(25,415,975,870),ends='31. des.',note='Ekstra presset pris helt fram til 31. desember.')
add(22,'is','Premium fløteis','Hennig-Olsen','0,8–0,85 l',69.9,'82,24–87,38 kr/l','other',(25,875,975,1390),ends='31. des.',note='Ekstra presset pris helt fram til 31. desember.')
grid(23,[('julebrus-unil','Julebrus uten sukker','Unil','1,5 l',8.9,'5,93 kr/l','other',{'note':'Pant kommer i tillegg.'}),('julebrus-sylte','Rudolf & Nissens julebrus uten sukker','Oskar Sylte','1,5 l',18.9,'12,60 kr/l','other',{'note':'Pant kommer i tillegg.'}),('appelsinjuice','Appelsinjuice ferskpresset med/uten fruktkjøtt','Cevita','1 l',39.9,'','other',{'note':'Pant kommer i tillegg.'})],top=350,mid=960)
add(23,'hamar-julebrus','Hamar julebrus uten sukker','Hamar','6 × 0,33 l',79,'39,90 kr/l','other',(100,975,785,1390),note='Pant kommer i tillegg.')
grid(24,[('sylte-halv','Sylte halv rund','First Price','Ca. 450 g',169,'169,00 kr/kg','basics',{'amount':'kr/kg'}),('sylte-skiver','Sylte i skiver','First Price','200 g',34.8,'174,00 kr/kg','basics'),('juleskinke','Juleskinke kokt med svor','First Price','Ca. 1 kg',119,'119,00 kr/kg','dinner',{'amount':'kr/kg'})],top=340,mid=815)
add(24,'rodbeter-agurk','Rødbeter/agurk i skiver','First Price','490 g',17.9,'55,08–63,93 kr/kg','basics',(20,820,350,1390),amount='kr/glass',note='Kiloprisintervall som trykt i avisen.')
add(24,'rosenkal','Rosenkål fryst','First Price','600 g',17.9,'29,83 kr/kg','produce',(670,870,980,1390))
add(25,'vossakorv','Vossakorv','First Price','350 g',19.9,'56,86 kr/kg','dinner',(25,430,500,870))
add(25,'julepolse','Julepølse','First Price','400 g',24.9,'62,25 kr/kg','dinner',(505,430,990,870))
for i,d in enumerate([('sursild','Sursild','1 kg',39.9,''),('tyttebaer','Tyttebærsyltetøy','960 g',39.9,'41,56 kr/kg'),('surkal','Surkål','450 g',5.9,'13,11 kr/kg')]):
    slug,name,pack,price,unit=d;add(25,slug,name,'First Price',pack,price,unit,'basics',(20+i*320,910,340+i*320,1390))
beer_note='Pant kommer i tillegg. Alkoholfritt øl.'
grid(26,[('clausthaler','Clausthaler Original alkoholfritt','Clausthaler','0,33 l, boks',7.9,'23,94 kr/l','other',{'note':beer_note}),('santa','Santa Clausthaler alkoholfritt','Clausthaler','0,33 l, boks',7.9,'23,94 kr/l','other',{'note':beer_note}),('munkholm','Munkholm Original alkoholfritt','Munkholm','0,33 l, boks',7.9,'23,94 kr/l','other',{'note':beer_note}),('radler','Clausthaler Radler Lemon/Radler Lite Pear','Clausthaler','0,33 l, boks',7.9,'23,94 kr/l','other',{'note':beer_note}),('vorterol','Vørterøl alkoholfritt','','0,33 l, boks',7.9,'23,94 kr/l','other',{'note':beer_note}),('juleol','Munkholm juleøl alkoholfritt','Munkholm','0,33 l, boks',7.9,'23,94 kr/l','other',{'note':beer_note})],top=370,mid=875,bottom=1410)
grid(27,[('sukker','Sukker','Eldorado','1 kg',32.9,'','basics'),('melis','Melis','Eldorado','500 g',13.9,'27,80 kr/kg','basics'),('kokesjokolade','Kokesjokolade lys/mørk','Eldorado','100 g',14.9,'149,00 kr/kg','basics'),('melange','Melange margarin','Mills','500 g',36.9,'73,80 kr/kg','basics'),('marsipan','Marsipan','Eldorado','500 g',19.9,'39,80 kr/kg','basics'),('grot ris'.replace(' ',''),'Geisha grøtris','Toro','800 g',14.9,'18,62 kr/kg','basics')],top=370,mid=890)
add(28,'laban','Labans Nissefest','Nidar','350 g',39.9,'114,00 kr/kg','other',(50,390,460,860))
add(28,'julemarsipan','Julemarsipan','Nidar','193 g, marsipan og sjokolade',39.9,'206,74 kr/kg','other',(510,390,950,860))
for i,d in enumerate([('juleskum','Juleskum','Cloetta','200 g',19.9,'99,50 kr/kg'),('supermix','Supermix Jul','Brynild','220 g',44.9,'204,09 kr/kg'),('stardust','Stardust','Haribo','170 g',19.9,'117,06 kr/kg')]):
    slug,name,brand,pack,price,unit=d;add(28,slug,name,brand,pack,price,unit,'other',(25+i*325,920,350+i*325,1390))
add(30,'pommes','Pommes frites fryst','First Price','1,2 kg',23.9,'19,92 kr/kg','dinner',(20,695,315,1045))
add(30,'brokkoliblanding','Brokkoliblanding fryst','First Price','500 g',15.9,'31,80 kr/kg','produce',(20,1060,335,1370))
add(30,'lapskaus','Lapskausblanding fryst','First Price','800 g',14.9,'18,63 kr/kg','produce',(655,1060,980,1370))
add(31,'bleier-bonus','Bleieavtale','Libero / Pampers / Vilje','Bleiepakker',None,'','other',(20,20,985,410),label='50 % Trumf-bonus',note='Krever digital avtale med KIWI PLUSS. Gjelder Libero, Pampers og Vilje bleiepakker. Bonus på hver pakke, ikke direkte prisavslag.')
add(31,'hygiene-bonus','Bind-, tampong- og truseinnleggsavtale','','Alle bind-, tampong- og truseinnleggspakker',None,'','other',(20,20,985,410),label='50 % Trumf-bonus',note='Krever digital avtale med KIWI PLUSS. Bonus på hver pakke, ikke direkte prisavslag.')
add(31,'nedpriset-gront','Nedpriset frukt og grønt – Fortsatt God','','Utvalgte varer i butikk',None,'','produce',(20,475,985,865),label='Se nedsatt pris i butikken',note='Restemattips og nedpriset frukt og grønt. Ingen fast pris eller rabattprosent oppgitt i avisen.')
# Source prices cross a few column boundaries; use complete product/price regions.
fixes={
'coverage-kiwi-p13-spekeskinke':(335,375,625,880),
'coverage-kiwi-p13-risgrot':(335,910,615,1410),
'coverage-kiwi-p13-julegrot':(615,910,980,1410),
'coverage-kiwi-p21-freia':(445,960,980,1390),
}
for r in rows:
    if r['id'] in fixes:
        box=fixes[r['id']];r['bounds']=[round(v/(1000 if i%2==0 else 1500),6) for i,v in enumerate(box)]
        im=Image.open(P/'assets/kiwi'/f"{r['page']:02}.jpg").crop(box);im.thumbnail((600,600),Image.Resampling.LANCZOS);im.save(P/r['image'],quality=82)
    if r['id']=='coverage-kiwi-p21-stratos':r['bounds']=[0.02,0.64,0.44,0.926667]
    if r['id']=='coverage-kiwi-p31-bleier-bonus':r['bounds']=[0.02,0.025,0.27,0.267]
    if r['id']=='coverage-kiwi-p31-hygiene-bonus':r['bounds']=[0.275,0.025,0.58,0.267]
overrides['salmon']={'bounds':[0.61,0.25,0.98,0.587]}
result={'offers':rows,'overrides':overrides,'reviewedPages':list(range(1,32)),'skipped':[{'page':29,'reason':'Informasjon om KIWI prissjekk; ingen særskilt vare eller tilbudsflis.'},{'page':31,'reason':'Nederste del er generell informasjon om reseptfrie legemidler, uten særskilt produkt eller tilbud; de tre konkrete bonus-/kategoriannonsene øverst er kartlagt.'}]}
assert len(overrides)==23,(len(overrides),set(existing)-set(overrides))
assert len({r['id'] for r in rows})==len(rows)
assert all((r['price'] is not None or r.get('offerLabel')) for r in rows)
assert all(len(r['bounds'])==4 and 0<=r['bounds'][0]<r['bounds'][2]<=1 and 0<=r['bounds'][1]<r['bounds'][3]<=1 for r in rows)
(OUT/'kiwi.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Per-page outlined review sheets retain the original page and allow overlay coverage QA.
for start in range(1,32,6):
    sheet=Image.new('RGB',(1200,1200),'white');d=ImageDraw.Draw(sheet)
    for idx,page in enumerate(range(start,min(start+6,32))):
        im=Image.open(P/'assets/kiwi'/f'{page:02}.jpg');draw=ImageDraw.Draw(im)
        for r in rows:
            if r['page']==page:
                b=r['bounds'];draw.rectangle(tuple(round(v*(im.width if i%2==0 else im.height)) for i,v in enumerate(b)),outline='#ff0066',width=5)
        for ident,v in overrides.items():
            if existing[ident]['page']==page:
                b=v['bounds'];draw.rectangle(tuple(round(x*(im.width if i%2==0 else im.height)) for i,x in enumerate(b)),outline='#0066ff',width=5)
        im.thumbnail((390,575));x=idx%3*400;y=idx//3*600;sheet.paste(im,(x,y+22));d.text((x+5,y+3),f'KIWI {page}: {counts.get(page,0)} tiles',fill='black')
    sheet.save(OUT/f'kiwi-review-{start:02}.jpg',quality=87)
print('NEW',len(rows),'OVERRIDES',len(overrides),'TOTAL',len(rows)+len(overrides));print('Per-page totals',counts)
