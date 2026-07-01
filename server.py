"""MCP server TradingView untuk analisis XAUUSD.

Tools:
- get_price            : harga & indikator terkini
- get_support_resistance: level S/R dari pivot point TradingView
- predict_direction    : prediksi arah harga multi-timeframe
- suggest_entry        : saran entry lengkap (entry, SL, TP, risk/reward)
"""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

import analysis

mcp = FastMCP("tradingview-xauusd")


def _fetch(interval: str):
    a = analysis.fetch_analysis(interval)
    return a.indicators, a.summary


@mcp.tool()
def get_price(interval: str = "1h") -> dict:
    """Ambil harga XAUUSD terkini beserta indikator utama (RSI, MACD, EMA,
    ADX, ATR, Bollinger Bands) dan rekomendasi TradingView.

    interval: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1w, 1M
    """
    indicators, summary = _fetch(interval)
    result = analysis.price_snapshot(indicators, summary)
    result["interval"] = interval
    return result


@mcp.tool()
def get_support_resistance(interval: str = "1h", method: str = "classic") -> dict:
    """Hitung level support & resistance XAUUSD dari pivot point TradingView.

    interval: 1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1w, 1M
    method: classic, fibonacci, camarilla, woodie, demark
    """
    indicators, _ = _fetch(interval)
    result = analysis.support_resistance(indicators, method)
    result["interval"] = interval
    return result


@mcp.tool()
def predict_direction(intervals: list[str] | None = None) -> dict:
    """Prediksi arah harga XAUUSD dengan konfluensi beberapa timeframe.

    intervals: daftar timeframe, default ["15m", "1h", "4h", "1d"]
    """
    intervals = intervals or ["15m", "1h", "4h", "1d"]
    per_interval = {}
    for tf in intervals:
        indicators, summary = _fetch(tf)
        per_interval[tf] = {"indicators": indicators, "summary": summary}
    return analysis.direction_prediction(per_interval)


@mcp.tool()
def suggest_entry(interval: str = "1h", risk_reward_min: float = 1.5) -> dict:
    """Saran entry XAUUSD: arah (BUY/SELL/TUNGGU), harga entry, stop loss,
    take profit, dan rasio risk/reward.

    interval: timeframe utama untuk level entry (default 1h)
    risk_reward_min: rasio risk/reward minimum agar entry disarankan (default 1.5)
    """
    confluence_tfs = ["15m", "1h", "4h", "1d"]
    if interval not in confluence_tfs:
        confluence_tfs.append(interval)
    per_interval = {}
    for tf in confluence_tfs:
        indicators, summary = _fetch(tf)
        per_interval[tf] = {"indicators": indicators, "summary": summary}

    direction = analysis.direction_prediction(per_interval)
    indicators = per_interval[interval]["indicators"]
    summary = per_interval[interval]["summary"]
    result = analysis.entry_suggestion(indicators, summary, direction, risk_reward_min)
    result["interval"] = interval
    result["prediksi_multi_timeframe"] = direction["detail_per_timeframe"]
    return result


if __name__ == "__main__":
    mcp.run()
