# AUDIT_REPORT.md — FishCast Ürün ve Kod Denetimi

> Audit tarihi: 2026-03-17  
> Kapsam: `INSTRUCTIONS.md`, `docs/*`, `backend/app/*`, `frontend/src/*`, canlı arayüz ve temel endpoint doğrulamaları

## Remediation Durumu

Bu rapor ilk audit bulgularını ve sonrasında kapatılan işleri birlikte taşır.

Kapatılan ana başlıklar:
- Misafir modlu rapor gönderme ve rapor geçmişi akışı çalışır hale getirildi.
- `GET /api/v1/solunar/today` eklendi.
- Ana sayfa, mera detayı, harita ve rapor formu prod görünümüne yaklaştırıldı.
- Harita pin koordinatları kıyı referansına daha yakın olacak şekilde düzeltildi.
- Bozuk Türkçe karakterlerin büyük kısmı temizlendi; özellikle backend fallback mesajları ve karar metinleri düzeltildi.

Hâlâ izlenmesi gereken başlıklar:
- Firestore gerçek prod kimlik bilgileri olmadan yerel fallback ile çalışıyor; canlı dağıtımda resmi cloud bağlantısı ayrıca doğrulanmalı.
- Mera koordinatları saha teyitli `exact` seviyesinde değil; ürün dili bu yüzden doğru şekilde `approx / kıyı referansı` olarak tutuluyor.
- Dokümanlardaki eski stack/README drift’i tamamen kapanmış değil.

## Audit Kapsamı ve Yöntemi

Okunan kaynaklar:
- `INSTRUCTIONS.md`
- `docs/ARCHITECTURE.md`
- `docs/API_CONTRACTS.md`
- `docs/SCORING_ENGINE.md`
- `docs/TASKS.md`
- `docs/RUNBOOK_PROD.md`
- `docs/RELEASE_NOTES_v1.3.2.md`
- `frontend/README.md`

İncelenen ana kod alanları:
- `backend/app/main.py`, `models/`, `routers/`, `services/`, `data/`
- `frontend/src/app/`, `components/`, `hooks/`, `lib/`, `contexts/`

Doğrulama yöntemi:
- `fastapi.testclient` ile temel endpoint çağrıları
- Tarayıcıda ana sayfa ve mera detay sayfası kontrolü
- Dosya envanteri, veri setleri ve contract karşılaştırması

## Gerçekten Çalışan Özellikler

Bu bölüm sadece audit sırasında gerçekten doğrulanan parçaları içerir.

### API
- `GET /api/v1/health` çalışıyor, `200` dönüyor.
- `GET /api/v1/spots` çalışıyor, `16` mera dönüyor.
- `GET /api/v1/species` çalışıyor, `9` tür dönüyor.
- `GET /api/v1/techniques` çalışıyor, `7` teknik dönüyor.
- `GET /api/v1/decision/today` çalışıyor ve `DecisionResponse` benzeri yapı dönüyor.
- `GET /api/v1/scores/today` çalışıyor.
- `GET /api/v1/scores/spot/tarabya` çalışıyor.

### Veri Dosyaları
- `spots.json` mevcut ve `16` kayıt içeriyor.
- `species.json` mevcut ve `9` kayıt içeriyor.
- `techniques.json` mevcut ve `7` kayıt içeriyor.
- `rules.yaml` mevcut ve `31` kural içeriyor.
- `rules.yaml` içinde `3` disabled kural var.

### Frontend
- Ana sayfa açılıyor.
- `/spot/tarabya` detay sayfası açılıyor.
- Bölge kartları, özet metrikler ve zaman pencereleri render ediliyor.
- Harita bölümü yükleniyor.

## Kırık / Çalışmayan Özellikler

### P0

1. Rapor gönderme akışı varsayılan kurulumda fiilen çalışmıyor.  
Durum: `broken`
- Canlı UI’da “Giriş Yap” butonu disabled.
- `frontend/.env.example` içindeki Firebase alanları boş; default kurulumda kullanıcı giriş yapamıyor.
- Mera detay sayfasındaki rapor formu kullanıcıyı girişe zorluyor, dolayısıyla temel topluluk akışı bloke.

