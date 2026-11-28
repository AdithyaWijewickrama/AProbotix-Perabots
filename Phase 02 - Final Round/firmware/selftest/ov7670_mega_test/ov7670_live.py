"""
ov7670_live.py - live view from ov7670_mega_test on Mega 2 (until the ESP32-S3 arrives).

Two modes (key F switches):
  fast    continuous 40 x 30 grey video, about 3-4 frames/s (starts in this mode)
  detail  80 x 60 grey, about 0.3-1 frame/s, with zoom keys 1-4 (4 = full sensor sharpness, for focusing)

Close the Serial Monitor first (the port can only be open once). Then:
    pip install pyserial            (once)
    python ov7670_live.py COM11     (your Mega 2 port)
Keys: F fast/detail   + / - faster / slower (fast mode)   1 2 3 4 zoom (detail mode)
      S save the frame as PNG   E auto exposure lock on/off   O other byte order   Q quit
Real live video at full size comes with the ESP32-S3 (test-bench web page, Camera tab).
"""
import os
import queue
import struct
import sys
import threading
import time
import tkinter as tk
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
VIEW_W = 480                                           # window picture width in screen pixels
ZOOM_NAMES = {1: "whole view", 2: "zoom x2", 3: "zoom x4", 4: "zoom x8"}


def spread(v):
    m = sum(v) / len(v)
    return (sum((x - m) ** 2 for x in v) / len(v)) ** 0.5


