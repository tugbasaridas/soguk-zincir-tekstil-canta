"""Çanta içinde sensör nereye konmalı? Kritik sensör konumunun seçimi.

Sunumdaki karşılığı:
  - Riskler (Elektrik-Elektronik): "Çanta içinde en yüksek termal korelasyona sahip
    kritik sensör konumları önceliklendirilir"
  - İş planı (12): "Çanta içi sensör konumlandırma"

Termal model çanta içini üç düğümle (hava, ürün, PCM) hesaplar. Farklı konumlardaki
bir sensörün okuması bu düğümlerin ağırlıklı karışımı olarak modellenir. Ağırlıklar
VARSAYIMDIR (sensörün hangi yüzeye ne kadar yakın olduğunu temsil eder); prototipte
gerçek ölçümle güncellenmelidir.

Ölçütler (27 senaryo ortalaması):
  - korelasyon : sensör okuması ile ürün sıcaklığı arasındaki Pearson korelasyonu
  - fark_MAE   : sensör okuması ile ürün sıcaklığı arasındaki ortalama mutlak fark
  - alarm_farki: sensör 6 °C'yi geçtiği an - ürün 6 °C'yi geçtiği an (dk; eksi = erken alarm)

    python sensor_konumu.py
"""
import json, os
import numpy as np
from termal_model import TASARIMLAR, simule_et, ESIK
from senaryolar import PCM_LIST, ORTAM_LIST

KAPAK_ARALIK, KAPAK_SURE = 5400, 120

# konum: (hava, ürün, PCM) ağırlıkları ve kapak açıkken ortam havasına maruz kalma oranı
KONUMLAR = {
    "Kapak altı (üst bölge)": dict(w=(1.0, 0.0, 0.0), kapak=0.30),
    "Orta hava (mevcut)": dict(w=(1.0, 0.0, 0.0), kapak=0.0),
    "Ürün kabı yanı": dict(w=(0.3, 0.7, 0.0), kapak=0.0),
    "PCM cebi yanı": dict(w=(0.5, 0.0, 0.5), kapak=0.0),
}


def okuma(t, out, w, kapak):
    hava, urun, pcm = out[:, 1], out[:, 2], out[:, 3]
    acik = ((t % KAPAK_ARALIK) > KAPAK_ARALIK - KAPAK_SURE) & (t > 0)
    y = w[0] * hava + w[1] * urun + w[2] * pcm
    return y + kapak * acik * (out[:, 0] - hava)


def gecis(t, x):
    i = np.argmax(x > ESIK)
    return t[i] / 60 if x[i] > ESIK else None


def calistir():
    sonuc = {k: dict(korelasyon=[], fark_MAE=[], alarm_farki=[]) for k in KONUMLAR}
    for ti, tas in enumerate(TASARIMLAR):
        for pcm in PCM_LIST:
            for amb in ORTAM_LIST:
                rng = np.random.default_rng(1000 + ti * 100 + int(pcm * 10) * 10 + int(amb))
                t, out = simule_et(tas.UA, pcm, amb, rng=rng)
                urun = out[:, 2]; tu = gecis(t, urun)
                for k, c in KONUMLAR.items():
                    y = okuma(t, out, **c)
                    sonuc[k]["korelasyon"].append(np.corrcoef(y, urun)[0, 1])
                    sonuc[k]["fark_MAE"].append(np.mean(np.abs(y - urun)))
                    ty = gecis(t, y)
                    if tu is not None and ty is not None:
                        sonuc[k]["alarm_farki"].append(ty - tu)
    ozet = []
    for k, d in sonuc.items():
        ozet.append(dict(konum=k, korelasyon=round(float(np.mean(d["korelasyon"])), 3),
                         fark_MAE=round(float(np.mean(d["fark_MAE"])), 2),
                         alarm_farki_dk=round(float(np.mean(d["alarm_farki"])), 1)))
    ozet.sort(key=lambda r: -r["korelasyon"])
    return ozet


if __name__ == "__main__":
    os.makedirs("cikti", exist_ok=True)
    o = calistir()
    json.dump(o, open("cikti/sensor_konumu.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in o:
        print(r)
