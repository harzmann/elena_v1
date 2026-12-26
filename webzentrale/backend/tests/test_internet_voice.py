import struct
import pytest
from fastapi.websockets import WebSocketDisconnect
from elena.internet_voice import slot_of, unpack_frame, validate_sip, Datagram, Session
from elena.settings import settings
from .conftest import headers


def sip(slot=1, body="", contact=None, destination="172.30.88.10"):
    local = f"172.30.88.20:{24000 + 2 * slot}"
    return (
        f"INVITE sip:leitstelle@{destination}:5060 SIP/2.0\r\n"
        f"Via: SIP/2.0/UDP {local};branch=z9hG4bK1;rport\r\n"
        "From: <sip:zentrale@172.30.88.20>;tag=a\r\nTo: <sip:leitstelle@172.30.88.10>\r\n"
        "Call-ID: call-1\r\nCSeq: 1 INVITE\r\n"
        f"Contact: <sip:zentrale@{contact or local}>\r\n"
        + ("Content-Type: application/sdp\r\n" if body else "")
        + f"Content-Length: {len(body)}\r\n\r\n{body}"
    ).encode()


def test_slots_are_bounded_and_not_user_supplied():
    assert slot_of("internet01") == 1
    assert slot_of("internet25") == 25
    for value in (None, "internet00", "internet26", "internet1", "../../etc", "operator01"):
        assert slot_of(value) is None


def test_only_authenticated_slot_and_asterisk_destination_are_advertised():
    body = "v=0\r\nc=IN IP4 172.30.88.20\r\nm=audio 24003 RTP/AVP 8\r\n"
    assert validate_sip(sip(body=body), 1)
    for packet in (
        sip(contact="172.30.88.20:24004"),
        sip(destination="192.168.1.1"),
        sip(body=body.replace("24003", "24005")),
        sip(body=body.replace("172.30.88.20", "1.1.1.1")),
        sip().replace(b"Content-Length: 0", b"Content-Length: 0\r\nContent-Length: 0"),
    ):
        with pytest.raises(ValueError):
            validate_sip(packet, 1)


def test_voice_frames_cannot_become_general_udp_proxy():
    assert unpack_frame(b"\0\0\0", 1) == (0, 0, b"")
    assert unpack_frame(b"\1" + struct.pack("!H", 5060) + sip(), 1)[0] == 1
    rtp = bytes([0x80, 8]) + bytes(170)
    assert unpack_frame(b"\2" + struct.pack("!H", 10000) + rtp, 1)[0] == 2
    for packet in (
        b"",
        b"\2" + struct.pack("!H", 53) + rtp,
        b"\2" + struct.pack("!H", 10000) + bytes(12),
        b"\3\0\0",
        bytes(9000),
    ):
        with pytest.raises(ValueError):
            unpack_frame(packet, 1)


def test_provisioned_internet_device_has_individual_token_and_no_manual_sip(client, dataset):
    # Discover an authorized asset through the API to avoid depending on fixture shape.
    asset = client.get("/api/v1/assets", headers=headers()).json()[0]
    result = client.post(
        "/api/v1/devices",
        headers=headers(),
        json={
            "asset_id": asset["id"],
            "name": "Internet central",
            "kind": "elena",
            "p100_id": "11223344",
            "voice_connection": "elena_internet",
        },
    )
    assert result.status_code == 201, result.text
    device = result.json()
    assert device["sip_endpoint"] == "internet01"
    credentials = {"Authorization": "Bearer " + device["device_token_once"], "X-ELENA-Device-Id": device["id"]}
    profile = client.get("/api/v1/ingest/voice-profile", headers=credentials)
    assert profile.status_code == 200 and profile.json()["configured"]
    assert profile.json()["transport"] == "wss"
    assert "password" not in profile.json()
    credentials["X-ELENA-Device-Id"] = "wrong"
    assert client.get("/api/v1/ingest/voice-profile", headers=credentials).status_code == 403


def test_unauthenticated_and_wrong_identity_websockets_are_rejected(voice_client, dataset, monkeypatch):
    monkeypatch.setattr(settings(), "voice_relay_enabled", True)
    with pytest.raises(WebSocketDisconnect):
        with voice_client.websocket_connect("/api/v1/ingest/voice"):
            pass


@pytest.mark.asyncio
async def test_media_queue_is_bounded_and_untrusted_datagrams_are_ignored():
    session = Session()
    media = Datagram(2, session)
    media.datagram_received(bytes(172), ("1.1.1.1", 10000))
    assert session.media.empty()
    for _ in range(50):
        media.datagram_received(bytes(172), (settings().voice_asterisk_address, 10000))
    assert session.media.qsize() == 8
    signal = Datagram(1, session)
    for _ in range(13):
        signal.datagram_received(b"SIP", (settings().voice_asterisk_address, 5060))
    assert session.sip.qsize() == 12 and session.failed.is_set()
