"""Visually mapped original flyer tiles. Pixel rectangles normalize to source pages."""
import json
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
catalog={c:dict(offers=[],overrides={},reviewedPages=list(range(1,n+1)),skipped=[]) for c,n in [('meny',13),('spar',31)]}
existing=json.loads((ROOT/'sources.json').read_text(encoding='utf-8'))['offers']

def bounds(c,box):
    w=1183 if c=='meny' else 1050
    return [round(box[0]/w,6),round(box[1]/1500,6),round(box[2]/w,6),round(box[3]/1500,6)]

def E(ident,box):
    o=next(o for o in existing if o['id']==ident)
    catalog[o['chain']]['overrides'][ident]={'bounds':bounds(o['chain'],box)}

def add(c,page,slug,box,name,brand='',pack='Utvalgte varianter',price=None,amount='',category='other',unit='',label=None,note='',ends=None,member=False,crop=None):
    ident=f'coverage-{c}-p{page:02}-{slug}'
    assert not any(o['id']==ident for o in catalog[c]['offers'])
    im=Image.open(ROOT/f'assets/{c}/{page:02}.jpg').crop(crop or box).convert('RGB')
    im.thumbnail((600,600),Image.Resampling.LANCZOS)
    im.save(ROOT/f'assets/offers/{ident}.jpg',quality=82,optimize=True)
    default='Kundeavis 6.–12. desember 2026.' if c=='meny' else 'SPAR riksutgave, uke 50/2026. Hentet med postnummer 0150.'
    o=dict(id=ident,chain=c,name=name,brand=brand,pack=pack,price=price,unitPrice=unit,category=category,page=page,
           ends=ends or ('12. des.' if c=='meny' else 'Uke 50'),note=default+' '+note,amount=amount,
           image=f'assets/offers/{ident}.jpg',bounds=bounds(c,box),
           offerLabel=label or (f'{price:.2f}'.replace('.',',')+' '+amount if price is not None else 'Se pris i avisen'))
    if member: o['member']=True
    catalog[c]['offers'].append(o)

def M(p,s,b,n,brand='',pack='Utvalgte varianter',price=None,amount='',category='other',**kw):
    add('meny',p,s,b,n,brand,pack,price,amount,category,**kw)
def S(p,s,b,n,brand='',pack='Utvalgte varianter',price=None,amount='',category='other',**kw):
    add('spar',p,s,b,n,brand,pack,price,amount,category,**kw)

# MENY: cover contains five distinct offers.
E('expand-meny-evergood',(30,1080,312,1425))
M(1,'ribbe',(776,659,1158,1028),'Nystekt ribbe','MENYs kjøkken','Pr. hg',29.9,'kr/hg','dinner',unit='299,00 kr/kg',note='Pris per 100 g; kjøpsbeløp avhenger av faktisk vekt. Førpris 33,90 kr/hg.',crop=(650,450,1158,1035))
M(1,'fiskeloins',(316,1080,591,1425),'Fiskeloins','Salma / Frøya / Lerøy / Odé','180–650 g, laks/torsk',category='dinner',label='20 % rabatt',note='Stort utvalg; eksakt sluttpris er ikke trykt.')
M(1,'klementiner',(595,1080,870,1425),'Klementiner','Cevita','Import, løsvekt',19.9,'kr/kg','produce',unit='19,90 kr/kg',note='Kilopris; kjøpsbeløp avhenger av faktisk vekt.')
M(1,'jacobs',(875,1080,1158,1425),'Jacobs Utvalgte, plukk & miks','Jacobs Utvalgte',label='3 for 2',note='Alle produkter. 33 % av summen trekkes fra i kassen. Krever kjøp av 3; enkeltpris er ikke trykt.')

