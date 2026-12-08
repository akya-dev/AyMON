#!/usr/bin/env python3
"""PRJEDU_rtus - the maintenance shell, logged in for you.

The engine makes the engineer's password at every start and writes it to
log/shell_login.txt; this script reads it and logs in to 127.0.0.1:2326.

    python shell.py                          type commands, 'exit' to leave
    python shell.py "fleet list CN_MQ"       run one command and print its answer

A plain telnet client works as well (telnet 127.0.0.1 2326, login 'eng',
the password from log/shell_login.txt). Python 3, standard library only.
"""
import os, socket, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT = "PUMPS/HUB> "

class Shell:
    def __init__(self, port=2326):
        self.sk = socket.create_connection(("127.0.0.1", port), timeout=10)
        self.buf = b""

    def _text(self):
        out, b, i = bytearray(), self.buf, 0
        while i < len(b):                               # drop telnet negotiation (IAC ..)
            if b[i] == 255 and i + 1 < len(b):
                i += 3 if 251 <= b[i + 1] <= 254 else 2
                continue
            out.append(b[i]); i += 1
        return out.decode("utf-8", "replace").replace("\r", "")

    def read_until(self, mark, secs=20):
        t0 = time.time()
        while time.time() - t0 < secs:
            t = self._text()
            if mark in t: break
            self.sk.settimeout(0.3)
            try:
                c = self.sk.recv(65536)
                if not c: break
                self.buf += c
            except socket.timeout:
                pass
        t = self._text()
        self.buf = b""
        return t

    def send(self, line):
        self.sk.sendall((line + "\r\n").encode("utf-8"))

    def login(self, usr, pwd):
        self.read_until("login: ")
        self.send(usr)
        self.read_until("password: ")
        self.send(pwd)
        return PROMPT in self.read_until(PROMPT)

    def cmd(self, line, secs=30):
        self.send(line)
        t = self.read_until(PROMPT, secs)
        lines = t.split("\n")
        if lines and lines[0].strip() == line.strip(): lines = lines[1:]     # the echo
        return "\n".join(l for l in lines if not l.startswith(PROMPT.strip())).strip()

def main():
    try:
        with open(os.path.join(HERE, "log", "shell_login.txt"), encoding="utf-8") as f:
            usr, pwd = f.read().split()[:2]
    except (OSError, ValueError):
        print("log/shell_login.txt not found: start the engine first (run.bat / run.sh)")
        return 1
    sh = Shell()
    if not sh.login(usr, pwd):
        print("login refused - was the engine restarted? Its password changes at every start.")
        return 1
    if len(sys.argv) > 1:
        print(sh.cmd(" ".join(sys.argv[1:])))
        sh.send("exit")
        return 0
    print("logged in as %s - 'help', 'fleet help', 'exit'" % usr)
    while True:
        try: line = input(PROMPT)
        except EOFError: break
        if line.strip() in ("exit", "quit"):
            sh.send("exit"); break
        if line.strip(): print(sh.cmd(line))
    return 0

if __name__ == "__main__":
    sys.exit(main())
