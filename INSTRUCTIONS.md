# INSTRUCTIONS.md — FishCast Project

> Contract Version: 1.7.0 | API 2.2.1 | 2026-12-09
>
> CEN 3001 Advanced Computer Programming — FastAPI dönem projesi

## Proje
**FishCast** — Istanbul kıyı balıkçıları için veri temelli av karar destek sistemi.
MVP: 3 hafta. Kural motoru balıkçı feedback'iyle agresif iterate edilecek.

## Changelog v2.2.1 (2026-12-09) — Hava sağlayıcısı kesintilerine dayanıklılık, aydınlık tema
- **Olay:** Open-Meteo tek bir istekte 503 döndü (36 sn sonra düzeldi). Uygulama yeniden denemediği ve
  başarısız sonucu 10 dk önbellekte tuttuğu için kullanıcı 10 dk "Hava verisi alınamadı" gördü; varsayılan
  değerler de (aralıkta 15 °C hava) gerçek dışıydı.
- **Yeniden deneme:** `app/utils/http.py` — bağlantı/zaman aşımı ve 429/5xx yanıtlarda kısa beklemelerle
  toplam 3 deneme; hava, deniz ve görünüm istekleri bunu kullanır.
- **Son iyi ölçüm:** her başarılı Open-Meteo yanıtı veritabanına (`cache_entries`, `open_meteo_latest`)
  yazılır. Sağlayıcı yanıt vermezse son 3 saat içindeki ölçüm `dataQuality=cached` ile kullanılır;
  `dataIssues` kaç dakika önceki olduğunu söyler. Bütün sunucu örnekleri aynı kaydı paylaşır.
- **Kısa önbellek:** canlı olmayan hava sonucu bellekte 60 sn (canlı: 10 dk), deniz tahmini eksik görünüm
  2 dk (tam: 30 dk) tutulur.
- **Aydınlık tema (frontend):** üst çubuktaki güneş/ay düğmesiyle koyu ↔ aydınlık. Seçim `localStorage`'da
  (`fishcast-theme`) saklanır; seçim yoksa sistem ayarı (`prefers-color-scheme`) geçerlidir. `<head>`'deki
  küçük betik temayı ilk boyamadan önce uygular (yanlış temada parlama yok). Bütün renkler `globals.css`
  değişkenlerinden okunur; saydam yüzeyler temaya göre ters dönen `ink` rengini kullanır (`bg-ink/[0.04]`).
  Harita karoları koyu temada tersine çevrilir, aydınlıkta doğal kalır.
- Sözleşme değişmedi (1.7.0). 369 backend testi (20 yeni), %93 kapsam; 51 frontend testi (13 yeni).

## Changelog v2.2.0 / contract 1.7.0 (2026-12-08) — Mera uyumu
- **Sorun:** hava ve solunar bütün şehir için aynı olduğundan, kuralların tetiklenmediği sakin günlerde
  16 meranın skoru aynı çıkıyordu (ör. hepsi 81).
- **Mera uyumu (`app/services/spot_fit.py`):** katalogdaki mera özellikleri (derinlik, akıntı, zemin, pelajik
  geçiş, ana türler) türün habitat tercihiyle eşleştirilir; anlık rüzgârın meraya geliş yönü ve korunak da
  hesaba girer. Tür skoruna −8..+8 puan eklenir. Puan türün İstanbul ortalamasına göre görelidir; şehir
  geneli ortalama skor ve GO eşiği kaymaz.
- **Açıklanabilir:** `breakdown.spotFit` + `spotFitReasonsTR`; kararın `whyTR` satırı "Sarıkanat için uygun
  mera: güçlü akıntı, pelajik geçiş hattı" der. Arayüzde tür kartında "Mera uyumu" satırı.
- **Mera skoru:** `overallScore` artık en iyi 3 türün ortalaması (bir meraya en iyi türleri için gidilir).
- **Tutarlılık düzeltmesi:** `/scores/*` uçları `/decision/today` ile aynı gün ışığı ve su kütlesi bağlamını
  kullanır; aynı tür aynı merada iki uçta farklı skor göstermez.
