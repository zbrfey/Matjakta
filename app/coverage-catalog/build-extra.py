"""Visually transcribed complete Extra Ost week 50 offer tiles, pages 1-35."""
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
offers = []
overrides = {}

def add(page, slug, name, brand, pack, price, box, *, unit='', cat='other', amount='kr/pk', label=None, note='', member=False, ends='13. des.', crop=None):
    ident = f'coverage-extra-p{page:02d}-{slug}'
    source = Image.open(ROOT / 'assets' / 'extra' / f'{page:02d}.jpg')
    bounds = [round(v/(source.width if i%2==0 else source.height), 6) for i,v in enumerate(box)]
    image = source.crop(crop or box)
    image.thumbnail((600,600), Image.Resampling.LANCZOS)
    image.convert('RGB').save(ROOT / 'assets' / 'offers' / f'{ident}.jpg', quality=82)
    row = dict(id=ident, chain='extra', name=name, brand=brand, pack=pack, price=price,
        unitPrice=unit, category=cat, page=page, ends=ends, amount=amount,
        note='Regional avis: Øst. '+(note or 'Pris fra ukens kundeavis.'),
        image=f'assets/offers/{ident}.jpg', bounds=bounds)
    if label: row['offerLabel'] = label
    if member: row['member'] = True
    offers.append(row)

