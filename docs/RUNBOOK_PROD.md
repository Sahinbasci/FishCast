# FishCast Production Runbook

> API 2.2.1 · contract 1.7.0 · 2026-12-09 · Barındırma: **Vercel + Neon Postgres**

## Adresler

| | Adres |
|---|---|
| Frontend (Next.js) | https://fish-cast.vercel.app — Vercel projesi `fish-cast` (Root Directory `frontend`, GitHub `main` → otomatik deploy) |
| Backend (FastAPI) | https://fishcast-api.vercel.app — Vercel projesi `fishcast-api` (CLI ile deploy, `backend/`) |
| API dokümantasyonu | https://fishcast-api.vercel.app/docs · `/redoc` · `/openapi.json` |
| Veritabanı | Neon Postgres `fishcast-db` (Vercel Marketplace, ücretsiz plan, `fra1`) |
| Bölge | Fonksiyonlar ve veritabanı Frankfurt (`fra1`) — İstanbul'a en yakın |

## Ortam değişkenleri (`fishcast-api`)

| Değişken | Kaynak | Not |
|---|---|---|
| `DATABASE_URL` | Neon entegrasyonu | Havuzlu (PgBouncer) bağlantı — uygulama sorguları |
| `DATABASE_URL_UNPOOLED` | Neon entegrasyonu | Doğrudan bağlantı — açılışta Alembic göçleri |
| `SECRET_KEY` | Elle (gizli) | JWT imza anahtarı, ≥32 karakter. Değişirse tüm oturumlar düşer. |
| `CRON_SECRET` | Elle (gizli) | Vercel Cron bunu `Authorization: Bearer` ile gönderir; uygulama `INTERNAL_SECRET` olarak okur |
| `ENVIRONMENT` | Elle | `production` (zayıf anahtar / OFFLINE_MODE ile açılışı engeller) |
| `TRUST_PROXY_HEADERS` | Elle | `true` — hız sınırı gerçek istemci IP'sine göre çalışır |
| `STORMGLASS_API_KEY` | (isteğe bağlı) | Gerekmez: deniz verisi anahtarsız Open-Meteo Marine'den gelir. Tanımlıysa önce Stormglass denenir. |

Frontend (`fish-cast`): `NEXT_PUBLIC_API_URL=https://fishcast-api.vercel.app/api/v1` (derleme anında gömülür; değişirse yeniden deploy gerekir).

## Deploy

```bash
cd backend
vercel deploy --prod          # build: pyproject.toml → uv ile kurulum, Python 3.12
```

- Yapılandırma: [backend/vercel.json](../backend/vercel.json) (`framework: fastapi`, `regions: fra1`, cron),
  giriş noktası `pyproject.toml` → `[tool.vercel] entrypoint = "app.main:app"`.
- Yüklenmeyen dosyalar: [backend/.vercelignore](../backend/.vercelignore) (`venv/`, testler, yerel DB).
- Frontend'i yeni ortam değişkeniyle yeniden derlemek: `vercel redeploy fish-cast.vercel.app -e production`.

## Deploy sonrası doğrulama

1. `GET /api/v1/_meta` → `environment=production`, `offlineMode=false`, `databaseBackend=postgresql`, `buildSha` = son commit.
2. `GET /api/v1/health` → `status=ok`, `database=ok`.
3. `GET /api/v1/decision/today` → 3 bölge, `meta.contractVersion=1.7.0`, `daySummary.dataQuality=live`.
4. `GET /api/v1/decision/outlook?days=3` → 3 gün × 3 dilim.
5. `GET /api/v1/stats/community` → `periodDays=7`, 7 günlük `daily` dizisi.
6. `GET /api/v1/internal/calculate-scores` (anahtarsız) → **403**.
7. `GET /api/v1/scores/today` → 16 mera, `overallScore` değerleri birbirinden farklı (mera uyumu).

## Zamanlanmış iş (Vercel Cron)

- Her gün `0 3 * * *` UTC (≈ 06:00 İstanbul, Hobby planda saat içinde herhangi bir dakika) →
  `GET /api/v1/internal/calculate-scores` → günün kararı `daily_snapshots` tablosuna yazılır (`/decision/history`).
- Yalnızca production deploy'unda çalışır; kaçırılan çalıştırma tekrar denenmez (en iyi çaba).
- Elle tetikleme: `curl -H "Authorization: Bearer $CRON_SECRET" https://fishcast-api.vercel.app/api/v1/internal/calculate-scores`

## İzleme ve sorun giderme

| Belirti | Kontrol |
|---|---|
| 5xx / yavaş yanıt | `vercel logs fishcast-api.vercel.app` — her satırda `rid=<X-Request-ID>`; hata yanıtındaki istek kimliğiyle eşleştirin |
| `health.database = unavailable` | Neon panelinde compute durumu (ücretsiz planda boşta uyur, ilk istek ~1 sn gecikir) |
| `dataQuality = cached` | Open-Meteo geçici olarak yanıt vermiyor (üç deneme de başarısız); son 3 saatteki gerçek ölçüm kullanılıyor, `dataIssues` kaç dakika önceki olduğunu yazar. 60 sn içinde yeniden denenir. |
| `dataQuality = fallback` | Open-Meteo 3 saattir erişilemiyor ya da veritabanında hiç ölçüm yok — varsayılan değerler. Loglarda `Open-Meteo fetch hatası` satırına bakın |
| `/decision/outlook` → 503 | Open-Meteo tahmin servisi yanıt vermiyor; bugünün kararı etkilenmez, 30 dk içinde kendiliğinden düzelir |
| 401 her istekte | `SECRET_KEY` değiştirildiyse eski token'lar geçersizdir; yeniden giriş gerekir |
| 429 | Hız sınırı (giriş 10/dk, kayıt 5/dk, rapor 20/dk / IP) — `Retry-After` başlığına bakın |
| Tarayıcıda CORS hatası | Origin `CORS_ALLOWED_ORIGINS` listesinde ya da `fish-cast(-*)?.vercel.app` regex'ine uymalı |

## Geri alma

```bash
vercel rollback fishcast-api.vercel.app     # önceki production deploy'una döner
```

## Veritabanı göçleri (Alembic)

- Uygulama her soğuk açılışta `alembic upgrade head` çalıştırır (`app/db.py::run_migrations`); elle adım gerekmez.
- Postgres'te göç bir advisory lock altında çalışır: eşzamanlı açılan fonksiyon örnekleri birbirini bekler.
- 2.0.0'dan kalan veritabanı (tablolar `create_all` ile kurulmuş) ilk 2.1.0 açılışında temel sürüm `0001`'e
  **damgalanır**; tablo ya da veri değişmez. Kontrol: `SELECT version_num FROM alembic_version;` → `0001`.
- Yeni göç yazarken: değişikliği ekleme yönlü tutun (yeni tablo / boş geçilebilir sütun). Böylece
  `vercel rollback` ile eski koda dönmek veritabanını bozmaz.
