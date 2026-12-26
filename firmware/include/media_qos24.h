#pragma once
// Copyright (c) 2026 Joerg Harzmann. Set and verify voice priority at socket setup only.
#include <lwip/sockets.h>
#include "media_priority24.h"

namespace media24 {
inline int prioritizeSocket(int fd,int desired=VoiceTos){
    sockaddr_storage address={};socklen_t n=sizeof(address);
    if(fd<0||getsockname(fd,reinterpret_cast<sockaddr*>(&address),&n))return -1;
    int level=IPPROTO_IP,option=IP_TOS;
#if LWIP_IPV6
    if(address.ss_family==AF_INET6){
#ifdef IPV6_TCLASS
        level=IPPROTO_IPV6;option=IPV6_TCLASS;
#else
        return -1; // This SDK has no IPv6 traffic-class socket option.
#endif
    }
#endif
    int actual=-1;n=sizeof(actual);
    if(setsockopt(fd,level,option,&desired,sizeof(desired))||getsockopt(fd,level,option,&actual,&n))return -1;
    return actual==desired?actual:-1;
}
inline int prioritizeDatagramPort(uint16_t ownedPort,int desired=VoiceTos){
    if(!ownedPort)return -1;
    // Arduino NetworkUDP does not expose its descriptor. Identify only our
    // already-bound datagram port, using the SDK's bounded socket table.
    // This runs immediately after begin(), never while rendering audio.
    for(int fd=LWIP_SOCKET_OFFSET;fd<LWIP_SOCKET_OFFSET+CONFIG_LWIP_MAX_SOCKETS;fd++){
        int type=0;socklen_t n=sizeof(type);
        if(getsockopt(fd,SOL_SOCKET,SO_TYPE,&type,&n)||type!=SOCK_DGRAM)continue;
        sockaddr_storage address={};n=sizeof(address);
        if(getsockname(fd,reinterpret_cast<sockaddr*>(&address),&n))continue;
        uint16_t port=0;
        if(address.ss_family==AF_INET)port=ntohs(reinterpret_cast<sockaddr_in*>(&address)->sin_port);
#if LWIP_IPV6
        else if(address.ss_family==AF_INET6)port=ntohs(reinterpret_cast<sockaddr_in6*>(&address)->sin6_port);
#endif
        if(ownedDatagram(type==SOCK_DGRAM,port,ownedPort))return prioritizeSocket(fd,desired);
    }
    return -1;
}
}
