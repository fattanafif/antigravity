# 🔮 Gemini Quota Dashboard  v3 · Multi-Account

Dashboard localhost untuk monitor model & kuota Gemini — support **banyak akun sekaligus**.

## Cara Pakai

```bash
pip install flask requests
python3 app.py
# buka → http://localhost:5500
```

## Fitur

| Fitur | Detail |
|-------|--------|
| 👥 Multi-Account | Tambah sebanyak akun yang kamu mau |
| 🔐 OAuth2 | Login Google persis seperti Antigravity |
| 🎫 Access Token | Paste token dari Antigravity / DevTools |
| 🔑 API Key | Dari aistudio.google.com/apikey |
| 📊 Quota per akun | Bar progress, sisa request/token, timer reset |
| ⇄ Compare View | Bandingkan kuota semua akun side-by-side |
| 💾 Persisten | Semua akun tersimpan di localStorage browser |

## Struktur tampilan

```
┌─────────────────────────────────────────────────────┐
│  🔮 Gemini Quota Dashboard          [⇄ Compare]     │
├────────────┬────────────────────────────────────────┤
│  Accounts  │  Account Header                        │
│  ──────    │  Stats: 40 Models · 30 Gen · 5 Embed   │
│  [+Add]    │  ─────────────────────────────────────  │
│            │  MODEL QUOTA                           │
│ 👤 Akun 1  │  [All][Flash][Pro][Embed]              │
│ 👤 Akun 2  │                                        │
│ 👤 Akun 3  │  Gemini 1.5 Pro ────────── 6d 13h     │
│            │  Gemini Flash  ──────────── 3h 26m     │
│            │  ...                                   │
└────────────┴────────────────────────────────────────┘
```

## Custom Port

```bash
PORT=8080 python3 app.py
```

## Catatan
- Semua credentials disimpan di **localStorage browser** saja
- Kuota dari header `X-RateLimit-*` — tersedia untuk sebagian model  
- View **Compare** otomatis load semua akun untuk perbandingan
