"""Exercise the offline dump tool using synthetic PCAP files."""

from pathlib import Path
import struct
import zlib

import dpkt
import pytest

from pycozmo import Frame
from pycozmo.protocol_declaration import FrameType
from pycozmo.tools import dump


def write_capture(path: Path, linktype: int) -> None:
    payload = Frame(FrameType.RESET, 0, 0, 0, []).to_bytes()
    udp = dpkt.udp.UDP(sport=1234, dport=1235, data=payload)
    udp.ulen = len(udp)
    ip = dpkt.ip.IP(src=b"\x7f\x00\x00\x01", dst=b"\x7f\x00\x00\x01", p=dpkt.ip.IP_PROTO_UDP, data=udp)
    ip.len = len(ip)
    if linktype & 0xffff == dpkt.pcap.DLT_EN10MB:
        frame = bytes(dpkt.ethernet.Ethernet(type=dpkt.ethernet.ETH_TYPE_IP, data=ip))
        if linktype & 0x04000000:
            # A four-byte Ethernet FCS follows a frame padded to its minimum length.
            frame = frame.ljust(60, b"\x00")
            frame += struct.pack("<I", zlib.crc32(frame))
    elif linktype & 0xffff == dpkt.pcap.DLT_LINUX_SLL:
        frame = bytes(dpkt.sll.SLL(ethtype=dpkt.ethernet.ETH_TYPE_IP, data=ip))
    else:
        frame = bytes(ip)
    with path.open("wb") as output:
        writer = dpkt.pcap.Writer(output, linktype=linktype)
        writer.writepkt(frame, ts=1)


@pytest.mark.parametrize("linktype", [dpkt.pcap.DLT_EN10MB, 0x24000000 | dpkt.pcap.DLT_EN10MB])
def test_dump_ethernet_capture(linktype: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "ethernet.pcap"
    write_capture(path, linktype)
    app = dump.DumpApp()
    app.decode_pcap(str(path))
    assert app.frame_count == 1
    assert "Frames: 1" in capsys.readouterr().out


# LINKTYPE_RAW is always 101 on disk, whereas DLT_RAW varies by platform.
@pytest.mark.parametrize("linktype", [101, 0x04000000 | 101, dpkt.pcap.DLT_LINUX_SLL])
def test_dump_rejects_non_ethernet_capture(linktype: int, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    path = tmp_path / "non-ethernet.pcap"
    write_capture(path, linktype)
    app = dump.DumpApp()
    with pytest.raises(ValueError, match="Unsupported PCAP link type"):
        app.decode_pcap(str(path))
    assert app.frame_count == 0
    assert capsys.readouterr().out == ""


def test_dump_cli_reports_unsupported_capture(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = tmp_path / "non-ethernet.pcap"
    write_capture(path, dpkt.pcap.DLT_LINUX_SLL)
    monkeypatch.setattr("sys.argv", ["pycozmo_dump", str(path)])
    with pytest.raises(SystemExit, match="Unsupported PCAP link type"):
        dump.main()