2. Ürün genelinde yoğun Türkçe karakter bozulması var.  
Durum: `broken`
- Ana sayfada görünen örnekler: `Bogaz Ustasi Notu`, `Veri kirik`, `Giris Yap`, `Ilk Takim`.
- Bu sorun ürün kalitesini doğrudan düşürüyor ve “yarım/AI üretimi” hissi veriyor.

3. Harita ve koordinat doğruluğu müşteri seviyesinde değil.  
Durum: `broken`
- `spots.json` içindeki tüm koordinatlar `approx`.
- Pinler saha kullanımına uygun kıyı hassasiyetinde değil.
- Harita görsel hiyerarşi, seçili mera, legend ve saha odaklı bilgi yoğunluğu açısından zayıf.

### P1

4. `GET /api/v1/solunar/today` endpoint’i yok.  
Durum: `missing`
- Audit sırasında `404` döndü.
- Solunar veri modeli sistemde var ama kamuya açık ayrı endpoint olarak sunulmuyor.

5. Frontend–backend auth/persistence stratejisi dokümanlarla pratik kullanım arasında kopuk.  
Durum: `broken`
- Runbook prod ortamında Firebase Auth varsayıyor.
- Default local/prod preview ortamında bu akış hazır değil.
- Kullanıcıya çalışan bir fallback sunulmuyor.

6. Spot detay sayfası ürün contract’ındaki açıklama/karar zenginliğini göstermiyor.  
Durum: `broken`
- Explain listesi kullanıcıya okunur formatta yok.
- Confidence label seviyesi yok (`high/medium/low` gibi).
- Solunar timeline görseli yok.

7. Ana sayfa karar ekranı bilgi veriyor ama ürünün ana sorularını yeterince net cevaplamıyor.  
Durum: `weak`
- “Bugün gitmeli miyim?” cevabı güçlü ve merkezi bir GO/MARGINAL/NO-GO hero olarak sunulmuyor.
- “En iyi mera / en iyi tür / en iyi saat” öne çıkışı dağınık.

### P2

8. `frontend/README.md` hâlâ create-next-app boilerplate.  
Durum: `stale`

9. Repo içinde `.DS_Store` gibi gereksiz dosyalar var.  
Durum: `cleanup`

## Eksik Özellikler

### P0

1. Varsayılan kurulumda çalışır topluluk kimliği / rapor geçmişi deneyimi yok.  
Beklenen: Kullanıcı ilk açılışta rapor gönderebilmeli veya en azından sürtünmesiz bir misafir akışı olmalı.

### P1

2. Dokümanlarda ve ürün hedefinde öne çıkan explain/why katmanı UI’da tam görünmüyor.

3. Erişilebilirlik seviyesi WCAG 2.1 AA’ya yakın değil.
- `aria-label` kullanımı çok sınırlı.
- Klavye akışları ve focus görünürlüğü audit’te belirgin şekilde tamamlanmış görünmüyor.

4. Müşteri seviyesinde loading skeleton sistemi yok.
- Çoğu yerde spinner veya boş bekleme durumu var.

5. Email tabanlı auth akışı görünmüyor.
- Dokümanda “Google + Email” deniyor, mevcut frontend yalnızca Google SDK akışına odaklanmış.

## UI/UX Sorunları

### P0

1. Tasarım dili premium değil; cam efekti + koyu arka plan kombinasyonu jenerik ve “AI üretimi” hissi veriyor.
2. Hero alanı ürün değerini ve günün kararını tek bakışta vermiyor.
3. Türkçe karakter bozuklukları güven duygusunu kırıyor.

### P1

4. Navbar kimlik durumu kullanıcıyı başarıya götürmüyor.
- Disabled buton var ama çözüm yolu yok.
- Ürüne yeni gelen biri için açık bir onboarding akışı bulunmuyor.

5. Harita, sayfanın geri kalanına göre işlevsel ama görsel olarak zayıf kalıyor.
- Yan panel, filtre, seçili mera odak durumu ve saha bilgisi yoğunluğu eksik.

