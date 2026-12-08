#!/usr/bin/env python3
"""PRJEDU_rtus - three pump-station RTUs in one process.

Each RTU is what a small field controller does on the AyMON RTU wire
(MQTT 3.1.1, the engine's pro_topic_ver="1" topics):

  connect      with its own login (log/rtu_logins.txt, written by the engine
               at its start) and a will: PUMPS/ST1/$R01/@rtu_lnk = 0
  identity     @rtu_lnk 1, @rtu_hw, @rtu_fw, @rtu_prj, and @rtu_dsc = the
               first 16 hex digits of its description's SHA-256
  description  answered on PUMPS/ST1/$R01/xml() when the centre asks on
               PUMPS/ST1/$R01/xml()/get
  values       PUMPS/ST1/$R01/$AI0/@val ... every two seconds
  commands     PUMPS/ST1/$R01/$DO0/@val/set -> applied, and the applied value
               published back on PUMPS/ST1/$R01/$DO0/@val

Python 3, standard library only:

    python rtu.py                start R01, R02, R03 and wait for commands
    python rtu.py --port 1887    another broker port

Commands typed while it runs (one per line):

    drop R02     cut R02's connection without a goodbye: the broker sends its will
    up R02       let R02 connect again
    v2 R03       R03 gets new firmware with one more point (AI2): its
                 description and its summary change
    stray R01    R01 publishes a value under ANOTHER RTU's topic: its login
                 does not allow that, and the broker drops it
    show         every RTU's state
    quit         disconnect all and stop
"""
import argparse, hashlib, math, os, random, socket, struct, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
LOGINS = os.path.join(HERE, "log", "rtu_logins.txt")

DOC = "PUMPS/ST1"                      # the station document = the topic's first two levels
HW = "pump-rtu-2"                      # the profile PUMP matches 'pump-rtu*'
PRJ = "pumps-std"

def dsc_v1(rid, name):
    return ('<dev id="%s" desc="%s" rtu_hw="%s" rtu_fw="1.4.0" rtu_prj="%s">'
            '<bi id="IN" desc="inputs">'
            '<io id="AI0" desc="discharge pressure" val_unt="bar"/>'
            '<io id="AI1" desc="flow" val_unt="m3/h"/>'
            '<io id="DI0" desc="pump running"/>'
            '</bi>'
            '<io id="DO0" desc="pump command"/>'
            '</dev>' % (rid, name, HW, PRJ))

def dsc_v2(rid, name):
    return ('<dev id="%s" desc="%s" rtu_hw="%s" rtu_fw="1.5.0" rtu_prj="%s">'
            '<bi id="IN" desc="inputs">'
            '<io id="AI0" desc="discharge pressure" val_unt="bar"/>'
            '<io id="AI1" desc="flow" val_unt="m3/h"/>'
            '<io id="AI2" desc="motor temperature" val_unt="C"/>'
            '<io id="DI0" desc="pump running"/>'
            '</bi>'
            '<io id="DO0" desc="pump command"/>'
            '</dev>' % (rid, name, HW, PRJ))

def summ(text): return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]

# ---- a minimal MQTT 3.1.1 client ---------------------------------------
def vbi(n):
    out = bytearray()
    while True:
        b = n % 128; n //= 128
        if n: b |= 0x80
        out.append(b)
        if not n: return bytes(out)

def s(x):
    b = x.encode("utf-8") if isinstance(x, str) else x
    return struct.pack(">H", len(b)) + b

def pkt(first, body): return bytes([first]) + vbi(len(body)) + body

def say(msg):
    sys.stdout.write("%s %s\n" % (time.strftime("%H:%M:%S"), msg))
    sys.stdout.flush()

def read_logins():
    out = {}
    try:
        with open(LOGINS, encoding="utf-8") as f:
            for line in f:
                p = line.split()
                if len(p) == 3: out[p[0]] = (p[1], p[2])
    except OSError:
        pass
    return out

