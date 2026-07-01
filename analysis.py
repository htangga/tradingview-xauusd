"""Logika analisis XAUUSD berbasis data TradingView.

Semua fungsi murni menerima dict indikator dari tradingview_ta sehingga
mudah diuji tanpa koneksi jaringan.
"""

from __future__ import annotations

import os
from typing import Any

from tradingview_ta import TA_Handler, Interval

SYMBOL = os.environ.get("TV_SYMBOL", "XAUUSD")
EXCHANGE = os.environ.get("TV_EXCHANGE", "OANDA")
SCREENER = os.environ.get("TV_SCREENER", "cfd")

INTERVAL_MAP = {
    "1m": Interval.INTERVAL_1_MINUTE,
    "5m": Interval.INTERVAL_5_MINUTES,
    "15m": Interval.INTERVAL_15_MINUTES,
    "30m": Interval.INTERVAL_30_MINUTES,
    "1h": Interval.INTERVAL_1_HOUR,
    "2h": Interval.INTERVAL_2_HOURS,
    "4h": Interval.INTERVAL_4_HOURS,
    "1d": Interval.INTERVAL_1_DAY,
    "1w": Interval.INTERVAL_1_WEEK,
    "1M": Interval.INTERVAL_1_MONTH,
}

PIVOT_METHODS = {
    "classic": "Pivot.M.Classic",
    "fibonacci": "Pivot.M.Fibonacci",
    "camarilla": "Pivot.M.Camarilla",
    "woodie": "Pivot.M.Woodie",
    "demark": "Pivot.M.Demark",
}


def fetch_analysis(interval: str):
    """Ambil analisis TradingView untuk satu timeframe."""
    if interval not in INTERVAL_MAP:
        raise ValueError(
            f"Interval '{interval}' tidak dikenal. Pilihan: {', '.join(INTERVAL_MAP)}"
        )
    handler = TA_Handler(
        symbol=SYMBOL,
        exchange=EXCHANGE,
        screener=SCREENER,
        interval=INTERVAL_MAP[interval],
    )
    return handler.get_analysis()


def price_snapshot(indicators: dict[str, Any], summary: dict[str, Any]) -> dict[str, Any]:
    """Ringkasan harga & indikator utama."""
    return {
        "symbol": f"{EXCHANGE}:{SYMBOL}",
        "close": indicators.get("close"),
        "open": indicators.get("open"),
        "high": indicators.get("high"),
        "low": indicators.get("low"),
        "change_percent": round(indicators.get("change", 0.0), 3),
        "rsi": indicators.get("RSI"),
        "macd": {
            "macd": indicators.get("MACD.macd"),
            "signal": indicators.get("MACD.signal"),
        },
        "ema": {
            "ema20": indicators.get("EMA20"),
            "ema50": indicators.get("EMA50"),
            "ema200": indicators.get("EMA200"),
        },
        "adx": indicators.get("ADX"),
        "atr": indicators.get("ATR"),
        "bollinger": {
            "upper": indicators.get("BB.upper"),
            "lower": indicators.get("BB.lower"),
        },
        "rekomendasi_tradingview": summary,
    }


def support_resistance(
    indicators: dict[str, Any], method: str = "classic"
) -> dict[str, Any]:
    """Level support/resistance dari pivot point TradingView."""
    if method not in PIVOT_METHODS:
        raise ValueError(
            f"Metode '{method}' tidak dikenal. Pilihan: {', '.join(PIVOT_METHODS)}"
        )
    prefix = PIVOT_METHODS[method]
    close = indicators.get("close")

    levels = {"pivot": indicators.get(f"{prefix}.Middle")}
    for i in (1, 2, 3):
        levels[f"s{i}"] = indicators.get(f"{prefix}.S{i}")
        levels[f"r{i}"] = indicators.get(f"{prefix}.R{i}")

    supports = sorted(
        (v for k, v in levels.items() if v is not None and close is not None and v < close),
        reverse=True,
    )
    resistances = sorted(
        v for k, v in levels.items() if v is not None and close is not None and v > close
    )

    return {
        "method": method,
        "close": close,
        "levels": {k: round(v, 2) if v is not None else None for k, v in levels.items()},
        "support_terdekat": round(supports[0], 2) if supports else None,
        "resistance_terdekat": round(resistances[0], 2) if resistances else None,
        "semua_support_di_bawah_harga": [round(v, 2) for v in supports],
        "semua_resistance_di_atas_harga": [round(v, 2) for v in resistances],
    }


def _score_from_summary(summary: dict[str, Any]) -> int:
    mapping = {
        "STRONG_BUY": 2,
        "BUY": 1,
        "NEUTRAL": 0,
        "SELL": -1,
        "STRONG_SELL": -2,
    }
    return mapping.get(summary.get("RECOMMENDATION", "NEUTRAL"), 0)


