# FishCast — Frontend

Next.js 16 (App Router) + React 19 arayüzü. Veriyi [FishCast API](../backend)'den alır.

```bash
npm ci
cp .env.example .env.local      # NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
npm run dev                     # http://localhost:3000
npm test                        # Jest
npm run lint && npx tsc --noEmit
npm run build
```

## Yapı

| Yol | İçerik |
|---|---|
| `src/app/` | Sayfalar: `/` (karar masası), `/spot/[id]`, `/catches` (av günlüğü), `/hesap` (hesap) |
| `src/contexts/AuthContext.tsx` | JWT oturumu (`POST /auth/token`) + misafir modu |
| `src/lib/api.ts` | Tipli API istemcisi; her yanıt Zod ile doğrulanır |
| `src/lib/schemas.ts` | API sözleşmesinin Zod şemaları ([docs/API_CONTRACTS.md](../docs/API_CONTRACTS.md)) |
| `src/lib/session.ts` | Token'ın süresiyle birlikte saklanması |
| `src/hooks/useLiveReports.ts` | `GET /reports/live` Server-Sent Events aboneliği |
| `src/components/` | Karar, harita, rapor, hesap ve canlı akış bileşenleri |

Yayın: Vercel projesi `fish-cast` (Root Directory `frontend`), `main` dalından otomatik deploy.