for ident,b in [('mandelpotet',(30,200,308,540)),('julepolse',(30,558,308,985)),('medisterkaker',(15,1015,308,1460)),('medisterdeig',(320,1140,588,1460)),('ribbe-varm',(320,205,1138,1127)),('tynnribbe',(600,1140,1138,1460))]: E('expand-meny-'+ident,b)
E('expand-meny-lutefisk',(45,205,860,1127)); E('expand-meny-poteter-utvalg',(875,1060,1140,1460))
M(3,'fiskeloins',(875,200,1140,660),'Fiskeloins','Salma / Frøya / Lerøy / Odé','180–650 g, torsk/laks',category='dinner',label='20 % rabatt',note='Stort utvalg; eksakt sluttpris er ikke trykt.')
M(3,'garnvik-laks',(875,680,1140,1050),'Røkt / varmrøkt laks','Garnvik','200 g',129,'kr/pk','basics',unit='645,00 kr/kg',note='Førpris 165,00 kr.')
M(3,'jacobs',(40,1140,860,1460),'Jacobs Utvalgte, plukk & miks','Jacobs Utvalgte',label='3 for 2',note='Alle produkter. 33 % av summen trekkes fra i kassen. Krever kjøp av 3; enkeltpris er ikke trykt.')
M(4,'angusburger-varm',(45,180,1138,773),'Varm angusburger','MENY','Ca. 195 g, cheddar, BBQ-saus og brioche',64.9,'kr/stk','dinner',unit='332,82 kr/kg',crop=(350,185,1138,773))
M(4,'fiskekaker',(40,790,400,1110),'Ferske fiskekaker','Fra fiskedisken','95 g, kolje/steinbit',17.9,'kr/stk','dinner',unit='188,42 kr/kg')
M(4,'baconburger',(410,790,773,1110),'Baconburger','MENYs kjøkken','Ca. 140 g',20,'kr/stk','dinner',unit='142,86 kr/kg',note='Førpris 33,00 kr.')
M(4,'angusburger',(780,790,1140,1110),'Fersk angusburger','MENY','130 g, original',29.9,'kr/stk','dinner',unit='230,00 kr/kg',note='Førpris 36,90 kr.')
M(4,'lasagne',(40,1125,400,1460),'Lasagne','MENY','Pr. hg',24.9,'kr/hg','dinner',unit='249,00 kr/kg',note='Pris per 100 g; kjøpsbeløp avhenger av faktisk vekt.')
M(4,'arrabbiata',(410,1125,773,1460),'Pasta arrabbiata','MENYs kjøkken','Pr. hg',16.9,'kr/hg','dinner',unit='169,00 kr/kg',note='Med kylling. Pris per 100 g; kjøpsbeløp avhenger av faktisk vekt. Førpris 23,90 kr/hg.')
M(4,'lussekatt',(780,1125,1140,1460),'Lussekatt','Fra bakeriet','50 g',10,'kr/stk','basics',unit='200,00 kr/kg',note='Førpris 19,90 kr.')
for ident,b in [('kissabel',(35,175,772,779)),('klementiner',(780,175,1140,510)),('mango',(780,518,1140,780)),('parer',(410,790,773,1110)),('tomater',(40,1130,400,1460)),('flotepoteter',(410,1130,773,1460)),('kalrotstappe',(780,1130,1140,1460))]: E('expand-meny-'+ident,b)
M(5,'klementiner-blad',(40,790,400,1110),'Klementiner med blader','Bollo','750 g, import',39.9,'kr/pk','produce',unit='53,20 kr/kg')
M(5,'rod-kiwi',(780,790,1140,1110),'Rød kiwi','Del Monte','300 g / 4-pk, import',34.9,'kr/pk','produce',unit='116,33 kr/kg')
M(6,'jacobs',(45,45,1140,847),'Jacobs Utvalgte, plukk & miks','Jacobs Utvalgte',label='3 for 2',note='Alle produkter. 33 % av summen trekkes fra i kassen. Krever kjøp av 3; enkeltpris er ikke trykt.')
M(6,'gavekort',(40,860,400,1155),'Gavekort','MENY','Valgfri sum',label='Valgfri sum',note='Gavekort kan kjøpes på valgfri sum; fast pris er ikke oppgitt.')
M(6,'askim',(410,860,773,1155),'Matgave fra Askim / Rørosbakeren','Askim / Rørosbakeren','4-pk: eplemost, ripsgelé, jordbærsyltetøy, Knekkis kjeks',299,'kr/pk')
M(6,'sjokoladefryd',(780,860,1140,1155),'Sjokoladefryd','Jentene på Tunet','65 g / 6 biter',139,'kr/pk',unit='2138,46 kr/kg',note='Førpris 159,00 kr.')
M(6,'frisider',(40,1170,400,1460),'Frisider, alkoholfri','Frisider','2 × 0,75 l, eple/bringebær og eple',229,'kr/pk',unit='152,67 kr/l')
M(6,'inderoy',(410,1170,773,1460),'Akevittsennep og julesennep','Inderøy 64°','2 × 250 g',119,'kr/pk','basics',unit='238,00 kr/kg')
M(6,'royland',(780,1170,1140,1460),'Salami og syltetøy, gavepakke','Røyland Gård / Inderøy Slakteri','570 g / 3-pk',319,'kr/pk',unit='559,65 kr/kg')

