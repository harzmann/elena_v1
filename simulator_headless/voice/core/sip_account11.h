// Included inside lab namespace after SipMessage. Platform supplies MD5/SHA-256.
struct Digest11 {
    std::map<std::string,std::string> values;unsigned count=0;
    bool parse(const std::string& header){
        values.clear();count=0;if(lower(header.substr(0,7))!="digest ")return false;size_t pos=7;
        while(pos<header.size()){
            while(pos<header.size()&&(header[pos]==','||isspace((unsigned char)header[pos])))pos++;
            auto eq=header.find('=',pos);if(eq==header.npos)break;auto key=lower(trim(header.substr(pos,eq-pos)));pos=eq+1;std::string value;
            while(pos<header.size()&&isspace((unsigned char)header[pos]))pos++;
            if(pos<header.size()&&header[pos]=='"'){
                pos++;bool ended=false;while(pos<header.size()){char c=header[pos++];if(c=='"'){ended=true;break;}if(c=='\\'&&pos<header.size())c=header[pos++];value+=c;}if(!ended)return false;
            }else{auto end=header.find(',',pos);value=trim(header.substr(pos,end==header.npos?end:end-pos));pos=end==header.npos?header.size():end;}
            if(key.empty()||values.count(key)||value.find_first_of("\r\n")!=value.npos)return false;values[key]=value;
        }
        auto a=lower(values.count("algorithm")?values["algorithm"]:"MD5");
        if(a!="md5"&&a!="md5-sess"&&a!="sha-256"&&a!="sha-256-sess")return false;
        if(!values.count("realm")||!values.count("nonce")||values["nonce"].empty())return false;
        if(values.count("qop")){bool auth=false;std::istringstream in(values["qop"]);std::string item;while(std::getline(in,item,','))if(lower(trim(item))=="auth")auth=true;if(!auth)return false;}return true;
    }
    static std::string quote(const std::string& v){std::string out;for(char c:v){if(c=='"'||c=='\\')out+='\\';out+=c;}return '"'+out+'"';}
    std::string header(const std::string& method,const std::string& uri,const std::string& user,const std::string& password,const std::string& cn,const std::function<std::string(const std::string&,const std::string&)>& hash){
        if(values.empty()||!hash)return "";std::string a=values.count("algorithm")?values["algorithm"]:"MD5";auto low=lower(a);auto base=low.rfind("sha-256",0)==0?"SHA-256":"MD5";
        auto ha1=hash(base,user+":"+values["realm"]+":"+password);if(low.find("-sess")!=low.npos)ha1=hash(base,ha1+":"+values["nonce"]+":"+cn);
        auto ha2=hash(base,method+":"+uri);char nc[9];snprintf(nc,sizeof(nc),"%08x",++count);bool qop=values.count("qop");
        auto response=hash(base,ha1+":"+values["nonce"]+":"+(qop?std::string(nc)+":"+cn+":auth:":"")+ha2);
        std::string out="Digest username="+quote(user)+", realm="+quote(values["realm"])+", nonce="+quote(values["nonce"])+", uri="+quote(uri)+", response="+quote(response)+", algorithm="+a;
        if(qop)out+=", qop=auth, nc="+std::string(nc)+", cnonce="+quote(cn);else if(low.find("-sess")!=low.npos)out+=", cnonce="+quote(cn);
        if(values.count("opaque"))out+=", opaque="+quote(values["opaque"]);return out;
    }
};
inline std::string uri11(const std::string& v){auto a=v.find('<'),b=v.find('>');return a!=v.npos&&b>a?v.substr(a+1,b-a-1):trim(v.substr(0,v.find(';')));}
inline std::vector<std::string> routes11(const std::string& in){
    std::vector<std::string> out;size_t at=0;bool angle=false,quoted=false;
    for(size_t i=0;i<=in.size();i++){char c=i<in.size()?in[i]:',';if(c=='"'&&(i==0||in[i-1]!='\\'))quoted=!quoted;
        if(!quoted){if(c=='<')angle=true;if(c=='>')angle=false;}if(c==','&&!angle&&!quoted){auto s=trim(in.substr(at,i-at));if(!s.empty())out.push_back(s);at=i+1;}}
    return out;
}
struct SipAccount11 {
    bool enabled=false,registered=false;std::string registrar,domain,user,authUser,password,target,proxy,protocol="UDP",localIP,contactIP,error,cnonce,call;
    unsigned serverPort=5060,contactPort=5070,expires=300,regSeq=0,retries=0,authTries=0;uint32_t due=0,deadline=0;bool waiting=false;
    std::string pending;Digest11 origin,proxyAuth;std::deque<std::string> out;
    std::function<std::string(const std::string&,const std::string&)> hash;
    std::string registrationURI()const{return "sip:"+registrar+":"+std::to_string(serverPort);}
    std::string identity()const{return "sip:"+user+"@"+(domain.empty()?registrar:domain);}
    std::string contact()const{return "<sip:"+user+"@"+contactIP+":"+std::to_string(contactPort)+(protocol=="UDP"?"":";transport="+lower(protocol))+">";}
    std::string targetURI()const{if(target.rfind("sip:",0)==0||target.rfind("sips:",0)==0)return target;return "sip:"+target+"@"+(domain.empty()?registrar:domain);}
    std::string auth(const std::string& method,const std::string& uri){
        if(method=="ACK"||method=="CANCEL")return "";auto u=authUser.empty()?user:authUser;std::string out;
        auto a=origin.header(method,uri,u,password,cnonce,hash);if(!a.empty())out+="Authorization: "+a+"\r\n";
        a=proxyAuth.header(method,uri,u,password,cnonce,hash);if(!a.empty())out+="Proxy-Authorization: "+a+"\r\n";return out;
    }
    bool challenge(const SipMessage& m){return (m.status()==407?proxyAuth:origin).parse(m.h(m.status()==407?"proxy-authenticate":"www-authenticate"));}
    void start(uint32_t now,const std::string& seed){cnonce=seed;call=seed+"-register@"+localIP;regSeq=0;registered=false;waiting=false;due=now;authTries=0;origin.values.clear();proxyAuth.values.clear();error.clear();out.clear();}
    void registration(uint32_t now){
        auto uri=registrationURI();regSeq++;
        pending="REGISTER "+uri+" SIP/2.0\r\nVia: SIP/2.0/"+protocol+" "+localIP+":"+std::to_string(contactPort)+";branch=z9hG4bK"+cnonce+std::to_string(regSeq)+";rport\r\nMax-Forwards: 70\r\nFrom: <"+identity()+">;tag="+cnonce+"\r\nTo: <"+identity()+">\r\nCall-ID: "+call+"\r\nCSeq: "+std::to_string(regSeq)+" REGISTER\r\nContact: "+contact()+"\r\nExpires: "+std::to_string(expires)+"\r\n"+auth("REGISTER",uri)+"Content-Length: 0\r\n\r\n";
        out.push_back(pending);waiting=true;deadline=now+12000;due=now+500;retries=0;
    }
    bool receive(const SipMessage& m,uint32_t now){
        if(!enabled||m.h("call-id")!=call||m.cseqMethod()!="REGISTER")return false;
        if(m.cseq()!=regSeq||!m.status()||m.status()<200)return true;waiting=false;pending.clear();
        if(m.status()==200){unsigned seconds=expires;auto contact=m.h("contact");auto at=contact.find(";expires=");auto text=at==contact.npos?m.h("expires"):contact.substr(at+9);
            if(!text.empty())seconds=strtoul(text.c_str(),nullptr,10);if(!seconds){registered=false;error="Registration expires=0";due=now+60000;return true;}
            registered=true;error.clear();authTries=0;due=now+std::max(1000u,std::min(seconds,3600u)*800u);return true;}
        if((m.status()==401||m.status()==407)&&authTries++<3&&challenge(m)){registration(now);return true;}
        if(m.status()==423){unsigned minimum=strtoul(m.h("min-expires").c_str(),nullptr,10);if(minimum>expires&&minimum<=3600){expires=minimum;registration(now);return true;}}
        registered=false;error="SIP registration "+std::to_string(m.status());due=now+60000;authTries=0;return true;
    }
    void tick(uint32_t now){
        if(!enabled)return;if(waiting){
            if(int32_t(now-deadline)>=0){registered=false;waiting=false;error="Registration timeout";due=now+15000;authTries=0;}
            else if(protocol=="UDP"&&int32_t(now-due)>=0){out.push_back(pending);due=now+std::min(4000u,500u<<std::min(3u,++retries));}
        }else if(int32_t(now-due)>=0)registration(now);
    }
};
inline int sipStreamLength11(const std::string& bytes){
    if(bytes.size()>16384)return -1;auto end=bytes.find("\r\n\r\n");if(end==bytes.npos)return 0;std::istringstream in(bytes.substr(0,end));std::string line;std::getline(in,line);int length=-1;
    while(std::getline(in,line)){auto colon=line.find(':');if(colon==line.npos)return -1;auto key=lower(trim(line.substr(0,colon)));if(key=="content-length"||key=="l"){
        if(length>=0)return -1;auto value=trim(line.substr(colon+1));if(value.empty()||value.find_first_not_of("0123456789")!=value.npos)return -1;unsigned n=strtoul(value.c_str(),nullptr,10);if(n>4096)return -1;length=n;}}
    if(length<0)return -1;auto total=end+4+length;if(total>8192)return -1;return bytes.size()>=total?int(total):0;
}
