"""Check the actual bounded ESP32 WebSocket writer against its wire format."""
import os
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]


class VoiceFramesTests(unittest.TestCase):
    def test_masking_boundaries_single_audio_write_and_write_failure(self):
        header = (ROOT / 'firmware/include/elena_voice11.h').read_text(encoding='utf-8')
        actual = header.split('inline bool frame(', 1)[1].split('inline bool upgrade(', 1)[0]
        actual = 'inline bool frame(' + actual
        source = r'''
#include <algorithm>
#include <cstdint>
#include <cstring>
#include <vector>
#include <cassert>
#include <iostream>
void esp_fill_random(void* out,size_t n){memset(out,0xa7,n);}
struct NetworkClientSecure {
    std::vector<uint8_t> bytes;std::vector<size_t> writes;bool fail=false;
    size_t write(const uint8_t* data,size_t n){
        if(fail)return n-1;
        bytes.insert(bytes.end(),data,data+n);writes.push_back(n);return n;
    }
};
''' + actual + r'''
int main(){
    for(size_t n:std::vector<size_t>{0,3,125,126,175,512,513,8195}){
        std::vector<uint8_t> payload(n);for(size_t i=0;i<n;i++)payload[i]=uint8_t(i);
        NetworkClientSecure tls;assert(frame(tls,2,payload.data(),n));
        assert(tls.bytes[0]==0x82 && (tls.bytes[1]&0x80));
        size_t at=2,length=tls.bytes[1]&127;
        if(length==126){length=(size_t(tls.bytes[2])<<8)|tls.bytes[3];at=4;}
        assert(length==n && tls.bytes.size()==at+4+n);
        for(size_t i=0;i<n;i++)assert((tls.bytes[at+4+i]^tls.bytes[at+i%4])==payload[i]);
        if(n==175)assert(tls.writes.size()==1 && tls.writes[0]==183);
    }
    NetworkClientSecure rejected;assert(!frame(rejected,2,nullptr,8196));assert(rejected.writes.empty());
    NetworkClientSecure failed;failed.fail=true;assert(!frame(failed,10,nullptr,0));
    std::cout << "Actual WS writer: boundaries, masking, audio coalescing, short write OK\n";
}
'''
        out = Path(os.environ.get('LOCALAPPDATA', str(ROOT/'tmp'))) / 'ELENA-VoiceFrame20'
        out.mkdir(parents=True, exist_ok=True)
        cpp, exe = out/'voice_frame.cpp', out/'voice_frame.exe'
        cpp.write_text(source, encoding='utf-8')
        built = subprocess.run([sys.executable, '-m', 'ziglang', 'c++', '-std=c++17', '-O2',
                                '-target', 'x86_64-windows-gnu', str(cpp), '-o', str(exe)],
                               capture_output=True, text=True)
        self.assertEqual(built.returncode, 0, built.stderr[-4000:])
        result = subprocess.run([str(exe)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
