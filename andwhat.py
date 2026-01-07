#!/usr/bin/env python3
"""
andwhat.py — closure scan + optional pack (copy-only)

Modes:
- scan-only (default): generate reports (missing closure, manifests) but do NOT copy
- pack mode (--pool): copy discovered files into a dedicated pool (flat-encoded or tree)

Inputs:
- --root: project boundary (e.g. /opt/hbai)
- --probe: JSONL from andwhatprobe.py (optional)
- --units-root: systemd units directory (optional)
- --unit-glob: filename filter (optional)
- --include: extra files/dirs to include (repeatable)

Outputs (written under --reports, default: ./results):
- _andwhat_run_meta.json
- _missing_exec_closure.log
- _andwhat_included_paths.txt
- _andwhat_sources.jsonl

Design invariants:
- never mutates target root
- never creates missing files
- comment-strips systemd units and parses directives only
- deterministic ordering
"""

import argparse
import fnmatch
import json
import os
import shutil
import time
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

UNIT_KEYS = {
    "ExecStart", "ExecStartPre", "ExecStartPost",
    "EnvironmentFile", "WorkingDirectory",
    "ReadWritePaths", "ReadOnlyPaths",
    "BindPaths", "BindReadOnlyPaths",
}

def encode_abs_path_flat(p: Path) -> str:
    return "__" + str(p).lstrip("/").replace("/", "__")

def iter_unit_directive_paths(unit_text: str) -> Iterable[str]:
    for raw in unit_text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if key not in UNIT_KEYS:
            continue
        for tok in val.strip().split():
            tok = tok.strip().strip(";").strip("'").strip('"')
            if tok.startswith("/"):
                yield tok

def load_probe_files(probe_path: Path) -> List[Path]:
    files: List[Path] = []
    if not probe_path.exists():
        return files
    for line in probe_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if obj.get("kind") == "probe_modules":
            for it in obj.get("items", []):
                f = it.get("file")
                if f:
                    files.append(Path(f))
    return files

def list_unit_files(units_root: Path, unit_glob: str) -> List[Path]:
    if not units_root.exists():
        return []
    out: Set[Path] = set()
    for p in units_root.rglob("*"):
        if not p.is_file():
            continue
        if p.suffix not in {".service", ".timer", ".path", ".conf"}:
            continue
        if unit_glob and not fnmatch.fnmatch(p.name, unit_glob):
            # best-effort include drop-ins if parent path contains the glob token
            if p.suffix == ".conf" and unit_glob in str(p.parent):
                out.add(p)
            continue
        out.add(p)
    return sorted(out, key=lambda x: str(x))

def safe_copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)

def expand_include_path(p: Path) -> List[Path]:
    if p.is_file():
        return [p]
    if p.is_dir():
        return [f for f in sorted(p.rglob("*"), key=lambda x: str(x)) if f.is_file()]
    return []

def main() -> int:
    ap = argparse.ArgumentParser(description="andwhat (closure scan + optional pack)")
    ap.add_argument("--root", required=True, help="Project root boundary, e.g. /opt/hbai")
    ap.add_argument("--probe", default="", help="Probe JSONL from andwhatprobe.py (optional)")
    ap.add_argument("--units-root", default="", help="systemd units root, e.g. /etc/systemd/system (optional)")
    ap.add_argument("--unit-glob", default="", help="filter unit filenames, e.g. 'hbai*' (optional)")
    ap.add_argument("--include", action="append", default=[], help="Extra paths to include (repeatable)")
    ap.add_argument("--reports", default="", help="Reports directory (default: ./results next to script)")
    ap.add_argument("--pool", default="", help="If set, copy files into this dedicated pool directory")
    ap.add_argument("--flat", action="store_true", help="Flat pool: encode abs paths into filenames (default)")
    ap.add_argument("--tree", action="store_true", help="Tree pool: mirror abs paths under pool/")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    script_dir = Path(__file__).resolve().parent
    reports_dir = Path(args.reports).resolve() if args.reports else (script_dir / "results")
    pool_dir = Path(args.pool).resolve() if args.pool else None

    if not args.flat and not args.tree:
        args.flat = True

    # Collect with source tags
    sources: Dict[Path, Set[str]] = {}
    missing_exec: Set[str] = set()

    # Probe files
    if args.probe:
        for f in load_probe_files(Path(args.probe)):
            fp = f.resolve()
            sources.setdefault(fp, set()).add("probe")

    # Unit-derived paths (root-bounded)
    if args.units_root:
        units_root = Path(args.units_root).resolve()
        for uf in list_unit_files(units_root, args.unit_glob):
            try:
                txt = uf.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            for p in iter_unit_directive_paths(txt):
                pp = Path(p)
                if str(pp).startswith(str(root)):
                    sources.setdefault(pp.resolve(), set()).add("unit")
                    if not pp.exists():
                        missing_exec.add(str(pp))

    # Includes (may be outside root)
    for inc in args.include:
        ip = Path(inc).resolve()
        if ip.exists():
            for f in expand_include_path(ip):
                sources.setdefault(f.resolve(), set()).add("include")
        else:
            # missing include is evidence but not fatal
            sources.setdefault(ip, set()).add("include_missing")

    # Build final include list (existing files only)
    include_files = sorted([p for p in sources.keys() if p.is_file() and p.exists()], key=lambda x: str(x))

    # Reports
    reports_dir.mkdir(parents=True, exist_ok=True)

    (reports_dir / "_missing_exec_closure.log").write_text(
        "\n".join(sorted(missing_exec)) + ("\n" if missing_exec else ""),
        encoding="utf-8",
    )

    (reports_dir / "_andwhat_included_paths.txt").write_text(
        "\n".join(str(p) for p in include_files) + ("\n" if include_files else ""),
        encoding="utf-8",
    )

    with (reports_dir / "_andwhat_sources.jsonl").open("w", encoding="utf-8") as f:
        for p in include_files:
            f.write(json.dumps({"path": str(p), "sources": sorted(sources.get(p, set()))}, sort_keys=True) + "\n")

    (reports_dir / "_andwhat_run_meta.json").write_text(
        json.dumps({
            "ts": time.time(),
            "host": os.uname().nodename,
            "root": str(root),
            "probe": args.probe or None,
            "units_root": args.units_root or None,
            "unit_glob": args.unit_glob or None,
            "include": args.include,
            "reports": str(reports_dir),
            "pool": str(pool_dir) if pool_dir else None,
            "mode": "flat" if args.flat else "tree",
            "counts": {
                "included_files": len(include_files),
                "missing_exec_closure": len(missing_exec),
            },
        }, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    # Optional pack (copy-only)
    copied = 0
    if pool_dir is not None:
        pool_dir.mkdir(parents=True, exist_ok=True)
        for src in include_files:
            if args.flat:
                dst = pool_dir / encode_abs_path_flat(src)
            else:
                dst = pool_dir / str(src).lstrip("/")
            safe_copy_file(src, dst)
            copied += 1

    print(f"[ok] included_files={len(include_files)} missing_exec_closure={len(missing_exec)} copied_files={copied}")
    print(f"[ok] reports: {reports_dir}")
    if pool_dir is not None:
        print(f"[ok] pool: {pool_dir}")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
