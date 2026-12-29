#!/usr/bin/env python3
"""Run one foreground render in a private process group. Python 3.11+."""
import argparse
import ctypes
import datetime
import errno
import json
import math
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

MIB = 1024 * 1024


def mac_group(pgid):
    """Darwin: PROC_PIDTASKINFO reports virtual bytes then resident bytes."""
    if not hasattr(mac_group, "lib"):
        mac_group.lib = ctypes.CDLL("/usr/lib/libproc.dylib", use_errno=True)
    lib = mac_group.lib
    size = 64
    while True:
        pids = (ctypes.c_int * size)()
        ctypes.set_errno(0)
        n = lib.proc_listpgrppids(pgid, pids, ctypes.sizeof(pids))
        if n <= 0:
            err = ctypes.get_errno()
            if err in (errno.ESRCH, 0):
                return {}
            raise OSError(err, "proc_listpgrppids")
        if n < size:
            break
        size *= 2
        if size > 131072:
            raise RuntimeError("process group too large")
    rss = {}
    for pid in pids[:n]:
        if pid <= 0:
            continue
        data = (ctypes.c_uint64 * 12)()
        ctypes.set_errno(0)
        count = lib.proc_pidinfo(pid, 4, ctypes.c_uint64(0), data, ctypes.sizeof(data))
        if count >= 16:
            rss[pid] = int(data[1])
        elif ctypes.get_errno() != errno.ESRCH:
            raise OSError(ctypes.get_errno(), "proc_pidinfo")
    return rss


def ps_group(pgid):
    out = subprocess.run(["/bin/ps", "-axo", "pid=,pgid=,rss=,stat="], text=True,
                         check=True, capture_output=True, timeout=2)
    rss = {}
    for row in out.stdout.splitlines():
        fields = row.split()
        pid, group, kib = map(int, fields[:3])
        if group == pgid and not fields[3].startswith('Z'):
            rss[pid] = kib * 1024
    return rss


def read_args():
    p = argparse.ArgumentParser(description="Monitor one private foreground process group.")
    p.add_argument("--timeout", type=float, default=600, help="seconds")
    p.add_argument("--rss-mib", type=float, default=8192)
    p.add_argument("--min-free-gib", type=float, default=15)
    p.add_argument("--out-dir", type=Path, default=Path("."), help="existing directory to check")
    p.add_argument("--interval", type=float, default=0.5, help="sample period in seconds")
    p.add_argument("--grace", type=float, default=2, help="grace period in seconds")
    p.add_argument("--log", type=Path, help="append a single JSON summary")
    p.add_argument("command", nargs=argparse.REMAINDER)
    a = p.parse_args()
    if a.command and a.command[0] == "--":
        a.command.pop(0)
    if not a.command or not a.out_dir.is_dir():
        p.error("use an existing output directory and supply -- COMMAND ARG ...")
    values = [a.timeout, a.rss_mib, a.min_free_gib, a.interval, a.grace]
    if any(not math.isfinite(v) or v <= 0 for v in values) or a.interval < 0.02:
        p.error("limits must be positive, finite, and interval >= 0.02")
    if not all(hasattr(os, s) for s in ("waitid", "wait4", "WNOWAIT", "WEXITED", "P_PID")):
        p.error("requires POSIX waitid with WNOWAIT and wait4")
    return a


def exited(pid):
    # Keep the process group leader unreaped until cleanup is complete.
    r = os.waitid(os.P_PID, pid, os.WNOHANG | os.WEXITED | os.WNOWAIT)
    return r is not None and r.si_pid == pid


