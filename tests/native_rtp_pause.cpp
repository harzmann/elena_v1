#include "lab_core.h"
#include "station_protocol.h"
#include "duplex_core.h"
#include "media_priority24.h"
#include "lift_integration.h"
#include <cstdlib>
#include <iostream>
#include <vector>

// Zig ReleaseFast defines NDEBUG: these checks must always execute, including
// packet parsing and state-changing calls inside each checked expression.
#define CHECK(expression) do { if (!(expression)) { std::cerr << __FILE__ << ":" << __LINE__ << ": " << #expression << "\n"; std::abort(); } } while (false)

static lab::RtpView packet(uint16_t sequence, uint32_t timestamp, uint32_t ssrc,
                           const int16_t* samples, uint8_t* bytes) {
    lab::rtp(bytes, samples, sequence, timestamp, ssrc);
    lab::RtpView view;
    CHECK(lab::parseRtp(bytes, 172, view));
    return view;
}

static void pausedP100(uint16_t sequence,unsigned reserve=3) {
    lab::Jitter jitter(reserve);
    lab::Dtmf detector;
    lab::P100Sender sender;
    lab::ToneStream tones;
    uint32_t timestamp = 0xffffe000, now = 0;
    uint8_t bytes[172];
    int16_t incoming[160], output[160], transmitted[160];
    std::string digits;
    CHECK(sender.begin(1, "12345678", now));
    auto play = [&] {
        jitter.pop(output);
        for (auto sample : output) {
            char digit = detector.sample(sample);
            if (digit) { digits += digit; sender.digit(digit, now); }
        }
        sender.render(transmitted);
        sender.tick(now);
        now += 20;
    };
    tones.start("D");
    for (int i = 0; i < 10; ++i) {
        tones.render(incoming);
        CHECK(jitter.push(packet(sequence++, timestamp, 42, incoming, bytes)));
        timestamp += 160;
        play();
    }
    // Asterisk sends the start tone, suppresses silence, then sends the ACK.
    // Sequence numbers count packets; timestamps still include the silence.
    for (int i = 0; i < 130; ++i) { timestamp += 160; play(); }
    CHECK(sender.state == lab::PState::WaitAck);
    tones.start("A");
    for (int i = 0; i < 10; ++i) {
        tones.render(incoming);
        CHECK(jitter.push(packet(sequence++, timestamp, 42, incoming, bytes)));
        timestamp += 160;
        play();
    }
    for (int i = 0; i < 4; ++i) play();
    CHECK(digits == "DA");
    CHECK(sender.state == lab::PState::Voice);
    CHECK(jitter.resyncs == 1);
}

static void ordering() {
    lab::Jitter jitter;
    uint8_t bytes[172];
    int16_t samples[160] = {}, output[160];
    auto push = [&](uint16_t seq, uint32_t ssrc = 42) {
        return jitter.push(packet(seq, uint32_t(seq) * 160, ssrc, samples, bytes));
    };
    CHECK(push(65534));
    CHECK(push(0)); // reordered packet across sequence wrap
    CHECK(push(65535));
    CHECK(!push(65535)); // duplicate
    jitter.pop(output); jitter.pop(output);
    CHECK(jitter.pop(output));
    CHECK(jitter.pop(output));
    CHECK(jitter.pop(output));
    CHECK(jitter.resyncs == 0);
    for (int i = 0; i < 3; ++i) jitter.pop(output);
    CHECK(!push(0)); // short underflow must not replay old packets
    for (int i = 0; i < 100; ++i) jitter.pop(output);
    CHECK(!push(65535));
    CHECK(!push(1, 99)); // another SSRC cannot acquire this stream
    CHECK(push(1)); // first fresh packet after a long pause
    CHECK(!push(0)); // remains old, even while rebuffering
    CHECK(push(2));
    jitter.reset();
    CHECK(push(300, 99));
}

