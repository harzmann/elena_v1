"""Convert the existing ELENA asset to a firmware RGB565 bitmap; no new artwork."""
from pathlib import Path
from PIL import Image
import hashlib
ROOT=Path(__file__).absolute().parents[1]
src=ROOT/'simulator_rp2040/assets/elena-ui.png'
image=Image.open(src).convert('RGBA');image.thumbnail((40,52),Image.Resampling.LANCZOS)
canvas=Image.new('RGBA',(40,52),'white');canvas.alpha_composite(image,((40-image.width)//2,(52-image.height)//2));canvas=canvas.convert('RGB')
pixels=[((r>>3)<<11)|((g>>2)<<5)|(b>>3) for r,g,b in canvas.getdata()]
text='#pragma once\n#include <stdint.h>\n// Existing ELENA asset SHA256 '+hashlib.sha256(src.read_bytes()).hexdigest()+'\nnamespace logo10 {\ninline const uint16_t pixels[2080]={\n'
text+='\n'.join(','.join('0x%04x'%v for v in pixels[i:i+20])+',' for i in range(0,len(pixels),20))+'\n};\n}\n'
(ROOT/'firmware/include/elena_logo10.h').write_text(text,encoding='utf-8')