- **Yapılandırma:** bütün tercih ve sınırlar `scoring_config.yaml` → `spotFit`, `overallScore`.
- **Sayılar:** 33 uç, 349 backend testi (%92 kapsam), 38 frontend testi.

## Changelog v2.1.0 / contract 1.6.0 (2026-12-08) — Canlı deniz verisi, görünüm, istatistikler
- **Canlı deniz verisi:** su sıcaklığı ve dalga yüksekliği anahtarsız **Open-Meteo Marine** API'sinden gelir
  (sıra: Stormglass anahtarı varsa o → Open-Meteo Marine → veritabanı önbelleği → aylık ortalama).
  Production'da `dataQuality` artık `live`.
- **Gerçek gün aralıkları:** `daySummary` rüzgâr ve sıcaklık aralıkları saatlik tahminin gerçek min/maks değerleridir (eskiden ± tahmin).
- **Yeni uç `GET /decision/outlook?days=1..5`:** saatlik hava + deniz tahminiyle gün başına üç dilimde (07:00, 13:00, 19:00)
  aynı karar motoru çalışır; `status` (go / marginal / nogo), `bestSlot`, `confidence0to1`. 30 dk önbellek, tahmin servisi yoksa **503**.
- **Yeni uç `GET /reports/user/stats`:** kişinin (kullanıcı ya da misafir) av günlüğü özeti — SQL toplama sorguları.
- **Yeni uç `GET /stats/community?days=1..30`:** anonim topluluk özeti, İstanbul gününe göre günlük dağılım.
- **Alembic göçleri:** `create_all` yerine açılışta `alembic upgrade head`; Postgres'te advisory lock ile eşzamanlı açılış güvenli.
  Göç öncesi kurulmuş veritabanı (tablolar var, `alembic_version` yok) temel sürüme damgalanır.
- **Güvenlik başlıkları:** `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy` her yanıtta.
- **Sözleşme güvencesi:** `backend/scripts/export_contract_samples.py` gerçek API yanıtlarını dışa aktarır;
  frontend Jest testleri bu örnekleri Zod şemalarına karşı doğrular. CI, göçleri gerçek Postgres 17 üzerinde de çalıştırır.
- **Frontend:** Meralar sayfası (`/spots`), 3 günlük görünüm, topluluk nabzı, favoriler satırı, av günlüğü istatistikleri,
  mobil alt sekme çubuğu, bildirimler, onay pencereleri, iskelet ekranlar, 404/hata sayfaları, PWA manifest.
- **Sayılar:** 33 uç, 307 backend testi (%91 kapsam), 34 frontend testi.

