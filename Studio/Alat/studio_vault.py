#!/usr/bin/env python3
"""
Cerita-AI Studio — 3-Layer Zero-RAM Data Protection Vault (studio_vault.py)

Protects all old & new studio work across multi-agent sessions (Claude, GPT/Codex, Antigravity)
with ZERO background daemons and ZERO extra SSD space (via macOS APFS Copy-on-Write clones):

1. Layer 1 (Code, Scripts, Contracts & Rules):
   - Auto-audits staged files (blocks secrets & >10 MiB binaries)
   - Commits timestamped Git snapshots directly in Cerita-AI/ and pushes to GitHub
2. Layer 2 (Immutable APFS CoW Media Archive + Append-Only SHA-256 Ledger):
   - Finds all master deliverables (.mp4, master/anchor .wav, Master-Rigs .blend)
   - Clones each unique version via macOS APFS `cp -c` (0 extra SSD blocks!) into
     `Studio/Vault/Immutable-Archive/<YYYY-MM-DD>/<stem>__<sha256[:10]><ext>`
   - Locks archived clones read-only (`chmod 0o444`) so no AI agent can overwrite/delete old renders
   - Appends every version into `Studio/Vault/media_ledger.json` (tracked in Git)
3. Layer 3 (Google Drive Offsite Cloud Vault via `gdrive` CLI):
   - Uploads any un-synced content-addressed versions in `media_ledger.json` to
     Google Drive folder `Cerita-AI-Vault/` without ever overwriting older versions.

Usage:
  python3 Studio/Alat/studio_vault.py snapshot --push
  python3 Studio/Alat/studio_vault.py status
  python3 Studio/Alat/studio_vault.py sync-drive
  python3 Studio/Alat/studio_vault.py verify
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys

STUDIO_ROOT = Path(__file__).resolve().parents[2]
VAULT_DIR = STUDIO_ROOT / "Studio" / "Vault"
ARCHIVE_DIR = VAULT_DIR / "Immutable-Archive"
LEDGER_PATH = VAULT_DIR / "media_ledger.json"
DRIVE_FOLDER_CACHE = VAULT_DIR / ".gdrive_vault_folder_id"
DRIVE_VAULT_NAME = "Cerita-AI-Vault"
MAX_GIT_FILE_BYTES = 10 * 1024 * 1024  # 10 MiB safety gate for GitHub


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def should_archive_media(rel: Path) -> str | None:
    """Return media category ('video', 'audio_master', 'master_rig') or None."""
    parts = set(rel.parts)
    if "Studio" in parts and "Vault" in parts:
        return None
    if any(p.startswith(".venv") or p.startswith("_tmp_") for p in rel.parts):
        return None
    if "_shots_cache" in parts or "frames" in parts or "stills" in parts or "take" in parts:
        return None

    ext = rel.suffix.lower()
    name = rel.name

    # Skip per-shot light/pilot fragments (e.g., Sh01.mp4) while keeping full previews & finals
    if ext == ".mp4":
        if name.startswith("Sh") and len(name) <= 9:
            return None
        return "video"

    if ext == ".blend":
        if "Master-Rigs" in parts or "Master" in name:
            return "master_rig"
        return None

    if ext == ".wav":
        low = name.lower()
        if (
            "master" in low
            or low in {"mix.wav", "dialog.wav"}
            or "Suara-Jangkar" in parts
            or "jangkar" in parts
            or "Assets-Audio" in parts
        ):
            return "audio_master"
        return None

    return None


def discover_media_files() -> list[tuple[Path, Path, str]]:
    found: list[tuple[Path, Path, str]] = []
    for root, dirs, files in os.walk(STUDIO_ROOT):
        dirs[:] = [
            d
            for d in dirs
            if d not in {".git", "__pycache__", "Immutable-Archive", "_shots_cache", "frames", "stills", "take"}
            and not d.startswith(".venv")
            and not d.startswith("_tmp_")
        ]
        root_p = Path(root)
        for fname in sorted(files):
            full = root_p / fname
            if full.is_symlink() or not full.is_file():
                continue
            rel = full.relative_to(STUDIO_ROOT)
            cat = should_archive_media(rel)
            if cat and full.stat().st_size > 0:
                found.append((full, rel, cat))
    return found


def load_ledger() -> dict:
    if LEDGER_PATH.exists():
        return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    return {
        "schema_version": "1.0",
        "studio_root": str(STUDIO_ROOT),
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "entries": [],
    }


def save_ledger(ledger: dict) -> None:
    VAULT_DIR.mkdir(parents=True, exist_ok=True)
    ledger["updated_at"] = now_iso()
    tmp = LEDGER_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(LEDGER_PATH)


def apfs_cow_clone(src: Path, dst: Path) -> str:
    """Create a 0-extra-byte APFS Copy-on-Write clone on macOS (fallback to hardlink/copy2)."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return "existing"
    res = subprocess.run(["cp", "-c", str(src), str(dst)], capture_output=True, text=True)
    method = "apfs_cow_clone"
    if res.returncode != 0:
        try:
            os.link(src, dst)
            method = "hardlink"
        except OSError:
            shutil.copy2(src, dst)
            method = "copy2"
    # Lock archive file read-only so no agent can accidentally mutate or overwrite it
    os.chmod(dst, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
    return method


def archive_local_media() -> tuple[int, int]:
    """Scan studio deliverables, create read-only APFS CoW clones, and append to ledger."""
    ledger = load_ledger()
    known_keys = {(e["sha256"], e["source_relpath"]) for e in ledger["entries"]}
    sha_to_archive = {e["sha256"]: e["archive_relpath"] for e in ledger["entries"]}

    media_files = discover_media_files()
    new_entries = 0
    new_blobs = 0

    for full, rel, category in media_files:
        digest = sha256_file(full)
        rel_str = rel.as_posix()
        st = full.stat()
        mtime_dt = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).astimezone()
        day_folder = mtime_dt.strftime("%Y-%m-%d")

        if digest in sha_to_archive:
            arch_rel = Path(sha_to_archive[digest])
            arch_full = STUDIO_ROOT / arch_rel
            if not arch_full.exists():
                apfs_cow_clone(full, arch_full)
                new_blobs += 1
        else:
            safe_stem = f"{rel.parent.name}__{rel.stem}".replace(" ", "_")
            arch_name = f"{safe_stem}__{digest[:10]}{rel.suffix.lower()}"
            arch_full = ARCHIVE_DIR / day_folder / arch_name
            method = apfs_cow_clone(full, arch_full)
            arch_rel = arch_full.relative_to(STUDIO_ROOT)
            sha_to_archive[digest] = arch_rel.as_posix()
            if method != "existing":
                new_blobs += 1

        if (digest, rel_str) not in known_keys:
            ledger["entries"].append(
                {
                    "id": f"{category}:{digest[:12]}:{len(ledger['entries']) + 1:04d}",
                    "category": category,
                    "source_relpath": rel_str,
                    "archive_relpath": sha_to_archive[digest],
                    "sha256": digest,
                    "size_bytes": st.st_size,
                    "source_mtime": mtime_dt.isoformat(timespec="seconds"),
                    "archived_at": now_iso(),
                    "drive_file_id": None,
                    "drive_uploaded_at": None,
                }
            )
            known_keys.add((digest, rel_str))
            new_entries += 1

    save_ledger(ledger)
    return new_entries, new_blobs


