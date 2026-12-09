# ARCHITECTURE.md — FishCast Teknik Mimari

> Contract Version: 1.7.0 | API 2.2.1 | 2026-12-09

## Sistem Diagramı
```
┌──────────────┐    ┌──────────────────────────┐    ┌───────────────────┐
│  Next.js App │───▶│ FastAPI Backend (v2.1)   │───▶│ Open-Meteo        │
│  (Vercel)    │◀───│                          │◀───│ Open-Meteo Marine │
│              │    │ routers/  → HTTP katmanı │    │ ephem (solunar)   │
│ Decision UI  │    │ dependencies.py → DI     │    └───────────────────┘
│ Map + Scores │    │ services/ → motor + iş   │
│ Reports      │    │ schemas/  → Pydantic I/O │
│ Live (SSE)   │    │ core/     → config, JWT, │
└──────────────┘    │   middleware, rate limit │
                    └────────────┬─────────────┘
                                 │ SQLModel (SQLAlchemy 2)
                    ┌────────────┴─────────────┐
                    │ SQLite (yerel/test)      │
                    │ Postgres / Neon (prod)   │
                    └──────────────────────────┘
```

### Katmanlar
| Katman | Sorumluluk |
|---|---|
| `app/main.py` | `create_app()` fabrikası: lifespan, middleware, router'lar, OpenAPI |
| `app/core/` | `Settings` (pydantic-settings), JWT + Argon2, hız sınırı, ASGI middleware, hata biçimi |
| `app/dependencies.py` | Tipli `Annotated` bağımlılıklar: `SessionDep`, `CatalogDep`, `CurrentUserDep`, `IdentityDep`, `ConditionsDep`, `ValidSpotDep` |
| `app/routers/` | İnce HTTP katmanı; her uçta `response_model` |
| `app/schemas/` | İstek/yanıt şemaları (camelCase JSON ↔ snake_case Python) |
| `app/services/` | Skor/kural/mod motoru ve mera uyumu (`spot_fit.py`) — saf fonksiyonlar; tahmin görünümü (`outlook.py`), rapor iş mantığı ve istatistikler, önbellek |
| `app/models/tables.py` | SQLModel tabloları |
| `app/migrations/` | Alembic göçleri; `app/db.py::run_migrations` açılışta `upgrade head` çalıştırır |
| `app/catalog.py` | `app/data/*.json|yaml` açılışta yüklenir ve doğrulanır |

## Veri Akışı
### Günlük karar arşivi (cron)
1. `POST /internal/calculate-scores` (Vercel Cron için `GET` + `Authorization: Bearer <INTERNAL_SECRET>`)
2. Hava + solunar verileri toplanır, normalize edilir (units table)
3. Her mera için tür skorları + mode derivation, bölge bazında en iyi mera
4. Sonuç `daily_snapshots` tablosuna yazılır (gün başına tek kayıt, upsert)
5. `GET /decision/history` arşivi özetler

### Önümüzdeki günler (`GET /decision/outlook`)
1. Open-Meteo'dan saatlik hava, Open-Meteo Marine'den saatlik deniz tahmini alınır (iki istek, eşzamanlı).
2. Yarından başlayarak her gün için üç dilim (07:00, 13:00, 19:00) o saatin tahminiyle `WeatherData`'ya çevrilir.
3. Her dilimde **aynı** `generate_decision` çalışır (`telemetry=False`); en yüksek skorlu bölge dilimin `lead`'i olur.
4. Gün: `status` (en iyi skor ≥ 70 → `go`, tüm dilimler NO-GO → `nogo`, aksi `marginal`), `bestSlot`, gündüz saatlerinin rüzgâr/sıcaklık aralığı.
5. `confidence0to1` gün uzaklaştıkça düşer (0.80 → 0.32); sezgisel bir göstergedir.
6. Sonuç uygulama belleğinde 30 dk saklanır (`app.state.outlook`); hava tahmini alınamazsa **503**, deniz tahmini alınamazsa aylık ortalama ile devam edilir.

