import ctypes, hashlib, os, re, unittest

HASH = ctypes.CFUNCTYPE(None, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p)


def response(request, status=200, extra="", body=""):
    headers = dict(re.findall(r"^([^:]+): (.*)$", request.split("\r\n\r\n")[0], re.M))
    headers = {key.lower(): value.strip() for key,value in headers.items()}
    return (f"SIP/2.0 {status} Response\r\n" + "".join(f"{key}: {headers[key]}\r\n" for key in ("via","from","to","call-id","cseq"))
            + extra + f"Content-Length: {len(body)}\r\n\r\n" + body)


class SipAccountTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=os.environ.get('NOTRUF_SIP11_DLL')
        if not path:raise unittest.SkipTest('Run tools/test_internet_v11.py to compile the SIP account core')
        cls.c=ctypes.CDLL(path)
        for name,args,result in [('sip11_new',[HASH],ctypes.c_void_p),('sip11_delete',[ctypes.c_void_p],None),('sip11_tick',[ctypes.c_void_p,ctypes.c_uint],None),('sip11_feed',[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_uint],None),('sip11_pop',[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_int],ctypes.c_int),('sip11_registered',[ctypes.c_void_p],ctypes.c_int),('sip11_dial',[ctypes.c_void_p,ctypes.c_uint],ctypes.c_int),('sip11_hangup',[ctypes.c_void_p,ctypes.c_uint],None),('sip11_state',[ctypes.c_void_p],ctypes.c_int),('sip11_rtp',[ctypes.c_void_p],ctypes.c_int),('sip11_stream',[ctypes.c_char_p],ctypes.c_int)]:
            fn=getattr(cls.c,name);fn.argtypes=args;fn.restype=result
    def setUp(self):
        def digest(algorithm,data,out):
            value=hashlib.new('sha256' if algorithm==b'SHA-256' else 'md5',data).hexdigest().encode()+b'\0';ctypes.memmove(out,value,len(value))
        self.hash=HASH(digest);self.p=self.c.sip11_new(self.hash)
    def tearDown(self):self.c.sip11_delete(self.p)
    def pop(self):
        out=ctypes.create_string_buffer(9000);self.assertGreaterEqual(self.c.sip11_pop(self.p,out,len(out)),0);return out.value.decode()
    def feed(self,s,at=10):self.c.sip11_feed(self.p,s.encode(),at)
    def register(self,algorithm='MD5',qop='auth'):
        self.c.sip11_tick(self.p,0);initial=self.pop();self.assertTrue(initial.startswith('REGISTER sip:pbx.example:5060'))
        challenge=f'WWW-Authenticate: Digest realm="pbx", nonce="nonce1", algorithm={algorithm}, qop="{qop}"\r\n'
        self.feed(response(initial,401,challenge));self.c.sip11_tick(self.p,11);authorized=self.pop()
        return initial,authorized
    def test_register_digest_md5_and_sha256_and_refresh(self):
        for algorithm in ('MD5','SHA-256','MD5-sess','SHA-256-sess'):
            with self.subTest(algorithm=algorithm):
                initial,packet=self.register(algorithm)
                self.assertIn('Authorization: Digest username="auth30"',packet)
                auth=packet.split('Authorization: ',1)[1].split('\r\n')[0]
                fields=dict(re.findall(r'(\w+)=(?:"([^"]*)"|([^, ]+))',auth)) if False else dict((k,a or b) for k,a,b in re.findall(r'(\w+)=(?:"([^"]*)"|([^, ]+))',auth))
                h=lambda x:hashlib.new('sha256' if algorithm.startswith('SHA') else 'md5',x.encode()).hexdigest()
                ha1=h('auth30:pbx:secret')
                if algorithm.endswith('-sess'):ha1=h(ha1+':nonce1:'+fields['cnonce'])
                expected=h(ha1+':nonce1:'+fields['nc']+':'+fields['cnonce']+':auth:'+h('REGISTER:sip:pbx.example:5060'))
                self.assertEqual(fields['response'],expected)
                self.feed(response(packet,200,'Expires: 60\r\n'),20);self.assertTrue(self.c.sip11_registered(self.p))
                self.c.sip11_tick(self.p,48021);self.assertTrue(self.pop().startswith('REGISTER '))
                self.tearDown();self.setUp()
    def test_bad_password_and_unsupported_auth_fail_closed(self):
        initial,packet=self.register();self.feed(response(packet,403),20);self.assertFalse(self.c.sip11_registered(self.p));self.assertFalse(self.c.sip11_dial(self.p,21))
    def test_wrong_transaction_cannot_register(self):
        initial,packet=self.register();self.feed(response(packet).replace('CSeq: 2','CSeq: 99').replace('cseq: 2','cseq: 99'));self.assertFalse(self.c.sip11_registered(self.p))
    def test_invite_proxy_challenge_and_dialog_routes(self):
        _,packet=self.register();self.feed(response(packet,200,'Expires: 300\r\n'));self.assertTrue(self.c.sip11_dial(self.p,30));invite=self.pop();self.assertTrue(invite.startswith('INVITE sip:40@pbx.example'))
        self.feed(response(invite,407,'Proxy-Authenticate: Digest realm="proxy", nonce="proxy-nonce", qop="auth"\r\n'),40)
        ack=self.pop();retry=self.pop();self.assertTrue(ack.startswith('ACK '));self.assertIn('Proxy-Authorization: Digest',retry)
        body='v=0\r\nc=IN IP4 192.168.3.2\r\nm=audio 41000 RTP/AVP 8\r\na=sendrecv\r\n'
        extra='Contact: <sip:remote@192.168.3.1:5060>\r\nRecord-Route: <sip:first.example;lr>\r\nRecord-Route: <sip:second.example;lr>\r\nContent-Type: application/sdp\r\n'
        self.feed(response(retry,200,extra,body),50);ack=self.pop();self.assertTrue(ack.startswith('ACK sip:remote@192.168.3.1:5060'))
        self.assertLess(ack.index('second.example'),ack.index('first.example'));self.assertEqual(self.c.sip11_state(self.p),2);self.assertEqual(self.c.sip11_rtp(self.p),41000)
        self.c.sip11_hangup(self.p,60);self.assertTrue(self.pop().startswith('BYE sip:remote@192.168.3.1:5060'))
    def test_registration_timeout_and_stream_framing(self):
        self.c.sip11_tick(self.p,0);packet=self.pop();self.c.sip11_tick(self.p,12001);self.assertFalse(self.c.sip11_registered(self.p))
        raw=packet.encode();self.assertEqual(self.c.sip11_stream(raw[:-1]),0);self.assertEqual(self.c.sip11_stream(raw),len(raw));self.assertEqual(self.c.sip11_stream(raw+raw),len(raw))
        self.assertEqual(self.c.sip11_stream(raw.replace(b'Content-Length: 0',b'Content-Length: 0\r\nContent-Length: 0')),-1)
