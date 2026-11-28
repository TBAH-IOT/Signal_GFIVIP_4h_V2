"""Reproduce the V2 portfolio from the bundled real Binance snapshot."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from .continuous import calculate_book
from .model import COINS, PROFILE_ID, ROOT, clean


def reproduce_current(out=None):
    directory = ROOT / "data" / "continuous"
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("profile_id") != PROFILE_ID:
        raise ValueError("Market snapshot does not belong to V2")
    frames = {}
    for item in manifest["datasets"]:
        path = directory / item["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != item["export_sha256"]:
            raise ValueError(f"Market snapshot checksum mismatch: {path.name}")
        frames[item["coin"]] = pd.read_csv(path, float_precision="round_trip")
    if set(frames) != set(COINS):
        raise ValueError("V2 requires all 20 coins")
    book = calculate_book(frames)
    result = dict(summary=book.metrics["TOTAL"], start_ms=book.start_ms,
                  asof_ms=book.asof_ms, profile_id=book.profile_id,
                  checks=dict(source_checksums=True, closed_candles_only=True,
                              no_borrowing=bool(book.marks.cash.min() >= -1e-8),
                              no_trade_before_start=all(t["entry_ms"] >= book.start_ms for t in book.trades)))
    if out:
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "v2_replay_summary.json").write_text(
            json.dumps(clean(result), ensure_ascii=False, indent=2), encoding="utf-8")
        pd.DataFrame(book.trades).to_csv(out / "v2_replay_trades.csv", index=False)
        book.marks.to_csv(out / "v2_replay_equity.csv.gz", index=False, compression="gzip")
    return result
