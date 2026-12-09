"""Product tiles visually reviewed on all 27 original REMA pages."""
from pathlib import Path
from PIL import Image
import json

ROOT=Path(__file__).resolve().parents[1]
offers=[]
overrides={}
def add(page,slug,name,price,pack,bounds,brand='',category='other',amount='kr/stk',label=None,note='',ends='12. des.',member=False):
    ident=f'coverage-rema-p{page:02}-{slug}'
    with Image.open(ROOT/f'assets/rema/{page:02}.jpg') as original:
        crop=original.crop(tuple(round(v*(original.width if i%2==0 else original.height)) for i,v in enumerate(bounds)))
        crop.thumbnail((600,600),Image.Resampling.LANCZOS)
        crop.convert('RGB').save(ROOT/f'assets/offers/{ident}.jpg',quality=82,optimize=True)
    offer=dict(id=ident,chain='rema',name=name,brand=brand,pack=pack,price=price,unitPrice='',category=category,page=page,ends=ends,note=note or 'Pris og varianter fra REMA 1000s kundeavis. Se avisen for vilkår.',amount=amount if price is not None else '',image=f'assets/offers/{ident}.jpg',bounds=bounds)
    if label:offer['offerLabel']=label
    if member:offer['member']=True
    offers.append(offer)

add(1,'klementiner','Klementiner',19.9,'Løsvekt',[.035,.19,.98,.57],'BAMA','produce','kr/kg')
for slug,name,price,pack,box,brand in [
 ('potetgull','Potetgull',24.9,'240–250 g',[.04,.22,.675,.58],'Maarud'),
 ('julenisse','Julenisse, melkesjokolade',29.9,'100 g',[.70,.22,.98,.58],'Freia'),
 ('marsipanpolser','Marsipanpølser 5-pk',29.9,'110 g',[.035,.58,.35,.93],'Nidar'),
 ('julemiks','Julemiks pose',39.9,'152 g',[.37,.58,.68,.93],'Freia'),
 ('julemarsipan','Julemarsipan',39.9,'193 g',[.70,.58,.98,.93],'Nidar')]:add(2,slug,name,price,pack,box,brand)
add(3,'tomtegløgg','Tomtegløgg',19.9,'500 ml',[.37,.22,.66,.47],'Orkla Foods Norge',amount='kr/stk + pant',note='Pant kommer i tillegg.')
add(3,'royal','Royal iskrem',69.9,'900 ml, utvalgte varianter',[.03,.68,.98,.93],'Diplom-Is')
add(5,'svinefilet','Ytrefilet av svin',69.9,'400 g, urtemarinert',[.62,.30,.98,.61],'REMA 1000','dinner','kr/pk')
add(7,'juice','Fersk juice',29.9,'1 l, utvalgte varianter',[.08,.16,.97,.49],'REMA 1000','basics','kr/stk + pant',note='Pant kommer i tillegg.')
add(7,'druer','Røde druer',34.9,'500 g',[.035,.50,.50,.88],'BAMA','produce','kr/pk')
add(7,'potet-mandel','Potet mandel',39.9,'4 kg',[.52,.50,.98,.88],'BAMA','produce','kr/pk')
for slug,name,price,pack,box,brand,amount in [
 ('krydret-ribbe','Krydret tynnribbe',159,'Pris per kg',[.06,.14,.51,.39],'REMA 1000','kr/kg'),
 ('tynnribbe','Tynnribbe',169,'Pris per kg',[.54,.14,.98,.39],'REMA 1000','kr/kg'),
 ('pinnekjott-nordfjord','Urøkt pinnekjøtt',279,'Pris per kg',[.06,.40,.51,.65],'Nordfjord','kr/kg'),
 ('pinnekjott-spekeloftet','Urøkt pinnekjøtt',299,'Pris per kg',[.54,.40,.98,.65],'Spekeloftet','kr/kg'),
 ('mandelpotet','Mandelpotet',29.9,'1 kg',[.03,.67,.34,.93],'BAMA','kr/pk'),
 ('kalrotstappe-500','Kålrotstappe',27.9,'500 g',[.36,.67,.66,.93],'BAMA','kr/pk'),
 ('kalrotstappe-1000','Kålrotstappe',39.9,'1 kg',[.68,.67,.99,.93],'BAMA','kr/pk')]:add(9,slug,name,price,pack,box,brand,'dinner',amount)
