"""Run the actual S3 AEC binary in the isolated, prepared QEMU container."""
from pathlib import Path
import subprocess,time,json,re
ROOT=Path(__file__).absolute().parents[1];OUT=ROOT/'output/virtual_tests_v09/aec';OUT.mkdir(parents=True,exist_ok=True)
cmd=['docker','exec','pico-notruf-v09-aec','/tmp/qemu/qemu/bin/qemu-system-xtensa','-M','esp32s3','-m','8M','-global','driver=ssi_psram,property=is_octal,value=true','-drive','file=/tmp/flash.bin,if=mtd,format=raw','-nographic','-no-reboot']
start=time.monotonic()
with (OUT/'QEMU.log').open('w',encoding='utf-8') as log:
    process=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT)
    while process.poll() is None and time.monotonic()-start<300:
        time.sleep(1)
        text=(OUT/'QEMU.log').read_text(encoding='utf-8',errors='replace')
        if 'AEC_RESULT ' in text or 'Guru Meditation' in text or 'Unsupported opcode' in text:break
    subprocess.run(['docker','stop','-t','1','pico-notruf-v09-aec'],capture_output=True)
    process.wait(timeout=10)
text=(OUT/'QEMU.log').read_text(encoding='utf-8',errors='replace');match=re.search(r'AEC_RESULT (\{[^\r\n]+\})',text)
report={'command':cmd,'seconds':round(time.monotonic()-start,2),'cpu':'Espressif QEMU esp32s3 Xtensa','qemu_release':'esp-develop-9.2.2-20261109','sdk':'Arduino 3.3.11 / IDF 5.5.5','scope':'Real S3 binary: synthetic linear echo + near-end tone, direct Espressif FD_LOW_COST backend and RFC4231 HMAC. No I2S, WiFi, DMA timing or room acoustics emulated.','result':json.loads(match.group(1)) if match else None,'success':bool(match and json.loads(match.group(1)).get('numeric_pass'))}
(OUT/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(json.dumps(report))