static void delayedBurst(uint16_t sequence, unsigned count,unsigned reserve=3) {
    lab::Jitter jitter(reserve);
    uint8_t bytes[172];
    int16_t samples[160] = {}, output[160];
    auto push = [&] {
        uint16_t seq = sequence++;
        return jitter.push(packet(seq, uint32_t(seq) * 160, 42, samples, bytes));
    };
    for (unsigned i = 0; i < 10; ++i) { push(); jitter.pop(output); }
    // The network holds a block, then delivers it together. Subsequent packets
    // resume their normal 20-ms cadence; no permanent queue delay may remain.
    for (unsigned i = 0; i < count; ++i) jitter.pop(output);
    for (unsigned i = 0; i < count; ++i) push();
    for (unsigned i = 0; i < 20; ++i) { push(); jitter.pop(output); }
    unsigned losses = jitter.lost, overflows = jitter.overflow;
    for (unsigned i = 0; i < 200; ++i) { CHECK(push()); CHECK(jitter.pop(output)); }
    CHECK(jitter.lost == losses && jitter.overflow == overflows);
    if (count >= 20) CHECK(jitter.resyncs > 0);
    // The recovered stream must still carry an in-band P100 acknowledgement.
    lab::ToneStream tones;
    lab::Dtmf detector;
    std::string digits;
    tones.start("A");
    for (unsigned i = 0; i < 20; ++i) {
        tones.render(samples);CHECK(push());jitter.pop(output);
        for (auto sample : output) { char ch = detector.sample(sample); if (ch) digits += ch; }
    }
    CHECK(digits == "A");
}

static void fullQueueGuards() {
    lab::Jitter jitter;
    uint8_t bytes[172];
    int16_t samples[160] = {};
    auto push = [&](uint16_t seq, uint32_t ssrc = 42) {
        return jitter.push(packet(seq, uint32_t(seq) * 160, ssrc, samples, bytes));
    };
    for (unsigned i = 100; i < 116; ++i) CHECK(push(i));
    CHECK(!push(115)); // duplicate cannot cause a backlog reset
    CHECK(!push(116, 99)); // another stream cannot acquire the queue
    CHECK(!push(99)); // a reordered old packet cannot move the queue forward
    CHECK(jitter.resyncs == 0);
    CHECK(push(116)); // a fresh packet can recover the saturated stream
    CHECK(jitter.resyncs == 1);
    CHECK(!push(115)); // recovery must not replay old audio
}

static unsigned renderingStall(bool refresh,uint16_t sequence,unsigned& rescued) {
    lab::Jitter jitter;uint8_t bytes[172];int16_t samples[160]={},out[160];
    uint32_t now=0,next=0,arrival=0;rescued=0;
    auto receive=[&]{
        for(unsigned n=0;n<16&&arrival<=now;n++,arrival+=20)
            CHECK(jitter.push(packet(sequence++,arrival*8,42,samples,bytes))||!refresh);
    };
    while(now<2000){
        receive();
        for(unsigned n=0;n<4&&now>=next;n++){
            if(refresh&&media24::prepare(jitter,receive))rescued++;
            jitter.pop(out);next+=20;
            now+=(now>=200&&now<300)?25:1;
        }
        now++;
    }
    return jitter.lost;
}
static void receiveBeforeEveryFrame() {
    CHECK(media24::VoiceTos==192);
    CHECK(media24::ownedDatagram(true,40000,40000));
    CHECK(!media24::ownedDatagram(false,40000,40000)); // HTTP/TCP stays in its own queue
    CHECK(!media24::ownedDatagram(true,123,40000));
    CHECK(!media24::ownedDatagram(true,0,0));
    CHECK(!media24::expired(1000,1001,6000)); // receipt newer than the loop's snapshot
    CHECK(!media24::expired(7000,1000,6000));
    CHECK(media24::expired(7001,1000,6000));
    CHECK(!media24::expired(10,0xfffffff0,6000));
    CHECK(media24::expired(6000,0xfffffff0,6000));
    for(uint16_t sequence:{uint16_t(1000),uint16_t(65530)}){
        unsigned rescued=0;
        unsigned old=renderingStall(false,sequence,rescued),fresh=renderingStall(true,sequence,rescued);
        CHECK(old>0);CHECK(fresh==0);
        std::cout << "Receive scheduling replay: old gaps=" << old << ", refreshed gaps=" << fresh << "\n";
    }
    lab::Jitter jitter;uint8_t bytes[172];int16_t samples[160]={},out[160];
    for(unsigned n=10;n<13;n++)CHECK(jitter.push(packet(n,n*160,42,samples,bytes)));
    for(unsigned n=0;n<5;n++)jitter.pop(out);
    CHECK(media24::prepare(jitter,[&]{CHECK(jitter.push(packet(13,2080,42,samples,bytes)));}));
    CHECK(jitter.pop(out)&&jitter.lost==0);
    media24::Timing timing;lab::RtpView v;v.seq=65535;v.timestamp=0xfffff000;
    timing.arrival(0xfffff000,v);v.seq++;v.timestamp+=160;
    CHECK(timing.arrival(uint32_t(0xfffff000u+20000u),v)==0);
    CHECK(timing.maxGapUs==20000&&timing.minTransitUs==0&&timing.maxTransitUs==0);
    v.timestamp+=160;CHECK(timing.arrival(uint32_t(0xfffff000u+80000u),v)&media24::Timing::Gap);
    CHECK(timing.maxTransitUs==40000);
    for(unsigned n=0;n<300;n++)timing.note(n,0,n,0,media24::Timing::Underflow,0);
    CHECK(timing.stored==256&&timing.dropped==44);
    // Busy simulation does no model work and cannot accumulate a catch-up burst.
    lift10::Controller lift;lift.begin(true,0,true,0);lift.tick(10000,true);
    CHECK(lift.overruns==0);lift.tick(10001);CHECK(lift.overruns==0);
}

