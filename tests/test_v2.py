import json
import hashlib

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from mom_basis.api import create_app
from mom_basis.continuous import calculate_book
from mom_basis.model import (BACKTEST_START_MS, BASIS_THRESHOLD, COINS,
                             MODEL_ID, MOM_QUANTILE, PROFILE_ID, ROOT,
                             SIGNAL_NAME, features, signal_id)
from mom_basis.replay import reproduce_current


@pytest.fixture(scope="module")
def frames():
    manifest = json.loads((ROOT / "data" / "continuous" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["profile_id"] == PROFILE_ID
    result = {}
    for item in manifest["datasets"]:
        path = ROOT / "data" / "continuous" / item["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == item["export_sha256"]
        result[item["coin"]] = pd.read_csv(path, float_precision="round_trip")
    assert set(result) == set(COINS)
    return result


@pytest.fixture(scope="module")
def book(frames):
    return calculate_book(frames)


def test_factor_rule_and_separate_model_identity(frames):
    assert MOM_QUANTILE == .03
    assert BASIS_THRESHOLD == -.001
    assert SIGNAL_NAME.endswith("_V2")
    assert "v2" in MODEL_ID
    assert signal_id("BTC", BACKTEST_START_MS) != hashlib.sha256(
        f"mom16_basis_L_q01_w672_min168_h16_fixed500_v1:BTC:{BACKTEST_START_MS}".encode()
    ).hexdigest()[:24]
    d = frames["BTC"].iloc[:-1]
    f = features(d)
    mom = d.close.reset_index(drop=True).pct_change(16, fill_method=None)
    expected = mom.rolling(672, min_periods=168).quantile(.03)
    pd.testing.assert_series_equal(f.mom_q03, expected, check_names=False)
    assert (f.basis_threshold == -.001).all()
    assert not (f.active & (f.basis > -.001)).any()
    assert not (f.active & (f.mom16 > f.mom_q03)).any()


def test_verified_v2_snapshot_and_no_future_candle(book, frames):
    s = book.metrics["TOTAL"]
    assert book.profile_id == PROFILE_ID
    assert book.start_ms == BACKTEST_START_MS
    assert s["n_trades"] == 584
    assert s["gross_wins"] == 372
    assert s["net_wins"] == 359
    assert s["net_pnl"] == pytest.approx(1782.1331782944276, abs=1e-7)
    assert s["max_drawdown"] == pytest.approx(-.038859888220865835, abs=1e-10)
    assert book.marks.cash.min() >= 0
    assert all(t["entry_ms"] >= BACKTEST_START_MS for t in book.trades)
    assert all(t["model_id"] == MODEL_ID and t["signal_name"] == SIGNAL_NAME for t in book.trades)
    changed = dict(frames)
    changed["BTC"] = frames["BTC"].copy()
    changed["BTC"].loc[changed["BTC"].index[-1], ["high", "low", "close", "basis"]] = [1e9, .0001, 1e9, -100]
    second = calculate_book(changed)
    assert [(t["coin"], t["entry_ms"]) for t in second.trades] == [
        (t["coin"], t["entry_ms"]) for t in book.trades]
    assert second.metrics["TOTAL"]["net_pnl"] == pytest.approx(s["net_pnl"], abs=1e-8)


def test_portable_replay_and_api(tmp_path, book):
    reproduced = reproduce_current()
    assert reproduced["checks"]["source_checksums"]
    assert reproduced["summary"]["n_trades"] == book.metrics["TOTAL"]["n_trades"]
    with TestClient(create_app(tmp_path / "v2_state", live=False)) as client:
        model = client.get("/api/model").json()
        health = client.get("/api/health").json()
        stats = client.get("/api/stats").json()
        assert model["signal_name"] == SIGNAL_NAME
        assert model["version"] == "2.0.0"
        assert model["mom_quantile"] == .03
        assert model["basis_threshold"] == -.001
        assert health["profile_id"] == PROFILE_ID
        assert stats["n_trades"] == 584
        assert stats["net_pnl"] == pytest.approx(book.metrics["TOTAL"]["net_pnl"], abs=1e-7)
        assert all(t["signal_name"] == SIGNAL_NAME for t in client.get("/api/notifications").json()["items"])
