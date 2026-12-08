"""Frontend sözleşme testleri için gerçek API yanıt örnekleri üretir.

Kullanım (backend klasöründen):
    python scripts/export_contract_samples.py ../frontend/src/lib/__fixtures__

Uygulamayı OFFLINE modda ve bellek içi veritabanıyla açar, uçları çağırır ve
yanıtları JSON dosyaları olarak yazar. Frontend'deki Jest testi
(`contract-samples.test.ts`) bu dosyaları Zod şemalarıyla doğrular; böylece
backend'in gönderdiği şekil ile frontend'in beklediği şekil arasındaki
uyumsuzluklar (ör. `null` yerine eksik alan) testte yakalanır.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def main(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    settings = Settings(
        _env_file=None, environment="test", database_url="sqlite://", offline_mode=True, rate_limit_enabled=False
    )
    with TestClient(create_app(settings)) as client:
        api = "/api/v1"
        client.post(f"{api}/auth/register", json={"email": "ornek@example.com", "password": "ornek-parola-1", "displayName": "Örnek"})
        token = client.post(f"{api}/auth/token", data={"username": "ornek@example.com", "password": "ornek-parola-1"}).json()
        auth = {"Authorization": f"Bearer {token['access_token']}"}
        for payload in (
            {"spotId": "bebek", "species": "istavrit", "quantity": 12, "avgSize": "17cm", "technique": "lrf", "notes": "Örnek not"},
            {"spotId": "tarabya", "species": "cinekop", "quantity": 4, "avgSize": "21cm", "technique": "yemli_dip", "bait": "midye"},
        ):
            client.post(f"{api}/reports", json=payload, headers=auth)
        client.put(f"{api}/users/me/favorites/bebek", headers=auth)

        samples = {
            "decision-today": client.get(f"{api}/decision/today"),
            "decision-outlook": client.get(f"{api}/decision/outlook?days=3"),
            "scores-today": client.get(f"{api}/scores/today"),
            "score-spot": client.get(f"{api}/scores/spot/bebek"),
            "spots": client.get(f"{api}/spots"),
            "stats-community": client.get(f"{api}/stats/community"),
            "user-stats": client.get(f"{api}/reports/user/stats", headers=auth),
            "user-reports": client.get(f"{api}/reports/user", headers=auth),
            "spot-aggregate": client.get(f"{api}/reports/spot/bebek"),
            "favorites": client.get(f"{api}/users/me/favorites", headers=auth),
            "me": client.get(f"{api}/users/me", headers=auth),
        }
        for name, response in samples.items():
            response.raise_for_status()
            (out_dir / f"{name}.json").write_text(
                json.dumps(response.json(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
            )
        print(f"{len(samples)} örnek yazıldı → {out_dir}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