# MENY page 7: each of the sixteen grid cells is an offer.
M(7,'julestjerne',(40,35,305,415),'Julestjerne','','12 cm',49.9,'kr/stk')
M(7,'einerrokt',(320,35,583,420),'Einerrøkt laks / ørret','Lofoten','220 g',99,'kr/pk','basics',unit='450,00 kr/kg',note='Førpris 135,00–139,00 kr.')
M(7,'nidelven',(600,35,862,420),'Nidelven blå','Gangstad gårdsysteri','Fra ostedisken, pr. hg',48.9,'kr/hg','basics',unit='489,00 kr/kg',note='Førpris 70,90 kr/hg; kjøpsbeløp avhenger av vekt.')
M(7,'stilton',(880,35,1140,420),'Blue Stilton','Fra ostedisken','Pr. hg',37.9,'kr/hg','basics',unit='379,00 kr/kg',note='Førpris 54,90 kr/hg; kjøpsbeløp avhenger av vekt.')
M(7,'blomstermiks',(40,435,305,765),'Klassisk blomstermiks','','Bukett',299,'kr/stk',note='7 dagers holdbarhetsgaranti. Finnes i de fleste MENY-butikker.')
M(7,'bondebrod',(320,435,862,765),'Nystekt grovt bondebrød','Fra bakeriet','660 g',35,'kr/stk','basics',unit='53,03 kr/kg',note='Kan kjøpes nystekt eller halvstekt for steking hjemme. Førpris 49,90 kr.')
M(7,'jarlsberg',(880,435,1140,765),'Jarlsberg','TINE','700 g, skorpefri',99,'kr/stk','basics',unit='141,43 kr/kg',note='Førpris 149,00 kr.')
M(7,'frosne-fristelser',(40,785,305,1110),'Frosne fristelser','Bringebærlandet','160 g',99,'kr/pk',unit='618,75 kr/kg',note='Førpris 149,00 kr.')
M(7,'bakemiks',(320,785,583,1110),'Bakemiks','Toro','331–612 g, utvalgte produkter',39.9,'kr/pk','basics',note='Førpris 49,90–59,90 kr.')
M(7,'gryter',(600,785,862,1110),'Gryter','Toro','81–166 g, stort utvalg',34.9,'kr/pk','dinner',note='Førpris 44,90–49,90 kr.')
M(7,'peppes',(880,785,1140,1110),'Peppes pizza','Peppes','500–570 g, utvalgte varianter',59.9,'kr/stk','dinner',unit='105,10–119,80 kr/kg',note='Førpris 82,00–99,00 kr.')
M(7,'coffee-world',(40,1130,305,1460),'Coffee of the World','Coffee of the World','340–700 g, hele bønner / 10-pk kapsler',category='basics',label='3 for 2',note='Plukk & miks. 33 % rabatt ved kjøp av 3; enkeltpris er ikke oppgitt.')
M(7,'clausthaler',(320,1130,583,1460),'Clausthaler','Clausthaler','0,33 l, santa/original',7.9,'kr/stk',unit='23,94 kr/l',note='Pant kommer i tillegg. Førpris 11,90–17,50 kr.')
M(7,'fripa',(600,1130,862,1460),'Fripa','Klokk & Co','0,33 l, jul/mango/IPA',19.9,'kr/stk',unit='60,30 kr/l',note='Pant kommer i tillegg. Førpris 24,90 kr.')
M(7,'taco-bonus',(880,1130,1140,1460),'Taco-produkter','Stort utvalg',category='dinner',label='40 % Trumf-bonus',member=True,note='Fast Trumf-bonus for MENY MER-kunder. 40 % av ordinærpris tilbake til Trumf-kontoen; dette er bonus, ikke avslag i kasseprisen.')