# Distinct grouped variant offers retain the grouping printed in the flyer.
add(1,'sjokolade','Storplater','Freia / Nidar','150–200 g',29.9,(30,450,470,1030),unit='149,50–199,33 kr/kg',amount='kr/stk')
add(1,'fryste-gronnsaker','Fryste grønnsaker og poteter','Coop','250–1800 g',None,(475,35,1020,1030),cat='produce',amount='',label='40 % rabatt',note='40 % rabatt på Coop fryste grønnsaker og poteter. Utvalget kan variere fra butikk til butikk.')
add(1,'cola-zero','Coca-Cola Zero Sugar','Coca-Cola','6 × 1,5 l',89,(30,1035,540,1385),unit='9,89 kr/l',note='Partivare. Pant kommer i tillegg.')
add(1,'cola-original','Coca-Cola Original','Coca-Cola','6 × 1,5 l',99,(545,1035,1020,1385),unit='11,00 kr/l',note='Partivare. Pant kommer i tillegg.')
add(2,'jif','Utvalgt Jif','Jif','500 ml',24.9,(410,40,1020,845),amount='kr/stk',note='Utvalgte rengjøringsprodukter. Utvalget kan variere fra butikk til butikk.')
add(2,'engangsmopp','Engangsmopp','Jif','10 stk',59.9,(35,435,455,970),unit='5,99 kr/stk')
add(4,'juice','Juice / limonade','Smak*','1 l. Utvalgte varianter',None,(35,35,1020,815),label='30 % medlemsrabatt',amount='',member=True,note='Coop-medlemskupp: 30 % rabatt. Ikke-medlem: se hyllepris. Utvalget kan variere.')
add(4,'ullsokker','Ullsokker 3-pk','Janus','Barn str. 20–34 / voksen str. 36–46',129,(35,820,1020,1435),member=True,note='Coop-medlemskupp. Ikke-medlem: 299 kr. Midlertidig i sortiment.')
add(5,'brod','Utvalgte brød','Coop','Uskåret/skåret/fryst. 700/750 g',None,(30,40,1020,800),cat='basics',amount='',label='2 for 40 kr',note='Kjøp 2 for 40 kr. 1 stk 37,90–52,50 kr. Utvalget kan variere.')
add(5,'palegg-salater','Pålegg og salater','Coop','100–180 g. Utvalgte varianter',None,(30,800,1020,1435),cat='basics',amount='',label='3 for 2',note='Plukk og miks: kjøp 3, betal for 2. Den billigste spanderes. 1 stk fra 22,90–59,90 kr. Utvalget kan variere.')
add(6,'alkoholfritt','Utvalgt alkoholfritt øl','Clausthaler / Munkholm','4/6 × 0,33 l',None,(30,300,1020,1435),amount='',label='20 % rabatt',note='20 % rabatt på utvalgt alkoholfritt øl. Utvalget kan variere fra butikk til butikk.')
add(8,'klementiner','Klementiner','Løsvekt','Pr. kg',19.9,(35,305,1015,820),unit='19,90 kr/kg',cat='produce',amount='kr/kg',crop=(35,305,1015,795))
add(10,'xtra-pinnekjott','Pinnekjøtt av lam','Xtra','Røkt / urøkt. Pr. kg',199,(35,320,1015,890),unit='199,00 kr/kg',cat='dinner',amount='kr/kg')
add(10,'henriettes-pinnekjott','Pinnekjøtt av lam','Henriettes','Bøkerøkt / urøkt. Pr. kg',299,(35,890,1015,1430),unit='299,00 kr/kg',cat='dinner',amount='kr/kg')
add(11,'xtra-fryst-ribbe','Fryst tynnribbe','Xtra','Naturell. Pr. kg',59,(35,345,520,890),cat='dinner',amount='kr/kg')
add(11,'coop-fryst-ribbe','Fryst tynnribbe','Coop','Naturell. Pr. kg',69,(525,345,1015,890),cat='dinner',amount='kr/kg')
add(11,'xtra-fersk-ribbe','Fersk tynnribbe','Xtra','Krydret. Pr. kg',99,(35,895,345,1430),cat='dinner',amount='kr/kg')
add(11,'coop-krydret-ribbe','Fersk tynnribbe','Coop','Krydret. Pr. kg',119,(350,895,690,1430),cat='dinner',amount='kr/kg')
add(11,'coop-naturell-ribbe','Fersk tynnribbe','Coop','Naturell. Pr. kg',119,(695,895,1015,1430),cat='dinner',amount='kr/kg')
add(12,'klementiner-nett','Klementiner i nett','Xtra','1 kg',14.9,(40,310,525,800),cat='produce',unit='14,90 kr/kg',amount='kr/nett')
add(12,'klementiner','Klementiner','Løsvekt','Pr. kg',19.9,(530,310,1010,800),cat='produce',unit='19,90 kr/kg',amount='kr/kg')
add(12,'poteter-4kg','Norske mandelpoteter','Coop','4 kg',39.8,(40,805,525,1430),cat='produce',unit='9,95 kr/kg')
add(12,'poteter-15kg','Norske mandelpoteter','Coop','1,5 kg',14.9,(530,805,1010,1430),cat='produce',unit='9,93 kr/kg')
add(13,'ribberull','Ribberull','Gilde','170 g',33.8,(40,40,435,550),cat='basics',unit='198,82 kr/kg')
add(13,'julesylte-juleskinke','Julesylte / juleskinke','Gilde','170/180 g',49.9,(440,40,1010,550),cat='basics',unit='Fra 277,22 kr/kg')
add(13,'julebrunost','Julebrunost','Tine','Krydret. 500 g',49.9,(40,555,435,940),cat='basics',unit='99,80 kr/kg')
add(13,'edamer','Norsk Edamer','Tine','Fra Ørsta. 850 g',138,(40,945,435,1430),cat='basics',unit='162,35 kr/kg')
add(13,'cloudy-eple','Presset Cloudy Eple','Sunniva','1 l',35.9,(440,555,715,1430))
add(13,'eple-appelsin','Eple & Appelsin','Sunniva','1 l',39.9,(720,555,1010,1430))
add(14,'strandaskinke','Strandaskinke','Stranda','120/135 g',79.9,(45,370,1005,845),cat='basics',unit='Fra 591,85 kr/kg')
add(14,'julesild','Julesild 3-pk','Delikat','720 g',99,(45,850,1005,1130),cat='basics',unit='349,82 kr/kg',note='Pakningsvekt og kilopris gjengitt som trykt i avisen.')
add(14,'julepostei','Julepostei bacon','Mills','185 g',29.9,(45,1135,535,1430),cat='basics',unit='161,62 kr/kg')
add(14,'rodbetsalat','Rødbetsalat','Mills','200 g',33.4,(540,1135,1005,1430),cat='basics',unit='167,00 kr/kg')
add(15,'hvetemel','Siktet hvetemel','Regal','2 kg',19.9,(40,210,285,635),cat='basics',unit='9,95 kr/kg')
add(15,'icing-black','Writing Icing Black','Dr. Oetker','25 g',19.9,(290,210,455,635),cat='basics',unit='796,00 kr/kg')
add(15,'baking-glue','Baking Glue','Dr. Oetker','100 g',29.9,(455,210,625,635),cat='basics',unit='299,00 kr/kg',amount='kr/tube',crop=(460,210,635,635))
add(15,'glasur-lilla','Pynteglasur lilla','Dr. Oetker','125 g',26.9,(625,210,795,635),cat='basics',unit='215,20 kr/kg',amount='kr/stk',crop=(640,210,785,635))
add(15,'glasur-farger','Pynteglasur grønn / rød / hvit','Dr. Oetker','125 g',34.9,(795,210,1010,635),cat='basics',unit='279,20 kr/kg',amount='kr/stk',crop=(790,210,1010,635))
add(15,'gelehjerter','Geléhjerter','Dr. Oetker','100 g',20.9,(40,640,375,1035),cat='basics',unit='209,00 kr/kg')
add(15,'geletopper','Gelétopper','Dr. Oetker','100 g',34.9,(380,640,675,1035),cat='basics',unit='349,00 kr/kg')
add(15,'vaniljesaus','Vaniljesaus uten sukker','Piano','0,5 l',26.9,(680,640,1010,1035),cat='basics',unit='53,80 kr/l',note='Uten tilsatt sukker. Inneholder søtstoffer.')
add(15,'konditorfarger','Konditorfarger','Dr. Oetker','4 × 10 g',39.9,(40,1040,375,1430),cat='basics',unit='997,50 kr/kg')
add(15,'sugar-decorations','Sugar Decorations','Dr. Oetker','11 g',39.9,(380,1040,675,1430),cat='basics',unit='3627,27 kr/kg')
add(15,'writing-icing','Writing Icing','Dr. Oetker','76 g',43.9,(680,1040,1010,1430),cat='basics',unit='577,63 kr/kg')
add(16,'kokesjokolade-70','70 % kokesjokolade','Freia','100 g',15.9,(40,210,490,450),cat='basics',unit='159,00 kr/kg',amount='kr/stk')
add(16,'dronning','Dronning sjokolade','Freia','100 g',26.4,(40,455,490,700),cat='basics',unit='264,00 kr/kg',amount='kr/stk')
add(16,'lys-sjokolade','Lys kokesjokolade','Freia','100 g',29.9,(40,705,490,940),cat='basics',unit='299,00 kr/kg',amount='kr/stk')
add(16,'hvit-sjokolade','Hvit sjokolade','Freia','90 g',33.4,(40,945,490,1175),cat='basics',unit='371,11 kr/kg',amount='kr/stk')
add(16,'selskapssjokolade','Selskapssjokolade','Freia','100 g',34.9,(40,1180,490,1430),cat='basics',unit='349,00 kr/kg',amount='kr/stk')
add(16,'vaniljesukker','Vaniljesukker','Freia','175 g',32.9,(495,210,780,495),cat='basics',unit='188,00 kr/kg',amount='kr/stk')
add(16,'bakepulver','Bakepulver','Freia','250 g',32.9,(495,500,780,790),cat='basics',unit='131,60 kr/kg',amount='kr/stk')
add(16,'kremflote','Kremfløte','Tine','0,75 l',43.9,(785,210,1010,790),cat='basics',unit='58,53 kr/l')
add(16,'kulturmjolk','Kulturmjølk','Tine','1000 g',24.9,(495,795,730,1430),cat='basics')
add(16,'skumma-kulturmjolk','Skumma kulturmjølk','Tine','1000 g',23.9,(735,795,1010,1430),cat='basics')
add(18,'potetgull','Potetgull Classic salt','Maarud','240 g',24.9,(40,45,605,950),unit='103,75 kr/kg')
add(18,'sennep','Grov sennep','Idun','275 g',19.9,(610,45,1010,760),cat='basics',unit='72,36 kr/kg',amount='kr/glass')
add(18,'castello','Blue','Castello','150 g',23.9,(40,955,605,1430),cat='basics',unit='159,33 kr/kg',amount='kr/stk')
add(18,'ribberull','Ribberull','Gilde','100 g',19.9,(610,765,1010,1430),cat='basics',unit='199,00 kr/kg')
add(19,'julepolse','Julepølse','Xtra','400 g',24.9,(40,330,665,950),cat='dinner',unit='62,25 kr/kg')
add(19,'ribberull','Ribberull','Xtra','150 g',29.9,(670,330,1010,950),cat='basics',unit='199,33 kr/kg')
add(19,'sylte-vekt','Sylte','Xtra','Pr. kg',169,(40,955,665,1430),cat='basics',amount='kr/kg')
add(19,'sylte-pk','Sylte','Xtra','150 g',26.1,(670,955,1010,1430),cat='basics',unit='174,00 kr/kg')
add(20,'rokt-laks','Røkt laks','Xtra','Hel side. Pr. kg',229,(40,320,355,1100),cat='dinner',amount='kr/kg')
add(20,'tyttebaersyltetoy','Tyttebærsyltetøy','Xtra','940 g',39.1,(400,320,705,710),cat='basics',unit='41,60 kr/kg',amount='kr/stk')
add(20,'sursild','Sursild','Xtra','Av kryddersild. 1 kg',39.9,(710,320,1010,710),cat='basics',unit='105,00 kr/kg',amount='kr/stk',note='Pakningsvekt og kilopris gjengitt som trykt i avisen.')
add(20,'rodbeter','Rødbeter i skiver','Xtra','490 g',17.9,(400,715,705,1100),cat='basics',unit='55,08 kr/kg',amount='kr/glass',note='490 g, hvorav 325 g rødbeter. Kilopris for avrent vare.')
add(20,'agurker','Agurker i skiver','Xtra','490 g',17.9,(710,715,1010,1100),cat='basics',unit='63,93 kr/kg',amount='kr/glass',note='490 g, hvorav 280 g agurker. Kilopris for avrent vare.')
add(20,'surkal','Surkål','Xtra','450 g',5.9,(40,1105,530,1430),cat='dinner',unit='13,11 kr/kg')
add(20,'rodkal','Rødkål','Xtra','450 g',13.9,(535,1105,1010,1430),cat='dinner',unit='30,89 kr/kg')
add(21,'bodpolser','Bodpølser','Grilstad','240 g. Rødvin / elg / bacon',79,(40,345,535,1430),cat='basics',unit='329,17 kr/kg',amount='kr/stk',note='Partivare. Utvalgte varianter.')
add(21,'yoghurt','Yoghurt blåbær','Q','125 g',12.9,(540,345,1010,995),cat='basics',unit='103,20 kr/kg')
add(21,'castello','Blue','Castello','150 g',23.9,(540,1000,1010,1430),cat='basics',unit='159,33 kr/kg',amount='kr/stk')
add(22,'ertestuing','Ertestuing','Toro','Snarkokt. 164 g',17.3,(535,40,1010,690),cat='dinner',unit='34,60 kr/kg',amount='kr/pose',note='Avistilbudet oppgir 164 g og 34,60 kr/kg. Begge gjengis som trykt.')
add(23,'chokobaer','Chokobær bringebær / jordbær med hvit sjokolade','Chokobær','75/85 g',29.9,(40,80,1010,725),unit='351,76/398,67 kr/kg')
add(23,'tonic','Tonic','Schweppes','1 l',43.9,(40,605,525,1410),amount='kr/flaske',note='Pant kommer i tillegg.')
add(23,'lakrispinner','Lakrispinner','Coop','180 g',20,(530,785,1010,1410),unit='111,11 kr/kg',amount='kr/stk')
add(24,'ullsokker','Ullsokker 3-pk','Janus','Barn str. 20–34 / voksen str. 36–46',129,(55,365,475,910),member=True,note='Coop-medlemskupp. Ikke-medlem: 299 kr. Midlertidig i sortiment.')
add(24,'blender','Digital blender','Gladkokken','200 W. Kapasitet 1,5 l',599,(450,70,995,695),amount='kr/stk',member=True,note='Coop-medlemskupp. Ikke-medlem: 1199 kr. Forhåndsinnstilte programmer og Auto Clean. Midlertidig i sortiment.')
add(24,'dunpledd','Helårs dunpledd','Norsk Dun','130 × 170 cm',599,(55,715,995,1335),amount='kr/stk',member=True,note='Coop-medlemskupp. Ikke-medlem: 1198 kr. Midlertidig i sortiment.',crop=(65,875,990,1330))
add(25,'ullgenser','Haugastøl ullgenser unisex','Northpeak','S–XXL. 100 % merinoull',349,(340,65,995,800),amount='kr/stk',member=True,note='Coop-medlemskupp. Ikke-medlem: 899 kr. Midlertidig i sortiment.')
add(25,'multistyler','HAC-132184.5 multistyler','Emerio','1400 W',499,(55,325,335,1210),amount='kr/stk',member=True,note='Coop-medlemskupp. Ikke-medlem: 799 kr. Midlertidig i sortiment.',crop=(55,325,335,1210))
add(25,'lego-snomenn','Jul 40812 Snømenn','Lego','1 pk',119,(535,800,995,1085),member=True,note='Coop-medlemskupp. Ikke-medlem: 179 kr. Midlertidig i sortiment.')
add(25,'lego-jul','Jul: juledekorasjon bord / pepperkakehus','Lego','40743 / 40809',349,(325,1090,995,1345),member=True,note='Coop-medlemskupp. Ikke-medlem: 549 kr. Midlertidig i sortiment.')
add(26,'carmex','Leppepomade','Carmex','Pr. stk',24.9,(315,385,975,925),amount='kr/stk')
add(26,'handkrem','Working Hands håndkrem','O’Keeffe’s','96 g',119,(125,800,745,1410),unit='1239,58 kr/kg',amount='kr/boks')
add(27,'zalo','Ultra oppvasksåpe','Zalo','5 dl',34.4,(45,170,520,840),unit='68,80 kr/l',amount='kr/flaske')
add(27,'sun','Maxpower Alt i 1','Sun','60 tabletter',69.9,(525,295,1010,840),unit='1,17 kr/vask')
add(27,'lano','Håndsåpe refill','Lano','300 ml',22.9,(45,845,520,1410),unit='76,33 kr/l',amount='kr/stk')
add(27,'bliw','Håndsåpe skogsbær','Bliw','300 ml',13.5,(525,845,1010,1410),unit='45,00 kr/l',amount='kr/stk')
add(28,'plumbo','Heavy Gel','Plumbo','3 doser. 550 g',69.9,(45,240,1010,1415),unit='23,30 kr/dose',amount='kr/flaske')
add(29,'julegruppe','Julegruppe','Blomster','Str. 1',199,(40,150,1010,800),amount='kr/stk')
add(29,'svibeldekorasjon','Svibeldekorasjon','Blomster','Pr. stk',199,(40,805,1010,1410),amount='kr/stk',member=True,note='Coop-medlemskupp. Ikke-medlem: se hyllepris.')
add(30,'melk-38','Lettmelk / skummet melk','Änglamark','1 l. Fra Rørosmeieriet',None,(40,285,520,665),cat='basics',amount='',label='2 for 38 kr',note='Plukk og miks: 2 for 38 kr. 1 stk 21,00/21,20 kr. Utvalgte varianter.')
add(30,'melk-42','Lettmelk / helmelk','Änglamark','1 l. Fra Rørosmeieriet',None,(530,285,1010,665),cat='basics',amount='',label='2 for 42 kr',note='Plukk og miks: 2 for 42 kr. 1 stk 21,90/24,40 kr. Utvalgte varianter.')
add(30,'plantedrikk','Plantedrikk','Änglamark','1 l. Utvalgte varianter',None,(40,675,520,1050),cat='basics',amount='',label='2 for 50 kr',note='Plukk og miks: 2 for 50 kr. 1 stk 27,90–35,90 kr.')
add(30,'syltetoy','Syltetøy','Coop','500 g. Utvalgte varianter',None,(530,675,1010,1050),cat='basics',amount='',label='2 for 60 kr',note='Plukk og miks: 2 for 60 kr. 1 stk 38,70–48,90 kr.')
add(30,'morgenstykker','Morgenstykker 8-pk','Coop','560 g',None,(40,1055,520,1415),cat='basics',amount='',label='2 for 60 kr',note='Kjøp 2 for 60 kr. 1 stk 36,90 kr.')
add(30,'spekeskinke-salami','Oppdal spekeskinke / salami','Coop','100/150 g',None,(530,1055,1010,1415),cat='basics',amount='',label='2 for 70 kr',note='Plukk og miks: 2 for 70 kr. 1 stk 37,50/39,50 kr.')
add(31,'sprudle','Sprudle','Coop','1,5 l. Utvalgte varianter',None,(40,185,1010,805),amount='',label='3 for 25 kr + pant',note='Plukk og miks: 3 for 25 kr. Pant kommer i tillegg. 1 flaske 9,90/17,90 kr.')
add(31,'brus','Brus','Coop','1,5 l. Utvalgte varianter',None,(40,810,1010,1415),amount='',label='2 for 29,50 kr + pant',note='Plukk og miks: 2 for 29,50 kr. Pant kommer i tillegg. 1 flaske 16,40–18,50 kr.')
add(32,'bleier','Alle bleier','Coop / Libero m.fl.','Utvalgte størrelser',None,(45,210,1000,735),amount='',label='50 % medlemsrabatt',member=True,note='Coop-medlemmer får 50 % rabatt på alle bleier hos Extra. Ikke-medlem: se hyllepris.')
add(32,'hygiene','Bind, tamponger, truseinnlegg og inkontinensprodukter','Always / Libresse / o.b. / Tena m.fl.','Utvalgte varianter',None,(45,755,1000,1285),amount='',label='50 % medlemsrabatt',member=True,note='Coop-medlemmer får 50 % rabatt på alle bind, tamponger, truseinnlegg og inkontinensprodukter hos Extra. Ikke-medlem: se hyllepris.')
add(33,'kaker','Alle kaker fra minkake.no','Minkake.no','Bestilles på minkake.no; hentes i Extra-butikk',None,(30,210,995,1410),amount='',label='30 % rabatt',ends='3. jan. 2027',note='30 % rabatt på alle kaker fra minkake.no som hentes 30.11.2026–03.01.2027. Bestill på minkake.no. Rabatten trekkes fra i kassen ved henting.')
add(34,'smultringer','Smultringer','Coop','43 g',None,(35,100,995,1020),cat='basics',amount='',label='3 for 12 kr',note='Kjøp 3 for 12 kr. 1 stk 6,90 kr.')
add(34,'pizzabolle','Pizzabolle med tomatsaus','Coop','100 g',20,(35,1040,995,1470),cat='basics',unit='200,00 kr/kg',amount='kr/stk')

