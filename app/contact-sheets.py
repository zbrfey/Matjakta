from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
root=Path(__file__).resolve().parent
for chain in ['rema','extra','kiwi','spar','meny']:
    files=sorted((root/'assets'/chain).glob('[0-9][0-9].jpg'))[:16]
    if not files:continue
    sheet=Image.new('RGB',(800,330*((len(files)+3)//4)),'#eeeeee');draw=ImageDraw.Draw(sheet)
    for i,file in enumerate(files):
        image=Image.open(file);image.thumbnail((190,300));x=(i%4)*200+(200-image.width)//2;y=(i//4)*330+22
        sheet.paste(image,(x,y));draw.text(((i%4)*200+8,(i//4)*330+4),f'{chain} {file.stem}',fill='#111111')
    sheet.save(root/'research'/f'{chain}-contact.jpg',quality=88)
