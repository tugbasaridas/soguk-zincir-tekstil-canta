"""PCM erime sıcaklığının etkisi: 5 °C (simülasyondaki) ile 3 °C (önerilen) karşılaştırması.

Sunumdaki karşılığı:
  - Proje Amacı / alt amaç: "PCM erime sıcaklığının, kütlesinin ve ön soğutma durumunun
    koruma süresine etkisini belirlemek"
  - "Simülasyon 5 °C PCM ile yapılmıştır; 6 °C eşiğe daha fazla pay bırakması için
    üretimde 3 °C PCM önerilmektedir."

Her iki PCM de protokole göre erime noktasının 2 K altında (5 °C için 3 °C, 3 °C için 1 °C)
tamamen donmuş başlar. Ortam profili, kapak açılmaları ve ürün aynıdır.

    python pcm_erime.py
"""
import json, os
import numpy as np
from termal_model import TASARIMLAR, Parametre, simule_et, esik_suresi, esik_ustu_sure
from senaryolar import ORTAM_LIST

ERIME = (5.0, 3.0)
KUTLE = (0.5, 1.0)


def calistir():
    sonuc = []
    for ti, tas in enumerate(TASARIMLAR):
        for pcm in KUTLE:
            for amb in ORTAM_LIST:
                satir = dict(tasarim=tas.kisa, pcm_kg=pcm, ortam=amb)
                for tm in ERIME:
                    p = Parametre(pcm_tm=tm)
                    rng = np.random.default_rng(1000 + ti * 100 + int(pcm * 10) * 10 + int(amb))
                    t, out = simule_et(tas.UA, pcm, amb, rng=rng, p=p, T0_pcm=tm - 2.0)
                    s = esik_suresi(t, out[:, 2])
                    satir[f"esik_h_{tm:g}C"] = 8.0 if s is None else round(s, 2)
                    satir[f"urun_min_{tm:g}C"] = round(float(out[:, 2].min()), 2)
                    satir[f"esik_ustu_h_{tm:g}C"] = round(esik_ustu_sure(t, out[:, 2])[0], 2)
                satir["kazanc_kat"] = round(satir["esik_h_3C"] / satir["esik_h_5C"], 2)
                sonuc.append(satir)
    return sonuc


if __name__ == "__main__":
    os.makedirs("cikti", exist_ok=True)
    s = calistir()
    k1 = [r["kazanc_kat"] for r in s if r["pcm_kg"] == 1.0]
    k05 = [r["kazanc_kat"] for r in s if r["pcm_kg"] == 0.5]
    ozet = dict(kazanc_1kg=[min(k1), max(k1)], kazanc_05kg=[min(k05), max(k05)],
                urun_min_3C=min(r["urun_min_3C"] for r in s))
    json.dump(dict(satirlar=s, ozet=ozet), open("cikti/pcm_erime.json", "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    for r in s:
        print(r)
    print(ozet)
