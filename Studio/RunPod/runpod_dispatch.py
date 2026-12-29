#!/usr/bin/env python3
"""
CERITA-AI · UNIVERSAL RUNPOD GPU DISPATCHER (AGENT-AGNOSTIC)
Dipakai oleh SEMUA agent (Antigravity, Codex CLI/GPT, Claude Code CLI) agar otomatis
mengecek ketersediaan RunPod GPU, mengirim tugas berat (Blender render, VoxCPM2 CUDA,
Whisper CUDA, FFmpeg NVENC), menarik hasil balik ke Mac, dan OTOMATIS mematikan Pod
begitu selesai (anti lupa matikan Pod & anti boncos saldo!).

Zero external Python dependencies (100% Python 3 stdlib).

Commands:
  python3 Studio/RunPod/runpod_dispatch.py status
  python3 Studio/RunPod/runpod_dispatch.py start [--wait 180]
  python3 Studio/RunPod/runpod_dispatch.py stop
  python3 Studio/RunPod/runpod_dispatch.py bootstrap
  python3 Studio/RunPod/runpod_dispatch.py sync-up --path Aura-Video/Episode-02
  python3 Studio/RunPod/runpod_dispatch.py sync-down --path Aura-Video/Episode-02/Output
  python3 Studio/RunPod/runpod_dispatch.py run --cmd "blender -b ..." \
      [--sync-up Aura-Video/Episode-02] [--sync-down Aura-Video/Episode-02/Output] [--auto-stop]
"""
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

STUDIO_ROOT = Path(__file__).resolve().parents[2]
RUNPOD_DIR = Path(__file__).resolve().parent
DEFAULT_ENV_FILE = RUNPOD_DIR / "runpod.env"


def load_env(env_path: Path = DEFAULT_ENV_FILE) -> Dict[str, str]:
    cfg: Dict[str, str] = {}
    if env_path.is_file():
        for raw in env_path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            cfg[k] = v
    # Environment variables always override file values
    for k in (
        "RUNPOD_ENABLED",
        "RUNPOD_API_KEY",
        "RUNPOD_POD_ID",
        "RUNPOD_SSH_HOST",
        "RUNPOD_SSH_PORT",
        "RUNPOD_SSH_USER",
        "RUNPOD_SSH_KEY",
        "RUNPOD_REMOTE_ROOT",
        "RUNPOD_AUTO_STOP",
    ):
        if os.environ.get(k):
            cfg[k] = os.environ[k]
    cfg.setdefault("RUNPOD_ENABLED", "1")
    cfg.setdefault("RUNPOD_SSH_USER", "root")
    cfg.setdefault("RUNPOD_SSH_PORT", "22")
    cfg.setdefault("RUNPOD_SSH_KEY", "~/.ssh/id_ed25519")
    cfg.setdefault("RUNPOD_REMOTE_ROOT", "/workspace/Cerita-AI")
    cfg.setdefault("RUNPOD_AUTO_STOP", "1")
    return cfg