def stop_owned(proc, lookup, grace):
    # proc was started via start_new_session. No PID from ps or user input
    # is ever a signal target. Leader PID cannot recycle before wait4.
    if proc.returncode is not None or proc.pid <= 1 or proc.pid == os.getpgrp():
        raise RuntimeError("not a private process group")
    def send(sig):
        try:
            os.killpg(proc.pid, sig)
        except ProcessLookupError:
            pass
    send(signal.SIGTERM)
    deadline = time.monotonic() + grace
    while time.monotonic() < deadline:
        try:
            if exited(proc.pid) and not lookup(proc.pid):
                return False
        except (OSError, RuntimeError, subprocess.SubprocessError):
            break
        time.sleep(0.04)
    send(signal.SIGKILL)
    return True


def run(a):
    native = sys.platform == "darwin"
    lookup = mac_group if native else ps_group
    t0 = time.monotonic()
    info = dict(timestamp_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                backend="libproc" if native else "ps", limit_mib=a.rss_mib,
                timeout_s=a.timeout, reserve_gib=a.min_free_gib, interval_s=a.interval,
                samples=0, group_peak_mib=0, max_live_processes=0, sigkill=False)
    outfile = a.log.open("a", encoding="utf-8") if a.log else None
    stop = []
    def requested(signum, frame):
        if not stop:
            stop.append(signum)
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(sig, requested)
    def disk_ok():
        available = shutil.disk_usage(a.out_dir).free / (1024 ** 3)
        info["min_observed_free_gib"] = round(min(info.get("min_observed_free_gib", available), available), 3)
        return available >= a.min_free_gib
    def finish(reason, code):
        info.update(status=reason, exit_code=code, elapsed_s=round(time.monotonic()-t0, 3))
        summary = json.dumps(info, sort_keys=True)
        print(summary, file=sys.stderr)
        if outfile:
            with outfile:
                print(summary, file=outfile)
        return code
    try:
        if not disk_ok():
            return finish("disk_preflight", 73)
        if stop:
            return finish("interrupt", 128 + stop[0])
        proc = subprocess.Popen(a.command, start_new_session=True, stdin=subprocess.DEVNULL)
    except OSError as e:
        info["errno"] = e.errno
        return finish("start_error", 126)
    reason, code = "monitor_error", 125
    missed = 0
    try:
        while True:
            if stop:
                reason, code = "interrupt", 128 + stop[0]
                break
            if time.monotonic() - t0 >= a.timeout:
                reason, code = "timeout", 124
                break
            if not disk_ok():
                reason, code = "disk", 73
                break
            done = exited(proc.pid)
            rss = lookup(proc.pid)
            if not done and proc.pid not in rss:
                # Darwin can return ESRCH briefly before waitid sees the zombie.
                missed += 1
                if missed <= 5 or exited(proc.pid):
                    time.sleep(0.01)
                    continue
                raise RuntimeError("live leader not measurable")
            missed = 0
            total = sum(rss.values()) / MIB
            info["samples"] += 1
            info["group_peak_mib"] = max(info["group_peak_mib"], round(total, 3))
            info["max_live_processes"] = max(info["max_live_processes"], len(rss))
            if total > a.rss_mib:
                reason, code = "rss", 137
                break
            if done:
                reason, code = ("orphan_workers", 125) if rss else ("completed", 0)
                break
            time.sleep(max(0, min(a.interval, a.timeout - (time.monotonic() - t0))))
    except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as e:
        info["error"] = type(e).__name__
    finally:
        if reason != "completed":
            info["sigkill"] = stop_owned(proc, lookup, a.grace)
        _, status, ru = os.wait4(proc.pid, 0)
        proc.returncode = os.waitstatus_to_exitcode(status)
        info["child_code"] = proc.returncode
        info["wait4_peak_mib"] = round(ru.ru_maxrss * (1 if native else 1024) / MIB, 3)
    if reason == "completed":
        if info["wait4_peak_mib"] > a.rss_mib:
            reason, code = "rss_after_exit", 137
        elif proc.returncode:
            reason = "child_error"
            code = proc.returncode if proc.returncode > 0 else 128 - proc.returncode
    return finish(reason, code)


if __name__ == "__main__":
    sys.exit(run(read_args()))
