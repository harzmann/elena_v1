"""Copyright (c) 2026 Joerg Harzmann. Derive a peripheral-free synthetic S3 test from the pinned SIP reference."""
import importlib.util,json,shutil
from pathlib import Path
HERE=Path(__file__).absolute().parent
spec=importlib.util.spec_from_file_location('elena_reference102_prepare',HERE.parent/'voip_reference102/prepare.py')
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
sha=base.sha;config_values=base.config_values

def body(text,signature,replacement):
 start=text.index(signature);opening=text.index('{',start);depth=1;position=opening+1
 # These selected upstream bodies contain no unbalanced braces in quoted text.
 while depth:
  if text[position]=='{':depth+=1
  elif text[position]=='}':depth-=1
  position+=1
 return text[:opening]+'{\n'+replacement+'\n}'+text[position:]

def edit(path,operation):
 text=path.read_text(encoding='utf-8');path.write_text(operation(text),encoding='utf-8')

def prepare(cache,work,env):
 project=base.prepare(cache,work,env);main=project/'main';service=project/'components/esp_sip_service'
 for name in ('synthetic104.h','synthetic104.cpp','udp_observer104.c','wifi_diag104.c'):shutil.copy2(HERE/name,main/name)
 shutil.copy2(HERE/'synthetic104.h',service/'private_inc/synthetic104.h')
 def session(text):
  text=text.replace('#include "aec_source103.h"','#include "synthetic104.h"').replace('static esp_capture_audio_src_if_t *s_aec_source;','')
  text=text.replace('        elena_aec103_destroy(s_aec_source); s_aec_source = NULL;','')
  for signature in ('static esp_err_t build_capture(', 'static esp_err_t build_player('):text=body(text,signature,'    return ESP_ERR_NOT_SUPPORTED; /* No hardware media services in profile104. */')
  text=body(text,'static void apply_mic_gain(','    (void)db; /* No codec or I2C device. */')
  text=body(text,'static void configure_uplink_encoder(','    /* No capture service. PCMA test frames are generated directly. */')
  begin=text.index('esp_err_t sip_session_start(');opening=text.index('{',begin);cut=text.index('    esp_err_t ret = build_capture(',opening)
  prefix=text[opening+1:cut]
  replacement=prefix+'''    /* ELENA synthetic104: keep account/security setup, remove both hardware media ends. */
    esp_err_t ret=build_sip(&s_session.opts,&s_session.sip);
    if(ret==ESP_OK){elena_native103_bind(s_session.sip);ret=esp_service_start(ESP_SERVICE_BASE(s_session.sip));}
    if(ret!=ESP_OK){session_release();return ret;}
    s_session.active=true;
    return ESP_OK;'''
  text=body(text,'esp_err_t sip_session_start(',replacement)
  text=text.replace('            elena_ref102_new_call();','            elena_ref102_new_call();\n            elena_synthetic104_call_begin();')
  assert 'elena_aec103_' not in text
  return text
 edit(main/'sip_session.c',session)
 edit(main/'app_main.c',lambda t:body(t,'static void init_board(void)','    /* Profile104 never initializes a board peripheral or GPIO. */'))
 def runtime(text):
  text=text.replace('#include "aec_source103.h"','#include "synthetic104.h"').replace('elena_aec103_ready','elena_synthetic104_ready').replace('elena_aec103_report','elena_synthetic104_report')
  text=body(text,'void touch(void*)','    /* CLI-only synthetic test. No touch hardware or GPIO access. */')
  text=text.replace(' ESP_ERROR_CHECK(elena_native103_audio_scheduler());',' /* No audio task/scheduler registration in profile104. */')
  text=text.replace(' BaseType_t touch_created=xTaskCreatePinnedToCore(touch,"elena_touch",3072,nullptr,2,nullptr,1);\n ESP_ERROR_CHECK(touch_created==pdPASS?ESP_OK:ESP_ERR_NO_MEM);',' /* No touch task in this test profile. */')
  text=text.replace('&&touchReady&&','&&elena_synthetic104_ready()&&')
  text=text.replace('"elena_sip103"','"elena_syn104"')
  assert 'xTaskCreatePinnedToCore(touch' not in text and 'elena_aec103_' not in text
  return text
 edit(main/'native_runtime103.cpp',runtime)
 # The identified FH4R2 has2MB Quad PSRAM. Keep the low-priority HTTPS stack external.
 edit(main/'native_provision103.c',lambda t:t.replace('"elena_sip103"','"elena_syn104"'))
 # Preserve the original source marker; the implementation is deliberately absent in this profile.
 (main/'media_observer103.c').write_text('// Copyright (c) 2026 Joerg Harzmann. Profile104 observer stubs live in synthetic104.cpp; no codec/I2S access.\n')
 (main/'aec_source103.cpp').unlink()
 edit(main/'CMakeLists.txt',lambda t:t.replace('target_link_options(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=esp_codec_dev_write")','target_link_options(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=lwip_sendto" "-Wl,--wrap=lwip_recvfrom")'))
 # The board component remains a pinned dependency, but no peripheral is initialized.
 periph=project/'components/esp_board_manager/peripherals/periph_i2s/periph_i2s.c';assert periph.is_file()
 edit(periph,lambda t:t.replace('elena_native103_attach_rx(slot->chan_in);\n            ',''))
 def uplink(text):
  text=text.replace('#include "native_runtime103.h"','#include "native_runtime103.h"\n#include "synthetic104.h"')
  return body(text,'int sip_uplink_send_audio(','''    if(ctx==NULL||data==NULL||len<160)return 0;
    int bytes=elena_synthetic104_fill(data,len);
    if(bytes<=0){elena_ref102_tx(0);return 0;}
    elena_native103_tx(data,(size_t)bytes);elena_ref102_tx((unsigned)bytes);
    return bytes;''')
 edit(service/'src/esp_sip_uplink.c',uplink)
 def downlink(text):
  text=text.replace('#include "native_runtime103.h"','#include "native_runtime103.h"\n#include "synthetic104.h"')
  return body(text,'int sip_downlink_receive_audio(','''    if(ctx==NULL||data==NULL||len<=0)return -1;
    elena_synthetic104_receive(data,(size_t)len);
    int accepted=len==160;
    if(accepted)elena_native103_rx(data,(size_t)len);
    elena_ref102_rx((unsigned)len,accepted);
    return accepted?0:-1;''')
 edit(service/'src/esp_sip_downlink.c',downlink)
 # Mini-specific4MB Flash /2MB Quad PSRAM; never flash this configuration to the Octal-PSRAM Waveshare.
 def config(text):
  text=text.replace('CONFIG_ESPTOOLPY_FLASHSIZE_8MB=y','# CONFIG_ESPTOOLPY_FLASHSIZE_8MB is not set').replace('# CONFIG_ESPTOOLPY_FLASHSIZE_4MB is not set','CONFIG_ESPTOOLPY_FLASHSIZE_4MB=y').replace('CONFIG_ESPTOOLPY_FLASHSIZE="8MB"','CONFIG_ESPTOOLPY_FLASHSIZE="4MB"').replace('CONFIG_SPIRAM_MODE_OCT=y','CONFIG_SPIRAM_MODE_QUAD=y')
  return text
 edit(project/'sdkconfig',config)
 if (HERE/'sdkconfig.lock').exists():shutil.copy2(HERE/'sdkconfig.lock',project/'sdkconfig')
 partitions=list(project.glob('*.csv'));assert len(partitions)==1
 partitions[0].write_text('# Copyright (c) 2026 Joerg Harzmann. Synthetic104 test,4MB flash, no OTA.\nnvs,data,nvs,0x9000,0x6000,\nphy_init,data,phy,0xf000,0x1000,\nfactory,app,factory,0x10000,0x300000,\n')
 previous=json.loads((work/'preparation.json').read_text());previous.update(profile='synthetic104-mini-quad',audio_hardware=False,aec_enabled=False,psram_used=True)
 previous['files']={p.relative_to(project).as_posix():sha(p) for p in project.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}
 (work/'preparation.json').write_text(json.dumps(previous,indent=2));return project