## Changelog v2.0.0 / contract 1.5.0 (2026-12-08) — FastAPI yeniden yapılandırma
- **Uygulama fabrikası:** `create_app(settings)`; testler bellek içi DB ile bağımsız örnekler kurar.
- **Ayarlar:** tüm `os.getenv` çağrıları tipli `Settings` (pydantic-settings) sınıfında; production'da zayıf `SECRET_KEY` / `OFFLINE_MODE` ile açılış engellenir.
- **Dependency Injection:** `request.app.state` + `getattr` yerine `Annotated` bağımlılıklar (`SessionDep`, `CatalogDep`, `CurrentUserDep`, `IdentityDep`, `ConditionsDep`, `ValidSpotDep`).
- **Veritabanı:** Firestore + ham sqlite3 kaldırıldı → **SQLModel** (SQLite yerelde, Postgres/Neon production'da). Tablolar: `users`, `catch_reports`, `favorite_spots`, `cache_entries`, `daily_snapshots`.
- **Kimlik doğrulama:** Firebase Auth kaldırıldı → OAuth2 parola akışı + JWT (PyJWT) + Argon2id (pwdlib). Misafir modu korunur.
- **Yeni uçlar:** kayıt/giriş, profil, favoriler, rapor GET/PATCH/DELETE, sayfalama, SSE canlı akış (`/reports/live`), karar arşivi (`/decision/history`).
- **response_model her uçta:** `/docs` artık tüm yanıt şemalarını gösterir. Sözleşmeye uygun alias üretici (`score0to100`, `whyTR`); motor çıktısının hiçbir alanının düşmediği testle güvenceye alındı.
- **Saat dilimi hatası düzeltildi:** motor `datetime.now()` (sunucu saati) yerine İstanbul saatini kullanır; UTC sunucularda saate bağlı kurallar 3 saat kayıyordu.
- **Hız sınırı** (kayıt 5/dk, giriş 10/dk, rapor 20/dk), **istek kimliği + süre** middleware'i (saf ASGI), Türkçe ve tutarlı **hata biçimi**.
- **Kalıcı Stormglass önbelleği** veritabanında (sunucu yeniden başlasa da korunur).
- **Araçlar:** `pyproject.toml`, sabitlenmiş `requirements*.txt`, `fastapi dev`/`fastapi run`, ruff + mypy temiz, 272 test, %91 kapsam.

## Changelog v1.4.2 (2026-02-23)
- **Pressure timezone fix**: `_compute_pressure_change_3h()` now uses Istanbul local hour (not UTC) for hourly array indexing.
- **Firestore DB passthrough**: All routers pass `firestore_db` to `get_weather()` for cache fallback.
- **offFloor enforcement**: Off-season species scores never fall below configured floor (default 10).
- **mirmir tier fix**: Promoted to Tier 1 in `species.json` (was incorrectly Tier 2).
- **Disabled rule mechanism**: `enabled: false` + `disableReason` fields in rules.yaml. 3 rules disabled (pending data sources).
- **isDaylight conditions**: 4 night rules now use `isDaylight: false` instead of hardcoded time ranges.
- **waterMassStrength graded**: Water mass proxy rules scale bonus by wind strength (0.0–1.0).
- **Internal endpoint auth**: `X-Internal-Secret` header verification for `/internal/calculate-scores`.
- **/_meta enhanced**: activeRulesCount, disabledRulesCount, disabledRuleIds, dataSourceAvailability fields.
- **Async Firebase Auth**: `verify_id_token` runs in thread pool via `asyncio.to_thread()`.
- **Dockerfile hardening**: Non-root user (appuser), enhanced .dockerignore.
- **NoGoOverlay sheltered alternatives**: Shows sheltered spots with allowed techniques during NO-GO.
- **RegionCard reportSignals24h**: Displays community report signals in region cards.
- **Ruleset**: 20260223.1

## Changelog v1.4.1 (2026-02-22)
- **Firestore rules hardened**: Field allowlist (hasOnly), string size guards, max fields per doc, timestamp as native Firestore Timestamp type, immutable fields on update.
- **Aggregate-only public spot reports**: GET /reports/spot/{id} without auth returns totalReports/speciesCounts/techniqueCounts only — no raw per-report data.
- **Weather LRU cache**: OrderedDict + asyncio.Lock replaces plain dict with O(n) eviction. O(1) LRU eviction, thread-safe.
- **/_meta deploy guard**: GET /_meta returns offlineMode, allowTraceFull, buildSha. Deploy workflow asserts safety invariants.
- **Auth hardening**: check_revoked=True on token verification. Explicit error categorization (expired/revoked/invalid).
- **CORS 127.0.0.1**: Dev defaults include 127.0.0.1 ports alongside localhost.
- **Cloud Run concurrency**: 80 → 40 for safer memory profile.
- **CI/CD hardening**: OFFLINE_MODE=true for smoke, secret leak check, fork protection on docker-build + deploy.
- **GIT_SHA env var**: Injected by CI/CD, exposed via /_meta for build tracing.

## Changelog v1.4.0 (2026-02-22)
- **Production Dockerfile**: python:3.12-slim + gunicorn/uvicorn workers for Cloud Run.
- **CORS env-var driven**: `CORS_ALLOWED_ORIGINS` env var with safe defaults.
- **OFFLINE_MODE**: Env var for zero-external-call weather fixture (smoke/dev).
- **Weather TTL cache**: In-memory 10-min cache keyed by lat/lng.
- **Firebase Auth frontend**: Google Sign-In via AuthContext + NavBar.
- **Catch history page**: `GET /reports/user` endpoint + `/catches` page.
- **Firestore rules/indexes**: Least privilege security rules + composite indexes.
- **CI/CD**: GitHub Actions `ci.yml` (PR test/build) + `deploy.yml` (manual Cloud Run).
- **Next.js standalone**: `output: "standalone"` for optimized deployment.
- **Env examples**: `.env.example` for backend and frontend.
- **Runbook**: `docs/RUNBOOK_PROD.md` v1.4.0 — deploy, health, troubleshooting.

## Changelog v1.3.2 (2026-02-22)
- **Health block reason codes**: `reasonsCode[]` (machine), `reasonsTR[]` (Turkish), `reasons` alias (backward compat).
- **Trace guard**: `ALLOW_TRACE_FULL` env var gates `traceLevel=full` in production. Meta shows `traceLevelRequested`/`traceLevelApplied` when downgraded.
- **Telemetry**: Structured JSON logging via `fishcast.telemetry` logger. Event: `decision_generated`.
- **SeasonStatus UI config**: `SEASON_STATUS_CONFIG` in frontend constants.ts. SpeciesScore.tsx config-driven.
- **Smoke script**: `backend/scripts/smoke_decision.py` — 4 offline scenarios.
- **health.py fix**: `rulesCount` 24→31, `rulesetVersion` → `20260222.2`.
- **Runbook**: `docs/RUNBOOK_PROD.md` — endpoints, health interpretation, troubleshooting, telemetry.
- **Ruleset**: 20260222.2

## Changelog v1.3 (2026-02-22)
- **Additive season adjustment**: `seasonMultiplier` (multiplicative) → `seasonAdjustment` (additive). Off-season scores never zeroed.
- **Backward compat**: `breakdown.seasonMultiplier` always 1.0 (deprecated), `breakdown.seasonAdjustment` is authoritative.
- **Shoulder season**: New `"shoulder"` status in SeasonStatus enum.
- **Parça ihtimali**: Off-season + favorable conditions → reduced penalty, `isParca: true`.
- **Config injection (DI)**: All scoring/rules functions accept configs explicitly. `scoring_config.yaml` + `seasonality.yaml` loaded at startup.
- **Rule category caps**: Explicit `category` field per rule. Per-category caps + totalCap=25 with trace data.
- **7 new rules** (total 31): lodos/poyraz water mass effects, pressure falling/rising, summer LRF.
- **Wind normalization**: Single canonical utility `app/utils/wind.py`. 16→8 cardinal mapping.
- **Water mass proxy**: Lodos→warm Marmara, Poyraz→cold Black Sea. Config-driven thresholds.
- **Daylight computation**: `compute_daylight()` via ephem, timezone-safe (`Europe/Istanbul`).
- **Sheltered exceptions**: noGo + `shelteredExceptions[]` for sheltered spots (LRF-only, severe warning).
- **Optional spot fields**: `techniqueSuitability`, `windExposureMap`, `shelteredFrom`, `corridorPotential`, `seasonalHints`.
- **Confidence never 0.0**: Minimum 0.1, even off-season + fallback data.
- **TIER1_SPECIES**: mirmir promoted to Tier 1 (6 species scored).
- **Ruleset**: 20260222.1

## Changelog v1.2
- Decision Output v1: `GET /decision/today` endpoint, canonical contract
- Species Behavior Mode: `chasing|selective|holding` per species-day
- 16 Istanbul merası (regionId: anadolu/avrupa/city_belt) + coord accuracy tracking
- `dataQuality` enum (`live|cached|fallback`) + `dataIssues[]` string array
- `noGo` unified object: `{isNoGo, reasonsTR[]}`
- Rule bonus cap: per-species max +30
- 6 yeni Istanbul-specific rules (toplam 24)
- `windExposure` restructured: `{onshoreDirsDeg[], offshoreDirsDeg[], shelterScore0to1}`
- `modeHint` in rule DSL effects
- `bestWindowIndex` linking targets to windows
- `reportSignals24h` formalized
- `meta.contractVersion` + `meta.timezone` in Decision Output

## Tech Stack
- **Frontend:** Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS, SWR, Zod
- **Maps:** Leaflet.js (OpenStreetMap)
- **Backend:** Python 3.12 + FastAPI (SQLModel, pydantic-settings, PyJWT, pwdlib/Argon2)
- **Database:** SQLite (yerel/test) · Postgres — Neon (production)
- **Auth:** OAuth2 parola akışı + JWT (backend); misafir modu
- **Hosting:** Vercel — frontend `fish-cast.vercel.app`, API `fishcast-api.vercel.app` (Frankfurt) + Neon Postgres
- **Data:** Open-Meteo (hava), Open-Meteo Marine (su sıcaklığı/dalga; Stormglass isteğe bağlı), custom solunar (ephem)

## Proje Yapısı
```
fishcast/
├── frontend/src/
│   ├── app/          # page.tsx, spot/[id]/, decision/
│   ├── components/   # map/, score/, decision/, community/, ui/
│   ├── lib/          # api.ts, schemas.ts, types.ts, session.ts (JWT), guest.ts, constants.ts
│   └── hooks/
├── backend/app/
│   ├── main.py           # create_app() — lifespan, middleware, router'lar, OpenAPI
│   ├── core/             # config (Settings), security (JWT/Argon2), ratelimit, middleware, errors, versions
│   ├── dependencies.py   # Annotated DI: SessionDep, CatalogDep, CurrentUserDep, IdentityDep, ConditionsDep…
│   ├── db.py             # motor, oturum, UTCDateTime
│   ├── catalog.py        # app/data dosyalarının açılışta yüklenip doğrulanması
│   ├── routers/          # auth, users, reports, decision, scores, spots, species, techniques, solunar, health, internal
│   ├── schemas/          # Pydantic istek/yanıt şemaları (camelCase JSON)
│   ├── services/         # scoring, spot_fit, rules, mode, decision, outlook, weather, solunar, reports, cache_store
│   ├── models/           # tables.py (SQLModel) + Pydantic referans modelleri + enums.py
│   └── data/             # spots.json, species.json, rules.yaml, rules_schema.json
├── docs/
└── INSTRUCTIONS.md
```

## Coding Invariants (KRİTİK)

1. **HARDCODE YASAK:** Balıkçılık bilgisi ASLA kodda if/else ile yazılmaz. Spot metadata → `spots.json`, domain kuralları → `rules.yaml`. Kod generic kalır.
2. **Tüm enum'lar TEK canonical listeden gelir** → `API_CONTRACTS.md § Canonical Types`. Her dosya aynı enum'ları kullanır.
3. **MAP→ARRAY transform:** Motor MAP üretir, API ARRAY döner. Transform API layer'da. Kuralı `API_CONTRACTS.md § MAP vs ARRAY Transform`'de TEK YERDE tanımlı.
4. **Contract Version bump:** Major feature/schema değişikliğinde version artar, tüm dosyalarda güncellenir.
5. **Koordinat doğruluğu:** approx koordinatlar `accuracy:"approx"` olarak işaretlenmeli. Verified olmayan koordinatı verified olarak sunma.
6. **Zod (frontend) + Pydantic (backend)** → tüm API response'lar validate edilir.
7. **solunar:** HER YERDE ARRAY — `majorPeriods[]`, `minorPeriods[]`.
8. **Fotoğraf:** Yalnızca `https://` adresi olarak `photoUrl`. Base64 YASAK (şema doğrular).
9. **Her score/decision doc:** `meta.contractVersion` zorunlu.
10. **rules.yaml:** Startup JSON Schema validate → geçersiz = crash.

## Decision Output v1 — Özet

> `GET /decision/today` — Ana ürün çıktısı. Full contract: `API_CONTRACTS.md`.

İçerir: `meta` + `daySummary` (koşullar + dataQuality enum + dataIssues) + `bestWindows[]` (2-4) + `regions[]` (3 bölge × mera × türler × teknikler × whyTR) + `noGo` object.

### Species Behavior Mode
- **`chasing`** — Aktif, lure etkili
- **`selective`** — Seçici, doğal yem tercih
- **`holding`** — Pasif, dip/yavaş teknikler

Derivation: `SCORING_ENGINE.md § Mode Derivation`. MVP heuristic — bilimsel kesinlik iddiası yok.

## Units Table (KANONİK — Tek Kaynak)

| Canonical Name | Unit | Provider |
|---------------|------|----------|
| `windSpeedKmh` | km/h | Open-Meteo |
| `windDirDeg` | 0-359° | Open-Meteo |
| `windDirectionTR` | enum string | Derived |
| `windDirectionCardinal` | "N","NE" etc | Derived |
| `pressureHpa` | hPa | Open-Meteo |
| `pressureChange3hHpa` | hPa | Computed |
| `airTempC` | °C | Open-Meteo |
| `seaTempC` | °C | Open-Meteo Marine (Stormglass isteğe bağlı) |
| `waveHeightM` | m | Open-Meteo Marine (Stormglass isteğe bağlı) |
| `cloudCoverPct` | 0-100% | Open-Meteo |

> Normalization: `services/weather.py` tek noktada. m/s→km/h: ×3.6, °F→°C: (F-32)×5/9.

## Wind Direction Derivation
```python
def deg_to_cardinal(deg: float) -> str:
    dirs = ["N","NE","E","SE","S","SW","W","NW"]
    return dirs[round(deg / 45) % 8]

CARDINAL_TO_TR = {
    "N":"yıldız","NE":"poyraz","E":"gün_doğusu","SE":"kıble",
    "S":"keşişleme","SW":"lodos","W":"gün_batısı","NW":"karayel"
}
```

## MVP Tür Listesi

### Tier 1 (6 tür — skorlanır + mode)
| ID | Ad | Sezon |
|----|----|-------|
| `istavrit` | İstavrit | Yıl boyu (pik Eyl-Kas) |
| `cinekop` | Çinekop | Eyl-Ara |
| `sarikanat` | Sarıkanat | Eyl-Ara |
| `palamut` | Palamut | Ağu-Kas |
| `karagoz` | Karagöz | Yıl boyu |
| `mirmir` | Mirmir | Yıl boyu (v1.3'te Tier 1'e terfi) |

### Tier 2 — v1.1
`lufer`, `levrek`, `kolyoz`

## Teknikler (7)
| ID | Ad |
|----|----|
| `capari` | Çapari |
| `kursun_arkasi` | Kurşun Arkası |
| `spin` | Spin |
| `lrf` | LRF |
| `surf` | Surf |
| `yemli_dip` | Yemli Dip |
| `shore_jig` | Shore Jig |

## MVP Istanbul Meralar (16)

### Region IDs
| regionId | Açıklama |
|----------|----------|
| `avrupa` | Boğaz Avrupa (Tarabya→Boyacıköy + Baltalimanı) |
| `city_belt` | Tarihi yarımada + Karaköy (Sarayburnu→Galata) |
| `anadolu` | Boğaz Anadolu (Kandilli→Selvi) |

> Full spot dataset with coords: `ARCHITECTURE.md § Spots Dataset`.

## Rüzgar Skalası
| km/h | Skor | Durum |
|------|------|-------|
| 0-5 | 65 | Sakin |
| 5-15 | 90 | İDEAL |
| 15-25 | 75 | Sert |
| 25-35 | 40 | Zor |
| 35+ | 0 | NO-GO |

> NO-GO tek kaynak: `nogo_extreme_wind` rule (rules.yaml, priority 10). `SCORING_ENGINE.md § NO-GO Single Authority`.

## Kod Standartları
1. TypeScript strict — `any` YASAK
2. JSDoc/docstring her fonksiyona
3. Component max 150 satır
4. Zod validate (frontend), Pydantic (backend)
5. Error handling + Türkçe mesaj
6. Türkçe UI, İngilizce kod
7. Git: `feat:`, `fix:`, `refactor:`, `docs:`, `data:`
8. Istanbul bilgisi kodda HARDCODE YASAK

## Referanslar
- `docs/ARCHITECTURE.md` — katmanlar, veritabanı şeması (SQLModel), spot metadata, data source policy
- `docs/SCORING_ENGINE.md` — Ağırlıklar, 31 kural (28 aktif + 3 disabled), mode derivation, NO-GO authority, category caps
- `docs/API_CONTRACTS.md` — Decision Output v1, canonical types, MAP→ARRAY transform
- `docs/TASKS.md` — 3 haftalık MVP + golden fixtures
