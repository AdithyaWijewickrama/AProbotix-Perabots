"""
ov7670_grab.py - saves one 160 x 120 grey picture from the OV7670 test on the Mega (ov7670_mega_test).

Close the VS Code serial monitor first (the port can only be open once). Then, in a terminal:
    pip install pyserial            (once)
    python ov7670_grab.py COM7          (your Mega's port; Linux/Mac: /dev/ttyACM0 ...)
    python ov7670_grab.py COM7 zoom3    (zoom1 whole view, zoom2 x2, zoom3 x4 = 160 x 120 sensor pixels,
                                         zoom4 x8 = 80 x 60 sensor pixels; zoom 3/4 are sharpest)
Writes ov7670_test.png (and .pgm) next to this script. The camera sends Y, U, Y, V bytes (2 per pixel); for each
line the script keeps the byte stream that varies most - the Y (brightness) bytes.
"""
import os
import struct
import sys
import time
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))


def parse(data):                                    # (kept for the old one-shot format)
    """Raw line bytes from the Mega's answer: 'IMG 160 120\\r\\n' + 120 lines x 320 bytes + '\\r\\nEND'."""
    i = data.find(b"IMG ")
    if i < 0:
        raise ValueError("no IMG header (is ov7670_mega_test running? is the monitor closed?)")
    j = data.find(b"\n", i)
    w, h = (int(v) for v in data[i + 4:j].split())
    raw = data[j + 1:j + 1 + 2 * w * h]
    if len(raw) < 2 * w * h:
        raise ValueError("picture incomplete: %d of %d bytes" % (len(raw), 2 * w * h))
    return w, h, raw


def spread(v):
    m = sum(v) / len(v)
    return (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5


def to_grey(w, h, raw):
    """Per line: even or odd bytes, whichever varies more (Y); U/V stay near 128."""
    px = bytearray()
    for y in range(h):
        line = raw[2 * w * y:2 * w * (y + 1)]
        ev, od = line[0::2], line[1::2]
        px += ev if spread(ev) >= spread(od) else od
    return w, h, bytes(px)


def detail(w, h, px):
    return spread(px)


def save_png(path, w, h, px):
    raw = b"".join(b"\x00" + bytes(px[y * w:(y + 1) * w]) for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def read_exact(port, n, timeout):
    data, t0 = b"", time.time()
    while len(data) < n and time.time() - t0 < timeout:
        data += port.read(n - len(data))
    return data


def get_block(port, i):
    """Ask for block i; returns (w, h, lines, raw bytes) or None if the block arrived damaged."""
    port.reset_input_buffer()
    port.write(b"b%d" % i)
    t0 = time.time()
    line = b""
    while time.time() - t0 < 60:                 # header line: BLK i W H NL N SUM
        line = port.readline()
        if line.startswith(b"BLK") or line.startswith(b"ERR"):
            break
        if line.startswith(b"BAD"):
            print("  block %d: the Mega missed part of the frame (%s), asking again" % (i, line.decode().strip()))
            return None
    if line.startswith(b"ERR"):
        raise ValueError("the Mega says the camera setup failed: run test 1 in the monitor")
    if not line.startswith(b"BLK"):
        print("  no answer from the Mega for block %d (is ov7670_mega_test uploaded? monitor closed?)" % i)
        return None
    try:
        bi, w, h, nl, n, ssum = (int(v) for v in line.split()[1:7])
    except ValueError:
        return None
    raw = read_exact(port, n, 5)
    if bi != i or len(raw) != n:
        print("  block %d: got %d of %d bytes" % (i, len(raw), n))
        return None
    if (sum(raw) & 0xFFFF) != ssum:
        print("  block %d: checksum wrong (bytes changed on the way)" % i)
        return None
    return w, h, nl, raw


def request(port):
    blocks, w, h, nl = [], None, None, None
    i = 0
    while h is None or i * nl < h:
        for attempt in range(6):
            got = get_block(port, i)
            if got:
                break
            print("  block %d damaged on the USB link, asking again" % i)
        else:
            raise ValueError("block %d failed 6 times: check the USB cable, close other serial programs" % i)
        w, h, nl, raw = got
        blocks.append(raw)
        print("  block %d of %d ok" % (i + 1, (h + nl - 1) // nl))
        i += 1
    raw = b"".join(blocks)[:2 * w * h]
    return to_grey(w, h, raw)


def main():
    import serial
    if len(sys.argv) < 2:
        sys.exit("usage: python ov7670_grab.py COM7 [zoom1|zoom2|zoom3|zoom4]")
    zoom = 1
    if len(sys.argv) > 2 and sys.argv[2].lower().startswith("zoom") and sys.argv[2][4:] in ("1", "2", "3", "4"):
        zoom = int(sys.argv[2][4:])
    port = serial.Serial(sys.argv[1], 115200, timeout=0.5)
    try:
        port.set_buffer_size(rx_size=65536)      # Windows: a bigger receive buffer (no effect elsewhere)
    except Exception:
        pass
    with port:
        time.sleep(2.5)                     # the Mega restarts when the port opens
        port.reset_input_buffer()
        port.write(b"m%d" % zoom)
        time.sleep(0.5)
        print("zoom mode %d - grabbing: about 1 minute (zoom 3: 1-2 minutes; longer in dim light)..." % zoom)
        w, h, px = request(port)
    name = "ov7670_test.png" if zoom == 1 else "ov7670_test_zoom%d.png" % zoom
    save_png(os.path.join(HERE, name), w, h, px)
    with open(os.path.join(HERE, name[:-4] + ".pgm"), "wb") as f:
        f.write(b"P5 %d %d 255\n" % (w, h) + px)
    d = detail(w, h, px)
    print("saved %s (%d x %d), contrast %.1f" % (name, w, h, d))
    if d < 4:
        print("The picture is almost flat: point the camera at something with contrast, check D0..D7 (D22..D29),")
        print("or see the guide (section A12) about 2.8 V camera modules.")


if __name__ == "__main__":
    main()