class Rtu:
    def __init__(self, rid, name, port):
        self.rid, self.name, self.port = rid, name, port
        self.pfx = "%s/$%s" % (DOC, rid)
        self.dsc = dsc_v1(rid, name)
        self.fw = "1.4.0"
        self.do0 = 1 if rid != "R03" else 0
        self.sk = None
        self.wlk = threading.Lock()
        self.up = False                 # connected and accepted
        self.hold = False               # 'drop': stay away until 'up'
        self.why = "starting"
        self.t0 = random.random() * 10
        threading.Thread(target=self.run, daemon=True).start()

    # -- the connection --------------------------------------------------
    def run(self):
        while True:
            if self.hold or self.up:
                time.sleep(0.5); continue
            lg = read_logins().get(self.rid)
            if not lg:
                self.why = "no login in log/rtu_logins.txt yet (is the engine running?)"
                time.sleep(2); continue
            try:
                self.connect(lg[0], lg[1])
            except OSError as e:
                self.why = "broker not reachable: %s" % e
                time.sleep(3)

    def connect(self, usr, pwd):
        sk = socket.create_connection(("127.0.0.1", self.port), timeout=5)
        will_t, will_p = self.pfx + "/@rtu_lnk", "0"
        flags = 0x02 | 0x80 | 0x40 | 0x04 | (1 << 3)        # clean, user, password, will QoS 1
        body = (s("MQTT") + bytes([4, flags]) + struct.pack(">H", 30) + s("PUMPS_ST1_" + self.rid)
                + s(will_t) + s(will_p) + s(usr) + s(pwd))
        sk.sendall(pkt(0x10, body))
        sk.settimeout(5)
        hdr = sk.recv(4)
        if len(hdr) < 4 or hdr[0] >> 4 != 2:
            sk.close(); raise OSError("no CONNACK")
        if hdr[3] != 0:
            sk.close()
            self.why = "login refused (CONNACK %d) - waiting for a new log/rtu_logins.txt" % hdr[3]
            say("%s: %s" % (self.rid, self.why))
            time.sleep(10)
            return
        self.sk = sk
        self.up = True
        self.why = "connected"
        say("%s: connected as %s" % (self.rid, usr))
        self.send(pkt(0x82, struct.pack(">H", 1) + s(self.pfx + "/#") + bytes([1])))
        self.ident()
        threading.Thread(target=self.reader, args=(sk,), daemon=True).start()

    def reader(self, sk):
        buf = b""
        sk.settimeout(None)
        while True:
            try: c = sk.recv(65536)
            except OSError: break
            if not c: break
            buf += c
            while len(buf) >= 2:
                mul, n, i = 1, 0, 1
                try:
                    while True:
                        b = buf[i]; n += (b & 0x7F) * mul; mul *= 128; i += 1
                        if not b & 0x80: break
                except IndexError:
                    break
                if len(buf) < i + n: break
                first, body = buf[0], buf[i:i + n]
                buf = buf[i + n:]
                if first >> 4 == 3:
                    q = (first >> 1) & 3
                    tl = struct.unpack(">H", body[:2])[0]
                    topic = body[2:2 + tl].decode("utf-8", "replace")
                    p = 2 + tl
                    if q:
                        self.send(pkt(0x40, body[p:p + 2])); p += 2
                    self.on_pub(topic, body[p:].decode("utf-8", "replace"))
        if self.sk is sk:
            self.up = False
            self.sk = None
            if not self.hold:
                self.why = "connection lost"
                say("%s: connection lost, dialling again" % self.rid)
                time.sleep(3)

    def send(self, b):
        with self.wlk:
            sk = self.sk
            if sk is None: return
            try: sk.sendall(b)
            except OSError: pass

    def pub(self, topic, val):
        self.send(pkt(0x30, s(topic) + str(val).encode("utf-8")))

    # -- what an RTU says ------------------------------------------------
    def ident(self):
        self.pub(self.pfx + "/@rtu_lnk", "1")
        self.pub(self.pfx + "/@rtu_hw", HW)
        self.pub(self.pfx + "/@rtu_fw", self.fw)
        self.pub(self.pfx + "/@rtu_prj", PRJ)
        self.pub(self.pfx + "/@rtu_dsc", summ(self.dsc))

    def on_pub(self, topic, pay):
        if topic == self.pfx + "/xml()/get":
            say("%s: the centre asked for my description - sent (%d bytes)" % (self.rid, len(self.dsc)))
            self.pub(self.pfx + "/xml()", self.dsc)
        elif topic.endswith("/@val/set"):
            pt = topic[len(self.pfx) + 2:].split("/")[0]          # '$DO0/@val/set' -> 'DO0'
            if pt == "DO0":
                try: self.do0 = 1 if float(pay) else 0
                except ValueError: return
                say("%s: command DO0 = %s - applied" % (self.rid, self.do0))
                self.pub(self.pfx + "/$DO0/@val", self.do0)
                self.pub(self.pfx + "/$DI0/@val", self.do0)
            else:
                say("%s: command for %s ignored (not an output)" % (self.rid, pt))

    def values(self):
        if not self.up: return
        t = time.time() + self.t0
        run = self.do0
        p = (3.4 + 0.3 * math.sin(t / 7.0)) if run else (0.4 + 0.05 * math.sin(t / 5.0))
        q = (42.0 + 4.0 * math.sin(t / 11.0)) if run else 0.0
        self.pub(self.pfx + "/$AI0/@val", "%.2f" % p)
        self.pub(self.pfx + "/$AI1/@val", "%.1f" % q)
        self.pub(self.pfx + "/$DI0/@val", run)
        self.pub(self.pfx + "/$DO0/@val", self.do0)
        if self.fw == "1.5.0":
            self.pub(self.pfx + "/$AI2/@val", "%.1f" % ((55.0 if run else 30.0) + 2.0 * math.sin(t / 13.0)))

    # -- what the commands below do --------------------------------------
    def drop(self):
        self.hold = True
        sk = self.sk
        self.sk = None
        self.up = False
        self.why = "dropped (type 'up %s')" % self.rid
        if sk is not None:
            try: sk.shutdown(socket.SHUT_RDWR)          # no DISCONNECT: the broker sends the will
            except OSError: pass
            sk.close()

    def v2(self):
        self.dsc = dsc_v2(self.rid, self.name)
        self.fw = "1.5.0"
        say("%s: firmware 1.5.0, description summary now %s" % (self.rid, summ(self.dsc)))
        self.ident()

    def bye(self):
        self.hold = True
        self.send(bytes([0xE0, 0]))                     # DISCONNECT: the will is discarded
        sk = self.sk
        self.sk = None
        if sk is not None: sk.close()