def direction_prediction(per_interval: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Gabungkan rekomendasi beberapa timeframe menjadi satu prediksi arah.

    per_interval: {"1h": {"summary": {...}, "indicators": {...}}, ...}
    """
    detail = {}
    total = 0
    for tf, data in per_interval.items():
        summary = data["summary"]
        score = _score_from_summary(summary)
        total += score
        detail[tf] = {
            "rekomendasi": summary.get("RECOMMENDATION"),
            "sinyal_buy": summary.get("BUY"),
            "sinyal_sell": summary.get("SELL"),
            "sinyal_netral": summary.get("NEUTRAL"),
            "skor": score,
        }

    n = max(len(per_interval), 1)
    avg = total / n
    if avg >= 1.2:
        arah, keyakinan = "NAIK (bullish kuat)", "tinggi"
    elif avg >= 0.4:
        arah, keyakinan = "NAIK (bullish)", "sedang"
    elif avg <= -1.2:
        arah, keyakinan = "TURUN (bearish kuat)", "tinggi"
    elif avg <= -0.4:
        arah, keyakinan = "TURUN (bearish)", "sedang"
    else:
        arah, keyakinan = "SIDEWAYS / netral", "rendah"

    return {
        "prediksi_arah": arah,
        "keyakinan": keyakinan,
        "skor_rata_rata": round(avg, 2),
        "detail_per_timeframe": detail,
        "catatan": (
            "Prediksi berbasis konfluensi indikator TradingView (moving average + "
            "oscillator). Bukan jaminan — selalu gunakan manajemen risiko."
        ),
    }


def entry_suggestion(
    indicators: dict[str, Any],
    summary: dict[str, Any],
    direction: dict[str, Any],
    risk_reward_min: float = 1.5,
) -> dict[str, Any]:
    """Saran entry berdasarkan arah, S/R pivot, dan buffer ATR."""
    close = indicators.get("close")
    atr = indicators.get("ATR") or 0.0
    sr = support_resistance(indicators, "classic")
    sup = sr["support_terdekat"]
    res = sr["resistance_terdekat"]
    arah = direction["prediksi_arah"]

    base = {
        "harga_sekarang": close,
        "atr": round(atr, 2) if atr else None,
        "arah": arah,
        "support_terdekat": sup,
        "resistance_terdekat": res,
        "disclaimer": (
            "Ini alat bantu analisis, bukan nasihat keuangan. Risiko trading "
            "sepenuhnya tanggung jawab Anda."
        ),
    }

    if close is None:
        return {**base, "saran": "TUNGGU", "alasan": "Data harga tidak tersedia."}

    buffer = atr * 0.5 if atr else close * 0.001

    if arah.startswith("NAIK"):
        entry = close
        stop_loss = (sup - buffer) if sup else close - 2 * buffer
        tp_kandidat = sr["semua_resistance_di_atas_harga"]
        take_profits = tp_kandidat[:2] if tp_kandidat else [close + 2 * (close - stop_loss)]
        risk = entry - stop_loss
        reward = take_profits[-1] - entry
        rr = round(reward / risk, 2) if risk > 0 else None
        saran = "BUY" if rr is not None and rr >= risk_reward_min else "TUNGGU"
        alasan = (
            f"Konfluensi bullish; SL di bawah support {sup} dengan buffer 0.5×ATR."
            if saran == "BUY"
            else f"Risk/reward {rr} di bawah minimum {risk_reward_min} — tunggu pullback ke dekat support {sup}."
        )
        return {
            **base,
            "saran": saran,
            "entry": round(entry, 2),
            "stop_loss": round(stop_loss, 2),
            "take_profit": [round(tp, 2) for tp in take_profits],
            "risk_reward": rr,
            "alasan": alasan,
        }

    if arah.startswith("TURUN"):
        entry = close
        stop_loss = (res + buffer) if res else close + 2 * buffer
        tp_kandidat = sr["semua_support_di_bawah_harga"]
        take_profits = tp_kandidat[:2] if tp_kandidat else [close - 2 * (stop_loss - close)]
        risk = stop_loss - entry
        reward = entry - take_profits[-1]
        rr = round(reward / risk, 2) if risk > 0 else None
        saran = "SELL" if rr is not None and rr >= risk_reward_min else "TUNGGU"
        alasan = (
            f"Konfluensi bearish; SL di atas resistance {res} dengan buffer 0.5×ATR."
            if saran == "SELL"
            else f"Risk/reward {rr} di bawah minimum {risk_reward_min} — tunggu pullback ke dekat resistance {res}."
        )
        return {
            **base,
            "saran": saran,
            "entry": round(entry, 2),
            "stop_loss": round(stop_loss, 2),
            "take_profit": [round(tp, 2) for tp in take_profits],
            "risk_reward": rr,
            "alasan": alasan,
        }

    return {
        **base,
        "saran": "TUNGGU",
        "alasan": (
            f"Pasar sideways. Tunggu breakout: BUY jika tembus {res}, "
            f"SELL jika tembus {sup}."
        ),
        "level_breakout_atas": res,
        "level_breakout_bawah": sup,
    }
