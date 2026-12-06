"""PCM ön koşullandırmasının (başlangıç fazının) sıcaklık koruma süresine etkisi.

Sunumdaki karşılığı:
  - Proje Amacı / alt amaç: "PCM miktarının ve başlangıç fazının (ön koşullandırma)
    sıcaklık koruma süresine etkisini belirlemek"
  - Riskler (Tekstil): "PCM paketlerinin tam katı faza geçmemesi veya aşırı soğuma
    (supercooling) ... 5 °C'deki termal plato süresini kısaltabilir"

Aşırı soğuma (supercooling): sıvı PCM, erime sıcaklığının altına soğutulduğu hâlde
donmayabilir. Bu durumda PCM paketi çantaya kısmen ya da tamamen sıvı girer ve gizli
ısısının bir kısmını hiç kullanamaz. Burada bu durum, PCM'in başlangıçtaki sıvı oranı
(%0-%100) değiştirilerek simüle edilir.

    python on_kosullandirma.py
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from termal_model import TASARIMLAR, simule_et, esik_suresi, esik_ustu_sure

TAS = {t.kisa: t for t in TASARIMLAR}
DURUMLAR = [
    ("Protokol: 3 °C, tamamen katı", dict(T0_pcm=3.0)),
    ("%25 sıvı (kısmi donma)", dict(sivi_orani=0.25)),
    ("%50 sıvı (kısmi donma)", dict(sivi_orani=0.50)),
    ("%75 sıvı (aşırı soğuma)", dict(sivi_orani=0.75)),
    ("Tamamen sıvı (donmamış)", dict(sivi_orani=1.0)),
]


def calistir(pcm=1.0, ortam=30.0):
    sonuc = []
    for kod in ("T2", "T3"):
        tas = TAS[kod]
        for ad, kw in DURUMLAR:
            rng = np.random.default_rng(2024)            # aynı ortam profili, adil karşılaştırma
            t, out = simule_et(tas.UA, pcm, ortam, rng=rng, **kw)
            s = esik_suresi(t, out[:, 2])
            ust, ds = esik_ustu_sure(t, out[:, 2])
            sonuc.append(dict(tasarim=kod, durum=ad, esik_suresi_h=None if s is None else round(s, 2),
                              esik_ustu_h=round(ust, 2), derece_saat=round(ds, 1),
                              urun_min=round(float(out[:, 2].min()), 2)))
    return sonuc


if __name__ == "__main__":
    os.makedirs("cikti", exist_ok=True)
    sonuc = calistir()
    json.dump(sonuc, open("cikti/on_kosullandirma.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in sonuc:
        print(r)
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=150)
    x = np.arange(len(DURUMLAR)); w = 0.38
    for k, (kod, c) in enumerate((("T2", "#E58C9F"), ("T3", "#1EBE9B"))):
        v = [r["esik_suresi_h"] or 8 for r in sonuc if r["tasarim"] == kod]
        b = ax.bar(x + (k - 0.5) * w, v, w, color=c, label=TAS[kod].ad)
        ax.bar_label(b, labels=[f"{x:.1f}".replace(".", ",") for x in v], fontsize=8)
    ax.set_xticks(x, [d[0].replace(" (", "\n(").replace(", ", "\n") for d in DURUMLAR], fontsize=8)
    ax.set_ylabel("6 °C'ye kadar geçen süre (saat)")
    ax.set_title("PCM ön koşullandırması · 1 kg PCM · ortam 30 °C", fontsize=10)
    ax.legend(frameon=False, fontsize=8); ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout(); plt.savefig("cikti/on_kosullandirma.png")
