# FishCast

İstanbul balık avı verimlilik tahmin platformu — FastAPI backend + Next.js frontend + Firebase (Firestore/Auth).

Detaylı proje talimatları için [INSTRUCTIONS.md](INSTRUCTIONS.md), mimari için [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Clean Setup

Gereksinimler: **Python 3.12**, **Node.js 20+**, (opsiyonel) Firebase CLI.

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # değişkenleri doldur (bkz. dosyadaki açıklamalar)
uvicorn app.main:app --reload # http://localhost:8000
pytest                        # testler
```

Not: Yerel rapor deposu (SQLite) `backend/.runtime/` altında ilk çalıştırmada otomatik oluşur; migration gerekmez.

### Frontend

```bash
cd frontend
npm install
cp .env.example .env.local    # Firebase web config + API URL doldur
npm run dev                   # http://localhost:3000
npm test                      # testler
npm run build                 # prod build
```

### Firestore şema/kuralları

Veri şeması koddadır; Firestore kural ve index'lerini sıfırdan kurmak için:

```bash
firebase deploy --only firestore:rules,firestore:indexes
```

### Deploy

- **Backend:** GitHub Actions ([.github/workflows/deploy.yml](.github/workflows/deploy.yml)) → Google Cloud Run. Kimlik doğrulama Workload Identity Federation ile; `GCP_WIF_PROVIDER` ve `GCP_SERVICE_ACCOUNT` GitHub repo secrets'ta tanımlıdır.
- **Frontend:** Vercel.
