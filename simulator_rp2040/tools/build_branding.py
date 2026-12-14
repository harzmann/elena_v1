"""Convert the unchanged operator-provided logo to app-icon and LCD pixel formats."""
from pathlib import Path
import hashlib
import json
import shutil
from PIL import Image, ImageOps

ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'assets/elena-logo.png'
logo=Image.open(source).convert('RGBA')
ui=ImageOps.contain(logo,(320,410),Image.Resampling.LANCZOS)
ui.save(ROOT/'assets/elena-ui.png',optimize=True)
web=ROOT.parent/'webzentrale/frontend/public'
if web.is_dir():shutil.copyfile(ROOT/'assets/elena-ui.png',web/'elena-logo.png')
icon=Image.new('RGBA',(256,256),(255,255,255,0))
small=ImageOps.contain(logo,(240,240),Image.Resampling.LANCZOS)
icon.alpha_composite(small,((256-small.width)//2,(256-small.height)//2))
icon.save(ROOT/'assets/elena.ico',sizes=[(n,n) for n in [16,24,32,48,64,128,256]])
lcd=Image.new('RGB',(240,240),'black')
background=Image.new('RGB',(238,238),'white')
small=ImageOps.contain(logo,(222,208),Image.Resampling.LANCZOS)
background.paste(small,((238-small.width)//2,3),small)
lcd.paste(background,(1,1))
pixels=[((r>>3)<<11)|((g>>2)<<5)|(b>>3) for r,g,b in lcd.convert('RGB').get_flattened_data()]
runs=[]
for value in pixels:
    if runs and runs[-1][1]==value and runs[-1][0]<65535:runs[-1][0]+=1
    else:runs.append([1,value])
assert sum(n for n,v in runs)==240*240
lines=['#pragma once','#include <stdint.h>','// Generated from the unchanged, operator-provided ELENA logo. RGB565 RLE.', 'inline constexpr uint16_t elena_logo_rle[][2]={']
lines+=['{%u,0x%04x},'%(n,v) for n,v in runs]
lines+=['};','inline constexpr unsigned elena_logo_runs=sizeof(elena_logo_rle)/sizeof(elena_logo_rle[0]);',
        'inline void elena_logo_draw(uint16_t*pixels){unsigned at=0;for(unsigned r=0;r<elena_logo_runs;r++)for(unsigned n=0;n<elena_logo_rle[r][0]&&at<57600;n++)pixels[at++]=elena_logo_rle[r][1];}']
(ROOT/'src/elena_splash.h').write_text('\n'.join(lines)+'\n',encoding='utf-8')
proof={'source':'Operator-provided ELENA logo, 2026-12-13; no source artwork changes','original_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'icon_sha256':hashlib.sha256((ROOT/'assets/elena.ico').read_bytes()).hexdigest(),'lcd_pixels':len(pixels),'rle_bytes':4*len(runs)}
(ROOT/'assets/branding.json').write_text(json.dumps(proof,indent=2),encoding='utf-8')
print(json.dumps({'icon':True,'lcd_rle_bytes':4*len(runs)}))
