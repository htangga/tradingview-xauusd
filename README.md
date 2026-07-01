# MCP TradingView XAUUSD

MCP server untuk analisis **XAUUSD (Gold/USD)** dengan data real-time dari
TradingView. Setelah terpasang, Anda bisa memerintahkan Claude misalnya:

- *"Berapa harga emas sekarang dan bagaimana kondisi indikatornya?"*
- *"Buatkan level support dan resistance XAUUSD timeframe 4 jam"*
- *"Prediksi arah harga emas hari ini"*
- *"Kasih saran entry XAUUSD dengan risk/reward minimal 2"*

## Tools yang tersedia

| Tool | Fungsi |
|---|---|
| `get_price` | Harga terkini + indikator (RSI, MACD, EMA 20/50/200, ADX, ATR, Bollinger Bands) dan rekomendasi TradingView |
| `get_support_resistance` | Level support & resistance dari pivot point TradingView (classic, fibonacci, camarilla, woodie, demark) |
| `predict_direction` | Prediksi arah harga dengan konfluensi multi-timeframe (default 15m, 1h, 4h, 1d) |
| `suggest_entry` | Saran entry lengkap: BUY/SELL/TUNGGU, harga entry, stop loss (buffer 0.5×ATR di balik S/R), take profit, dan rasio risk/reward |

Timeframe yang didukung: `1m, 5m, 15m, 30m, 1h, 2h, 4h, 1d, 1w, 1M`.

## Cara paling simpel: Docker (direkomendasikan)

Cukup butuh [Docker](https://docs.docker.com/get-docker/) terpasang — tidak
perlu install Python apa pun.

```bash
git clone https://github.com/htangga/tradingview-xauusd.git
cd tradingview-xauusd
./run.sh build        # build image (sekali saja)
```

`./run.sh` akan otomatis build image jika belum ada, lalu menjalankan server.

### Daftarkan ke Claude Code (CLI)

```bash
claude mcp add tradingview-xauusd -- /path/ke/tradingview-xauusd/run.sh
```

Atau tanpa script, langsung pakai docker:

```bash
claude mcp add tradingview-xauusd -- docker run -i --rm tradingview-xauusd-mcp
```

### Daftarkan ke Claude Desktop

Tambahkan ke `claude_desktop_config.json`
(macOS: `~/Library/Application Support/Claude/`, Windows: `%APPDATA%\Claude\`):

```json
{
  "mcpServers": {
    "tradingview-xauusd": {
      "command": "docker",
      "args": ["run", "-i", "--rm", "tradingview-xauusd-mcp"]
    }
  }
}
```

Restart Claude Desktop, lalu tools akan muncul otomatis.

> **Catatan:** flag `-i` wajib ada karena MCP berkomunikasi lewat stdin/stdout.

## Alternatif: tanpa Docker (Python langsung)

Butuh Python 3.10+.

```bash
git clone https://github.com/htangga/tradingview-xauusd.git
cd tradingview-xauusd
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
claude mcp add tradingview-xauusd -- /path/ke/tradingview-xauusd/.venv/bin/python /path/ke/tradingview-xauusd/server.py
```

## Konfigurasi (opsional)

Simbol bisa diganti lewat environment variable:

| Variable | Default | Keterangan |
|---|---|---|
| `TV_SYMBOL` | `XAUUSD` | Simbol instrumen |
| `TV_EXCHANGE` | `OANDA` | Exchange/broker di TradingView |
| `TV_SCREENER` | `cfd` | Screener TradingView (`cfd`, `forex`, `america`, dll.) |

Contoh dengan Docker: `TV_SYMBOL=XAGUSD ./run.sh` (script meneruskan
variable tersebut ke container), atau tambahkan `-e TV_SYMBOL=XAGUSD` pada
perintah `docker run`.

## Menjalankan tes

```bash
.venv/bin/python tests/test_analysis.py
```

Tes menggunakan data mock sehingga tidak butuh koneksi internet.

## Cara kerja singkat

- Data diambil dari endpoint scanner TradingView melalui library
  [`tradingview-ta`](https://pypi.org/project/tradingview-ta/) — tidak perlu
  akun atau API key.
- Support/resistance memakai pivot point bawaan TradingView.
- Prediksi arah menggabungkan skor rekomendasi (STRONG_BUY … STRONG_SELL)
  dari beberapa timeframe menjadi satu kesimpulan dengan tingkat keyakinan.
- Saran entry menaruh stop loss di balik S/R terdekat dengan buffer 0.5×ATR,
  take profit di level S/R berikutnya, dan hanya menyarankan entry jika
  risk/reward memenuhi minimum (default 1.5).

## Disclaimer

Proyek ini alat bantu analisis, **bukan nasihat keuangan**. Keputusan dan
risiko trading sepenuhnya tanggung jawab Anda.
