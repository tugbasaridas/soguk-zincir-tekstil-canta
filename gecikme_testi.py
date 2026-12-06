"""Web panelinin yeni kayıttan sonra eşik uyarısı üretme süresi (≤ 5 sn hedefi).

Sunumdaki karşılığı:
  - Genel Hedefler: "Web arayüzünün yeni kayıttan sonra ≤5 saniye içinde eşik ihlali
    uyarısı üretebilmesi"

Yöntem: örnek kayıt (ornek_kayit_formati.csv) dakika dakika "geliyormuş" gibi panele
gönderilir. Her yeni kayıtla birlikte kaydın o ana kadarki tamamı POST /api/kayit
uç noktasına yüklenir (en kötü durum: her seferinde baştan hesap). Her isteğin yanıt
süresi ölçülür; uyarının ilk göründüğü istek ayrıca raporlanır.

    python gecikme_testi.py
"""
import json, os, time
import numpy as np
from fastapi.testclient import TestClient
from panel.app import app

KOK = os.path.dirname(os.path.abspath(__file__))


def calistir(adim=5):
    satirlar = open(os.path.join(KOK, "ornek_kayit_formati.csv"), encoding="utf-8").read().strip().splitlines()
    bas, veri = satirlar[0], satirlar[1:]
    sureler, uyari = [], None
    with TestClient(app) as c:
        c.get("/api/secenekler")                          # modeller yüklensin (ısınma)
        for k in list(range(65, len(veri) + 1, adim)) + [len(veri)]:
            govde = "\n".join([bas] + veri[:k]).encode("utf-8")
            t0 = time.perf_counter()
            r = c.post("/api/kayit?tasarim=T2&pcm=1.0&model=gbr", content=govde,
                       headers={"Content-Type": "text/csv"})
            dt = time.perf_counter() - t0
            r.raise_for_status()
            sureler.append(dt)
            if uyari is None and r.json()["ozet"]["ilk_uyari_dk"] is not None:
                uyari = dict(kayit_sayisi=k, yanit_sn=round(dt, 3),
                             uyari_dk=r.json()["ozet"]["ilk_uyari_dk"])
    s = np.array(sureler)
    return dict(istek_sayisi=int(s.size), ortalama_sn=round(float(s.mean()), 3),
                en_kotu_sn=round(float(s.max()), 3), hedef_sn=5.0,
                hedef_saglandi=bool(s.max() <= 5.0), ilk_uyari=uyari)


if __name__ == "__main__":
    os.makedirs("cikti", exist_ok=True)
    o = calistir()
    json.dump(o, open("cikti/gecikme_testi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(o)