def save_png(path, w, h, px):
    raw = b"".join(b"\x00" + bytes(px[y * w:(y + 1) * w]) for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def parse_stream(buf):
    """Takes frames and messages out of the byte stream. Returns (events, rest of the buffer).
    fast frame: A5 5A, number, flags, 1200 bytes, 16-bit sum (low first)
    detail frame: text line 'FRM 80 60 4800 sum yoff lock zoom' + 4800 bytes
    messages: lines starting with ERR / BAD / FAST / STOPPED"""
    ev = []
    while True:
        cands = [(buf.find(k), k) for k in (b"\xa5\x5a", b"FRM ", b"ERR", b"BAD", b"FAST", b"STOPPED")]
        cands = [c for c in cands if c[0] >= 0]
        if not cands:
            return ev, buf[-8:]                        # keep a tail: a marker may be split
        i, k = min(cands)
        if k == b"\xa5\x5a":
            if len(buf) < i + 1206:
                return ev, buf[i:]
            body = buf[i + 4:i + 1204]
            if (sum(body) & 0xFFFF) == (buf[i + 1204] | (buf[i + 1205] << 8)):
                fl = buf[i + 3]
                ev.append(("frame", 40, 30, body, fl & 1, (fl >> 1) & 1, "speed %d" % (fl >> 4)))
                buf = buf[i + 1206:]
            else:
                buf = buf[i + 1:]                      # A5 5A inside picture data: look further
            continue
        j = buf.find(b"\n", i)
        if j < 0:
            return ev, buf[i:]
        line = buf[i:j].strip()
        if k == b"FRM ":
            p = line.split()
            try:
                n, ssum, yoff, lock = int(p[3]), int(p[4]), int(p[5]), int(p[6])
                zoom = int(p[7]) if len(p) > 7 else 1
            except (ValueError, IndexError):
                buf = buf[j + 1:]
                continue
            if len(buf) < j + 1 + n:
                return ev, buf[i:]
            body = buf[j + 1:j + 1 + n]
            if (sum(body) & 0xFFFF) == ssum:
                ev.append(("frame", 80, 60, body, yoff, lock, ZOOM_NAMES.get(zoom, "?")))
            else:
                ev.append(("msg", "frame damaged on the USB link, skipped"))
            buf = buf[j + 1 + n:]
        else:
            ev.append(("msg", line.decode(errors="replace")))
            buf = buf[j + 1:]


class Reader(threading.Thread):
    def __init__(self, port, events):
        super().__init__(daemon=True)
        self.port, self.events, self.running = port, events, True

    def run(self):
        buf = b""
        while self.running:
            buf += self.port.read(4096)
            ev, buf = parse_stream(buf)
            for e in ev:
                self.events.put(e)


def main():
    import serial
    if len(sys.argv) < 2:
        sys.exit("usage: python ov7670_live.py COM11")
    port = serial.Serial(sys.argv[1], 115200, timeout=0.05)
    try:
        port.set_buffer_size(rx_size=65536)
    except Exception:
        pass
    print("waiting for the Mega to start...")
    time.sleep(2.5)                                    # the Mega restarts when the port opens
    port.reset_input_buffer()
    port.write(b"w")                                   # start in fast mode

    events = queue.Queue()
    reader = Reader(port, events)
    reader.start()

    root = tk.Tk()
    root.title("OV7670 live (Mega) - starting...")
    label = tk.Label(root, bg="black")
    label.pack()
    status = tk.Label(root, text="F fast/detail   +/- speed   1-4 zoom   S save   E exposure   O byte order   Q quit",
                      anchor="w")
    status.pack(fill="x")
    st = {"mode": "fast", "last": None, "times": [], "checked": False, "img": None}

    def send(c):
        port.write(c)

    def on_key(e):
        k = e.keysym.lower()
        if k == "q":
            root.destroy()
        elif k == "f":
            if st["mode"] == "fast":
                send(b"x"); time.sleep(0.3); send(b"v"); st["mode"] = "detail"
                status.config(text="switching to detail 80 x 60 (slow, keys 1-4 zoom)...")
            else:
                send(b"x"); time.sleep(0.3); send(b"w"); st["mode"] = "fast"
                status.config(text="switching to fast 40 x 30 video...")
            st["checked"], st["times"] = False, []
        elif k == "s" and st["last"]:
            w, h, data = st["last"]
            name = os.path.join(HERE, "ov7670_live_%s.png" % time.strftime("%H%M%S"))
            save_png(name, w, h, data)
            status.config(text="saved %s (%d x %d)" % (os.path.basename(name), w, h))
        elif k == "e":
            send(b"e")
        elif k == "o":
            send(b"o")
        elif k in ("plus", "equal", "kp_add") and st["mode"] == "fast":
            send(b"+")
            status.config(text="faster (if frames get stripy or stop, press -)")
        elif k in ("minus", "kp_subtract") and st["mode"] == "fast":
            send(b"-")
            status.config(text="slower")
        elif k in ("1", "2", "3", "4") and st["mode"] == "detail":
            send(b"m" + k.encode())
            st["checked"] = False
            status.config(text="switching to %s (the camera restarts, a few seconds)..." % ZOOM_NAMES[int(k)])

    root.bind("<Key>", on_key)

    def show(w, h, data):
        img = tk.PhotoImage(width=w, height=h)
        rows = ["{" + " ".join("#%02x%02x%02x" % (v, v, v) for v in data[y * w:(y + 1) * w]) + "}" for y in range(h)]
        img.put(" ".join(rows))
        st["img"] = img.zoom(VIEW_W // w)
        label.config(image=st["img"])

    def tick():
        latest = None
        while not events.empty():
            e = events.get()
            if e[0] == "msg":
                if not e[1].startswith(("FAST", "STOPPED")):
                    status.config(text=e[1])
            else:
                latest = e
        if latest:
            _, w, h, data, yoff, lock, what = latest
            if not st["checked"]:                      # flat picture = U/V bytes: switch to the Y bytes once
                st["checked"] = True
                if sorted(spread(data[y * w:(y + 1) * w]) for y in range(h))[h // 2] < 6:
                    send(b"o")
                    status.config(text="switching byte order...")
            show(w, h, data)
            st["last"] = (w, h, data)
            now = time.time()
            st["times"] = [t for t in st["times"] if now - t < 5] + [now]
            n = len(st["times"])
            fps = (n - 1) / max(0.1, now - st["times"][0]) if n > 1 else 0
            root.title("OV7670 live (Mega)  %s %dx%d  %s   %.1f frames/s   exposure %s" %
                       ("FAST" if w == 40 else "DETAIL", w, h, what, fps, "LOCKED" if lock else "auto"))
        root.after(30, tick)

    root.after(100, tick)
    try:
        root.mainloop()
    finally:
        reader.running = False
        try:
            port.write(b"x")
            time.sleep(0.3)
        except Exception:
            pass
        port.close()


if __name__ == "__main__":
    main()
