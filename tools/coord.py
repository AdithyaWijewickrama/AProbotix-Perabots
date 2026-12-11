#!/usr/bin/env python3
"""Team message board for the two computers (PC1 = Claude Code, Victus = Codex).

Messages live on the GitHub branch `team/board`, one file per computer (log-<name>.md),
so two computers never edit the same file. The script never touches your checkout,
your index or your current branch: it works with git plumbing only.

  python tools/coord.py whoami pc1          # once per computer (pc1, victus, or e.g. pc1-s2)
  python tools/coord.py read                # last 20 messages from everyone
  python tools/coord.py read 50
  python tools/coord.py send "DONE merge competition @ abc1234, offline tests pass"
  python tools/coord.py watch               # print new messages as they arrive (Ctrl+C to stop)

Start each message with a kind: NEED, TAKING, DONE, RESULT, FLASHED, ROBOT, BLOCKED, INFO.
"""
import datetime
import os
import subprocess
import sys
import tempfile
import time

BRANCH = "team/board"
REMOTE_REF = "refs/remotes/origin/" + BRANCH


def git(*args, data=None, env=None, check=True):
    r = subprocess.run(["git", *args], input=data, capture_output=True, env=env)
    if check and r.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace").strip()))
    return r


def fetch():
    git("fetch", "-q", "origin", "+refs/heads/%s:%s" % (BRANCH, REMOTE_REF), check=False)


def head():
    r = git("rev-parse", "--verify", "-q", REMOTE_REF, check=False)
    return r.stdout.decode().strip() or None


def me():
    name = os.environ.get("COORD_NAME") or git("config", "--get", "coord.name", check=False).stdout.decode().strip()
    if not name:
        sys.exit("Set this computer's name first:  python tools/coord.py whoami pc1   (or victus)")
    return name


def entries(commit):
    """All messages on the board as (timestamp, text) pairs, oldest first."""
    if not commit:
        return []
    files = git("ls-tree", "--name-only", commit).stdout.decode("utf-8").split()
    out = []
    for f in files:
        if not (f.startswith("log-") and f.endswith(".md")):
            continue
        text = git("show", "%s:%s" % (commit, f)).stdout.decode("utf-8", "replace")
        cur = None
        for line in text.splitlines():
            if line.startswith("- "):
                if cur:
                    out.append(cur)
                cur = line[2:]
            elif cur is not None and line.startswith("  "):
                cur += "\n" + line
        if cur:
            out.append(cur)
    out.sort(key=lambda e: e[:19])          # "YYYY-MM-DD HH:MM:SS" prefix
    return out


def cmd_read(n=20):
    fetch()
    for e in entries(head())[-n:]:
        print(e)


def cmd_send(text):
    name = me()
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    body = text.strip().replace("\r\n", "\n").replace("\n", "\n  ")
    line = ("- %s [%s] %s\n" % (stamp, name, body)).encode("utf-8")
    fname = "log-%s.md" % name
    for attempt in range(6):
        fetch()
        parent = head()
        old = b""
        if parent:
            r = git("show", "%s:%s" % (parent, fname), check=False)
            if r.returncode == 0:
                old = r.stdout
        if old and not old.endswith(b"\n"):
            old += b"\n"
        blob = git("hash-object", "-w", "--stdin", data=old + line).stdout.decode().strip()
        fd, idx = tempfile.mkstemp(prefix="coord-index-")
        os.close(fd)
        os.remove(idx)
        env = dict(os.environ, GIT_INDEX_FILE=idx)
        try:
            if parent:
                git("read-tree", parent, env=env)
            else:
                git("read-tree", "--empty", env=env)
            git("update-index", "--add", "--cacheinfo", "100644,%s,%s" % (blob, fname), env=env)
            tree = git("write-tree", env=env).stdout.decode().strip()
        finally:
            if os.path.exists(idx):
                os.remove(idx)
        args = ["commit-tree", tree, "-m", "board: %s" % name]
        if parent:
            args[2:2] = ["-p", parent]
        commit = git(*args).stdout.decode().strip()
        r = git("push", "-q", "origin", "%s:refs/heads/%s" % (commit, BRANCH), check=False)
        if r.returncode == 0:
            git("update-ref", REMOTE_REF, commit, check=False)
            print("sent:", line.decode("utf-8").strip())
            return
        time.sleep(1 + attempt)              # someone else posted at the same moment: fetch and retry
    sys.exit("could not post (push rejected 6 times): " + r.stderr.decode("utf-8", "replace"))


def cmd_watch(interval=20):
    fetch()
    seen = len(entries(head()))
    print("watching %s every %d s (Ctrl+C to stop)" % (BRANCH, interval))
    while True:
        time.sleep(interval)
        fetch()
        all_ = entries(head())
        for e in all_[seen:]:
            print(e, flush=True)
        seen = len(all_)


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help", "help"):
        print(__doc__)
        return
    c = argv[1]
    if c == "whoami":
        if len(argv) > 2:
            git("config", "coord.name", argv[2])
        print(me())
    elif c == "read":
        cmd_read(int(argv[2]) if len(argv) > 2 else 20)
    elif c == "send":
        if len(argv) < 3:
            sys.exit('usage: coord.py send "TEXT"')
        cmd_send(" ".join(argv[2:]))
    elif c == "watch":
        cmd_watch(int(argv[2]) if len(argv) > 2 else 20)
    else:
        sys.exit("unknown command %r (whoami, read, send, watch)" % c)


if __name__ == "__main__":
    main(sys.argv)