def run_git(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=STUDIO_ROOT,
        capture_output=True,
        text=True,
        check=check,
    )


def git_snapshot(message: str | None = None, push: bool = False) -> dict:
    if not (STUDIO_ROOT / ".git").exists():
        raise RuntimeError(f"Git repository not initialized in {STUDIO_ROOT}")

    run_git(["add", "-A"])

    # Safety Gate: verify no secret file or >10 MiB file was staged
    staged = run_git(["diff", "--cached", "--name-only"]).stdout.splitlines()
    blocked: list[str] = []
    for rel_s in staged:
        p = STUDIO_ROOT / rel_s
        low = p.name.lower()
        if (low == ".env" or (low.endswith(".env") and not low.endswith(".example")) or low.endswith((".key", ".pem"))):
            blocked.append(f"SECRET:{rel_s}")
        elif p.exists() and p.is_file() and p.stat().st_size > MAX_GIT_FILE_BYTES:
            blocked.append(f"OVERSIZE({p.stat().st_size // (1024 * 1024)}MiB):{rel_s}")

    if blocked:
        for b in blocked:
            rel_path = b.split(":", 1)[1]
            run_git(["reset", "HEAD", "--", rel_path], check=False)
        raise RuntimeError(f"Safety gate blocked staging of sensitive/oversize files: {blocked}")

    staged_after = run_git(["diff", "--cached", "--name-only"]).stdout.splitlines()
    committed = False
    commit_hash = run_git(["rev-parse", "--short", "HEAD"]).stdout.strip()

    if staged_after:
        msg = message or f"vault(snapshot): {now_iso()} — protect studio scripts, docs & media ledger"
        run_git(["commit", "-m", msg])
        committed = True
        commit_hash = run_git(["rev-parse", "--short", "HEAD"]).stdout.strip()

    pushed = False
    push_note = "skipped"
    if push:
        res = run_git(["push", "origin", "main"], check=False)
        if res.returncode == 0:
            pushed = True
            push_note = "pushed to origin/main"
        else:
            push_note = f"push failed: {res.stderr.strip()}"

    return {
        "committed": committed,
        "staged_count": len(staged_after),
        "commit": commit_hash,
        "pushed": pushed,
        "push_note": push_note,
    }