for slug,name,price,pack,box,brand,amount in [
 ('kalkunfilet','Kalkunfilet',199,'Pris per kg',[.02,.025,.49,.39],'Prior','kr/kg'),
 ('hel-kalkun','Hel kalkun, fryst',79,'Pris per kg',[.51,.025,.98,.39],'Prior','kr/kg'),
 ('julepolse','Julepølse grov',52.9,'400 g',[.035,.40,.49,.65],'REMA 1000','kr/pk'),
 ('medisterkaker','Medisterkaker',69.9,'800 g',[.52,.40,.98,.65],'REMA 1000','kr/pk'),
 ('rodkal','Rødkål',14.9,'450 g',[.035,.66,.34,.93],'Nora','kr/pk'),
 ('surkal','Surkål',7.9,'450 g',[.36,.66,.66,.93],'Nora','kr/pk'),
 ('vossakorv','Vossakorv',19.8,'350 g',[.68,.66,.98,.93],'Nordfjord','kr/pk')]:add(10,slug,name,price,pack,box,brand,'dinner',amount)
add(11,'sauser','Stange sauser',29.9,'250 ml, utvalgte varianter',[.55,.68,.98,.93],'Stange','dinner','kr/stk')
def tapas(page):
    add(page,'tapas','Tapas og ferdigretter merket 3 for 2',None,'80–150 g, plukk og miks',[.12,.13,.98,.58],'Taga','basics',label='3 for 2',note='Gjelder produkter merket 3 for 2. 33 % trekkes fra i kassen, som oppgitt i avisen.')
    add(page,'spekepolser','Spekepølser',49.9,'220 g, utvalgte varianter',[.025,.59,.325,.93],'Spekeloftet','basics')
    add(page,'serrano','Serrano Gran Reserva',59.9,'80 g',[.34,.63,.66,.93],'Lille Skinkefabrikken','basics',note='Billig partivare, som merket i avisen.')
    add(page,'strynskinke','Strynskinke',None,'2 × 150 g',[.68,.59,.98,.93],'Nordfjord','basics',label='2 for 99,00',note='Samlet pris 99,00 kr ved kjøp av to pakker à 150 g.')
tapas(12)
add(13,'handverkbrod','Håndverkbrød',39.9,'600–680 g, utvalgte brød',[.06,.11,.98,.48],'Mesterbakeren','basics')
add(13,'ra-juice','RÅ appelsinjuice',49.9,'1 l',[.06,.49,.37,.75],'RÅ','basics','kr/stk + pant',note='Pant kommer i tillegg.')
add(13,'rodbeter','Rødbeter skivede',19.9,'580 g',[.41,.49,.69,.66],'Nora','basics')
add(13,'agurk','Pariseragurker',19.9,'580 g',[.71,.49,.98,.66],'Nora','basics')
add(13,'rokt-laks','Røkt laks halvside',189.9,'500 g',[.045,.75,.52,.93],'Gode hav','basics','kr/pk')
add(13,'lettost','Synnøve lettost',109.9,'Pris per kg',[.55,.66,.98,.93],'Synnøve','basics','kr/kg',note='Partivare. Pakkeprisen avhenger av faktisk vekt.')
add(14,'julepalegg','Julepålegg merket 3 for 2',None,'100–385 g, plukk og miks',[.025,.055,.98,.48],'Flere leverandører','basics',label='3 for 2',note='Gjelder julepålegg merket 3 for 2. 33 % trekkes fra i kassen, som oppgitt i avisen.')
for slug,name,price,pack,box,brand in [
 ('peppermakrell','Peppermakrell',29.9,'100 g',[.03,.49,.32,.665],'Gode hav'),
 ('rodbetsalat','Rødbetsalat',32.9,'400 g',[.34,.49,.65,.665],'REMA 1000'),
 ('waldorf','Waldorfsalat',36.9,'400 g',[.67,.49,.98,.665],'REMA 1000'),
 ('julebrunost','Julebrunost',49.9,'500 g',[.03,.68,.32,.93],'Tine'),
 ('edamer','Edamer',138,'850 g',[.34,.68,.65,.93],'Tine'),
 ('edamer-vellagret','Edamer vellagret',149,'850 g',[.67,.68,.98,.93],'Tine')]:add(14,slug,name,price,pack,box,brand,'basics','kr/pk')
