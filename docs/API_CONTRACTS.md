# API_CONTRACTS.md — FishCast API

> Contract Version: 1.7.0 | API 2.2.0 | 2026-12-08
>
> Canlı, her zaman güncel şema: `GET /openapi.json` · Swagger: `/docs` · ReDoc: `/redoc`

## Base
- Dev: `http://localhost:8000/api/v1`
- Prod: `https://fishcast-api.vercel.app/api/v1` (Vercel, Frankfurt) · Swagger: https://fishcast-api.vercel.app/docs
- Auth: `Authorization: Bearer <access_token>` — `POST /auth/token` ile alınan JWT (Firebase kaldırıldı)
- Misafir modu: `X-Guest-Id: <id>` ve isteğe bağlı `X-Guest-Name: <url-encoded ad>`
- Her yanıtta: `X-Request-ID`, `X-Process-Time-Ms`, uç tipine göre `Cache-Control`, güvenlik başlıkları
  (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`)

## v1.7.0 değişiklikleri (API 2.2.0)
Yalnızca **ekleme** yönlüdür; 1.6.0 istemcileri değişiklik gerektirmez. Skor **değerleri** değişir.
- **Mera uyumu:** `speciesScores[].breakdown.spotFit` (tam sayı, −8..+8) ve `speciesScores[].spotFitReasonsTR`
  (en çok 4 gerekçe; puan 0 ise boş dizi). Puan tür skoruna eklenir. Ayrıntı: `SCORING_ENGINE.md § Mera Uyumu`.
- **`overallScore` anlamı:** sezonu açık türlerden en yüksek skorlu ilk **3** türün ortalaması
  (eskiden bütün türlerin ortalaması). Alanın tipi ve aralığı (0–100 tam sayı) aynıdır.
- **`whyTR`:** hedef türlerden biri merada ortalamanın üstündeyse `"<Tür> için uygun mera: <neden>, <neden>"` satırı gelir.
- **Tutarlılık:** aynı mera ve türün skoru `/decision/today` ile `/scores/spot/{spotId}` arasında aynıdır
  (skor uçları artık aynı gün ışığı ve su kütlesi bağlamını kullanır).

## v1.6.0 değişiklikleri (API 2.1.0)
Yalnızca **ekleme** yönlüdür; 1.5.0 istemcileri değişiklik gerektirmez.
- **Yeni uçlar:** `GET /decision/outlook` (§18), `GET /reports/user/stats` (§19), `GET /stats/community` (§20).
- **Deniz verisi canlı:** `seaTempC` ve `waveHeightM` Open-Meteo Marine'den gelir; `daySummary.dataQuality` olağan durumda `live`.
- **Gerçek aralıklar:** `daySummary.windSpeedKmhMin/Max` ve `airTempCMin/Max` saatlik tahminin gerçek min/maks değerleridir (eskiden anlık değer ± sabit pay).
- Her yanıta güvenlik başlıkları eklendi.

## v1.5.0 değişiklikleri (API 2.0.0)
- **Kimlik doğrulama:** Firebase ID token yerine FastAPI-native OAuth2 parola akışı + JWT (HS256, 7 gün).
- **Rapor sahipliği:** `identityType` artık `"user" | "guest"` (eskiden `"firebase" | "guest"`).
  Geçersiz/süresi dolmuş token gönderilirse istek misafire düşmez, **401** döner.
- **Yeni uçlar:** `/auth/register`, `/auth/token`, `/users/me` (GET/PATCH), `/users/me/favorites`,
  `/reports/{id}` (GET/PATCH/DELETE), `/reports/live` (SSE), `/decision/history`.
- `/reports/user` sayfalı: `?limit=1..100&offset=0`, yanıtta `limit`, `offset`, `totalCount` (toplam).
- Karar ve skor çıktılarının şekli değişmedi; isteğe bağlı alanlar (`traceLevelRequested` vb.) yoksa `null` değil, **hiç gönderilmez**.
- `/health` yanıtına `database` alanı, `/_meta` yanıtına `environment` ve `databaseBackend` eklendi; `firestoreWritten` → `snapshotsWritten`.

---

## MAP vs ARRAY Transform (TEK KAYNAK)

Skor motoru `speciesScores`'u bir **MAP** olarak üretir (key: speciesId). API'de **ARRAY** olarak döner.

**Transform kuralı (API layer'da uygulanır):**
1. MAP → entries → array
2. Sort: score DESC, speciesId ASC (tie-break)
3. Her entry'ye `speciesId` ve `speciesNameTR` inject

Bu kural burada TEK YERDE tanımlıdır. Diğer dosyalar buraya referans verir.

---

## Endpoints

### 1. GET `/health` — Public
```json
{"status":"ok","engineVersion":"1.0.0","rulesetVersion":"20260223.1","rulesCount":31}
```

### 2. GET `/decision/today` — Public (DECISION OUTPUT v1)

**Query params:**
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `traceLevel` | `"none"\|"minimal"\|"full"` | `"none"` | Trace detail in spot scores |

**Response includes `health` block (always present, v1.3.2 enhanced):**
```json
"health": {
  "status": "good"|"degraded"|"bad",
  "reasonsCode": [],
  "reasonsTR": [],
  "reasons": [],
  "normalized": { "windSpeedKmhRaw": 12.0, "windCardinalDerived": "NE", "pressureTrendDerived": "stable" }
}
```

**Reason codes (v1.3.2):** `data_quality_fallback`, `data_quality_cached`, `provider_issue`, `missing_sea_temp`, `missing_wave_height`.

**Trace guard (v1.3.2):** When `ALLOW_TRACE_FULL=false` (default), `traceLevel=full` is downgraded to `minimal`. Meta includes `traceLevelRequested` / `traceLevelApplied` when downgraded.

```json
{
  "meta": {
    "contractVersion": "1.3",
    "generatedAt": "2026-02-19T06:00:00Z",
    "timezone": "Europe/Istanbul"
  },
  "daySummary": {
    "windSpeedKmhMin": 8,
    "windSpeedKmhMax": 15,
    "windDirDeg": 45,
    "windDirectionTR": "poyraz",
    "pressureHpa": 1018,
    "pressureChange3hHpa": -1.5,
    "pressureTrend": "falling",
    "airTempCMin": 10,
    "airTempCMax": 16,
    "seaTempC": 12.5,
    "cloudCoverPct": 45,
    "waveHeightM": 0.4,
    "dataQuality": "live",
    "dataIssues": []
  },
  "bestWindows": [
    {
      "startLocal": "06:30",
      "endLocal": "08:30",
      "score0to100": 88,
      "confidence0to1": 0.82,
      "reasonsTR": [
        "Major solunar periyodu",
        "Basınç düşüşü aktiviteyi artırır"
      ]
    },
    {
      "startLocal": "16:00",
      "endLocal": "19:00",
      "score0to100": 82,
      "confidence0to1": 0.75,
      "reasonsTR": [
        "Minor solunar yaklaşıyor",
        "İstavrit akşam patlaması"
      ]
    }
  ],
  "regions": [
    {
      "regionId": "avrupa",
      "recommendedSpot": {
        "spotId": "arnavutkoy",
        "nameTR": "Arnavutköy",
        "spotWindBandKmhMin": 5,
        "spotWindBandKmhMax": 25,
        "whyTR": [
          "Pelajik koridorda — göçmen türler geçişte",
          "Poyraz hafif — Avrupa yakası korunaklı",
          "Basınç düşüşü çinekopu aktifleştiriyor"
        ],
        "targets": [
          {
            "speciesId": "cinekop",
            "speciesNameTR": "Çinekop",
            "score0to100": 82,
            "confidence0to1": 0.78,
            "mode": "selective",
            "bestWindowIndex": 1
          },
          {
            "speciesId": "istavrit",
            "speciesNameTR": "İstavrit",
            "score0to100": 75,
            "confidence0to1": 0.65,
            "mode": "chasing",
            "bestWindowIndex": 0
          }
        ],
        "recommendedTechniques": [
          {"techniqueId": "kursun_arkasi", "techniqueNameTR": "Kurşun Arkası", "setupHintTR": "Taze istavrit fileto ile"},
          {"techniqueId": "yemli_dip", "techniqueNameTR": "Yemli Dip", "setupHintTR": null}
        ],
        "avoidTechniques": [
          {"techniqueId": "spin", "techniqueNameTR": "Spin", "reasonTR": "Çinekop bugün seçici — lure verimsiz"}
        ],
        "reportSignals24h": {
          "totalReports": 8,
          "techniqueCounts": {"kursun_arkasi": 4, "yemli_dip": 3, "spin": 1},
          "naturalBaitBias": true,
          "notesTR": ["Son 24h: doğal yem 7/8 raporda tercih edilmiş"]
        }
      }
    },
    {
      "regionId": "anadolu",
      "recommendedSpot": {
        "spotId": "kandilli",
        "nameTR": "Kandilli-Çubuklu",
        "spotWindBandKmhMin": 5,
        "spotWindBandKmhMax": 20,
        "whyTR": [
          "Poyraz Anadolu'yu etkiliyor — dikkatli ol",
          "Kandilli pelajik koridor üzerinde"
        ],
        "targets": [
          {
            "speciesId": "istavrit",
            "speciesNameTR": "İstavrit",
            "score0to100": 68,
            "confidence0to1": 0.55,
            "mode": "chasing",
            "bestWindowIndex": 0
          }
        ],
        "recommendedTechniques": [
          {"techniqueId": "capari", "techniqueNameTR": "Çapari", "setupHintTR": "150g sinker"}
        ],
        "avoidTechniques": [],
        "reportSignals24h": null
      }
    },
    {
      "regionId": "city_belt",
      "recommendedSpot": {
        "spotId": "galata",
        "nameTR": "Galata Köprüsü",
        "spotWindBandKmhMin": 0,
        "spotWindBandKmhMax": 30,
        "whyTR": [
          "Rüzgardan korunaklı",
          "Çapari ile istavrit garantili"
        ],
        "targets": [
          {
            "speciesId": "istavrit",
            "speciesNameTR": "İstavrit",
            "score0to100": 70,
            "confidence0to1": 0.60,
            "mode": "chasing",
            "bestWindowIndex": 1
          }
        ],
        "recommendedTechniques": [
          {"techniqueId": "capari", "techniqueNameTR": "Çapari", "setupHintTR": null},
          {"techniqueId": "yemli_dip", "techniqueNameTR": "Yemli Dip", "setupHintTR": null}
        ],
        "avoidTechniques": [],
        "reportSignals24h": null
      }
    }
  ],
  "noGo": {
    "isNoGo": false,
    "reasonsTR": [],
    "shelteredExceptions": [
      {
        "spotId": "bebek",
        "allowedTechniques": ["lrf"],
        "warningLevel": "severe",
        "messageTR": "Bebek korunaklı — sadece LRF, dikkatli ol!"
      }
    ]
  }
}
```

> **dataQuality:** Enum `"live"|"cached"|"fallback"`. Issues in `dataIssues[]`.
> **bestWindowIndex:** 0-based index into `bestWindows[]`. null if no specific window.
> **noGo:** Object `{isNoGo, reasonsTR[], shelteredExceptions[]}`. Tek kaynak: rule engine.
> **shelteredExceptions (v1.3):** Only present when `isNoGo=true`. Lists sheltered spots where limited fishing is possible.
> **reportSignals24h:** null if no reports in 24h. Present only when data exists.
> **mode:** `"chasing"|"selective"|"holding"`. Affects technique ranking, not safety.

### 3. GET `/scores/today` — Public
Harita pini için tüm mera özetleri. (Schema unchanged from v1.1, `mode` field added per species.)
v1.7.0: `overallScore` en iyi 3 türün ortalamasıdır ve mera uyumu sayesinde sakin havada da meradan meraya değişir.

### 4. GET `/scores/spot/{spotId}` — Public
Detay skoru. speciesScores as ARRAY (see § MAP vs ARRAY Transform above).

**Query params:** `traceLevel` (`"none"|"minimal"|"full"`, default `"none"`) — controls trace detail in response.

`speciesScores` öğesi (v1.7.0, kısaltılmış):
```json
{"speciesId":"cinekop","speciesNameTR":"Çinekop","score0to100":82,"mode":"chasing",
 "breakdown":{"pressure":1.0,"wind":0.9,"seaTemp":0.45,"solunar":0.3,"time":0.6,
              "seasonAdjustment":12.0,"seasonMultiplier":1.0,"rulesBonus":0.0,"spotFit":2},
 "spotFitReasonsTR":["Bu meranın ana türlerinden","Güçlü akıntı","Pelajik geçiş hattı"]}
```
- `score0to100 = clamp(0, 100, round(ağırlıklı_toplam × 100 + seasonAdjustment) + rulesBonus + spotFit)`.
- `spotFit` türün İstanbul ortalamasına göre **göreli** puandır: artı, meranın o tür için ortalamadan iyi olduğunu söyler.
- `spotFitReasonsTR` puanın yönünü açıklar (artı puanda olumlu, eksi puanda olumsuz özellikler).

### 5. GET `/spots` — Public
### 6. POST `/reports` — Auth (photoUrl only, no base64)

Kimlik: JWT ya da misafir başlıkları (ikisi de yoksa **401**). Hız sınırı: 20 istek/dk/IP (**429** + `Retry-After`).
`photoUrl` yalnızca `https://` adresi olabilir (base64 yasak). Yanıt **201**:
```json
{"id":"c05a86…","spotId":"bebek","species":"istavrit","identityType":"user","timestamp":"2026-12-08T11:49:08Z","message":"Rapor başarıyla kaydedildi"}
```

### 7. GET `/reports/spot/{spotId}` — Public: aggregate / Auth: own reports (v1.4.1)

**Public (no auth):** Returns aggregate-only summary for last 24h. No raw per-report data exposed.

```json
{
  "spotId": "tarabya",
  "spotName": "Tarabya",
  "period": "24h",
  "totalReports": 12,
  "speciesCounts": {"istavrit": 35, "cinekop": 8},
  "techniqueCounts": {"capari": 7, "kursun_arkasi": 3, "yemli_dip": 2}
}
```

**Auth:** Returns authenticated user's own raw reports for this spot.

```json
{
  "spotId": "tarabya",
  "spotName": "Tarabya",
  "reports": [...],
  "totalCount": 5
}
```

### 8. GET `/reports/user` — Auth (v1.4.0)

Returns the authenticated user's own catch reports, newest first.

**Headers:** `Authorization: Bearer <access_token>` ya da `X-Guest-Id` (biri zorunlu)
**Query:** `limit` (1–100, varsayılan 50), `offset` (≥0)

**Response:**
```json
{
  "userId": "1", "identityType": "user", "displayName": "Kıyı Avcısı",
  "totalCount": 12, "limit": 50, "offset": 0,
  "reports": [
    {
      "spotId": "tarabya",
      "species": "istavrit",
      "quantity": 5,
      "avgSize": "20cm",
      "technique": "capari",
      "notes": null,
      "timestamp": "2026-02-22T10:30:00Z"
    }
  ]
}
```
**Errors:** 401 (no/invalid token).

### 9. GET `/species` — Public
### 10. GET `/techniques` — Public

### 11. GET `/_meta` — Public (v1.4.2 enhanced)

Deploy guard endpoint. Returns runtime configuration for CI/CD verification.

```json
{
  "offlineMode": false,
  "allowTraceFull": false,
  "rulesetVersion": "20260223.1",
  "rulesCount": 31,
  "activeRulesCount": 28,
  "disabledRulesCount": 3,
  "disabledRuleIds": ["post_poyraz_migration", "after_rain_bonus", "strong_current_warning"],
  "dataSourceAvailability": {
    "wind_history_48h": false,
    "rain_data": false,
    "current_speed": false
  },
  "buildSha": "abc123def456"
}
```

Deploy workflow asserts `offlineMode==false` and `allowTraceFull==false` after every production deploy.

**New fields (v1.4.2):**
- `activeRulesCount`: Number of enabled rules
- `disabledRulesCount`: Number of disabled rules (pending data sources)
- `disabledRuleIds`: List of disabled rule IDs for monitoring
- `dataSourceAvailability`: Status of pending data sources

---

### 12. Kimlik doğrulama (v1.5.0)

| Uç | Açıklama |
|---|---|
| `POST /auth/register` | `{"email","password"(≥8),"displayName"}` → **201** `{"id","email","displayName","createdAt"}`; e-posta kayıtlıysa **409**. 5 istek/dk. |
| `POST /auth/token` | Form (`application/x-www-form-urlencoded`): `username`=e-posta, `password` → `{"access_token","token_type":"bearer","expires_in"}`. Hatalı giriş **401** (e-postanın kayıtlı olup olmadığı sızdırılmaz). 10 istek/dk. |
| `GET /users/me` | Profil. |
| `PATCH /users/me` | `{"displayName"?, "currentPassword"?, "newPassword"?}` — parola değişikliği mevcut parolayı ister (**400**). |
| `DELETE /users/me` | **204** — hesap, favoriler ve kullanıcının tüm raporları kalıcı silinir. |

### 13. Favori meralar (v1.5.0, giriş gerekir)
| Uç | Açıklama |
|---|---|
| `GET /users/me/favorites` | `[{"spotId","spotName","regionId","createdAt"}]` (yeniden eskiye) |
| `PUT /users/me/favorites/{spotId}` | İdempotent: **201** eklendi / **200** zaten vardı; bilinmeyen mera **404** |
| `DELETE /users/me/favorites/{spotId}` | **204**; favoride değilse **404** |

### 14. Rapor CRUD (v1.5.0, yalnızca sahibi)
| Uç | Açıklama |
|---|---|
| `GET /reports/{id}` | Tam rapor (`spotNameTR` dahil) |
| `PATCH /reports/{id}` | Kısmi güncelleme: `species`, `quantity`, `avgSize`, `technique`, `bait`, `notes`. Zorunlu alanlar `null` yapılamaz (**422**). `updatedAt` dolar. |
| `DELETE /reports/{id}` | **204** |

Başkasının raporu için **404** döner (403 değil): raporun varlığı da sızdırılmaz.

### 15. GET `/reports/live` — Public, Server-Sent Events (v1.5.0)
`Content-Type: text/event-stream`. Olaylar:
```
event: ready
data: {"backlog": 1}
retry: 3000

event: report
id: c05a86592b4d4d718ef834c22fd3197a
data: {"id":"c05a86…","spotId":"bebek","spotNameTR":"Bebek","species":"istavrit","quantity":14,"avgSize":"17cm","technique":"lrf","timestamp":"2026-12-08T11:49:08Z"}
```
- İlk bağlantıda son 6 saatin en fazla 20 raporu gönderilir; sonra yeni raporlar yayınlanır.
- Kişi bilgisi (kullanıcı, ad, not) **yayınlanmaz**.
- Bağlantı ~4 dk sonra kapanır; tarayıcı `Last-Event-ID` ile kaldığı yerden devam eder. Boşta kalan bağlantıya FastAPI periyodik keep-alive yorumu gönderir.

### 16. GET `/decision/history` — Public (v1.5.0)
`?limit=1..60` (varsayılan 14). Cron ile arşivlenen günlerin özeti:
```json
[{"date":"2026-12-08","generatedAt":"…","dataQuality":"live","isNoGo":false,
  "regions":[{"regionId":"avrupa","spotId":"tarabya","nameTR":"Tarabya","topSpeciesId":"istavrit","topScore0to100":82}]}]
```

### 17. POST|GET `/internal/calculate-scores` — İç uç
`X-Internal-Secret: <INTERNAL_SECRET>` ya da `Authorization: Bearer <INTERNAL_SECRET>` (Vercel Cron, GET).
INTERNAL_SECRET tanımlı değilse yalnızca production dışında serbest. Yanıt:
`{"status":"completed","date","spotsProcessed":16,"snapshotsWritten":1,"dataQuality","dataIssues"}`

### 18. GET `/decision/outlook` — Public (v1.6.0)
`?days=1..5` (varsayılan 3). Yarından başlayarak her gün için üç dilimde (07:00, 13:00, 19:00 İstanbul)
günün kararını üreten **aynı motor** saatlik hava + deniz tahminiyle çalışır.
```json
{"meta":{"contractVersion":"1.6.0","generatedAt":"2026-12-08T15:22:49Z","timezone":"Europe/Istanbul"},
 "days":[{"date":"2026-12-09","status":"go","bestSlot":"aksam","confidence0to1":0.8,
   "windSpeedKmhMin":10,"windSpeedKmhMax":15,"airTempCMin":14,"airTempCMax":17,
   "dataQuality":"live","dataIssues":[],
   "slots":[{"slot":"sabah","labelTR":"Sabah","timeLocal":"07:00","isNoGo":false,"reasonsTR":[],
     "lead":{"spotId":"emirgan","nameTR":"Emirgan","regionId":"avrupa","speciesId":"istavrit",
             "speciesNameTR":"İstavrit","score0to100":81,"techniqueId":"yemli_dip","techniqueNameTR":"Yemli Dip"},
     "windSpeedKmh":10.3,"windDirectionTR":"poyraz","airTempC":13.8,"seaTempC":11.0}]}]}
```
- `status`: `go` (en iyi dilimin skoru ≥ 70) · `marginal` · `nogo` (tüm dilimler NO-GO; `bestSlot` = `null`).
- `slot`: `sabah` | `ogle` | `aksam`. NO-GO dilimde `lead` = `null`, neden `reasonsTR` içindedir.
- `confidence0to1`: yarın 0.80, sonraki her gün 0.12 azalır (sezgisel gösterge; bilimsel iddia değildir).
- Aralıklar gündüz saatlerini (06–21) kapsar. Topluluk sinyalleri tahmine **katılmaz** (gelecekte rapor yoktur).
- Sunucuda 30 dk önbellek, `Cache-Control: public, max-age=600`. Hava tahmini alınamazsa **503**
  (`{"detail": …}`); deniz tahmini alınamazsa aylık ortalama kullanılır ve `dataQuality` = `fallback` olur.

### 19. GET `/reports/user/stats` — Kimlik gerekir (JWT ya da `X-Guest-Id`) (v1.6.0)
Kişinin av günlüğü özeti. Toplamlar veritabanında hesaplanır.
```json
{"totalReports":2,"totalFish":16,"activeDays":1,"largestAvgSizeCm":21,
 "firstReportAt":"2026-12-08T15:22:49Z","lastReportAt":"2026-12-08T15:22:49Z",
 "speciesCounts":{"istavrit":12,"cinekop":4},"techniqueCounts":{"lrf":1,"yemli_dip":1},
 "topSpots":[{"spotId":"bebek","spotNameTR":"Bebek","reports":1,"fish":12}]}
```
- `speciesCounts` balık adedi, `techniqueCounts` rapor adedi sayar. Rapor yoksa sayılar `0`, tarihler ve `largestAvgSizeCm` `null`.
- Kimlik yoksa **401**.

### 20. GET `/stats/community` — Public (v1.6.0)
`?days=1..30` (varsayılan 7, bugün dahil). Anonim topluluk özeti; yanıtta kişi bilgisi yoktur.
```json
{"periodDays":7,"totalReports":2,"totalFish":16,"activeSpots":2,
 "speciesCounts":{"istavrit":12,"cinekop":4},"techniqueCounts":{"lrf":1,"yemli_dip":1},
 "topSpots":[{"spotId":"bebek","spotNameTR":"Bebek","reports":1,"fish":12}],
 "daily":[{"date":"2026-12-07","reports":0,"fish":0},{"date":"2026-12-08","reports":2,"fish":16}]}
```
- `daily` her zaman `periodDays` uzunluğundadır (raporsuz günler `0` ile gelir), eskiden yeniye sıralıdır; günler İstanbul saatine göredir.
- `topSpots` en fazla 5 mera.

## Canonical Types — Zod (Frontend)

```typescript
import { z } from "zod";

// ENUMS
export const SpeciesId = z.enum(["istavrit","cinekop","sarikanat","palamut","karagoz","lufer","levrek","kolyoz","mirmir"]);
export const TechniqueId = z.enum(["capari","kursun_arkasi","spin","lrf","surf","yemli_dip","shore_jig"]);
export const BaitId = z.enum(["istavrit_fileto","krace_fileto","hamsi_fileto","karides","midye","deniz_kurdu","boru_kurdu","mamun"]);
export const Shore = z.enum(["european","anatolian"]);
export const RegionId = z.enum(["anadolu","avrupa","city_belt"]);
export const SpeciesMode = z.enum(["chasing","selective","holding"]);
export const DataQuality = z.enum(["live","cached","fallback"]);
export const PressureTrend = z.enum(["falling","rising","stable"]);
export const SeasonStatus = z.enum(["peak","shoulder","active","off","closed"]); // "off" = off-season (v1.3.1)
export const CoordAccuracy = z.enum(["approx","verified"]);

// DECISION OUTPUT
export const DecisionMeta = z.object({
  contractVersion: z.string(),
  generatedAt: z.string(),
  timezone: z.literal("Europe/Istanbul"),
  traceLevelRequested: z.string().optional(),  // NEW v1.3.2: present when trace downgraded
  traceLevelApplied: z.string().optional(),    // NEW v1.3.2: present when trace downgraded
});

export const DaySummary = z.object({
  windSpeedKmhMin: z.number(), windSpeedKmhMax: z.number(),
  windDirDeg: z.number().min(0).max(359), windDirectionTR: z.string(),
  pressureHpa: z.number(), pressureChange3hHpa: z.number(),
  pressureTrend: PressureTrend,
  airTempCMin: z.number(), airTempCMax: z.number(),
  seaTempC: z.number().nullable(), cloudCoverPct: z.number().nullable(),
  waveHeightM: z.number().nullable(),
  dataQuality: DataQuality, dataIssues: z.array(z.string()),
});

export const BestWindow = z.object({
  startLocal: z.string(), endLocal: z.string(),
  score0to100: z.number().int().min(0).max(100),
  confidence0to1: z.number().min(0).max(1),
  reasonsTR: z.array(z.string()),
});

export const DecisionTarget = z.object({
  speciesId: SpeciesId, speciesNameTR: z.string(),
  score0to100: z.number().int().min(0).max(100),
  confidence0to1: z.number().min(0).max(1),
  mode: SpeciesMode,
  bestWindowIndex: z.number().int().nullable(),
});

export const TechniqueReco = z.object({
  techniqueId: TechniqueId, techniqueNameTR: z.string(),
  setupHintTR: z.string().nullable(),
});

export const AvoidTechnique = z.object({
  techniqueId: TechniqueId, techniqueNameTR: z.string(),
  reasonTR: z.string(),
});

export const ReportSignals = z.object({
  totalReports: z.number().int(),
  techniqueCounts: z.record(z.number()),
  naturalBaitBias: z.boolean(),
  notesTR: z.array(z.string()).optional(),
}).nullable();

export const RecommendedSpot = z.object({
  spotId: z.string(), nameTR: z.string(),
  spotWindBandKmhMin: z.number(), spotWindBandKmhMax: z.number(),
  whyTR: z.array(z.string()),
  targets: z.array(DecisionTarget),
  recommendedTechniques: z.array(TechniqueReco),
  avoidTechniques: z.array(AvoidTechnique),
  reportSignals24h: ReportSignals,
});

export const RegionDecision = z.object({
  regionId: RegionId,
  recommendedSpot: RecommendedSpot,
});

export const ShelteredExceptionEntry = z.object({
  spotId: z.string(),
  allowedTechniques: z.array(z.string()),
  warningLevel: z.string(),
  messageTR: z.string(),
});

export const NoGo = z.object({
  isNoGo: z.boolean(),
  reasonsTR: z.array(z.string()),
  shelteredExceptions: z.array(ShelteredExceptionEntry).optional(),  // NEW v1.3
});

export const HealthBlock = z.object({  // v1.3.1 + v1.3.2 enhanced
  status: z.enum(["good","degraded","bad"]),
  reasonsCode: z.array(z.string()).optional(),  // NEW v1.3.2: machine codes
  reasonsTR: z.array(z.string()).optional(),     // NEW v1.3.2: Turkish text
  reasons: z.array(z.string()).optional(),        // backward compat alias
  normalized: z.object({
    windSpeedKmhRaw: z.number(),
    windCardinalDerived: z.string(),
    pressureTrendDerived: z.string(),
  }),
});

export const DecisionResponse = z.object({
  meta: DecisionMeta,
  daySummary: DaySummary,
  bestWindows: z.array(BestWindow),
  regions: z.array(RegionDecision),
  noGo: NoGo,
  health: HealthBlock.optional(),  // NEW v1.3.1
});

// SCORE TYPES (per-spot detail)
export const SolunarPeriod = z.object({ start: z.string(), end: z.string() });
export const Solunar = z.object({
  majorPeriods: z.array(SolunarPeriod), minorPeriods: z.array(SolunarPeriod),
  moonPhase: z.string(), moonIllumination: z.number(), solunarRating: z.number(),
});

export const ScoreBreakdown = z.object({
  pressure: z.number(), wind: z.number(), seaTemp: z.number(),
  solunar: z.number(), time: z.number(),
  seasonMultiplier: z.number(),  // DEPRECATED v1.3: always 1.0
  seasonAdjustment: z.number().optional(),  // NEW v1.3: additive int
  rulesBonus: z.number(),
  spotFit: z.number().optional(),  // NEW v1.7: mera uyumu puanı (−8..+8)
});

export const SpeciesScore = z.object({
  speciesId: SpeciesId, speciesNameTR: z.string(),
  score0to100: z.number().int(), suppressedByNoGo: z.boolean(),
  bestTime: z.string().nullable(), confidence0to1: z.number(),
  seasonStatus: SeasonStatus, mode: SpeciesMode,
  recommendedTechniques: z.array(TechniqueReco),
  avoidTechniques: z.array(AvoidTechnique),
  breakdown: ScoreBreakdown.optional(),
  spotFitReasonsTR: z.array(z.string()).optional(),  // NEW v1.7
});

export const ReportRequest = z.object({
  spotId: z.string(), species: SpeciesId,
  quantity: z.number().min(1).max(100),
  avgSize: z.string().regex(/^\d+cm$/),
  technique: TechniqueId, bait: BaitId.nullable(),
  notes: z.string().max(500).nullable().optional(),
  photoUrl: z.string().nullable().optional(),
});
```

## Canonical Types — Pydantic (Backend)

```python
from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional

class SpeciesId(str, Enum):
    istavrit="istavrit"; cinekop="cinekop"; sarikanat="sarikanat"
    palamut="palamut"; karagoz="karagoz"; lufer="lufer"
    levrek="levrek"; kolyoz="kolyoz"; mirmir="mirmir"

class TechniqueId(str, Enum):
    capari="capari"; kursun_arkasi="kursun_arkasi"; spin="spin"
    lrf="lrf"; surf="surf"; yemli_dip="yemli_dip"; shore_jig="shore_jig"

class RegionId(str, Enum):
    anadolu="anadolu"; avrupa="avrupa"; city_belt="city_belt"

class SpeciesMode(str, Enum):
    chasing="chasing"; selective="selective"; holding="holding"

class DataQuality(str, Enum):
    live="live"; cached="cached"; fallback="fallback"

class PressureTrend(str, Enum):
    falling="falling"; rising="rising"; stable="stable"

class DecisionMeta(BaseModel):
    contract_version: str = Field(alias="contractVersion")
    generated_at: str = Field(alias="generatedAt")
    timezone: str
    class Config: populate_by_name = True

class DaySummary(BaseModel):
    wind_speed_kmh_min: float = Field(alias="windSpeedKmhMin")
    wind_speed_kmh_max: float = Field(alias="windSpeedKmhMax")
    wind_dir_deg: int = Field(alias="windDirDeg")
    wind_direction_tr: str = Field(alias="windDirectionTR")
    pressure_hpa: float = Field(alias="pressureHpa")
    pressure_change_3h_hpa: float = Field(alias="pressureChange3hHpa")
    pressure_trend: PressureTrend = Field(alias="pressureTrend")
    air_temp_c_min: float = Field(alias="airTempCMin")
    air_temp_c_max: float = Field(alias="airTempCMax")
    sea_temp_c: Optional[float] = Field(alias="seaTempC")
    cloud_cover_pct: Optional[float] = Field(alias="cloudCoverPct")
    wave_height_m: Optional[float] = Field(alias="waveHeightM")
    data_quality: DataQuality = Field(alias="dataQuality")
    data_issues: list[str] = Field(alias="dataIssues")
    class Config: populate_by_name = True

class BestWindow(BaseModel):
    start_local: str = Field(alias="startLocal")
    end_local: str = Field(alias="endLocal")
    score: int = Field(alias="score0to100", ge=0, le=100)
    confidence: float = Field(alias="confidence0to1", ge=0, le=1)
    reasons_tr: list[str] = Field(alias="reasonsTR")
    class Config: populate_by_name = True

class DecisionTarget(BaseModel):
    species_id: str = Field(alias="speciesId")
    species_name_tr: str = Field(alias="speciesNameTR")
    score: int = Field(alias="score0to100", ge=0, le=100)
    confidence: float = Field(alias="confidence0to1", ge=0, le=1)
    mode: SpeciesMode
    best_window_index: Optional[int] = Field(alias="bestWindowIndex")
    class Config: populate_by_name = True

class TechniqueReco(BaseModel):
    technique_id: str = Field(alias="techniqueId")
    technique_name_tr: str = Field(alias="techniqueNameTR")
    setup_hint_tr: Optional[str] = Field(alias="setupHintTR")
    class Config: populate_by_name = True

class AvoidTechnique(BaseModel):
    technique_id: str = Field(alias="techniqueId")
    technique_name_tr: str = Field(alias="techniqueNameTR")
    reason_tr: str = Field(alias="reasonTR")
    class Config: populate_by_name = True

class ReportSignals(BaseModel):
    total_reports: int = Field(alias="totalReports")
    technique_counts: dict[str,int] = Field(alias="techniqueCounts")
    natural_bait_bias: bool = Field(alias="naturalBaitBias")
    notes_tr: Optional[list[str]] = Field(alias="notesTR", default=None)
    class Config: populate_by_name = True

class RecommendedSpot(BaseModel):
    spot_id: str = Field(alias="spotId")
    name_tr: str = Field(alias="nameTR")
    spot_wind_band_min: float = Field(alias="spotWindBandKmhMin")
    spot_wind_band_max: float = Field(alias="spotWindBandKmhMax")
    why_tr: list[str] = Field(alias="whyTR")
    targets: list[DecisionTarget]
    recommended_techniques: list[TechniqueReco] = Field(alias="recommendedTechniques")
    avoid_techniques: list[AvoidTechnique] = Field(alias="avoidTechniques")
    report_signals_24h: Optional[ReportSignals] = Field(alias="reportSignals24h")
    class Config: populate_by_name = True

class RegionDecision(BaseModel):
    region_id: str = Field(alias="regionId")
    recommended_spot: RecommendedSpot = Field(alias="recommendedSpot")
    class Config: populate_by_name = True

class NoGo(BaseModel):
    is_no_go: bool = Field(alias="isNoGo")
    reasons_tr: list[str] = Field(alias="reasonsTR")
    class Config: populate_by_name = True

class DecisionResponse(BaseModel):
    meta: DecisionMeta
    day_summary: DaySummary = Field(alias="daySummary")
    best_windows: list[BestWindow] = Field(alias="bestWindows")
    regions: list[RegionDecision]
    no_go: NoGo = Field(alias="noGo")
    class Config: populate_by_name = True

class ReportCreate(BaseModel):
    spot_id: str = Field(alias="spotId")
    species: SpeciesId
    quantity: int = Field(ge=1, le=100)
    avg_size: str = Field(alias="avgSize", pattern=r"^\d+cm$")
    technique: TechniqueId
    bait: Optional[str] = None
    notes: Optional[str] = Field(default=None, max_length=500)
    photo_url: Optional[str] = Field(alias="photoUrl", default=None)
    class Config: populate_by_name = True
```

---

## Error Format
Tüm hatalar FastAPI standardındaki gibi tek bir Türkçe `detail` metni taşır (frontend bu alanı okur):
```json
{"detail": "Mera bulunamadı: atlantis"}
```
Doğrulama hatalarında (**422**) ek olarak alan bazlı `errors` listesi döner:
```json
{"detail": "İstek doğrulanamadı — password: String should have at least 8 characters",
 "errors": [{"type":"string_too_short","loc":["body","password"],"msg":"…","input":"123"}]}
```
Beklenmeyen hatalar (**500**) iç ayrıntı sızdırmaz, `istek kimliği` (X-Request-ID) içerir.
401 yanıtlarında `WWW-Authenticate: Bearer` başlığı bulunur.

## Rate Limiting
Kayan pencere, IP başına (proxy arkasında `TRUST_PROXY_HEADERS=true` ile `X-Real-IP` / `X-Forwarded-For`):

| Uç | Sınır |
|---|---|
| `POST /auth/register` | 5 / dk |
| `POST /auth/token` | 10 / dk |
| `POST /reports` | 20 / dk |

Aşılırsa **429** + `Retry-After` (saniye). Sayaçlar süreç belleğindedir; yatay ölçekte Redis'e taşınmalıdır.