### Mera uyumu (skoru meraya özgü kılan bileşen)
Hava ve solunar bütün şehir için aynıdır; kurallar tetiklenmediğinde 16 meranın skoru eşitleniyordu.
`app/services/spot_fit.py` kataloğun bildiği mera özelliklerini (derinlik, akıntı, zemin, pelajik geçiş,
ana türler, rüzgâr korunağı) türün habitat tercihiyle eşleştirir ve tür skoruna −8..+8 puan ekler.
Puan türün şehir ortalamasına göre görelidir (ortalama skor kaymaz), gerekçeleriyle birlikte döner
(`breakdown.spotFit`, `spotFitReasonsTR`). Mera skoru en iyi üç türün ortalamasıdır. Tercihler ve
sınırlar `scoring_config.yaml` → `spotFit` altındadır. Ayrıntı: `SCORING_ENGINE.md § Mera Uyumu`.

### İstatistikler
- `GET /reports/user/stats` — toplamlar ve dağılımlar veritabanında hesaplanır (`COUNT`, `SUM`, `GROUP BY`).
- `GET /stats/community` — son N günün raporları İstanbul gününe göre gruplanır; yanıtta kişi bilgisi yoktur.

### Av Raporu
1. `POST /reports` — JWT (kayıtlı) ya da `X-Guest-Id` (misafir) kimliğiyle
2. Doğrulama (tür/teknik enum, `\d+cm`, yalnızca `https://` fotoğraf adresi) + hız sınırı (20/dk)
3. `catch_reports` tablosuna yazılır
4. Son 24 saatin raporları `reportSignals24h` olarak karar motoruna girer (tek sorgu)
5. `GET /reports/live` (SSE) yeni raporu anonim olarak yayınlar

## Units Table
> Ref: `INSTRUCTIONS.md § Units Table`. Veritabanı, API ve scoring aynı birimleri kullanır.

## Statik Alan Verisi

### Meralar (`app/data/spots.json`)

```json
{
  "id": "bebek",
  "name": "Bebek",
  "lat": 41.0764,
  "lng": 29.0434,
  "accuracy": "approx",
  "type": "shore",
  "shore": "european",
  "regionId": "avrupa",
  "regionGroup": "bosporus_core",
  "district": "Beşiktaş",
  "description": "Boğaz'ın en popüler mera hattı",
  "pelagicCorridor": true,
  "urbanCrowdRisk": "high",
  "primarySpecies": ["levrek","cinekop","istavrit","karagoz"],
  "primaryTechniques": ["lrf","shore_jig","yemli_dip"],
  "techniqueBias": ["lrf","shore_jig"],
  "features": ["kayalık","akıntılı","gece_uygun","aydınlatmalı"],
  "depth": "medium",
  "currentExposure": "high",
  "windExposure": {
    "onshoreDirsDeg": [180, 225],
    "offshoreDirsDeg": [0, 45],
    "shelterScore0to1": 0.4
  },
  "specialRules": ["bebek_night_levrek"]
}
```

#### Spots Dataset (spots.json — 16 Mera)

