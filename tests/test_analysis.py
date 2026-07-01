"""Tes logika analisis dengan data mock (tanpa koneksi ke TradingView)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import analysis

# Snapshot indikator XAUUSD realistis (harga ~3300)
MOCK_INDICATORS = {
    "close": 3300.0,
    "open": 3290.0,
    "high": 3310.0,
    "low": 3285.0,
    "change": 0.35,
    "RSI": 58.2,
    "MACD.macd": 4.1,
    "MACD.signal": 3.2,
    "EMA20": 3292.0,
    "EMA50": 3280.0,
    "EMA200": 3210.0,
    "ADX": 27.5,
    "ATR": 12.0,
    "BB.upper": 3315.0,
    "BB.lower": 3270.0,
    "Pivot.M.Classic.Middle": 3295.0,
    "Pivot.M.Classic.S1": 3280.0,
    "Pivot.M.Classic.S2": 3265.0,
    "Pivot.M.Classic.S3": 3250.0,
    "Pivot.M.Classic.R1": 3312.0,
    "Pivot.M.Classic.R2": 3328.0,
    "Pivot.M.Classic.R3": 3345.0,
    "Pivot.M.Fibonacci.Middle": 3295.0,
    "Pivot.M.Fibonacci.S1": 3283.0,
    "Pivot.M.Fibonacci.R1": 3308.0,
}

BUY_SUMMARY = {"RECOMMENDATION": "BUY", "BUY": 14, "SELL": 5, "NEUTRAL": 7}
SELL_SUMMARY = {"RECOMMENDATION": "STRONG_SELL", "BUY": 3, "SELL": 18, "NEUTRAL": 5}
NEUTRAL_SUMMARY = {"RECOMMENDATION": "NEUTRAL", "BUY": 9, "SELL": 9, "NEUTRAL": 8}


def test_price_snapshot():
    snap = analysis.price_snapshot(MOCK_INDICATORS, BUY_SUMMARY)
    assert snap["close"] == 3300.0
    assert snap["rsi"] == 58.2
    assert snap["ema"]["ema200"] == 3210.0
    assert snap["rekomendasi_tradingview"]["RECOMMENDATION"] == "BUY"


def test_support_resistance_classic():
    sr = analysis.support_resistance(MOCK_INDICATORS, "classic")
    assert sr["support_terdekat"] == 3295.0  # pivot di bawah harga
    assert sr["resistance_terdekat"] == 3312.0
    assert sr["semua_support_di_bawah_harga"] == [3295.0, 3280.0, 3265.0, 3250.0]
    assert sr["semua_resistance_di_atas_harga"] == [3312.0, 3328.0, 3345.0]


def test_support_resistance_invalid_method():
    try:
        analysis.support_resistance(MOCK_INDICATORS, "ngawur")
        assert False, "harus ValueError"
    except ValueError:
        pass


def test_direction_bullish():
    per = {
        "1h": {"summary": BUY_SUMMARY, "indicators": MOCK_INDICATORS},
        "4h": {"summary": BUY_SUMMARY, "indicators": MOCK_INDICATORS},
        "1d": {"summary": {"RECOMMENDATION": "STRONG_BUY"}, "indicators": MOCK_INDICATORS},
    }
    d = analysis.direction_prediction(per)
    assert d["prediksi_arah"].startswith("NAIK")
    assert d["skor_rata_rata"] > 0


def test_direction_sideways():
    per = {
        "1h": {"summary": NEUTRAL_SUMMARY, "indicators": MOCK_INDICATORS},
        "4h": {"summary": BUY_SUMMARY, "indicators": MOCK_INDICATORS},
        "1d": {"summary": {"RECOMMENDATION": "SELL"}, "indicators": MOCK_INDICATORS},
    }
    d = analysis.direction_prediction(per)
    assert "SIDEWAYS" in d["prediksi_arah"]


def test_entry_buy():
    direction = {"prediksi_arah": "NAIK (bullish)"}
    e = analysis.entry_suggestion(MOCK_INDICATORS, BUY_SUMMARY, direction, 1.5)
    assert e["saran"] in ("BUY", "TUNGGU")
    assert e["stop_loss"] < e["entry"]
    assert all(tp > e["entry"] for tp in e["take_profit"])
    # SL = support terdekat (3295) - 0.5*ATR (6) = 3289
    assert e["stop_loss"] == 3289.0
    # risk 11, reward ke TP2 3328 => RR 2.55 >= 1.5 => BUY
    assert e["saran"] == "BUY"
    assert e["risk_reward"] >= 1.5


def test_entry_sell():
    direction = {"prediksi_arah": "TURUN (bearish kuat)"}
    e = analysis.entry_suggestion(MOCK_INDICATORS, SELL_SUMMARY, direction, 1.5)
    assert e["stop_loss"] > e["entry"]
    assert all(tp < e["entry"] for tp in e["take_profit"])
    # SL = resistance terdekat (3312) + 6 = 3318; risk 18, reward ke 3280 = 20 → RR 1.11 < 1.5
    assert e["saran"] == "TUNGGU"


def test_entry_sideways():
    direction = {"prediksi_arah": "SIDEWAYS / netral"}
    e = analysis.entry_suggestion(MOCK_INDICATORS, NEUTRAL_SUMMARY, direction, 1.5)
    assert e["saran"] == "TUNGGU"
    assert e["level_breakout_atas"] == 3312.0
    assert e["level_breakout_bawah"] == 3295.0


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as exc:
                fails += 1
                print(f"FAIL {name}: {exc}")
    sys.exit(1 if fails else 0)
