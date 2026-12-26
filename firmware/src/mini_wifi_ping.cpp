#ifdef ELENA_MINI_WIFI_PING
// Copyright (c) 2026 Joerg Harzmann. Standalone Mini Wi-Fi/router endurance test.
// USB configuration stays in RAM; no alarm, audio or station protocol runs here.
#include <Arduino.h>
#include <ArduinoJson.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <ping/ping_sock.h>
#include <atomic>

namespace {
constexpr uint32_t Duration = 30u * 60u * 1000u;
struct Event { uint32_t at, seq, rtt, reason; uint8_t kind; };
QueueHandle_t events;
std::atomic<uint32_t> dropped{0};
esp_ping_handle_t ping = nullptr;
bool running = false, finished = false, stopping = false;
bool configured = false;
uint32_t lastReconnect = 0;
uint32_t started = 0, sent = 0, received = 0, disconnects = 0;
uint32_t minRtt = UINT32_MAX, maxRtt = 0;
uint64_t totalRtt = 0;
String line;
bool overflow = false;
void post(Event e) { if (xQueueSend(events, &e, 0) != pdTRUE) ++dropped; }
void result(esp_ping_handle_t h, bool ok) {
    Event e{millis(), 0, 0, 0, uint8_t(ok ? 1 : 2)};
    esp_ping_get_profile(h, ESP_PING_PROF_SEQNO, &e.seq, sizeof(uint16_t));
    if (ok) esp_ping_get_profile(h, ESP_PING_PROF_TIMEGAP, &e.rtt, sizeof(e.rtt));
    post(e);
}
void emit(JsonDocument& doc) { serializeJson(doc, Serial); Serial.println(); }
void status(const char* type) {
    StaticJsonDocument<768> d;
    d["type"] = type; d["uptime_ms"] = millis(); d["running"] = running;
    d["connected"] = WiFi.status() == WL_CONNECTED;
    d["ip"] = WiFi.localIP().toString(); d["gateway"] = WiFi.gatewayIP().toString();
    d["rssi_dbm"] = WiFi.RSSI(); d["bssid"] = WiFi.BSSIDstr();
    d["channel"] = WiFi.channel(); d["duration_ms"] = Duration;
    int8_t power = 0; uint8_t protocols = 0;
    esp_wifi_get_max_tx_power(&power); esp_wifi_get_protocol(WIFI_IF_STA,&protocols);
    d["tx_power_quarter_dbm"] = power; d["protocols"] = protocols;
    wifi_config_t sta{};
    if (esp_wifi_get_config(WIFI_IF_STA,&sta) == ESP_OK) d["bssid_pinned"] = bool(sta.sta.bssid_set);
    wifi_ap_record_t ap{};
    bool associated = esp_wifi_sta_get_ap_info(&ap) == ESP_OK;
    d["associated"] = associated;
    if (associated) {
        char mac[18]; snprintf(mac,sizeof(mac),"%02X:%02X:%02X:%02X:%02X:%02X",ap.bssid[0],ap.bssid[1],ap.bssid[2],ap.bssid[3],ap.bssid[4],ap.bssid[5]);
        d["associated_bssid"] = mac; d["associated_ssid"] = reinterpret_cast<const char*>(ap.ssid);
        d["associated_rssi_dbm"] = ap.rssi;
    }
    d["elapsed_ms"] = running ? millis() - started : 0;
    d["sent"] = sent; d["received"] = received; d["lost"] = sent - received;
    d["disconnects"] = disconnects; d["log_drops"] = dropped.load();
    d["free_heap"] = ESP.getFreeHeap();
    emit(d);
}
void start() {
    if (running || finished || WiFi.status() != WL_CONNECTED) { status("start_rejected"); return; }
    esp_ping_config_t cfg = ESP_PING_DEFAULT_CONFIG();
    cfg.count = ESP_PING_COUNT_INFINITE; cfg.interval_ms = 1000; cfg.timeout_ms = 900;
    IPAddress gateway = WiFi.gatewayIP();
    if (!uint32_t(gateway)) { status("no_gateway"); return; }
    IP_ADDR4(&cfg.target_addr, gateway[0], gateway[1], gateway[2], gateway[3]);
    esp_ping_callbacks_t cb{};
    cb.on_ping_success = [](esp_ping_handle_t h, void*) { result(h, true); };
    cb.on_ping_timeout = [](esp_ping_handle_t h, void*) { result(h, false); };
    cb.on_ping_end = [](esp_ping_handle_t, void*) { post({millis(),0,0,0,5}); };
    if (esp_ping_new_session(&cfg, &cb, &ping) != ESP_OK) { status("ping_error"); return; }
    started = millis(); running = true;
    if (esp_ping_start(ping) != ESP_OK) {
        running = false; esp_ping_delete_session(ping); ping = nullptr; status("ping_error"); return;
    }
    status("started");
}
void command() {
    StaticJsonDocument<512> d;
    auto err = deserializeJson(d, line); line = "";
    if (err) { status("invalid_command"); return; }
    String cmd = d["cmd"] | "";
    if (cmd == "status") status("status");
    else if (cmd == "start") start();
    else if (cmd == "scan" && !running) {
        String wanted = d["ssid"] | "";
        int count = WiFi.scanNetworks();
        StaticJsonDocument<2048> out; out["type"] = "scan"; out["result"] = count;
        auto rows = out.createNestedArray("access_points");
        for (int i = 0; i < count; ++i) if (wanted.isEmpty() || WiFi.SSID(i) == wanted) {
            auto a = rows.createNestedObject(); a["ssid"] = WiFi.SSID(i);
            a["bssid"] = WiFi.BSSIDstr(i); a["rssi_dbm"] = WiFi.RSSI(i);
            a["channel"] = WiFi.channel(i); a["auth"] = int(WiFi.encryptionType(i));
        }
        emit(out); WiFi.scanDelete();
    }
    else if (cmd == "connect" && !running && !finished) {
        String ssid = d["ssid"] | "", password = d["password"] | "";
        if (ssid.isEmpty() || ssid.length() > 32 || password.length() > 63) { status("invalid_config"); return; }
        String selected = d["bssid"] | ""; uint8_t mac[6]{}; int channel = d["channel"] | 0;
        if (!selected.isEmpty() && (selected.length()!=17 || channel<1 || channel>13 ||
            sscanf(selected.c_str(),"%hhx:%hhx:%hhx:%hhx:%hhx:%hhx",&mac[0],&mac[1],&mac[2],&mac[3],&mac[4],&mac[5])!=6)) {
            status("invalid_config"); return;
        }
        int power = d["tx_power_quarter_dbm"] | 78, protocols = d["protocols"] | 7;
        if (power < 8 || power > 78 || (protocols != 1 && protocols != 3 && protocols != 7)) { status("invalid_config"); return; }
        WiFi.setAutoReconnect(false); WiFi.disconnect(false,false); delay(100);
        if (esp_wifi_set_max_tx_power(int8_t(power)) != ESP_OK || esp_wifi_set_protocol(WIFI_IF_STA,uint8_t(protocols)) != ESP_OK) {
            configured = false; status("radio_config_error"); return;
        }
        configured = true; lastReconnect = millis();
        WiFi.setScanMethod(WIFI_ALL_CHANNEL_SCAN); WiFi.setSortMethod(WIFI_CONNECT_AP_BY_SIGNAL);
        WiFi.setAutoReconnect(true);
        WiFi.begin(ssid.c_str(), password.c_str(), channel, selected.isEmpty()?nullptr:mac); status("connecting");
    } else status("command_rejected");
}
}
void setup() {
    Serial.begin(115200); line.reserve(512);
    events = xQueueCreate(64, sizeof(Event));
    if (!events) { while (true) delay(1000); }
    WiFi.onEvent([](arduino_event_id_t e, arduino_event_info_t info) {
        if (e == ARDUINO_EVENT_WIFI_STA_DISCONNECTED) post({millis(),0,0,info.wifi_sta_disconnected.reason,3});
        if (e == ARDUINO_EVENT_WIFI_STA_GOT_IP) post({millis(),0,0,0,4});
    });
    WiFi.persistent(false); WiFi.mode(WIFI_STA); WiFi.setSleep(false); WiFi.setAutoReconnect(true);
    status("boot");
}
void loop() {
    if (configured && !finished && WiFi.status() != WL_CONNECTED && millis() - lastReconnect >= 20000) {
        lastReconnect = millis(); WiFi.reconnect(); status("reconnecting");
    }
    for (unsigned n = 0; n < 128 && Serial.available(); ++n) {
        char ch = Serial.read();
        if (ch == '\r') continue;
        if (ch == '\n') { if (!overflow) command(); line = ""; overflow = false; }
        else if (line.length() < 511 && !overflow) line += ch;
        else { overflow = true; line = ""; }
    }
    if (running && !stopping && millis() - started >= Duration) {
        stopping = true; esp_ping_stop(ping);
    }
    Event e;
    while (xQueueReceive(events, &e, 0) == pdTRUE) {
        if (e.kind == 5 && stopping) {
            esp_ping_get_profile(ping, ESP_PING_PROF_REQUEST, &sent, sizeof(sent));
            esp_ping_get_profile(ping, ESP_PING_PROF_REPLY, &received, sizeof(received));
            StaticJsonDocument<768> d;
            d["type"] = "summary"; d["elapsed_ms"] = e.at - started;
            d["sent"] = sent; d["received"] = received; d["lost"] = sent - received;
            d["loss_percent"] = sent ? 100.0 * (sent - received) / sent : 0;
            d["rtt_min_ms"] = received ? minRtt : 0; d["rtt_max_ms"] = maxRtt;
            d["rtt_avg_ms"] = received ? double(totalRtt) / received : 0;
            d["disconnects"] = disconnects; d["log_drops"] = dropped.load();
            d["free_heap"] = ESP.getFreeHeap(); emit(d);
            running = false; finished = true; esp_ping_delete_session(ping); ping = nullptr;
            continue;
        }
        if (e.kind == 3 && running) ++disconnects;
        if ((e.kind == 1 || e.kind == 2) && running) {
            ++sent;
            if (e.kind == 1) { ++received; totalRtt += e.rtt; minRtt = std::min(minRtt,e.rtt); maxRtt = std::max(maxRtt,e.rtt); }
        }
        StaticJsonDocument<512> d;
        d["type"] = e.kind <= 2 ? "ping" : e.kind == 3 ? "disconnected" : "connected";
        d["uptime_ms"] = e.at; d["elapsed_ms"] = running ? e.at - started : 0;
        d["seq"] = e.seq; d["ok"] = e.kind == 1; d["rtt_ms"] = e.rtt;
        d["reason"] = e.reason; d["rssi_dbm"] = WiFi.RSSI();
        d["gateway"] = WiFi.gatewayIP().toString(); emit(d);
    }
    delay(2);
}

#endif