def ensure_drive_folder() -> str | None:
    if DRIVE_FOLDER_CACHE.exists():
        fid = DRIVE_FOLDER_CACHE.read_text(encoding="utf-8").strip()
        if fid:
            return fid

    search = subprocess.run(
        ["gdrive", "readonly", "search", "--name-exact", DRIVE_VAULT_NAME, "--json"],
        capture_output=True,
        text=True,
    )
    if search.returncode != 0:
        sys.stderr.write(f"[Drive] Not connected or awaiting sign-in:\n{search.stderr.strip() or search.stdout.strip()}\n")
        return None

    try:
        items = json.loads(search.stdout)
        files = items if isinstance(items, list) else items.get("files", [])
        for item in files:
            if item.get("mimeType") == "application/vnd.google-apps.folder" and not item.get("trashed"):
                fid = item["id"]
                DRIVE_FOLDER_CACHE.write_text(fid + "\n", encoding="utf-8")
                return fid
    except Exception:
        pass

    mk = subprocess.run(
        ["gdrive", "mutate", "mkdir", DRIVE_VAULT_NAME],
        capture_output=True,
        text=True,
    )
    if mk.returncode != 0:
        sys.stderr.write(f"[Drive] Could not create folder {DRIVE_VAULT_NAME}: {mk.stderr.strip() or mk.stdout.strip()}\n")
        return None

    # Re-query to grab exact ID cleanly
    search2 = subprocess.run(
        ["gdrive", "readonly", "search", "--name-exact", DRIVE_VAULT_NAME, "--json"],
        capture_output=True,
        text=True,
    )
    if search2.returncode == 0:
        items = json.loads(search2.stdout)
        files = items if isinstance(items, list) else items.get("files", [])
        for item in files:
            if item.get("mimeType") == "application/vnd.google-apps.folder":
                fid = item["id"]
                DRIVE_FOLDER_CACHE.write_text(fid + "\n", encoding="utf-8")
                return fid
    return None


def sync_drive(limit: int = 0) -> dict:
    ledger = load_ledger()
    folder_id = ensure_drive_folder()
    if not folder_id:
        return {"connected": False, "uploaded": 0, "remaining": sum(1 for e in ledger["entries"] if not e.get("drive_file_id"))}

    # Deduplicate uploads by sha256 so duplicate copies in Kirim-Ke-HP don't upload twice
    sha_to_drive: dict[str, str] = {
        e["sha256"]: e["drive_file_id"] for e in ledger["entries"] if e.get("drive_file_id")
    }
    uploaded = 0

    for entry in ledger["entries"]:
        if entry.get("drive_file_id"):
            continue
        sha = entry["sha256"]
        if sha in sha_to_drive:
            entry["drive_file_id"] = sha_to_drive[sha]
            entry["drive_uploaded_at"] = now_iso()
            continue

        if limit and uploaded >= limit:
            break

        arch_path = STUDIO_ROOT / entry["archive_relpath"]
        if not arch_path.exists():
            continue

        up = subprocess.run(
            ["gdrive", "mutate", "upload", str(arch_path), "--parent", folder_id],
            capture_output=True,
            text=True,
        )
        if up.returncode != 0:
            sys.stderr.write(f"[Drive] Upload halted on {arch_path.name}: {up.stderr.strip() or up.stdout.strip()}\n")
            break

        out_text = (up.stdout + "\n" + up.stderr).strip()
        drive_id = "uploaded"
        for tok in out_text.replace("(", " ").replace(")", " ").split():
            if len(tok) >= 25 and all(c.isalnum() or c in "-_" for c in tok):
                drive_id = tok
                break

        sha_to_drive[sha] = drive_id
        entry["drive_file_id"] = drive_id
        entry["drive_uploaded_at"] = now_iso()
        uploaded += 1
        save_ledger(ledger)

    save_ledger(ledger)
    remaining = len({e["sha256"] for e in ledger["entries"] if not e.get("drive_file_id")})
    return {"connected": True, "folder_id": folder_id, "uploaded": uploaded, "remaining_unique_blobs": remaining}


