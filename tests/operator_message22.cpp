// Copyright (c) 2026 Jörg Harzmann. Exercise wire validation, queue copy and consuming-loop parsing with ArduinoJson.
#include "operator_message22.h"
#include "operator_state22.h"
#include <cassert>
#include <string>
int main(){
    const std::string wire=R"({"event":"operator_state","sip_call_id":"device@relay","sequence":7,"state":"connected"})";
    std::string transport=wire;
    assert(operator22::validMessage(transport.data(),transport.size()));
    assert(transport==wire); // A mutable first parse used to destroy the queued JSON.
    std::string queued=transport;
    StaticJsonDocument<512> consumed;
    assert(!deserializeJson(consumed,queued.data(),queued.size()));
    operator22::State state;
    assert(state.receive("device@relay",consumed["sip_call_id"]|"",consumed["sequence"]|0u,consumed["state"]|""));
    assert(state.connected);
    assert(!operator22::validMessage(wire.data(),wire.size()-1));
    const std::string wrong=R"({"event":"operator_state","sip_call_id":"device@relay","sequence":"7","state":"connected"})";
    assert(!operator22::validMessage(wrong.data(),wrong.size()));
    std::string oversized(513,' ');assert(!operator22::validMessage(oversized.data(),oversized.size()));
    // Reproduce the original zero-copy corruption independently of the fix.
    auto mutated=wire;StaticJsonDocument<512> old;
    assert(!deserializeJson(old,mutated.data(),mutated.size()));assert(mutated!=wire);
}