```json
[
  {
    "id": "tarabya", "name": "Tarabya",
    "lat": 41.1297, "lng": 29.0534, "accuracy": "approx",
    "shore": "european", "regionId": "avrupa", "regionGroup": "bosporus_core",
    "pelagicCorridor": false, "urbanCrowdRisk": "low",
    "techniqueBias": ["yemli_dip", "capari"],
    "windExposure": {"onshoreDirsDeg": [0,45], "offshoreDirsDeg": [180,225], "shelterScore0to1": 0.6}
  },
  {
    "id": "emirgan", "name": "Emirgan",
    "lat": 41.1073, "lng": 29.0556, "accuracy": "approx",
    "shore": "european", "regionId": "avrupa", "regionGroup": "bosporus_core",
    "pelagicCorridor": true, "urbanCrowdRisk": "medium",
    "techniqueBias": ["lrf", "yemli_dip"],
    "windExposure": {"onshoreDirsDeg": [45,90], "offshoreDirsDeg": [225,270], "shelterScore0to1": 0.5}
  },
  {
    "id": "asiyan", "name": "Aşiyan",
    "lat": 41.0854, "lng": 29.0497, "accuracy": "approx",
    "shore": "european", "regionId": "avrupa", "regionGroup": "bosporus_core",
    "pelagicCorridor": true, "urbanCrowdRisk": "low",
    "techniqueBias": ["lrf", "shore_jig"],
    "windExposure": {"onshoreDirsDeg": [180,225], "offshoreDirsDeg": [0,45], "shelterScore0to1": 0.3}
  },
  {
    "id": "bebek", "name": "Bebek",
    "lat": 41.0764, "lng": 29.0434, "accuracy": "approx",
    "shore": "european", "regionId": "avrupa", "regionGroup": "bosporus_core",
    "pelagicCorridor": true, "urbanCrowdRisk": "high",
    "techniqueBias": ["lrf", "shore_jig"],
    "windExposure": {"onshoreDirsDeg": [180,225], "offshoreDirsDeg": [0,45], "shelterScore0to1": 0.4}
  },
  {
    "id": "arnavutkoy", "name": "Arnavutköy",
    "lat": 41.0687, "lng": 29.0376, "accuracy": "approx",
    "shore": "european", "regionId": "avrupa", "regionGroup": "bosporus_core",
    "pelagicCorridor": true, "urbanCrowdRisk": "medium",
    "techniqueBias": ["spin", "kursun_arkasi"],
    "windExposure": {"onshoreDirsDeg": [180,225], "offshoreDirsDeg": [0,45], "shelterScore0to1": 0.5}
  },
  {
    "id": "rumeli_hisari", "name": "Rumeli Hisarı",
    "lat": 41.0848, "lng": 29.0564, "accuracy": "approx",
    "shore": "european", "regionId": "avrupa", "regionGroup": "bosporus_core",
    "pelagicCorridor": true, "urbanCrowdRisk": "medium",
    "techniqueBias": ["spin", "shore_jig"],
    "windExposure": {"onshoreDirsDeg": [45,90], "offshoreDirsDeg": [225,270], "shelterScore0to1": 0.3}
  },
  {
    "id": "boyacikoy", "name": "Boyacıköy",
    "lat": 41.0919, "lng": 29.0542, "accuracy": "approx",
    "shore": "european", "regionId": "avrupa", "regionGroup": "bosporus_core",
    "pelagicCorridor": false, "urbanCrowdRisk": "low",
    "techniqueBias": ["yemli_dip", "lrf"],
    "windExposure": {"onshoreDirsDeg": [45,90], "offshoreDirsDeg": [225,270], "shelterScore0to1": 0.6}
  },
  {
    "id": "baltalimani", "name": "Baltalimanı",
    "lat": 41.0975, "lng": 29.0522, "accuracy": "approx",
    "shore": "european", "regionId": "avrupa", "regionGroup": "bosporus_core",
    "pelagicCorridor": true, "urbanCrowdRisk": "low",
    "techniqueBias": ["lrf", "yemli_dip"],
    "windExposure": {"onshoreDirsDeg": [45,90], "offshoreDirsDeg": [225,270], "shelterScore0to1": 0.4}
  },
  {
    "id": "sarayburnu", "name": "Sarayburnu",
    "lat": 41.0047, "lng": 28.9836, "accuracy": "approx",
    "shore": "european", "regionId": "city_belt", "regionGroup": "city_belt",
    "pelagicCorridor": true, "urbanCrowdRisk": "high",
    "techniqueBias": ["capari", "spin"],
    "windExposure": {"onshoreDirsDeg": [180,225], "offshoreDirsDeg": [0,45], "shelterScore0to1": 0.3}
  },
  {
    "id": "karakoy", "name": "Karaköy",
    "lat": 41.0222, "lng": 28.9769, "accuracy": "approx",
    "shore": "european", "regionId": "city_belt", "regionGroup": "city_belt",
    "pelagicCorridor": false, "urbanCrowdRisk": "high",
    "techniqueBias": ["yemli_dip", "capari"],
    "windExposure": {"onshoreDirsDeg": [0,45], "offshoreDirsDeg": [180,225], "shelterScore0to1": 0.7}
  },
  {
    "id": "eminonu", "name": "Eminönü",
    "lat": 41.0176, "lng": 28.9686, "accuracy": "approx",
    "shore": "european", "regionId": "city_belt", "regionGroup": "city_belt",
    "pelagicCorridor": false, "urbanCrowdRisk": "high",
    "techniqueBias": ["yemli_dip", "capari"],
    "windExposure": {"onshoreDirsDeg": [0,45], "offshoreDirsDeg": [180,225], "shelterScore0to1": 0.7}
  },
  {
    "id": "galata", "name": "Galata Köprüsü",
    "lat": 41.0201, "lng": 28.9734, "accuracy": "approx",
    "shore": "european", "regionId": "city_belt", "regionGroup": "city_belt",
    "pelagicCorridor": false, "urbanCrowdRisk": "high",
    "techniqueBias": ["yemli_dip", "capari"],
    "windExposure": {"onshoreDirsDeg": [], "offshoreDirsDeg": [], "shelterScore0to1": 0.9}
  },
  {
    "id": "kandilli", "name": "Kandilli-Çubuklu",
    "lat": 41.0673, "lng": 29.0561, "accuracy": "approx",
    "shore": "anatolian", "regionId": "anadolu", "regionGroup": "bosporus_core",
    "pelagicCorridor": true, "urbanCrowdRisk": "low",
    "techniqueBias": ["spin", "kursun_arkasi"],
    "windExposure": {"onshoreDirsDeg": [0,45], "offshoreDirsDeg": [180,225], "shelterScore0to1": 0.3}
  },
  {
    "id": "uskudar", "name": "Üsküdar",
    "lat": 41.0267, "lng": 29.0144, "accuracy": "approx",
    "shore": "anatolian", "regionId": "anadolu", "regionGroup": "bosporus_core",
    "pelagicCorridor": false, "urbanCrowdRisk": "high",
    "techniqueBias": ["yemli_dip", "capari"],
    "windExposure": {"onshoreDirsDeg": [180,225], "offshoreDirsDeg": [0,45], "shelterScore0to1": 0.5}
  },
  {
    "id": "beykoz", "name": "Beykoz",
    "lat": 41.1297, "lng": 29.0961, "accuracy": "approx",
    "shore": "anatolian", "regionId": "anadolu", "regionGroup": "bosporus_core",
    "pelagicCorridor": true, "urbanCrowdRisk": "low",
    "techniqueBias": ["lrf", "yemli_dip"],
    "windExposure": {"onshoreDirsDeg": [0,45], "offshoreDirsDeg": [180,225], "shelterScore0to1": 0.4}
  },
  {
    "id": "selvi", "name": "Selvi Noktası",
    "lat": 41.1100, "lng": 29.0800, "accuracy": "approx",
    "shore": "anatolian", "regionId": "anadolu", "regionGroup": "bosporus_core",
    "pelagicCorridor": true, "urbanCrowdRisk": "low",
    "techniqueBias": ["spin", "kursun_arkasi"],
    "windExposure": {"onshoreDirsDeg": [0,45], "offshoreDirsDeg": [180,225], "shelterScore0to1": 0.3}
  }
]
```