def main():
    ap = argparse.ArgumentParser(description="three pump-station RTUs for PRJEDU_rtus")
    ap.add_argument("--port", type=int, default=1887)
    a = ap.parse_args()
    rtus = {r.rid: r for r in (Rtu("R01", "pump station north", a.port),
                               Rtu("R02", "pump station river", a.port),
                               Rtu("R03", "pump station hill", a.port))}

    def pump():
        while True:
            for r in rtus.values(): r.values()
            time.sleep(2)
    threading.Thread(target=pump, daemon=True).start()

    say("R01 R02 R03 started. Commands: drop Rxx, up Rxx, v2 R03, stray R01, show, quit")
    for line in sys.stdin:
        p = line.split()
        if not p: continue
        c, r = p[0].lower(), rtus.get(p[1].upper()) if len(p) > 1 else None
        if c == "quit": break
        elif c == "show":
            for x in rtus.values():
                say("%s fw %s dsc %s DO0=%d  %s" % (x.rid, x.fw, summ(x.dsc), x.do0, x.why))
        elif c == "drop" and r:
            r.drop(); say("%s: dropped without a goodbye" % r.rid)
        elif c == "up" and r:
            r.hold = False; r.why = "dialling"; say("%s: may connect again" % r.rid)
        elif c == "v2" and r:
            r.v2()
        elif c == "stray" and r:
            other = "R02" if r.rid != "R02" else "R01"
            t = "%s/$%s/$AI0/@val" % (DOC, other)
            r.pub(t, "99")
            say("%s: published %s = 99 - outside its own prefix, the broker drops it" % (r.rid, t))
        else:
            say("? drop Rxx | up Rxx | v2 Rxx | stray Rxx | show | quit")
    else:
        # stdin closed (started without a console): keep running until killed
        while True: time.sleep(3600)
    for r in rtus.values(): r.bye()
    say("stopped")

if __name__ == "__main__":
    try: main()
    except KeyboardInterrupt: pass