6. Spot detay sayfası “karar merkezi” değil, daha çok ham veri kartları dizisi gibi.

### P2

7. Mobilde ilk meaningful paint hissi yavaş.
- Sayfa ilk etapta “Veriler hesaplanıyor...” ile başlıyor.

## Kod Kalitesi Sorunları

### P0

1. `any` benzeri gevşek tip kullanımı backend’de yaygın.  
Örnek alanlar:
- `backend/app/services/scoring.py`
- `backend/app/services/weather.py`
- `backend/app/routers/decision.py`
- `backend/app/routers/scores.py`

2. Tüm endpoint’lerde açık `response_model` yok.  
Özellikle decision/scores/reports tarafında tip sözleşmesi router seviyesinde daha net olmalı.

### P1

3. Doküman ve çalışma ağacı arasında versiyon drift’i var.
- Dokümanlar Next.js 14 diyor.
- `frontend/package.json` şu anda Next.js 16.1.7.

4. Scoring tarafında dokümanla birebir hizalı olmayan alanlar var.
- `PressureTrend` enum’u `rapid_falling` / `rapid_rising` içermiyor.
- Provider disagreement / cross-validation flag’leri görünmüyor.

5. Frontend’de bazı alanlar halen generic object seviyesinde taşınıyor; response modelleri daha sıkılaştırılmalı.

## Tutarsızlıklar

### P1

1. Dokümanlar Firestore odaklı anlatı kuruyor, fakat gerçek ürün çalışması env bağımlı ve fallback’siz.
2. `frontend/README.md` gerçek ürün mimarisini anlatmıyor.
3. Dokümanlarda güçlü explain/decision ürünü anlatılırken mevcut UI bu anlatıyı tam karşılamıyor.

## Performans Sorunları

### P1

1. Ana sayfa ilk kararı almak için karar verisi gelene kadar bekliyor; skeleton yerine spinner ağırlıklı deneyim var.
2. Harita yüklemesi tamamen client-side; bu kabul edilebilir ama ilk etkileşim kalitesi iyileştirilmeli.

### P2

3. Weather/decision hesapları istek sırasında canlı yapılabildiği için yüksek trafikte cache/prefetch stratejisi daha da güçlendirilmeli.

## Önceliklendirilmiş Bulgular

| Severity | Bulgu | Durum |
|---|---|---|
| P0 | Varsayılan kurulumda rapor gönderme/giriş akışı çalışmıyor | Fixed |
| P0 | Türkçe karakter ve metin kalitesi kırık | Mostly fixed |
| P0 | Harita ve kıyı koordinat doğruluğu yetersiz | Improved |
| P1 | `GET /api/v1/solunar/today` yok | Fixed |
| P1 | Spot detay sayfasında explain/confidence/solunar sunumu eksik | Improved |
| P1 | UI premium değil, ana karar hiyerarşisi zayıf | Improved |
| P1 | Docs/runtime drift var (özellikle Next.js sürümü) | Pending |
| P1 | `response_model` ve sıkı tipleme eksikleri var | Partially fixed |
| P2 | README ve repo temizliği eksik | Pending |

## Audit Sonucu

FishCast’ın çekirdeği çalışıyor: veri dosyaları yerinde, skor/karar endpoint’leri ayağa kalkıyor, temel rota ve mera ekranları açılıyor. Ancak ürün hâlâ müşteri teslim seviyesinde değil. En kritik problemler:

1. Kimlik + rapor + persistence akışının gerçek dünyada sürtünmesiz çalışmaması
2. Metin kalitesinin bozuk olması
3. Harita/koordinat/doğruluk hissinin zayıf olması
4. Görsel dilin yeterince premium ve güven veren seviyede olmaması

Bu audit sonrasındaki uygulama sırası:
- Önce rapor/auth/persistence hattını çalışır hale getirmek
- Ardından Türkçe/UI/harita/spot deneyimini prod seviyesine taşımak
- Son olarak test/build/manual QA ile release adayını sabitlemek