static unsigned networkJitter(unsigned reserve,uint16_t base,unsigned delay=65,unsigned held=4) {
    lab::Jitter jitter(reserve);std::vector<std::pair<unsigned,unsigned>> arrivals;
    for(unsigned n=0;n<100;n++)arrivals.push_back({n*20+(n>=20&&n<20+held?delay:0),n});
    std::sort(arrivals.begin(),arrivals.end());size_t at=0;uint8_t bytes[172];
    int16_t samples[160],out[160];for(auto& x:samples)x=1000;
    for(unsigned now=0;now<2400;now++){
        while(at<arrivals.size()&&arrivals[at].first==now){unsigned n=arrivals[at++].second;jitter.push(packet(uint16_t(base+n),n*160,42,samples,bytes));}
        if(now%20==0&&jitter.nextSequence()!=uint16_t(base+100))jitter.pop(out);
    }
    return jitter.lost;
}

int main() {
    pausedP100(1000);
    pausedP100(65530);
    pausedP100(1000,media24::VoicePrefill);pausedP100(65530,media24::VoicePrefill);
    ordering();
    for (unsigned count : {8u, 9u, 16u, 20u, 40u}) {
        delayedBurst(1000, count);
        delayedBurst(65530, count);
        delayedBurst(1000,count,media24::VoicePrefill);delayedBurst(65530,count,media24::VoicePrefill);
    }
    fullQueueGuards();
    receiveBeforeEveryFrame();
    for(uint16_t base:{uint16_t(1000),uint16_t(65530)}){
        unsigned old=networkJitter(3,base),reserved=networkJitter(media24::VoicePrefill,base);
        CHECK(old>0);CHECK(reserved==0);
        std::cout << "65-ms network jitter replay: old gaps=" << old << ", reserved gaps=" << reserved << "\n";
    }
    for(uint16_t base:{uint16_t(1000),uint16_t(65530)}){
        CHECK(networkJitter(5,base,140,7)>0);
        CHECK(networkJitter(media24::VoicePrefill,base,140,7)==0);
    }
    // A central reboot can leave an old CONTROL timestamp in the station.
    CHECK(!wire09::controlExpired(12000, 1000, 12000));
    CHECK(!wire09::controlExpired(12500, 1000, 12000));
    CHECK(wire09::controlExpired(13001, 1000, 12000));
    CHECK(!wire09::controlExpired(13001, 12900, 12000));
    CHECK(!wire09::controlExpired(50, 0xffffe000, 0xfffffff0));
    CHECK(wire09::controlExpired(1200, 0xffffe000, 0xfffffff0));
    CHECK(!wire09::outstandingRequest(0, 48));
    CHECK(!wire09::outstandingRequest(2, wire09::RequestState));
    CHECK(wire09::outstandingRequest(2, wire09::RequestState|wire09::RequestPending));
    CHECK(wire09::outstandingRequest(2, 128)); // legacy heartbeat
    duplex09::SpeechActivity speech;
    int16_t quiet[160],voice[160];for(int i=0;i<160;i++){quiet[i]=8;voice[i]=i%2?1000:-1000;}
    CHECK(!speech.update(quiet,160,50,true)&&!speech.active());
    CHECK(speech.update(voice,160,100,true)&&speech.active());
    CHECK(!speech.update(quiet,160,499,true)&&speech.active());
    CHECK(speech.update(quiet,160,500,true)&&!speech.active());
    CHECK(speech.update(voice,160,0xffffff00,true));
    CHECK(!speech.update(quiet,160,100,true)&&speech.active());
    CHECK(speech.update(quiet,160,144,true)&&!speech.active());
    CHECK(speech.update(voice,160,200,true));
    CHECK(speech.update(nullptr,0,201,false)&&!speech.active());
    std::cout << "RTP receive-before-playout, silence/burst recovery, P100 ACK, ordering, wrap and WELCOME lease: OK\n";
}
