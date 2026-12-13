from pathlib import Path
from PIL import Image,ImageOps,ImageDraw
p=Path(r'C:/Users/harzmann.EH-SYSTEMHAUS/.codex/tmp/notruf-hardware-v01')
files=sorted(p.glob('page-*.png'))
for group in range((len(files)+8)//9):
    out=Image.new('RGB',(1110,1635),'#d9e1e6');d=ImageDraw.Draw(out)
    for i,f in enumerate(files[group*9:(group+1)*9]):
        im=Image.open(f).convert('RGB');im.thumbnail((350,510))
        x=10+(i%3)*370;y=25+(i//3)*540
        out.paste(im,(x,y));d.text((x,y-18),f.stem,fill='black')
    out.save(p/f'contact-{group+1}.png')
print(len(files),'pages rendered')
