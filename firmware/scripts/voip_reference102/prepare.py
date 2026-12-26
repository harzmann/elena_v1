"""Copyright (c) 2026 Joerg Harzmann.

Prepare an isolated, compile-only Espressif SIP reference. Never flash or deploy.
Vendor archives remain pinned and intact; adaptations are applied to copies.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
BOARD = "waveshare_s3_amoled_132_audio"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def config_values(path):
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("CONFIG_"):
            name, value = line.split("=", 1)
            values[name] = value
        elif line.startswith("# CONFIG_") and line.endswith(" is not set"):
            values[line[2:-11]] = "n"
    return values


def replace_once(path, old, new):
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise RuntimeError(f"Upstream patch context mismatch: {path.name}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def prepare(cache, work, env):
    # Refuse reuse: the generator may remove sdkconfig when switching boards.
    work.mkdir(parents=True, exist_ok=False)
    (work / "NOT_FOR_DEPLOY.txt").write_text(
        "Compile-only reference. No validated ELENA delivery identity. "
        "Experimental application, no operational acceptance. Do not flash these binaries.\n", encoding="utf-8")
    sources = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
    originals = {}
    for name, spec in sources.items():
        archive = cache / spec["archive"]
        if not archive.exists():
            data = urllib.request.urlopen(spec["url"], timeout=90).read()
            if hashlib.sha256(data).hexdigest() != spec["sha256"]:
                raise RuntimeError("Archive SHA256 mismatch: " + name)
            archive.write_bytes(data)
        if sha(archive) != spec["sha256"]:
            raise RuntimeError("Cached archive SHA256 mismatch: " + name)
        dest = work / "upstream" / name
        dest.mkdir(parents=True)
        with zipfile.ZipFile(archive) as z:
            seen = set()
            for entry in z.infolist():
                path = PurePosixPath(entry.filename)
                if (path.is_absolute() or ".." in path.parts or ":" in entry.filename
                        or "\\" in entry.filename or stat.S_ISLNK(entry.external_attr >> 16)
                        or entry.filename.casefold() in seen):
                    raise RuntimeError("Unsafe archive path")
                seen.add(entry.filename.casefold())
            z.extractall(dest)
        originals[name] = dest / spec["subdirectory"]
    project = work / "project"
    shutil.copytree(originals["sip_cli"], project)
    manager = project / "components/esp_board_manager"
    service = project / "components/esp_sip_service"
    shutil.copytree(originals["esp_board_manager-0.7.0"], manager)
    shutil.copytree(originals["esp_sip_service-0.5.0"], service)
    shutil.copytree(HERE / "boards", project / "boards")
    for filename in ("reference_metrics102.c", "reference_metrics102.h"):
        shutil.copy2(HERE / filename, project / "main" / filename)
    shutil.copy2(HERE / "reference_metrics102.h", service / "private_inc/reference_metrics102.h")
    # Preserve vendor copyright/license text in every modified source.
    replace_once(project / "main/app_main.c", "static void init_board(void)\n{",
                 "static void init_board(void)\n{\n"
                 "    /* ELENA adaptation (c) 2026 Joerg Harzmann: Waveshare codec supply. */\n"
                 "    ESP_ERROR_CHECK(esp_board_periph_init(\"gpio_codec_power\"));\n")
    app = project / "main/app_main.c"
    replace_once(app, "void app_main(void)\n{", "void app_main(void)\n{\n    /* Headless voice path: never dump SIP packets or keys to the USB console. */\n    esp_log_level_set(\"*\", ESP_LOG_WARN);\n")
    replace_once(app, '#include "esp_netif.h"', '#include "esp_netif.h"\n'
                 '#include "esp_netif_sntp.h"\n#include "esp_wifi.h"\n#include "reference_metrics102.h"')
    replace_once(app, '    ESP_ERROR_CHECK(sip_cli_start());',
                 '    ESP_ERROR_CHECK(sip_cli_start());\n    elena_ref102_register_metrics();')
    replace_once(app, '            ESP_LOGI(TAG, "Wi-Fi connected");', '            ESP_LOGI(TAG, "Wi-Fi connected");\n            printf("ELENA_WIFI_TIME_READY\\n");')
    # Device-name constants exist even when their board feature is disabled.
    text = app.read_text(encoding="utf-8")
    if text.count('#ifdef ESP_BOARD_DEVICE_NAME_DISPLAY_LCD') != 2 or text.count('#ifdef ESP_BOARD_DEVICE_NAME_CAMERA') != 1:
        raise RuntimeError("Unexpected upstream optional-device guards")
    text = text.replace('#ifdef ESP_BOARD_DEVICE_NAME_DISPLAY_LCD', '#if CONFIG_ESP_BOARD_DEV_DISPLAY_LCD_SUPPORT')
    text = text.replace('#ifdef ESP_BOARD_DEVICE_NAME_CAMERA', '#if CONFIG_ESP_BOARD_DEV_CAMERA_SUPPORT')
    app.write_text(text, encoding="utf-8")
    replace_once(app, '            ESP_LOGI(TAG, "Wi-Fi connected");',
                 '            /* ELENA adaptation: match the measured awake Wi-Fi mode; verify TLS time. */\n'
                 '            ESP_RETURN_ON_ERROR(esp_wifi_set_ps(WIFI_PS_NONE), TAG, "Disable power save");\n'
                 '            static bool sntp_started;\n'
                 '            if (!sntp_started) {\n'
                 '                esp_sntp_config_t time_cfg = ESP_NETIF_SNTP_DEFAULT_CONFIG("pool.ntp.org");\n'
                 '                ESP_RETURN_ON_ERROR(esp_netif_sntp_init(&time_cfg), TAG, "Start time sync");\n'
                 '                sntp_started = true;\n'
                 '            }\n'
                 '            ESP_RETURN_ON_ERROR(esp_netif_sntp_sync_wait(pdMS_TO_TICKS(15000)), TAG, "TLS time sync");\n'
                 '            ESP_LOGI(TAG, "Wi-Fi connected");')
    # Never erase the existing station configuration as an automatic error recovery.
    replace_once(app, '        ESP_RETURN_ON_ERROR(nvs_flash_erase(), TAG, "Erase NVS");\n'
                 '        ret = nvs_flash_init();',
                 '        /* ELENA reference: preserve previous firmware NVS for rollback. */\n'
                 '        return ret;')
    session = project / "main/sip_session.c"
    # Upstream references CAMERA/DISPLAY macros even on an audio-only board.
    replace_once(session, "    void *cam = NULL;", "#if CONFIG_ESP_BOARD_DEV_CAMERA_SUPPORT\n    void *cam = NULL;")
    replace_once(session, "    *out_capture = capture;\n    return ESP_OK;\n}\n\nstatic esp_err_t build_player",
                 "    *out_capture = capture;\n    return ESP_OK;\n#else\n"
                 "    return ESP_ERR_NOT_SUPPORTED;\n#endif\n}\n\nstatic esp_err_t build_player")
    replace_once(session, "    esp_video_player_service_setup_t setup = ESP_VIDEO_PLAYER_SERVICE_SETUP_DEFAULT();",
                 "#if CONFIG_ESP_BOARD_DEV_DISPLAY_LCD_SUPPORT\n"
                 "    esp_video_player_service_setup_t setup = ESP_VIDEO_PLAYER_SERVICE_SETUP_DEFAULT();")
    replace_once(session, "    *out_player = player;", "#endif\n    *out_player = player;")
    replace_once(session, '    ESP_RETURN_ON_FALSE(!s_session.active,',
                 '    /* ELENA reference (c) 2026 Joerg Harzmann: fixed comparable media, no downgrade. */\n'
                 '    ESP_RETURN_ON_FALSE(opts->transport && strcmp(opts->transport, "tls") == 0 &&\n'
                 '        opts->srtp_mode == ESP_RTC_SRTP_REQUIRED && !opts->p2p_mode &&\n'
                 '        opts->audio_codec == ESP_CAPTURE_FMT_ID_G711A && opts->sample_rate == 8000 &&\n'
                 '        opts->video_codec == 0, ESP_ERR_INVALID_ARG, TAG, "Require TLS/SRTP and PCMA64 audio only");\n'
                 '    ESP_RETURN_ON_FALSE(!s_session.active,')
    replace_once(session, '#include <inttypes.h>', '#include <inttypes.h>\n#include <time.h>')
    replace_once(session, '#include "sip_example.h"', '#include "sip_example.h"\n#include "reference_metrics102.h"')
    replace_once(session, '#include "esp_player_service.h"',
                 '#include "esp_player_service.h"\n#include "esp_player_service_playback.h"')
    replace_once(session, '    ESP_RETURN_ON_ERROR(esp_video_player_service_create(&cfg, &player), TAG, "Create player service");',
                 '    ESP_RETURN_ON_ERROR(esp_video_player_service_create(&cfg, &player), TAG, "Create player service");\n'
                 '    /* Reference bring-up has no AEC: keep the physical output muted. */\n'
                 '    ESP_RETURN_ON_ERROR(esp_player_service_set_output_volume(player, 0), TAG, "Mute reference output");')
    replace_once(session, '        case ESP_SIP_SERVICE_EVENT_CALL_ANSWERED: {',
                 '        case ESP_SIP_SERVICE_EVENT_CALL_ANSWERED: {\n            elena_ref102_new_call();')
    replace_once(session, '    /* The option strings come from the CLI stack, so keep private copies. */',
                 '    ESP_RETURN_ON_FALSE(time(NULL) >= 1735689600, ESP_ERR_INVALID_STATE, TAG, "TLS requires synchronized time");\n'
                 '    /* The option strings come from the CLI stack, so keep private copies. */')
    replace_once(project / "main/sip_settings.h", "#define SIP_DEFAULT_SRTP_MODE  ESP_RTC_SRTP_OFF",
                 "/* ELENA reference (c) 2026 Joerg Harzmann: authenticated Internet media. */\n"
                 "#define SIP_DEFAULT_SRTP_MODE  ESP_RTC_SRTP_REQUIRED")
    # High-level 0.5.0 wrapper omits the public RTC trust-bundle field entirely.
    replace_once(service / "src/esp_sip_service.c", '#include "esp_sip_service_priv.h"',
                 '#include "esp_sip_service_priv.h"\n'
                 '/* ELENA adaptation (c) 2026 Joerg Harzmann: server certificate verification. */\n'
                 '#include "esp_crt_bundle.h"')
    replace_once(service / "src/esp_sip_service.c", "        .uri = service->uri,",
                 "        .uri = service->uri,\n        .crt_bundle_attach = esp_crt_bundle_attach,")
    if (HERE / "reference_ca.pem").exists():
        # A dedicated public test CA; private keys remain on the pilot server.
        shutil.copy2(HERE / "reference_ca.pem", project / "main/reference_ca.pem")
        replace_once(project / "main/CMakeLists.txt", 'INCLUDE_DIRS "./")',
                     'INCLUDE_DIRS "./" EMBED_TXTFILES "reference_ca.pem")')
        replace_once(service / "src/esp_sip_service.c", '#include "esp_crt_bundle.h"',
                     '#include "esp_crt_bundle.h"\n'
                     'extern const unsigned char elena_reference_ca[] asm("_binary_reference_ca_pem_start");')
        replace_once(service / "src/esp_sip_service.c", '        .crt_bundle_attach = esp_crt_bundle_attach,',
                     '        .cert_pem = (const char *)elena_reference_ca,')
    for filename in ("esp_sip_uplink.c", "esp_sip_downlink.c"):
        replace_once(service / "src" / filename, '#include "esp_sip_service_priv.h"',
                     '#include "esp_sip_service_priv.h"\n#include "reference_metrics102.h"')
    replace_once(service / "src/esp_sip_uplink.c",
                 '    if (esp_media_provider_read_frame(&service->uplink.provider, &frame, 0) != ESP_OK) {\n'
                 '        return 0;\n    }\n    return (int)frame.size;',
                 '    if (esp_media_provider_read_frame(&service->uplink.provider, &frame, 0) != ESP_OK) {\n'
                 '        elena_ref102_tx(0);\n        return 0;\n    }\n'
                 '    elena_ref102_tx((unsigned)frame.size);\n    return (int)frame.size;')
    # One occurrence is audio, another video; restrict the patch to the audio block.
    replace_once(service / "src/esp_sip_downlink.c",
                 '    return esp_media_track_write_frame(service->downlink.mngr, &frame, 0) == ESP_OK ? 0 : -1;\n'
                 '}\n\nint sip_downlink_receive_video',
                 '    int accepted = esp_media_track_write_frame(service->downlink.mngr, &frame, 0) == ESP_OK;\n'
                 '    elena_ref102_rx((unsigned)len, accepted);\n    return accepted ? 0 : -1;\n'
                 '}\n\nint sip_downlink_receive_video')
    # ELENA native application integration (c) 2026 Joerg Harzmann.
    for name in ("call_policy103.h", "aec_backend103.h", "aec_source103.h", "aec_source103.cpp",
                 "native_runtime103.h", "native_runtime103.cpp", "native_service_adapter103.c", "native_provision103.c", "native_https_control103.c", "media_observer103.c"):
        shutil.copy2(HERE / name, project / "main" / name)
    for name in ("lab_core.h", "operator_state22.h", "aec_backend09.h"):
        shutil.copy2(HERE.parents[1] / "include" / name, project / "main" / name)
    shutil.copy2(HERE / "native_runtime103.h", service / "private_inc/native_runtime103.h")
    replace_once(app, '#include "reference_metrics102.h"',
                 '#include "reference_metrics102.h"\n#include "native_runtime103.h"')
    replace_once(app, '    elena_ref102_register_metrics();',
                 '    elena_ref102_register_metrics();\n    elena_native103_init();')
    replace_once(session, '#include "reference_metrics102.h"',
                 '#include "reference_metrics102.h"\n#include "native_runtime103.h"\n#include "aec_source103.h"')
    replace_once(session, 'static sip_session_t s_session;',
                 'static sip_session_t s_session;\nstatic esp_capture_audio_src_if_t *s_aec_source;')
    replace_once(session, '    esp_service_t *service = (esp_service_t *)ctx;',
                 '    elena_native103_event(event);\n    esp_service_t *service = (esp_service_t *)ctx;')
    replace_once(session, '        esp_audio_capture_service_setup_t setup = {',
                 '        dev_audio_codec_handles_t *adc = NULL;\n'
                 '        ret = esp_board_manager_get_device_handle(ESP_BOARD_DEVICE_NAME_AUDIO_ADC, (void **)&adc);\n'
                 '        if (ret != ESP_OK) { esp_capture_service_destroy(capture); return ret; }\n'
                 '        s_aec_source = elena_aec103_create(adc->codec_dev);\n'
                 '        if (!s_aec_source) { esp_capture_service_destroy(capture); return ESP_ERR_NO_MEM; }\n'
                 '        esp_audio_capture_service_setup_t setup = {\n            .audio_src = s_aec_source,')
    replace_once(session, '            .fixed_src_sample_rate = opts->sample_rate,',
                 '            .fixed_src_sample_rate = 16000,')
    replace_once(session, '            (void)esp_capture_service_destroy(capture);\n            return ret;',
                 '            (void)esp_capture_service_destroy(capture);\n'
                 '            elena_aec103_destroy(s_aec_source); s_aec_source = NULL;\n            return ret;')
    replace_once(session, '    audio_setup.fixed_out_sample_info.sample_rate = opts->sample_rate;',
                 '    audio_setup.fixed_out_sample_info.sample_rate = 16000;')
    replace_once(session, '    /* Reference bring-up has no AEC: keep the physical output muted. */\n'
                 '    ESP_RETURN_ON_ERROR(esp_player_service_set_output_volume(player, 0), TAG, "Mute reference output");',
                 '    /* AEC uses the synchronous ES8311 DAC loopback; policy gates both directions. */\n'
                 '    ESP_RETURN_ON_ERROR(esp_player_service_set_output_volume(player, 75), TAG, "Speaker volume");')
    replace_once(session, 'static void session_release(void)\n{',
                 'static void session_release(void)\n{\n    elena_native103_bind(NULL);')
    replace_once(session, '        s_session.capture = NULL;',
                 '        s_session.capture = NULL;\n        elena_aec103_destroy(s_aec_source); s_aec_source = NULL;')
    replace_once(session, '        ret = esp_service_start(ESP_SERVICE_BASE(s_session.sip));',
                 '        elena_native103_bind(s_session.sip);\n        ret = esp_service_start(ESP_SERVICE_BASE(s_session.sip));')
    for name in ("esp_sip_uplink.c", "esp_sip_downlink.c"):
        replace_once(service / "src" / name, '#include "reference_metrics102.h"',
                     '#include "reference_metrics102.h"\n#include "native_runtime103.h"')
    replace_once(service / "src/esp_sip_uplink.c", '    elena_ref102_tx((unsigned)frame.size);',
                 '    elena_native103_tx(data, frame.size);\n    elena_ref102_tx((unsigned)frame.size);')
    replace_once(service / "src/esp_sip_downlink.c", '    uint32_t pts = next_pts(service, &service->downlink.audio_pts, service->downlink.audio_frame_duration_ms);',
                 '    elena_native103_rx(data, (size_t)len);\n    uint32_t pts = next_pts(service, &service->downlink.audio_pts, service->downlink.audio_frame_duration_ms);')
    replace_once(session, '    ESP_RETURN_ON_ERROR(esp_player_service_set_output_volume(player, 75), TAG, "Speaker volume");',
                 '    ESP_RETURN_ON_ERROR(esp_player_service_set_output_volume(player, 75), TAG, "Speaker volume");\n'
                 '    ESP_RETURN_ON_ERROR(elena_native103_observer_bind(player), TAG, "Player observer");')
    with (project / "main/CMakeLists.txt").open("a", encoding="utf-8") as f:
        f.write('\ntarget_link_options(${COMPONENT_LIB} INTERFACE "-Wl,--wrap=esp_codec_dev_write")\n')
    # Attach the nonblocking ADC overflow observer while the channel is READY,
    # before Board Manager starts its clock. No live channel is stopped for diagnostics.
    peripheral = manager / "peripherals/periph_i2s/periph_i2s.c"
    replace_once(peripheral, '#include "periph_i2s.h"',
                 '#include "periph_i2s.h"\n'
                 '/* ELENA observation (c) 2026 Joerg Harzmann: no work or allocation in ISR. */\n'
                 'extern void elena_native103_attach_rx(i2s_chan_handle_t rx);')
    text = peripheral.read_text(encoding="utf-8")
    if text.count('err = i2s_channel_enable(slot->chan_in);') != 3:
        raise RuntimeError("Unexpected Board Manager RX enable sites")
    peripheral.write_text(text.replace('err = i2s_channel_enable(slot->chan_in);',
                         'elena_native103_attach_rx(slot->chan_in);\n            err = i2s_channel_enable(slot->chan_in);'), encoding="utf-8")
    # Match the measured Waveshare ES8311 PGA setting, not the Korvo example gain.
    replace_once(project / "main/sip_settings.h", '#define SIP_MIC_GAIN  32.0f',
                 '/* ELENA Waveshare baseline (c) 2026 Joerg Harzmann: 6 dB microphone PGA. */\n'
                 '#define SIP_MIC_GAIN  6.0f')
    # Pin all directly selected releases; resolved transitives are recorded below.
    import yaml
    manifest = project / "main/idf_component.yml"
    cfg = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    cfg["dependencies"]["espressif/esp_board_manager"]["version"] = "==0.7.0"
    cfg["dependencies"]["espressif/esp_sip_service"]["version"] = "==0.5.0"
    cfg["dependencies"]["espressif/esp_media_protocols"] = {"version": "==1.0.3", "require": "public"}
    cfg["dependencies"]["espressif/esp_boards"] = {"version": "==0.7.3"}
    manifest.write_text(yaml.safe_dump(cfg, sort_keys=True), encoding="utf-8")
    defaults = project / "sdkconfig.defaults"
    replace_once(defaults, "CONFIG_ESPTOOLPY_FLASHMODE_QIO=y", "CONFIG_ESPTOOLPY_FLASHMODE_DIO=y")
    replace_once(defaults, "CONFIG_PARTITION_TABLE_OFFSET=0xA000", "CONFIG_PARTITION_TABLE_OFFSET=0x8000")
    replace_once(defaults, "CONFIG_ESP_CAPTURE_ENABLE_VIDEO=y", "# CONFIG_ESP_CAPTURE_ENABLE_VIDEO is not set")
    with defaults.open("a", encoding="utf-8") as f:
        f.write('\nCONFIG_MBEDTLS_CERTIFICATE_BUNDLE=y\n'
                'CONFIG_MBEDTLS_CERTIFICATE_BUNDLE_DEFAULT_FULL=y\n'
                'CONFIG_SIP_EXAMPLE_TRANSPORT_TLS=y\nCONFIG_SIP_EXAMPLE_SERVER_PORT=5061\n'
                'CONFIG_SIP_EXAMPLE_WIFI_SSID=""\nCONFIG_SIP_EXAMPLE_WIFI_PASSWORD=""\n'
                'CONFIG_SIP_EXAMPLE_USER=""\nCONFIG_SIP_EXAMPLE_PASSWORD=""\n'
                'CONFIG_SIP_EXAMPLE_SERVER=""\n')
        f.write('CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y\n')
    (project / "partitions.csv").write_text(
        '# ELENA reference (c) 2026 Joerg Harzmann; keep original NVS location.\n'
        'nvs, data, nvs, 0x9000, 0x6000,\n'
        'factory, app, factory, 0x10000, 6M,\n', encoding="utf-8")
    # Remove camera/16MB defaults rather than depending on conflicting choices.
    (project / "sdkconfig.defaults.esp32s3").write_text(
        'CONFIG_ESP_DEFAULT_CPU_FREQ_MHZ_240=y\n'
        'CONFIG_ESP32S3_INSTRUCTION_CACHE_32KB=y\n'
        'CONFIG_ESP32S3_DATA_CACHE_64KB=y\n'
        'CONFIG_ESP32S3_DATA_CACHE_LINE_64B=y\n'
        'CONFIG_ESPTOOLPY_FLASHSIZE_8MB=y\n'
        'CONFIG_SPIRAM_MODE_OCT=y\nCONFIG_SPIRAM_SPEED_80M=y\n', encoding="utf-8")
    replace_once(project / "CMakeLists.txt", 'include($ENV{IDF_PATH}/tools/cmake/project.cmake)',
                 '# ELENA: load board feature defaults when using the standalone generator.\n'
                 'set(SDKCONFIG_DEFAULTS "sdkconfig.defaults;components/gen_bmgr_codes/board_manager.defaults")\n'
                 'include($ENV{IDF_PATH}/tools/cmake/project.cmake)')
    with (work / "board-generator.log").open("w", encoding="utf-8") as log:
        subprocess.run([str(Path(env["IDF_PYTHON_ENV_PATH"]) / "Scripts/python.exe"),
                        str(manager / "gen_bmgr_config_codes.py"), "-b", BOARD,
                        "-c", str(project / "boards"), "--project-dir", str(project)],
                       env=env, cwd=project, stdout=log, stderr=subprocess.STDOUT, check=True)
    if (HERE / "sdkconfig.lock").is_file():
        shutil.copy2(HERE / "sdkconfig.lock", project / "sdkconfig")
    (work / "preparation.json").write_text(json.dumps({
        "target": "esp32s3", "board": BOARD, "sources": sources,
        "files": {p.relative_to(project).as_posix(): sha(p) for p in project.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc"},
        "deployable": False, "emergency_p100_integrated": True, "operational_acceptance": False,
    }, indent=2), encoding="utf-8")
    return project


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--environment", type=Path, required=True)
    parser.add_argument("--compile", action="store_true")
    args = parser.parse_args()
    env = dict(os.environ, **json.loads(args.environment.read_text(encoding="utf-8")))
    core = Path(env["IDF_PATH"]).parent
    env["PATH"] = os.pathsep.join([str(Path(env["IDF_PYTHON_ENV_PATH"]) / "Scripts"),
        str(core / "tool-cmake/bin"), str(core / "tool-ninja"),
        str(core / "toolchain-xtensa-esp-elf/bin"), env["PATH"]])
    env["IDF_COMPONENT_CHECK_NEW_VERSION"] = "0"
    env["IDF_TARGET"] = "esp32s3"
    env["PYTHONUTF8"] = "1"
    pins = json.loads((HERE / "dependency-pins.json").read_text(encoding="utf-8"))
    env["IDF_COMPONENT_CONSTRAINTS"] = ";".join(name + "==" + spec["version"] for name, spec in pins.items())
    project = prepare(args.cache.resolve(), args.work.resolve(), env)
    if args.compile:
        with (args.work / "compile.log").open("w", encoding="utf-8") as log:
            subprocess.run([str(Path(env["IDF_PYTHON_ENV_PATH"]) / "Scripts/python.exe"),
                            str(Path(env["IDF_PATH"]) / "tools/idf.py"), "-B", str(args.work / "build"),
                            "-D", "CMAKE_NINJA_FORCE_RESPONSE_FILE=ON", "build"],
                           env=env, cwd=project, stdout=log, stderr=subprocess.STDOUT, check=True)
    print("REFERENCE_PREPARED", args.work, flush=True)


if __name__ == "__main__":
    main()
