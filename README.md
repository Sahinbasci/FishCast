# FishCast

İstanbul kıyı balıkçıları için veri temelli **av karar destek API'si** — FastAPI backend + Next.js frontend.

> **CEN 3001 Advanced Computer Programming** dönem projesi (FastAPI).

Her gün canlı hava (Open-Meteo), deniz (Stormglass) ve solunar verisini 31 kurallık bir kural motoruyla
birleştirir; 16 mera × 6 tür için skor üretir ve şu soruyu yanıtlar:
**"Bugün nereye, hangi türe, hangi teknikle, saat kaçta?"**

## FastAPI'de neler var?

| Konu | Nerede |
|---|---|
| Uygulama fabrikası + `lifespan` | [backend/app/main.py](backend/app/main.py) |
| Tipli ayarlar (pydantic-settings) | [backend/app/core/config.py](backend/app/core/config.py) |
| Dependency Injection (`Annotated` + `Depends`) | [backend/app/dependencies.py](backend/app/dependencies.py) |
| SQLModel tabloları ve ilişkiler | [backend/app/models/tables.py](backend/app/models/tables.py) |
| OAuth2 parola akışı + JWT + Argon2 | [backend/app/routers/auth.py](backend/app/routers/auth.py), [backend/app/core/security.py](backend/app/core/security.py) |
| CRUD + sayfalama + sahiplik | [backend/app/routers/reports.py](backend/app/routers/reports.py) |
| Server-Sent Events (canlı akış) | `GET /api/v1/reports/live` |
| Her uçta `response_model` (Pydantic v2) | [backend/app/schemas/](backend/app/schemas/) |
| Hız sınırı (sınıf tabanlı bağımlılık) | [backend/app/core/ratelimit.py](backend/app/core/ratelimit.py) |
| Saf ASGI middleware (istek kimliği, Cache-Control) | [backend/app/core/middleware.py](backend/app/core/middleware.py) |
| Özel hata yakalayıcılar (Türkçe, tutarlı) | [backend/app/core/errors.py](backend/app/core/errors.py) |
| Testler (her test kendi uygulaması + bellek içi DB) | [backend/tests/](backend/tests/) — 277 test, %91 kapsam |

## Frontend'de neler var?

- **Hesap:** `/hesap` — kayıt/giriş (JWT), profil, parola değişikliği, favori meralar, hesap silme. Giriş yapmadan misafir modu.
- **Karar masası:** günün kararı, verimli pencereler, bölge kartları, harita ve **SSE ile canlı topluluk akışı**.
- **Av günlüğü:** `/catches` — raporları düzenleme, silme, sayfalı yükleme.
- Next.js 16 · React 19 · SWR · Zod ile çalışma zamanında sözleşme doğrulaması · 20 Jest testi.

## Hızlı başlangıç

Gereksinimler: **Python 3.12**, **Node.js 24** (frontend için).

### Backend

```bash
cd backend
python3.12 -m venv venv
source venv/bin/activate
pip install -r requirements-dev.txt
fastapi dev                     # http://localhost:8000/docs
```

- Hiçbir ayar gerekmez: veritabanı `backend/.runtime/fishcast.db` (SQLite) olarak otomatik oluşur.
- İsteğe bağlı ayarlar için: `cp .env.example .env`
- Swagger'da denemek için: `POST /auth/register` → sağ üstte **Authorize** (username = e-posta).

```bash
pytest                          # testler
ruff check . && mypy app        # lint + tip kontrolü
```

`uv` kullanıyorsanız: `uv venv --python 3.12 venv && uv pip sync requirements-dev.txt`.

### Frontend

```bash
cd frontend
npm ci
cp .env.example .env.local      # NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
npm run dev                     # http://localhost:3000
npm test
```

## Başlıca uçlar

| Uç | Açıklama |
|---|---|
| `GET /api/v1/decision/today` | Günün kararı: 3 bölge × en iyi mera, türler, teknikler, zaman pencereleri, NO-GO |
| `GET /api/v1/decision/history` | Günlük arşiv |
| `GET /api/v1/scores/today` · `/scores/spot/{id}` | Mera skorları |
| `POST /api/v1/auth/register` · `/auth/token` | Kayıt ve giriş (JWT) |
| `GET/PATCH /api/v1/users/me` · `/users/me/favorites` | Profil ve favori meralar |
| `POST/GET/PATCH/DELETE /api/v1/reports…` | Av raporları (kullanıcı ya da misafir) |
| `GET /api/v1/reports/live` | Canlı rapor akışı (SSE) |
| `GET /api/v1/spots` · `/species` · `/techniques` · `/solunar/today` | Referans veri |

Tam sözleşme: [docs/API_CONTRACTS.md](docs/API_CONTRACTS.md) · Mimari: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) ·
Skor motoru: [docs/SCORING_ENGINE.md](docs/SCORING_ENGINE.md) · Proje kuralları: [INSTRUCTIONS.md](INSTRUCTIONS.md)

## Deploy

| | Canlı adres |
|---|---|
| Uygulama | https://fish-cast.vercel.app |
| API | https://fishcast-api.vercel.app/api/v1 |
| API dokümantasyonu (Swagger) | https://fishcast-api.vercel.app/docs |

- **Backend:** Vercel (FastAPI, Python 3.12, Frankfurt) + **Neon Postgres**. Günlük karar arşivi Vercel Cron ile.
  Ayrıntılar ve deploy adımları: [docs/RUNBOOK_PROD.md](docs/RUNBOOK_PROD.md).
- **Frontend:** Vercel (Next.js), GitHub `main` dalından otomatik deploy.
- Docker imajı ([backend/Dockerfile](backend/Dockerfile)) başka bir bulutta `fastapi run` ile çalışır.
