"""

Cozmo communication dump tool. Reads and annotates Cozmo communication from pcap files or live captures.

"""

import sys
import os
import argparse

import dpkt
try:
    # noinspection PyPackageRequirements
    import pcap
except ImportError:
    pcap = None

import pycozmo


# LINKTYPE_RAW in a PCAP file is fixed; dpkt.pcap.DLT_RAW is platform-specific.
LINKTYPE_RAW = 101
LINK_HEADERS = {
    dpkt.pcap.DLT_EN10MB: dpkt.ethernet.Ethernet,
    dpkt.pcap.DLT_LINUX_SLL: dpkt.sll.SLL,
    dpkt.pcap.DLT_LINUX_SLL2: dpkt.sll2.SLL2,
}


class UnsupportedLinkType(ValueError):
    """ Raised when an offline capture has an unsupported link type. """


class DumpApp:

    def __init__(self) -> None:
        self.first_ts: float | None = None
        self.frame_count = 0
        self.filtered_frame_count = 0
        self.packet_count = 0
        self.unknown_count = 0
        self.filtered_packet_count = 0
        self.frame_type_filter = pycozmo.filter.Filter()
        # self.frame_type_filter.deny_ids({pycozmo.protocol_declaration.FrameType.PING.value})
        self.packet_type_filter = pycozmo.filter.Filter()
        # self.packet_type_filter.deny_ids({pycozmo.protocol_declaration.PacketType.PING.value})
        self.packet_id_filter = pycozmo.filter.Filter()
        # self.packet_id_filter.deny_ids({0x8f, 0x97})

    def decode_cozmo_frame(self, ts: float, buffer: bytes) -> None:
        frame = pycozmo.Frame.from_bytes(buffer)

        if self.frame_type_filter.filter(frame.type.value):
            self.filtered_frame_count += 1
            return

        print("{:<12s}first_seq=0x{:04x}, seq=0x{:04x}, ack=0x{:04x}, frame={:6d}, time={:.06f}".format(
            frame.type.name, frame.first_seq, frame.seq, frame.ack, self.frame_count + 1, ts))

        for pkt in frame.pkts:
            self.packet_count += 1
            if isinstance(pkt, pycozmo.protocol_base.UnknownPacket):
                self.unknown_count += 1
            if self.packet_type_filter.filter(pkt.type.value):
                self.filtered_packet_count += 1
                continue
            if self.packet_id_filter.filter(pkt.id):
                self.filtered_packet_count += 1
                continue
            direction = "->" if pkt.is_from_robot() else "<-"
            print("\t{} time={:.06f} {}".format(direction, ts, pkt))
            # if ts > 15:
            #     sys.exit(1)

    def handle_frame(self, ts: float, frame: bytes, linktype: int = dpkt.pcap.DLT_EN10MB) -> None:
        if self.first_ts is None:
            self.first_ts = ts
        rel_ts = ts - self.first_ts
        if linktype == LINKTYPE_RAW:
            # Raw IP captures can contain either IPv4 or IPv6.
            if not frame or frame[0] >> 4 != 4:
                return
            ip = dpkt.ip.IP(frame)
        else:
            ip = LINK_HEADERS[linktype](frame).data
            if not isinstance(ip, dpkt.ip.IP):
                return
        if ip.p != dpkt.ip.IP_PROTO_UDP:
            # Skip non-UDP frames
            return
        udp = ip.data
        if udp.data[:7] != pycozmo.protocol_declaration.FRAME_ID:
            # Skip non-Cozmo frames
            return
        self.decode_cozmo_frame(rel_ts, udp.data)
        self.frame_count += 1
        # if frame_count > 100:
        #     break

    def decode_pcap(self, fspec: str) -> None:
        with open(fspec, "rb") as f:
            reader = dpkt.pcap.Reader(f)
            # The upper 16 bits of the PCAP network field hold optional metadata (e.g. FCS length).
            linktype = reader.datalink() & 0xffff
            if linktype not in LINK_HEADERS and linktype != LINKTYPE_RAW:
                raise UnsupportedLinkType(f"Unsupported PCAP link type {linktype}.")
            for ts, frame in reader:
                self.handle_frame(ts, frame, linktype)

        print()
        print("Frames: {}".format(self.frame_count))
        print("Packets: {}".format(self.packet_count))
        if self.packet_count:
            print("Unknown packets: {} ({:.0f}%)".format(
                self.unknown_count, 100.0*self.unknown_count/self.packet_count))

    def capture(self, interface: str) -> None:
        pc = pcap.pcap(name=interface)
        # pc.setfilter('')
        print('listening on %s: %s' % (pc.name, pc.filter))
        pc.loop(0, self.handle_frame)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source", help="pcap file to read, or network interface to capture from")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    fspec = args.source

    app = DumpApp()

    if os.path.exists(fspec):
        try:
            app.decode_pcap(fspec)
        except UnsupportedLinkType as e:
            sys.exit(str(e))
    else:
        if pcap is None:
            sys.exit("Live packet capturing requires pypcap. Install with 'pip install --user pypcap'.")

        app.capture(fspec)


if __name__ == '__main__':
    main()