def _http_json(url: str, api_key: str, method: str = "GET", payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "Cerita-AI-RunPod-Dispatch/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body) if body.strip() else {}


def _graphql(api_key: str, query: str) -> Dict[str, Any]:
    url = f"https://api.runpod.io/graphql?api_key={api_key}"
    return _http_json(url, api_key, method="POST", payload={"query": query})


def fetch_pods(api_key: str) -> List[Dict[str, Any]]:
    # Primary: GraphQL `myself { pods { ... } }` returns rich runtime port mappings reliably
    q = """
    query {
      myself {
        pods {
          id
          name
          desiredStatus
          costPerHr
          machine { gpuDisplayName }
          runtime {
            uptimeInSeconds
            ports { ip isIpPublic privatePort publicPort type }
          }
        }
      }
    }
    """
    try:
        res = _graphql(api_key, q)
        pods = res.get("data", {}).get("myself", {}).get("pods")
        if isinstance(pods, list):
            return pods
    except Exception:
        pass

    # Fallback: REST API v2
    try:
        res = _http_json("https://api.runpod.io/v2/pods", api_key, method="GET")
        if isinstance(res, list):
            return res
        if isinstance(res, dict) and isinstance(res.get("pods"), list):
            return res["pods"]
    except Exception:
        pass
    return []


def extract_ssh_from_pod(pod: Dict[str, Any]) -> Tuple[Optional[str], int]:
    rt = pod.get("runtime") or {}
    for p in rt.get("ports") or []:
        if int(p.get("privatePort", 0)) == 22 and p.get("ip"):
            return str(p["ip"]), int(p.get("publicPort", 22))
    return None, 22


def resolve_pod_and_ssh(cfg: Dict[str, str]) -> Dict[str, Any]:
    enabled = cfg.get("RUNPOD_ENABLED", "1") == "1"
    api_key = cfg.get("RUNPOD_API_KEY", "").strip()
    pod_id = cfg.get("RUNPOD_POD_ID", "").strip()
    ssh_host = cfg.get("RUNPOD_SSH_HOST", "").strip()
    ssh_port = int(cfg.get("RUNPOD_SSH_PORT", "22") or "22")
    ssh_user = cfg.get("RUNPOD_SSH_USER", "root")
    ssh_key = os.path.expanduser(cfg.get("RUNPOD_SSH_KEY", "~/.ssh/id_ed25519"))

    info: Dict[str, Any] = {
        "enabled": enabled,
        "configured": bool(api_key or ssh_host),
        "available": False,
        "mode": "local_mac",
        "pod_id": pod_id or None,
        "pod_name": None,
        "desired_status": None,
        "gpu": None,
        "cost_per_hr_usd": None,
        "ssh_host": ssh_host or None,
        "ssh_port": ssh_port,
        "ssh_user": ssh_user,
        "ssh_key": ssh_key,
        "remote_root": cfg["RUNPOD_REMOTE_ROOT"],
        "auto_stop": cfg.get("RUNPOD_AUTO_STOP", "1") == "1",
    }

    if not enabled or not info["configured"]:
        return info

    selected: Optional[Dict[str, Any]] = None
    if api_key:
        pods = fetch_pods(api_key)
        if pod_id:
            selected = next((p for p in pods if p.get("id") == pod_id), None)
        else:
            running = [p for p in pods if p.get("desiredStatus") == "RUNNING"]
            selected = running[0] if running else (pods[0] if pods else None)

    if selected:
        info["pod_id"] = selected.get("id")
        info["pod_name"] = selected.get("name")
        info["desired_status"] = selected.get("desiredStatus")
        info["cost_per_hr_usd"] = selected.get("costPerHr")
        mach = selected.get("machine") or {}
        info["gpu"] = mach.get("gpuDisplayName")
        if not ssh_host:
            auto_ip, auto_port = extract_ssh_from_pod(selected)
            if auto_ip:
                info["ssh_host"] = auto_ip
                info["ssh_port"] = auto_port

    if info["ssh_host"] and (info["desired_status"] in (None, "RUNNING")):
        info["available"] = True
        info["mode"] = "runpod"
    return info


def pod_action(api_key: str, pod_id: str, action: str) -> Dict[str, Any]:
    """Start or stop a RunPod GPU Pod (REST v2 first, GraphQL fallback)."""
    assert action in ("start", "stop"), f"Unsupported action: {action}"
    try:
        return _http_json(
            f"https://api.runpod.io/v2/pods/{pod_id}/action",
            api_key,
            method="POST",
            payload={"action": action},
        )
    except Exception:
        if action == "stop":
            mut = f'mutation {{ podStop(input: {{ podId: "{pod_id}" }}) {{ id desiredStatus }} }}'
        else:
            mut = f'mutation {{ podResume(input: {{ podId: "{pod_id}", gpuCount: 1 }}) {{ id desiredStatus }} }}'
        return _graphql(api_key, mut)


def ssh_base_args(info: Dict[str, Any]) -> List[str]:
    args = [
        "-o", "StrictHostKeyChecking=accept-new",
        "-o", "ConnectTimeout=15",
        "-o", "ServerAliveInterval=30",
        "-p", str(info["ssh_port"]),
    ]
    if info["ssh_key"] and Path(info["ssh_key"]).is_file():
        args += ["-i", info["ssh_key"]]
    return args


def ssh_target(info: Dict[str, Any]) -> str:
    return f"{info['ssh_user']}@{info['ssh_host']}"


def run_ssh(info: Dict[str, Any], remote_cmd: str) -> int:
    cmd = ["ssh"] + ssh_base_args(info) + [ssh_target(info), remote_cmd]
    return subprocess.call(cmd)


def rsync_up(info: Dict[str, Any], rel_path: str) -> None:
    local = (STUDIO_ROOT / rel_path).resolve()
    if not local.exists():
        raise FileNotFoundError(f"Local path not found: {local}")
    remote_dir = f"{info['remote_root'].rstrip('/')}/{rel_path.strip('/')}"
    parent = str(Path(remote_dir).parent) if local.is_file() else remote_dir
    run_ssh(info, f"mkdir -p {shlex.quote(parent)}")

    ssh_cmd = "ssh " + " ".join(shlex.quote(x) for x in ssh_base_args(info))
    src = f"{str(local)}/" if local.is_dir() else str(local)
    dst = f"{ssh_target(info)}:{remote_dir}/" if local.is_dir() else f"{ssh_target(info)}:{remote_dir}"
    cmd = [
        "rsync", "-az", "--info=progress2",
        "--exclude=.DS_Store",
        "--exclude=.venv*",
        "--exclude=__pycache__",
        "--exclude=runpod.env",
        "--exclude=*.key",
        "--exclude=*.pem",
        "--exclude=frames/",
        "-e", ssh_cmd,
        src, dst,
    ]
    print(f"[RUNPOD SYNC-UP] {rel_path} -> {dst}", flush=True)
    subprocess.check_call(cmd)


def rsync_down(info: Dict[str, Any], rel_path: str) -> None:
    local = (STUDIO_ROOT / rel_path).resolve()
    local.mkdir(parents=True, exist_ok=True)
    remote_path = f"{info['remote_root'].rstrip('/')}/{rel_path.strip('/')}/"
    ssh_cmd = "ssh " + " ".join(shlex.quote(x) for x in ssh_base_args(info))
    cmd = [
        "rsync", "-az", "--info=progress2",
        "--exclude=frames/",
        "--exclude=runpod.env",
        "-e", ssh_cmd,
        f"{ssh_target(info)}:{remote_path}",
        f"{str(local)}/",
    ]
    print(f"[RUNPOD SYNC-DOWN] {remote_path} -> {local}", flush=True)
    subprocess.check_call(cmd)


def cmd_status(cfg: Dict[str, str]) -> int:
    info = resolve_pod_and_ssh(cfg)
    # Never print secrets
    print(json.dumps(info, indent=2, ensure_ascii=False))
    if info["available"]:
        return 0
    return 10  # Clean sentinel: RunPod not active -> agent may call `start` or fallback to Mac


def cmd_start(cfg: Dict[str, str], wait_secs: int) -> int:
    api_key = cfg.get("RUNPOD_API_KEY", "").strip()
    info = resolve_pod_and_ssh(cfg)
    if not api_key or not info["pod_id"]:
        print("[ERROR] Set RUNPOD_API_KEY dan RUNPOD_POD_ID di Studio/RunPod/runpod.env terlebih dahulu.", file=sys.stderr)
        return 1
    if info["desired_status"] != "RUNNING":
        print(f"[RUNPOD START] Starting pod {info['pod_id']} ...", flush=True)
        pod_action(api_key, info["pod_id"], "start")

    deadline = time.time() + wait_secs
    while time.time() < deadline:
        info = resolve_pod_and_ssh(cfg)
        if info["available"] and info["ssh_host"]:
            rc = run_ssh(info, "echo RUNPOD_SSH_OK && nvidia-smi --query-gpu=name --format=csv,noheader")
            if rc == 0:
                print(f"[RUNPOD READY] {info['pod_id']} ({info['gpu']}) at {info['ssh_host']}:{info['ssh_port']}", flush=True)
                return 0
        time.sleep(5)
    print("[ERROR] Timeout menunggu Pod RunPod & SSH aktif.", file=sys.stderr)
    return 1


def cmd_stop(cfg: Dict[str, str]) -> int:
    api_key = cfg.get("RUNPOD_API_KEY", "").strip()
    info = resolve_pod_and_ssh(cfg)
    if not api_key or not info["pod_id"]:
        print("[WARN] Tidak ada RUNPOD_API_KEY / RUNPOD_POD_ID untuk di-stop.", file=sys.stderr)
        return 1
    print(f"[RUNPOD STOP] Stopping pod {info['pod_id']} (biaya GPU berhenti -> Rp 0) ...", flush=True)
    res = pod_action(api_key, info["pod_id"], "stop")
    print(json.dumps(res, indent=2))
    return 0


def cmd_bootstrap(cfg: Dict[str, str]) -> int:
    info = resolve_pod_and_ssh(cfg)
    if not info["available"]:
        print("[ERROR] Pod belum RUNNING / SSH belum siap. Jalankan `start` terlebih dahulu.", file=sys.stderr)
        return 1
    rsync_up(info, "Studio/RunPod/bootstrap_runpod.sh")
    rc = run_ssh(info, f"bash {shlex.quote(info['remote_root'] + '/Studio/RunPod/bootstrap_runpod.sh')}")
    return rc


def cmd_run(cfg: Dict[str, str], remote_cmd: str, sync_up_paths: List[str], sync_down_paths: List[str], auto_stop: bool) -> int:
    info = resolve_pod_and_ssh(cfg)
    if not info["available"]:
        if cfg.get("RUNPOD_API_KEY") and info["pod_id"]:
            rc = cmd_start(cfg, wait_secs=180)
            if rc != 0:
                return rc
            info = resolve_pod_and_ssh(cfg)
        else:
            print("[ERROR] RunPod tidak aktif/terkonfigurasi. Fallback ke Mac lokal.", file=sys.stderr)
            return 10

    rc = 1
    try:
        for p in sync_up_paths:
            rsync_up(info, p)
        wrapped = (
            f"set -e; "
            f"[ -f /workspace/cerita-ai-env/activate.sh ] && source /workspace/cerita-ai-env/activate.sh; "
            f"cd {shlex.quote(info['remote_root'])}; "
            f"{remote_cmd}"
        )
        print(f"[RUNPOD EXEC] {remote_cmd}", flush=True)
        rc = run_ssh(info, wrapped)
        if rc == 0:
            for p in sync_down_paths:
                rsync_down(info, p)
    finally:
        if auto_stop and cfg.get("RUNPOD_API_KEY") and info.get("pod_id"):
            print("[RUNPOD AUTO-STOP] Mematikan Pod otomatis agar saldo aman...", flush=True)
            try:
                pod_action(cfg["RUNPOD_API_KEY"], info["pod_id"], "stop")
                print("[RUNPOD AUTO-STOP] Pod STOPPED.", flush=True)
            except Exception as exc:
                print(f"[WARN] Auto-stop gagal via API ({exc}); hentikan manual di console RunPod!", file=sys.stderr)
    return rc


def main() -> None:
    ap = argparse.ArgumentParser(description="Cerita-AI Universal RunPod GPU Dispatcher (Antigravity / Codex / Claude)")
    sub = ap.add_subparsers(dest="subcommand", required=True)

    sub.add_parser("status", help="Cek apakah RunPod aktif/siap (exit 0=RunPod ready, 10=fallback local Mac)")
    p_start = sub.add_parser("start", help="Nyalakan/resume Pod RunPod dan tunggu SSH siap")
    p_start.add_argument("--wait", type=int, default=180)
    sub.add_parser("stop", help="Matikan Pod RunPod segera (billing -> Rp 0)")
    sub.add_parser("bootstrap", help="Install sekali Blender 5.3.1 + Python + Whisper ke /workspace/cerita-ai-env")

    p_up = sub.add_parser("sync-up", help="Upload folder/file dari Mac ke RunPod /workspace/Cerita-AI")
    p_up.add_argument("--path", required=True, help="Path relatif terhadap Cerita-AI/")

    p_down = sub.add_parser("sync-down", help="Tarik hasil render/audio dari RunPod balik ke Mac")
    p_down.add_argument("--path", required=True, help="Path relatif terhadap Cerita-AI/")

    p_run = sub.add_parser("run", help="Sync-up -> eksekusi di GPU RunPod -> sync-down -> auto-stop Pod")
    p_run.add_argument("--cmd", required=True, help="Perintah shell untuk dijalankan di dalam Pod")
    p_run.add_argument("--sync-up", action="append", default=[], help="Folder relatif untuk di-sync naik (boleh diulang)")
    p_run.add_argument("--sync-down", action="append", default=[], help="Folder relatif hasil untuk ditarik pulang (boleh diulang)")
    p_run.add_argument("--auto-stop", action="store_true", help="Paksa auto-stop Pod setelah selesai")
    p_run.add_argument("--no-auto-stop", action="store_true", help="Biarkan Pod tetap menyala setelah selesai")

    args = ap.parse_args()
    cfg = load_env()

    if args.subcommand == "status":
        sys.exit(cmd_status(cfg))
    elif args.subcommand == "start":
        sys.exit(cmd_start(cfg, args.wait))
    elif args.subcommand == "stop":
        sys.exit(cmd_stop(cfg))
    elif args.subcommand == "bootstrap":
        sys.exit(cmd_bootstrap(cfg))
    elif args.subcommand == "sync-up":
        info = resolve_pod_and_ssh(cfg)
        if not info["available"]:
            print("[ERROR] RunPod belum aktif.", file=sys.stderr)
            sys.exit(10)
        rsync_up(info, args.path)
    elif args.subcommand == "sync-down":
        info = resolve_pod_and_ssh(cfg)
        if not info["available"]:
            print("[ERROR] RunPod belum aktif.", file=sys.stderr)
            sys.exit(10)
        rsync_down(info, args.path)
    elif args.subcommand == "run":
        auto_stop = False if args.no_auto_stop else (args.auto_stop or cfg.get("RUNPOD_AUTO_STOP", "1") == "1")
        sys.exit(cmd_run(cfg, args.cmd, args.sync_up, args.sync_down, auto_stop))


if __name__ == "__main__":
    main()