add(15,'larfilet','Kylling lårfilet',109.9,'600 g',[.53,.15,.98,.39],'Solvinge','dinner','kr/pk')
add(15,'kjottprodukter','Utvalgte kjøttprodukter',59.9,'560–800 g, utvalgte varianter',[.04,.40,.50,.65],'Nordfjord / Solvinge','dinner')
add(15,'kyllingprodukter','Utvalgte kyllingprodukter',59.9,'600–790 g, utvalgte varianter',[.53,.40,.98,.65],'Solvinge','dinner')
add(15,'laksefilet','Laksefilet fersk',149.9,'650 g uten skinn',[.53,.66,.98,.93],'Gode hav','dinner','kr/pk',note='Partivare. Pris fra avisen.')
add(17,'sjokolade','Sjokolade storplater',29.9,'150–200 g, utvalgte varianter',[.06,.155,.98,.565],'Freia / Nidar',ends='31. des.',note='Kampanjeperiode 23.11.–31.12., oppgitt nederst på siden.')
add(17,'friele','Frokostkaffe',77.9,'500 g',[.03,.58,.50,.88],'Friele','basics',ends='31. des.',note='Kampanjeperiode 23.11.–31.12., oppgitt nederst på siden.')
add(17,'toalettpapir','Toalettpapir 24-pk',79.9,'458 m',[.52,.58,.98,.88],'REMA 1000',ends='31. des.',note='Kampanjeperiode 23.11.–31.12., oppgitt nederst på siden.')
add(18,'cola','Coca-Cola uten sukker',68.72,'4 × 1,5 l',[.12,.045,.98,.93],'Coca-Cola','other','kr/pk + pant',note='Medlemspris med REMA-appen (20 %). Ordinær pris 85,90 kr. Pant kommer i tillegg.',member=True)
add(19,'royal','Royal iskrem',69.9,'900 ml, utvalgte varianter',[.06,.025,.98,.565],'Diplom-Is')
add(19,'candyk','Candyking smågodt',59.9,'Pris per kopp',[.035,.58,.49,.93],'Candyking',amount='kr/kopp')
add(19,'bondens','Bondens potetchips',None,'2 × 180 g',[.51,.58,.98,.93],'Bondens',label='2 for 49,00',note='Samlet pris 49,00 kr ved kjøp av to poser à 180 g.')
for slug,name,price,box,brand in [
 ('hel-kalkun-prior','Hel kalkun, fryst',79,[.045,.14,.50,.385],'Prior'),
 ('kalkunbryst','Kalkunbryst, fryst',219.9,[.53,.14,.98,.385],'Prior'),
 ('kalkun-sous-vide','Kalkunfilet sous vide',349,[.045,.40,.50,.66],'Stange'),
 ('hel-kalkun-stange','Hel kalkun, fryst',89,[.53,.40,.98,.66],'Stange')]:add(20,slug,name,price,'Pris per kg',box,brand,'dinner','kr/kg')
add(20,'sauser','Stange sauser',29.9,'250 ml, utvalgte varianter',[.035,.67,.98,.93],'Stange','dinner')
add(21,'servietter','Motivservietter',19.9,'20 stk',[.06,.165,.98,.66],'REMA 1000')
add(21,'kubbelys','Kubbelys',29.9,'1 stk',[.035,.67,.50,.93],'REMA 1000')
add(21,'kronelys','Kronelys',39.9,'6–8 stk',[.52,.67,.98,.93],'REMA 1000')
add(22,'stromper','Strømpebukser og knestrømper',None,'Utvalgte varianter, plukk og miks',[.055,.13,.98,.93],'Inntil',label='3 for 2',note='Alle strømpebukser og knestrømper fra Inntil. 33 % trekkes fra i kassen, som oppgitt i avisen.')
tapas(23)
for slug,name,price,pack,box in [
 ('balsam','Moroccan Argan balsam',59.9,'200 ml',[.04,.21,.34,.665]),
 ('sjampo','Moroccan Argan sjampo',59.9,'250 ml',[.355,.21,.655,.665]),
 ('harspray','Extreme Hold hårspray',72.9,'200 ml',[.68,.21,.98,.665]),
 ('soft-mud','Define Men Soft Mud',47.9,'80 ml',[.04,.67,.50,.93]),
 ('clay','Define Men Moulding Clay',74.9,'80 ml',[.53,.67,.98,.93])]:add(24,slug,name,price,pack,box,'Define')