M(8,'askim',(40,20,305,355),'Musserende drikke','Askim / Blaane','0,75 l, eple & kirsebær',69.9,'kr/stk',unit='93,20 kr/l',note='Førpris 79,90–85,00 kr.')
M(8,'balholm',(320,20,583,355),'Musserende drikke','Balholm','0,75 l, Margaret & Emma sprudlande',69.9,'kr/stk',unit='93,20 kr/l',note='Førpris 89,00–95,00 kr.')
M(8,'cola-zero',(600,20,862,355),'Coca-Cola Zero','Coca-Cola','8 × 1,5 l',119,'kr/pk',unit='9,92 kr/l',note='Pant kommer i tillegg. Original 129,00 kr / 10,75 kr/l. Førpris Zero 155,00 kr.')
M(8,'julebrus',(880,20,1140,355),'Julebrus uten sukker','Lerum','1,5 l',9.9,'kr/stk',unit='6,60 kr/l',note='Pant kommer i tillegg. Med sukker 11,90 kr / 7,93 kr/l. Førpris uten sukker 18,90 kr.')
M(8,'flotepoteter',(40,370,305,690),'Fløtepoteter med hvitløk','Grønn & Frisk','1,2 kg',59.9,'kr/pk','produce',unit='49,92 kr/kg')
M(8,'ribbe',(320,370,862,690),'Tynnribbe','Jæren Smak','Ca. 3 kg, fryst',229,'kr/kg','dinner',unit='229,00 kr/kg',note='Kilopris; pakkeprisen avhenger av vekt. Førpris 279,00 kr/kg.')
M(8,'kremflote',(880,370,1140,690),'Kremfløte','TINE','0,75 l, 37 %',49.9,'kr/stk','basics',unit='66,53 kr/l',note='Førpris 66,90 kr.')
M(8,'risgrot',(40,705,305,1025),'Risgrøt','Fjordland','970 g',39.9,'kr/pk','dinner',unit='41,13 kr/kg',note='Førpris 61,90 kr.')
M(8,'graddost',(320,705,583,1025),'Gräddost','TINE','Ca. 830 g',119,'kr/kg','basics',unit='119,00 kr/kg',note='Kilopris; pakkeprisen avhenger av faktisk vekt. Førpris 159,00 kr/kg.')
M(8,'sjokolade',(600,705,1140,1025),'Sjokoladeplater','Freia','150–200 g, stort utvalg',34.9,'kr/stk',unit='174,50–232,67 kr/kg',note='Førpris 49,90 kr.')
M(8,'agurk-rodbete',(40,1050,305,1355),'Skivede agurker / rødbeter','Nora','580 g',24.9,'kr/stk','basics',unit='71,14–92,22 kr/kg',note='Førpris 33,90–37,90 kr.')
M(8,'pariseragurk',(320,1050,583,1355),'Pariseragurker','Nora','580 g',19.9,'kr/stk','basics',unit='71,07 kr/kg',note='Førpris 39,90 kr.')
M(8,'surkal',(600,1050,862,1355),'Surkål / rødkål','Nora','450 g',14.9,'kr/pk','basics',unit='33,11 kr/kg',note='Førpris 23,90–27,90 kr.')
M(8,'floteis',(880,1050,1140,1375),'Premium fløteis','Hennig-Olsen','0,8–0,85 l',69.9,'kr/stk',unit='82,24–87,38 kr/l',note='Førpris 99,00 kr.')
M(9,'bestill-kake',(45,45,1138,1458),'Bestillingskaker','MENY','Valgfri kake og størrelse',label='Se pris ved bestilling',note='Bestilling av kake til ulike anledninger. Pris er ikke trykt på siden.')
M(10,'taco',(40,925,1140,1460),'Taco-produkter','Stort utvalg',category='dinner',label='40 % Trumf-bonus',member=True,note='Fast Trumf-bonus for MENY MER-kunder. 40 % av ordinærpris tilbake til Trumf-kontoen; dette er bonus, ikke avslag i kasseprisen.')
M(11,'vilje',(40,35,1140,1460),'Vilje-produkter','Vilje',label='20 % Trumf-bonus',member=True,note='Fast Trumf-bonus for MENY MER-kunder på stort utvalg Vilje-produkter. 20 % av ordinærpris tilbake til Trumf-kontoen; dette er bonus, ikke avslag i kasseprisen.')
M(12,'pizzadeig',(35,175,325,580),'Pizzadeig italiensk type','MENY','Ca. 230 g',30,'kr/pk','basics',unit='130,43 kr/kg')
M(12,'pizzamel',(0,600,325,1075),'Pizzamel','Caputo / Dallari',category='basics',label='3 for 2',note='Stort utvalg. 33 % rabatt ved kjøp av 3; enkeltpris er ikke trykt.')
M(12,'mutti',(35,1090,400,1460),'Tomater og pizzasaus','Mutti',category='basics',label='3 for 2',note='Stort utvalg. 33 % rabatt ved kjøp av 3; enkeltpris er ikke trykt.')
M(12,'ost',(410,1090,773,1460),'Mozzarella, parmesan og cheddar','Granarolo / Cathedral / Parmigiano Reggiano',category='basics',label='3 for 2',note='33 % rabatt ved kjøp av 3; enkeltpris er ikke trykt.')
M(12,'spekeskinke',(780,1090,1140,1460),'Tynnskåret spekeskinke','Utvalgte varianter','40–80 g',34.9,'kr/pk','basics',unit='436,25–872,50 kr/kg')
M(13,'tannpleie',(40,175,398,557),'Tannpleie','Stort utvalg',label='3 for 2',note='Plukk & miks; 33 % rabatt ved kjøp av 3. Enkeltpris er ikke trykt.')
M(13,'omo',(410,175,773,557),'Omo Color / Hvitt','Omo','14 stk kapsler, 5-i-1 Expert',label='2 for 99 kr',note='Krever kjøp av 2 pakker. Enkeltpris er ikke trykt.')
M(13,'batterier',(780,175,1140,557),'Lyspærer og batterier','Stort utvalg',label='3 for 2',note='Plukk & miks; 33 % rabatt ved kjøp av 3. Enkeltpris er ikke trykt.')
M(13,'torkeruller',(40,575,398,955),'Tørkeruller','Unik','8 ruller',64.9,'kr/pk',unit='65,96 kr/100 m')
M(13,'toalettpapir',(410,575,773,955),'Toalettpapir','Unik Soft','18 ruller',79.9,'kr/pk',unit='20,74 kr/100 m')
M(13,'lys-servietter',(780,575,1140,955),'Lys og servietter','Stort utvalg',label='3 for 2',note='Plukk & miks; 33 % rabatt ved kjøp av 3. Enkeltpris er ikke trykt.')
M(13,'smagodt',(20,1020,398,1460),'Smågodt i løsvekt','','Pr. hg',12.9,'kr/hg',unit='129,00 kr/kg',note='Fast helgetilbud. Førpris 17,90 kr/hg. Pris per 100 g; kjøpsbeløp avhenger av vekt.',ends='Helgetilbud')