def verify_vault() -> dict:
    ledger = load_ledger()
    ok = 0
    missing: list[str] = []
    corrupted: list[str] = []
    checked_sha: dict[str, bool] = {}

    for entry in ledger["entries"]:
        arch = STUDIO_ROOT / entry["archive_relpath"]
        sha = entry["sha256"]
        if not arch.exists():
            missing.append(entry["archive_relpath"])
            continue
        if sha not in checked_sha:
            checked_sha[sha] = sha256_file(arch) == sha
        if checked_sha[sha]:
            ok += 1
        else:
            corrupted.append(entry["archive_relpath"])

    unique_blobs = len({e["sha256"] for e in ledger["entries"]})
    total_bytes = sum(
        (STUDIO_ROOT / rel).stat().st_size
        for rel in {e["archive_relpath"] for e in ledger["entries"]}
        if (STUDIO_ROOT / rel).exists()
    )
    drive_synced = len({e["sha256"] for e in ledger["entries"] if e.get("drive_file_id")})

    return {
        "ledger_entries": len(ledger["entries"]),
        "unique_versions": unique_blobs,
        "verified_ok": ok,
        "missing": missing,
        "corrupted": corrupted,
        "protected_logical_gib": round(total_bytes / (1024**3), 2),
        "drive_synced_unique": drive_synced,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Cerita-AI Studio 3-Layer Data Protection Vault")
    parser.add_argument(
        "command",
        nargs="?",
        default="snapshot",
        choices=["snapshot", "status", "verify", "sync-drive"],
        help="Action to run (default: snapshot)",
    )
    parser.add_argument("-m", "--message", help="Custom Git commit message")
    parser.add_argument("--push", action="store_true", help="Push Git commit to origin/main")
    parser.add_argument("--drive", action="store_true", help="Also sync unique archived media to Google Drive")
    parser.add_argument("--drive-limit", type=int, default=0, help="Max files to upload in one sync-drive run")
    args = parser.parse_args()

    if args.command in {"status", "verify"}:
        rep = verify_vault()
        git_head = (
            run_git(["log", "-n", "1", "--oneline"], check=False).stdout.strip()
            if (STUDIO_ROOT / ".git").exists()
            else "NO_GIT"
        )
        git_dirty = (
            len(run_git(["status", "--porcelain"], check=False).stdout.splitlines())
            if (STUDIO_ROOT / ".git").exists()
            else -1
        )
        print(json.dumps({"git_head": git_head, "git_uncommitted_files": git_dirty, "vault": rep}, indent=2))
        return 0 if not rep["missing"] and not rep["corrupted"] else 2

    if args.command == "sync-drive":
        new_entries, new_blobs = archive_local_media()
        d_rep = sync_drive(limit=args.drive_limit)
        print(json.dumps({"new_entries": new_entries, "new_blobs": new_blobs, "drive": d_rep}, indent=2))
        return 0

    # Default: snapshot
    new_entries, new_blobs = archive_local_media()
    g_rep = git_snapshot(message=args.message, push=args.push)
    out = {
        "timestamp": now_iso(),
        "new_ledger_entries": new_entries,
        "new_immutable_apfs_clones": new_blobs,
        "git": g_rep,
    }
    if args.drive:
        out["drive"] = sync_drive(limit=args.drive_limit)
        if out["drive"].get("uploaded"):
            out["git_post_drive"] = git_snapshot(
                message="vault(drive): record Google Drive file IDs in media_ledger.json",
                push=args.push,
            )
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