petrows=[
 [('catnip','Dreamies Catnip',19.9,'60 g','Dreamies'),('kylling','Dreamies kylling',19.9,'60 g','Dreamies'),('creamy','Creamy Chicken',19.9,'40 g','Dreamies')],
 [('sausage','Pedigree Sausages',29.9,'60 g','Pedigree'),('dentastix','Dentastix 7-pk',29.9,'110 g','Pedigree'),('tasty','Tasty Minis',29.9,'140 g','Pedigree')],
 [('fjaerkre','Sheba fjærkre',10.9,'85 g','Sheba'),('selection','Sheba Selection',10.9,'85 g','Sheba'),('tunfisk','Sheba tunfisk',10.9,'85 g','Sheba')],
 [('soup','Sheba Soup Tuna',39.9,'160 g','Sheba'),('fish','Fish Fresh & Fine',39.9,'300 g','Sheba'),('poultry','Poultry Fresh & Fine',39.9,'300 g','Sheba')]]
for row,items in enumerate(petrows):
    top,bottom=[(.12,.39),(.395,.575),(.58,.765),(.77,.935)][row]
    for col,(slug,name,price,pack,brand) in enumerate(items):
        left,right=[(.035,.34),(.355,.66),(.675,.98)][col]
        add(25,slug,name,price,pack,[left,top,right,bottom],brand,note='Trykt varepris. Førprisfeltet på siden viser «0,-» og brukes ikke som sammenligningspris.')
add(26,'sjokolade','Sjokolade storplater',29.9,'150–200 g, utvalgte varianter',[.025,.17,.98,.93],'Freia / Nidar')
for slug,name,price,pack,box in [
 ('julestjerne','Flergrenet julestjerne',49.9,'1 stk',[.06,.02,.98,.46]),
 ('svibel7','Svibel',10,'7 cm',[.08,.48,.49,.74]),
 ('svibel12','Svibel',39.9,'12 cm',[.54,.48,.98,.74]),
 ('roser','Ansvarsroser',99.9,'1 bukett',[.08,.75,.49,.93]),
 ('bukett','Sesongens bukett',149,'1 bukett',[.54,.75,.98,.93])]:add(27,slug,name,price,pack,box,'BAMA')

# Existing IDs retain their images, prices and saved-list identity; improve tile edges only.
overrides.update({
 'pizza':{'bounds':[.025,.575,.355,.945]},'coffee':{'bounds':[.375,.575,.635,.945]},'bread':{'bounds':[.65,.575,.98,.945]},
 'chicken':{'bounds':[.04,.15,.50,.39]},'fishcakes':{'bounds':[.04,.66,.50,.93]},
 'expand-rema-kremflote':{'bounds':[.035,.22,.35,.47]},'expand-rema-meierismor':{'bounds':[.12,.48,.64,.66]},'expand-rema-risgrot':{'bounds':[.665,.22,.98,.66]},
 'pork':{'bounds':[.035,.30,.38,.59]},'expand-rema-couscous':{'bounds':[.39,.30,.67,.49]},'expand-rema-crispi-mix':{'bounds':[.69,.30,.98,.49]},'expand-rema-tzatziki':{'bounds':[.39,.51,.67,.67]},'expand-rema-klasetomat':{'bounds':[.69,.51,.98,.67]},
 'expand-rema-mandelpotet':{'bounds':[.08,.305,.50,.50]},'expand-rema-bearnaisesaus':{'bounds':[.06,.505,.35,.68]},'expand-rema-brokkolini':{'bounds':[.36,.505,.615,.68]}
})
output={'offers':offers,'overrides':overrides,'reviewedPages':list(range(1,28)),'skipped':[{'page':16,'reason':'Kampanjeoverskrift uten identifiserbar vare eller kjøpbart tilbud.'}]}
(ROOT/'coverage-catalog/rema.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(f'REMA: {len(offers)} new mapped offer tiles; all 27 pages reviewed.')