# Wider full-tile rectangles for original offers. Metadata and IDs stay intact.
def override(ident, page, box):
    im = Image.open(ROOT/'assets'/'extra'/f'{page:02d}.jpg')
    overrides[ident] = {'bounds':[round(v/(im.width if i%2==0 else im.height),6) for i,v in enumerate(box)]}

override('clementines',2,(30,835,1020,1440))
for slug,box in {
    'grot-ris':(30,285,540,705), 'surkal':(545,285,1020,705),
    'julebrod':(30,710,540,1075), 'graddost':(545,710,1020,1075),
    'juleskinke':(30,1080,540,1435), 'labans-nissefest':(545,1080,1020,1435)
}.items(): override('expand-extra-'+slug,3,box)
for slug,box in {'kokt-julepolse':(30,320,525,865),'rokt-julepolse':(530,320,1020,865),'medisterkaker':(30,870,525,1430),'vossakorv':(530,870,1020,1430)}.items(): override('expand-extra-'+slug,7,box)
for slug,box in {'ananas':(35,660,350,1430),'appelsiner':(355,835,670,1430),'mandelpoteter':(675,825,1015,1430)}.items(): override('expand-extra-'+slug,8,box)
for slug,box in {'brokkolini':(35,305,1015,940),'kalrot':(35,945,365,1430),'crispisalat':(370,945,680,1430),'snackpaprika':(685,945,1015,1430)}.items(): override('expand-extra-'+slug,9,box)
for slug,box in {'grandiosa':(35,45,550,565),'melis':(555,45,1015,565),'kremflote':(35,570,550,980),'meierismor':(555,570,1015,980),'friele-250':(35,985,550,1430),'friele-500':(555,985,1015,1430)}.items(): override('expand-extra-'+slug,17,box)
override('expand-extra-lettromme',22,(35,45,530,690))
override('expand-extra-salma-small',22,(35,695,1015,1430))

result = dict(offers=offers, overrides=overrides, reviewedPages=list(range(1,36)), skipped=[
    {'page':35,'reason':'Generell forklaring av Coop-medlemsfordeler og app, med illustrert eksempelavis; ingen selvstendige aktuelle produkttilbud.'},
    {'page':9,'reason':'Toppen opplyser om generell 11 % frukt- og grøntbonus for medlemmer. Alle fire produkttilbud nedenfor finnes fra før; bonusoverskriften er ikke et eget produkt.'}
])
(ROOT/'coverage-catalog'/'extra.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(f'{len(offers)} new offers; {len(overrides)} existing bounds; 35 reviewed pages')