# SPAR existing tiles gain full product rectangles instead of tight crop rectangles.
for ident,b in [('croissanter',(65,780,395,1105)),('rokt-orret',(690,745,1005,1110)),('oksekraft',(400,1110,675,1380)),('sennep',(690,1115,1005,1380)),('kalkun',(55,610,610,1370)),('druer',(620,610,1005,1370)),('klementiner',(60,95,1005,735)),('avokado',(60,735,1005,1370)),('blabar',(60,65,520,655)),('kissabel',(550,65,1000,655)),('ambrosia',(60,680,1000,1085)),('parer',(60,1085,1000,1370)),('gulrot',(65,65,1000,475)),('tomater',(520,490,1000,980)),('poteter',(60,985,1000,1370)),('salat',(40,150,1010,805))]: E('expand-spar-'+ident,b)
S(1,'taco',(65,500,505,1045),'Taco','Stort utvalg',category='dinner',label='40 % rabatt',note='Førpris 11,90–54,90 kr. Sluttpris per produkt er ikke trykt.')
S(1,'dessertis',(530,270,1010,958),'Dessertis','Hennig-Olsen','Stort utvalg, unntatt 2-liter',label='40 % rabatt',note='Gjelder ikke 2-liter. Førpris 69,90–99,90 kr. Sluttpris per produkt er ikke trykt.')
S(1,'poteter',(65,1045,505,1420),'Poteter','Gartner','Et utvalg, 2 kg',category='produce',label='30 % rabatt',note='Sluttpris per pakke er ikke trykt.')
S(1,'brus',(530,970,1010,1420),'Brus','Hele utvalget','1,5 l, plukk & miks',label='4 for 79,90 kr',note='Krever kjøp av 4 flasker. Pant kommer i tillegg. Avisen oppgir 19,98 kr pr. flaske ved kjøp av 4; enkeltpris ved kjøp av én er ikke trykt.')
S(2,'jacobs',(65,175,1005,740),'Jacobs Utvalgte','Jacobs Utvalgte',label='30 % rabatt',note='Stort utvalg. Førpris 29,90–139,00 kr. Gjelder t.o.m. 31.12.2026.',ends='31. des.')
S(2,'trofler',(400,785,680,1105),'Belgiske trøfler','Jacobs Utvalgte','200 g, med kakaopulver',41.93,'kr/pk',note='Trykt pris inkluderer 30 % rabatt. Førpris 59,90 kr. Gjelder t.o.m. 31.12.2026.',ends='31. des.')
S(2,'syltetoy',(65,1110,395,1380),'Syltetøy, fiken & honning','Jacobs Utvalgte','110 g',20.93,'kr/stk','basics',note='Trykt pris inkluderer 30 % rabatt. Førpris 29,90 kr. Gjelder t.o.m. 31.12.2026.',ends='31. des.')
S(7,'tilbehor',(40,815,1010,1385),'Grønn & Frisk tilbehør','Grønn & Frisk','Et utvalg, 350–1200 g',category='produce',label='30 % rabatt',note='Sluttpris per produkt er ikke trykt.')
S(8,'ribbenstek',(65,90,640,950),'Ribbenstek','Folkets','Krydret, ca. 1,3 kg',119,'kr/kg','dinner',note='Kilopris; pakkeprisen avhenger av vekt. Førpris 165,00 kr/kg.')
S(8,'vossakorv',(650,90,1005,715),'Vossakorv','Vossakjøt','350 g',59.9,'kr/pk','dinner',unit='171,14 kr/kg',note='Førpris 72,90 kr.')
S(8,'spaghetti',(65,960,650,1370),'Spaghetti','Sopps','450–500 g, original/fullkorn',14.9,'kr/pk','basics',unit='29,80–33,11 kr/kg',note='Førpris 17,90–22,90 kr.')
S(8,'sosiss',(665,745,1005,1370),'Sosisser','Gilde','400 g',79.9,'kr/pk','dinner',unit='199,75 kr/kg',note='Førpris 99,90 kr.')
S(9,'ribbe-gilde',(65,75,500,740),'Tynnribbe','Gilde','Frossen, pr. kg',119,'kr/kg','dinner',note='Kilopris; pakkeprisen avhenger av vekt. Førpris 179,00 kr/kg.',crop=(65,75,500,740))
S(9,'ribbe-prima',(505,75,1005,675),'Tynnribbe','Prima Jæren','Frossen, pr. kg',209,'kr/kg','dinner',note='Kilopris; pakkeprisen avhenger av vekt. Førpris 229,00 kr/kg.',crop=(495,75,1005,675))
S(9,'bacon',(65,750,355,1375),'Lutefiskbacon','Gilde','250 g',59.9,'kr/pk','dinner',unit='239,60 kr/kg',note='Førpris 73,90 kr.')
S(9,'lutefisk-fiskemann',(365,680,680,1375),'Lutefisk','Fiskemannen','Helside, med skinn',189,'kr/kg','dinner',note='Fast julepris. Kilopris; pakkeprisen avhenger av vekt.',crop=(365,965,720,1375))
S(9,'lutefisk-leroy',(685,680,1005,1375),'Lutefisk','Lerøy','Midtstykke, pr. kg',229,'kr/kg','dinner',note='Kilopris; pakkeprisen avhenger av vekt. Førpris 269,00 kr/kg.',crop=(640,680,1005,965))
S(10,'brusboks',(530,70,1005,730),'Coca-Cola / Fanta / Sprite','','Et utvalg, 0,33 l',9.9,'kr/stk',unit='30,00 kr/l',note='Pant kommer i tillegg. Førpris 20,90 kr.')
S(10,'pinnekjott',(40,770,1010,1385),'Pinnekjøtt','Gilde / Folkets / Jacobs Utvalgte / Vossakjøt','Bredt utvalg',category='dinner',label='Se pris i butikk',note='Utvalget kan variere. Ingen pris er trykt for disse variantene.')
S(11,'ribbe-varm',(40,60,1010,735),'Nygrillet ribbe','Fra varmeskapet','Pr. hg',34.9,'kr/hg','dinner',note='Fast julepris. Pris per 100 g; kjøpsbeløp avhenger av vekt.')
S(11,'burger',(40,770,785,1390),'Biffburger / kyllingburger','Fra varmeskapet','100–120 g',64.9,'kr/stk','dinner',note='Fast pris.')
S(11,'drikke-burger',(790,800,1005,1370),'Drikke til burger','Coca-Cola / Farris / Frus / Bris / Imsdal','0,5 l, et utvalg',label='+19,90 kr med burger',note='Tillegg ved kjøp av burger. Pant kommer i tillegg. Pris for drikke uten burger er ikke trykt.')
S(12,'salater',(65,85,535,790),'Påleggssalater','Mills','Stort utvalg',category='basics',label='30 % rabatt',note='Førpris 31,90–59,90 kr. Sluttpris per produkt er ikke trykt.')
S(12,'norvegia',(575,85,1000,510),'Norvegia','TINE','300 g, 26 %, skivet',54.9,'kr/pk','basics',unit='183,00 kr/kg',note='Førpris 59,90 kr.')
S(12,'stranda',(425,520,1000,940),'Stranda spekemat','Stranda','Stort utvalg',category='basics',label='3 for 2',note='Krever kjøp av 3; enkeltpris er ikke trykt.')
S(12,'kjottpalegg',(65,800,520,1365),'Julens kjøttpålegg','Gilde / Folkets','Stort utvalg',category='basics',label='3 for 2',note='Krever kjøp av 3; enkeltpris er ikke trykt.')
S(12,'helpolser',(565,930,1000,1365),'Helpølser, gaveeske','Grilstad','3 × 240 g',199,'kr/pk',unit='276,39 kr/kg',note='Førpris 249,00 kr.')
S(13,'castello',(40,550,1005,1370),'Castello','Castello','Stort utvalg',category='basics',label='30 % rabatt',note='Førpris 27,90–49,90 kr. Sluttpris per produkt er ikke trykt.')
S(14,'julebakst',(40,85,565,700),'Julebakst','Bakehuset','Et utvalg, 25–34 g',label='4 for 30 kr',note='Plukk & miks. Krever kjøp av 4; enkeltpris er ikke trykt.')
S(14,'julekake',(575,85,1005,700),'Julekake','Bakehuset Premium','600 g',39.9,'kr/stk','basics',unit='66,50 kr/kg',note='Førpris 54,90 kr.')
S(14,'freia',(60,730,525,1370),'Freia sjokolade','Freia','Et utvalg',label='30 % rabatt',note='Førpris 49,90–54,90 kr. Sluttpris per produkt er ikke trykt.')
S(14,'chips',(535,730,1005,1370),'Sørlandschips','Sørlandschips','230 g, Verdens Tynneste, havsalt',34.9,'kr/pk',unit='151,74 kr/kg',note='Førpris 46,90 kr.')
S(15,'strompebukse',(65,85,1005,730),'Strømpebukser / tights','Pierre Robert / La Mote','Stort utvalg',label='40 % rabatt',note='Førpris 99,90–129,00 kr. Sluttpris per produkt er ikke trykt.')
S(15,'define',(65,745,1005,1370),'Sjampo / balsam','Define','Et utvalg',label='30 % rabatt',note='Førpris 99,90 kr. Sluttpris per produkt er ikke trykt.')
S(16,'tulipaner',(40,65,1010,735),'Tulipaner','','14-pk',189,'kr/pk')
S(16,'ildtopp',(40,770,1010,1390),'Ildtopp XL','','13 cm',89.9,'kr/stk')
catalog['spar']['skipped'].append({'page':17,'reason':'Julekalenderkonkurranse, ingen produkttilbud.'})