> Tüm koordinatlar `accuracy:"approx"`. Production öncesi GPS ile doğrulanmalı.

#### v1.3 Optional Spot Fields
Spots may include these additional fields (all Optional with safe defaults in code):
```json
{
  "techniqueSuitability": {"lrf": 0.8, "yemli_dip": 0.9},
  "windLimitsByTechnique": {"lrf": 15, "spin": 25},
  "corridorPotential": 0.7,
  "shelteredFrom": ["NE", "N"],
  "windExposureMap": {"NE": "favorable", "SW": "hostile"},
  "seasonalHints": {"palamut": {"peakMonths": [8,9,10], "strength": 0.9}}
}
```
Code handles missing fields via `Optional[...] = None` defaults.

### Config Loading (v2.0)
Açılışta `app/catalog.py::load_catalog()` tüm statik veriyi yükler ve değişmez bir `Catalog` nesnesine koyar
(`app.state.catalog`; router'lara `CatalogDep` ile enjekte edilir):
- `spots.json`, `species.json`, `techniques.json` → Pydantic doğrulaması
- `rules.yaml` → JSON Schema doğrulaması (geçersiz → uygulama açılmaz)
- `scoring_config.yaml`, `seasonality.yaml` → tüm tür anahtarları `SpeciesId` enum'unda olmalı, aksi halde fail-fast
- Tekrarlayan mera kimliği → fail-fast

## Veritabanı Şeması (SQLModel, v2.0)

> v1.x'teki Firestore koleksiyonları (`scores`, `decisions`, `reports`) kaldırıldı.
> Şema **Alembic** göçleriyle yönetilir (`backend/app/migrations/versions/`); uygulama açılışta `upgrade head` çalıştırır.
> Zamanlar her zaman UTC saklanır (`UTCDateTime`).
>
> - Postgres'te göç, işlem düzeyinde bir advisory lock altında çalışır: aynı anda açılan iki örnek çakışmaz.
> - Göç sisteminden önce kurulmuş veritabanı (tablolar var, `alembic_version` yok) temel sürüm `0001`'e damgalanır; veri korunur.
> - Yeni göç: `cd backend && alembic revision --autogenerate -m "açıklama"` → dosyayı gözden geçirip commit edin.
> - Production'da göç, havuzsuz bağlantı (`DATABASE_URL_UNPOOLED`) üzerinden çalışır.

```
users 1 ──── N catch_reports      (misafir raporlarında user_id NULL)
users 1 ──── N favorite_spots     (kullanıcı silinirse CASCADE)
cache_entries                      (son deniz ölçümü, 3 saat TTL)
daily_snapshots                    (günlük karar arşivi, UNIQUE(date, kind))
```

### `users`
| Alan | Tip | Not |
|---|---|---|
| id | int PK | |
| email | str, UNIQUE, index | küçük harfe çevrilerek saklanır |
| display_name | str(80) | |
| hashed_password | str | Argon2id (pwdlib) |
| is_active | bool | |
| created_at | timestamptz | |

### `catch_reports`
| Alan | Tip | Not |
|---|---|---|
| id | str(32) PK | uuid4 hex |
| identity_type | `user` \| `guest` | |
| owner_id | str(64) | kullanıcı no (metin) ya da misafir kimliği |
| user_id | int FK → users.id, NULL | ON DELETE SET NULL |
| display_name | str(80) | |
| spot_id, species, technique | str | enum değerleri |
| quantity | int (1–100) | |
| avg_size | str | `\d+cm` |
| bait, notes, photo_url | str, NULL | |
| timestamp, created_at, updated_at | timestamptz | |
| verified | bool | |

İndeksler: `(spot_id, timestamp)` — topluluk sinyalleri; `(identity_type, owner_id, timestamp)` — "raporlarım".

### `favorite_spots`
Bileşik PK `(user_id, spot_id)`, `created_at`.

### `cache_entries`
`key` PK, `value` JSON, `updated_at`.

### `daily_snapshots`
`id` PK, `date` (YYYY-MM-DD, İstanbul), `kind` (`decision`), `payload` JSON (tam Decision Output), `generated_at`.

## Enum Tanımları (Canonical)
```typescript
type SpeciesId = "istavrit"|"cinekop"|"sarikanat"|"palamut"|"karagoz"|"lufer"|"levrek"|"kolyoz"|"mirmir"
type TechniqueId = "capari"|"kursun_arkasi"|"spin"|"lrf"|"surf"|"yemli_dip"|"shore_jig"
type Shore = "european"|"anatolian"
type RegionId = "anadolu"|"avrupa"|"city_belt"
type RegionGroup = "bosporus_core"|"city_belt"|"marmara_kıyı"
type SpeciesMode = "chasing"|"selective"|"holding"
type DataQuality = "live"|"cached"|"fallback"
type PressureTrend = "falling"|"rising"|"stable"
type DataSourceStatus = "ok"|"cached"|"fallback"|"error"
type SeasonStatus = "peak"|"shoulder"|"active"|"off"|"closed"  // "off" = off-season (v1.3.1), "closed" = legacy
type CrowdRisk = "low"|"medium"|"high"
type CoordAccuracy = "approx"|"verified"
type WindCardinal = "N"|"NE"|"E"|"SE"|"S"|"SW"|"W"|"NW"
```

## Data Source Policy
| Param | Provider | Fallback | TTL |
|-------|----------|----------|-----|
| pressure, wind, airTemp, cloud | Open-Meteo (geçici hatada 3 deneme) | Son başarılı ölçüm (DB, `dataQuality=cached`) → varsayılan değerler | 3h |
| seaTemp, wave | Open-Meteo Marine (Stormglass anahtarı varsa önce o; geçici hatada 3 deneme) | Son ölçüm (DB) → MONTHLY_SEA_TEMP | 3h |
| solunar | ephem | N/A | 24h |

ASLA skor üretimi atlanmaz. Fallback kullanılır, `dataQuality` buna göre set edilir.

**Geçici hatalar (v2.2.1).** Open-Meteo istekleri `app/utils/http.py::get_json_with_retry` ile yapılır:
bağlantı/zaman aşımı hataları ve 429/5xx yanıtlar 0,4 sn ve 1,2 sn beklemelerle iki kez yeniden denenir;
diğer 4xx yanıtlar hemen hata sayılır. Bellek içi hava önbelleği canlı veriyi 10 dk, canlı olmayan sonucu
yalnızca 60 sn tutar; böylece sağlayıcı döner dönmez gerçek veriye geçilir. Görünüm (`/decision/outlook`)
deniz tahmini eksikken 2 dk, tamken 30 dk önbellekte kalır.
