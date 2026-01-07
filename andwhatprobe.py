#!/usr/bin/env python3
import argparse, importlib, json, os, sys, time, subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

def load_app(app_spec: str):
    mod_name, attr = app_spec.split(":", 1)
    mod = importlib.import_module(mod_name)
    return getattr(mod, attr)

def _truncate(s: str, max_chars: int) -> Dict[str, Any]:
    s = s or ""
    if len(s) <= max_chars:
        return {"text": s, "truncated": False, "original_len": len(s)}
    return {
        "text": s[:max_chars] + f"\n[TRUNCATED original_len={len(s)} max_chars={max_chars}]\n",
        "truncated": True,
        "original_len": len(s),
    }

def run_cmd(argv: List[str], timeout_s: float, max_out: int, max_err: int) -> Dict[str, Any]:
    try:
        p = subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           text=True, timeout=timeout_s, check=False)
        return {
            "argv": argv,
            "rc": p.returncode,
            "timeout": False,
            "stdout": _truncate(p.stdout, max_out)["text"],
            "stderr": _truncate(p.stderr, max_err)["text"],
        }
    except Exception as e:
        return {"argv": argv, "error": repr(e)}

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--app", default="")
    ap.add_argument("--out", default="andwhat_probe.jsonl")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))

    app = None
    app_err: Optional[str] = None
    if args.app:
        try:
            app = load_app(args.app)
        except Exception as e:
            app_err = repr(e)

    modules = []
    for name, m in sorted(sys.modules.items()):
        f = getattr(m, "__file__", None)
        if f:
            modules.append({"module": name, "file": f})

    meta = {
        "kind": "probe_meta",
        "ts": time.time(),
        "root": str(root),
        "app_spec": args.app or None,
        "app_import_error": app_err,
    }

    outp = Path(args.out)
    with outp.open("w", encoding="utf-8") as f:
        f.write(json.dumps(meta) + "\n")
        f.write(json.dumps({"kind": "probe_modules", "items": modules}) + "\n")

    print(f"[ok] wrote {outp} (modules={len(modules)})")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