multi='33,33 % rabatt trekkes fra i kassen ved kjøp av 3. Det er ikke mulig å mikse mellom varegruppene. Enkeltpris er ikke trykt.'
def T(p,slug,box,name,brand='',pack='Utvalgte varianter',cat='other',note='',**kw):
    S(p,slug,box,name,brand,pack,category=cat,label='3 for 2',note=multi+' '+note,**kw)
T(18,'isklar',(65,325,520,820),'Isklar','Isklar','Hele utvalget, 1,5 l',note='Pant kommer i tillegg.')
T(18,'funlight',(535,100,1005,550),'Fun Light','Fun Light','Stort utvalg, 0,8 l',note='Pant kommer i tillegg.')
T(18,'sunn-snaekk',(475,575,1005,955),'Sunn Snækk','BAMA','Et utvalg','produce')
T(18,'kuttet-frukt',(65,840,465,1370),'Kuttet frukt','Cevita','Et utvalg','produce',note='Utvalget kan variere.')
T(18,'smoothie',(510,915,1005,1370),'Smoothie','Bendit','Stort utvalg, 250 ml',note='Pant kommer i tillegg. Utvalget kan variere.')
T(19,'maxim',(65,295,520,800),'Protein- / energibar','Maxim','Et utvalg')
T(19,'yoghurt',(535,240,1005,760),'Yoghurt','Rørosmeieriet','Et utvalg, 500 g','basics',note='Utvalget kan variere.')
T(19,'rettikoppen',(65,800,520,1370),'Rett i koppen','Toro','Et utvalg','basics')
T(19,'wasa',(575,780,1005,1370),'Sandwich','Wasa','Et utvalg','basics')
T(20,'alkoholfri',(65,295,630,800),'Clausthaler / Munkholm','Clausthaler / Munkholm','Et utvalg, 0,33 l',note='Pant kommer i tillegg.')
T(20,'tyggegummi',(550,125,1005,950),'Tyggegummi','Extra','Stort utvalg',crop=(550,630,1005,950))
T(20,'yoghurt',(60,820,540,1370),'Yoghurt','Synnøve / Q','Stort utvalg','basics')
T(20,'finsbraten',(570,980,1005,1370),'Pålegg','Finsbråten','Et utvalg, 90 g','basics')
T(21,'oatly',(65,385,510,940),'Oatly!','Oatly','Et utvalg','basics')
T(21,'skivet-ost',(540,100,1005,500),'Skivet ost','Synnøve','Et utvalg','basics')
T(21,'smaksrik-ost',(540,510,1005,940),'Smaksrike oster','TINE','Bit, et utvalg','basics')
T(21,'farris',(60,960,1005,1370),'Farris / Bris / Frus','Farris','Hele utvalget, 1,5 l',note='Pant kommer i tillegg.')
T(22,'avfallsposer',(65,330,500,700),'Avfallsposer / avfallssekker','Vilje / Fixa / Unik','Et utvalg',crop=(65,330,500,700))
T(22,'neutral',(505,150,1005,755),'Neutral','Neutral','Stort utvalg',crop=(500,150,1005,755))
T(22,'servietter',(65,715,505,1370),'Servietter / lys','Unik','Stort utvalg')
T(22,'osram',(540,755,1005,1370),'Lyspærer','Osram','Stort utvalg',note='Utvalget kan variere.')
T(23,'kaffekapsler',(65,310,405,1370),'Kaffekapsler','Et stort utvalg','Stort utvalg','basics')
T(23,'fevertree',(585,60,1005,535),'Fever-Tree','Fever-Tree','Et utvalg, 0,5 l')
T(23,'iskaffe',(400,455,1005,880),'Iskaffe','TINE','Et utvalg, 330 ml',crop=(400,455,1005,845))
T(23,'barnemat',(430,850,1005,1370),'Klemmeposer / mellommåltid','Stort utvalg','Stort utvalg','basics')
T(24,'drgreve',(65,330,475,880),'Dr. Greve','Dr. Greve','Stort utvalg')
T(24,'makrell',(530,125,1005,500),'Makrell i tomat','Lofoten','Et utvalg, 110 g','basics')
T(24,'bakst',(500,520,1005,945),'Boller / wienerbakst','Bakehuset','Et utvalg','basics',note='Alltid nystekt. Utvalget kan variere.')
T(24,'frifor',(65,900,575,1370),'Fri for-produkter','Stort utvalg','Stort utvalg','basics')
T(24,'notter',(595,920,1005,1370),'Nøtter','Den Lille Nøttefabrikken','Et utvalg')
S(25,'gavekort',(135,280,905,990),'Digitalt gavekort','SPAR / EUROSPAR','Valgfri sum',label='Se beløp ved kjøp',note='Kjøpes digitalt i butikk eller på nett. Fast pris er ikke trykt.')
S(26,'kalrot',(265,365,1005,825),'Kålrot','','Pr. kg',9.9,'kr/kg','produce',note='Kilopris; kjøpsbeløp avhenger av vekt.')
S(26,'banan',(95,820,1005,1370),'Bananer','Bendit','Pr. kg',29.9,'kr/kg','produce',note='Kilopris; kjøpsbeløp avhenger av vekt.')
S(27,'ali',(65,310,1005,1370),'Ali kaffe','Ali','Et utvalg, 250 g',42.9,'kr/pk','basics',unit='171,60 kr/kg')
# First Price brand page: each pictured product has no printed numeric price.
for slug,box,name,pack,cat in [
 ('nottemiks',(20,175,310,540),'Nøttemiks','600 g','other'),
 ('syltetoy',(280,235,525,525),'Tyttebærsyltetøy','960 g','basics'),
 ('gulrot',(550,210,805,575),'Norske gulrøtter','1 kg','produce'),
 ('rosenkal',(785,225,1045,600),'Rosenkål','600 g, dypfryst','produce'),
 ('saft',(65,440,300,1020),'Husholdningssaft','1,5 l','other'),
 ('svisker',(765,620,1005,950),'Svisker','227 g','basics'),
 ('risgrot',(25,985,330,1420),'Risgrøt','900 g','dinner'),
 ('surkal',(280,1120,510,1460),'Surkål','450 g','basics'),
 ('rokt-laks',(445,995,755,1400),'Røkt laks i skiver','200 g','basics'),
 ('poteter',(720,900,1020,1460),'Norske poteter','2,5 kg','produce')]:
    # The collage overlaps package edges. Disjoint control rectangles keep the
    # two corner buttons separated while crops retain the entire package.
    controlboxes={
      'nottemiks':(20,175,280,540),'syltetoy':(285,235,530,525),
      'gulrot':(550,210,780,575),'rosenkal':(785,225,1045,600),
      'risgrot':(25,985,280,1420),'surkal':(285,1120,505,1460),
      'rokt-laks':(510,995,745,1400),'poteter':(750,900,1020,1460)}
    S(28,slug,controlboxes.get(slug,box),name,'First Price',pack,category=cat,label='Se pris i butikk',note='Alltid lav pris-kampanje. Ingen konkret pris er trykt på siden.',crop=box)
catalog['spar']['skipped'].append({'page':29,'reason':'Generisk profilside for kaldt alkoholfritt øl; ingen konkret pris eller tilbudsbetingelse.'})
S(30,'libero',(65,65,1005,480),'Bleier','Libero','Hele utvalget',label='51 % medlemsrabatt',member=True,note='51 % avslag i kassen for Trumf-medlemmer. Sluttpris per pakke er ikke trykt.')
catalog['spar']['skipped'] += [
 {'page':30,'reason':'Nedre deler gjelder Trumf Pay og digital reklamasjon, ikke egne produkttilbud.'},
 {'page':31,'reason':'Informasjon om legemidler og datovarer i appen. Produktprisene på telefonskjermen er uttrykkelig illustrasjoner; faktiske tilbud kan avvike.'}]

for c in catalog:
    (ROOT/f'coverage-catalog/{c}.json').write_text(json.dumps(catalog[c],ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(c,len(catalog[c]['offers']),'new,',len(catalog[c]['overrides']),'existing bounds,',len(catalog[c]['reviewedPages']),'pages reviewed')
