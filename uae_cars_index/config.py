"""Env config: .env at repo root, then ALGOLIA_* process env (env wins).

The Algolia search key is public but rotatable: it lives in .env (gitignored),
never in committed code (ADR-0001).
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(env_path: Path | None = None) -> dict:
    path = Path(env_path) if env_path else ROOT / ".env"
    vals: dict[str, str] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"').strip("'")
    vals.update({k: v for k, v in os.environ.items() if k.startswith("ALGOLIA_")})
    return vals
