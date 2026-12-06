"""Duyarlılık analizi: literatürden alınan parametreler belirsiz olduğunda sonuç ne kadar değişir?

Sunumdaki karşılığı:
  - Riskler (Tekstil): "Kumaş parametreleri için sabit tek bir değer yerine geniş bir
    değer aralığı üzerinden duyarlılık analizi yapılır"

Yöntem: tek-seferde-bir-parametre (one-at-a-time). Her parametre alt ve üst değerine
çekilir, diğerleri varsayılanda kalır; T2 ve T3 için 1 kg PCM, 30 °C ortamda ürünün
6 °C'ye ulaşma süresi hesaplanır. Sonuç tornado grafiğiyle gösterilir.

    python duyarlilik.py
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import termal_model as TM
from termal_model import TASARIMLAR, Parametre, simule_et, esik_suresi, yansitici_astar_R

TAS = {t.kisa: t for t in TASARIMLAR}

# (ad, alt, üst) — aralıklar literatürdeki tipik değer aralıklarından seçilmiştir
PARAMETRELER = [
    ("Kumaş/dolgu ısıl iletkenliği k (±%20)", "k", 0.8, 1.2),
    ("Katman kalınlıkları (±%20)", "d", 0.8, 1.2),
    ("Astar yayıcılığı ε (0,03 – 0,20)", "eps", 0.03, 0.20),
    ("Yüzey film direnci (0,13 – 0,21 m²K/W)", "ryuz", 0.13, 0.21),
    ("PCM gizli ısısı (150 – 210 kJ/kg)", "L", 150e3, 210e3),
    ("Kapak açılma etkisi (4× – 8×)", "kapak", 4.0, 8.0),
]


def UA_hesapla(tas, k=1.0, d=1.0, eps=TM.EPS_ALUMINIZE, ryuz=TM.R_YUZEY):
    r = ryuz
    for ad, kal, kk in tas.katmanlar:
        if kal is None:
            r += yansitici_astar_R(eps_astar=eps)
        else:
            r += (kal * d) / (kk * k)
    return TM.ALAN / r


def esik(tas, pcm=1.0, ortam=30.0, **deg):
    p = Parametre(pcm_L=deg.pop("L")) if "L" in deg else Parametre()
    kapak = deg.pop("kapak", 6.0)
    UA = UA_hesapla(tas, **deg)
    rng = np.random.default_rng(2024)
    t, out = simule_et(UA, pcm, ortam, rng=rng, p=p, kapak_kat=kapak)
    s = esik_suresi(t, out[:, 2])
    return 8.0 if s is None else s


def calistir():
    sonuc = {}
    for kod in ("T2", "T3"):
        tas = TAS[kod]
        taban = esik(tas)
        satir = []
        for ad, anahtar, alt, ust in PARAMETRELER:
            a, u = esik(tas, **{anahtar: alt}), esik(tas, **{anahtar: ust})
            satir.append(dict(parametre=ad, alt=round(a, 2), ust=round(u, 2), fark=round(abs(u - a), 2)))
        satir.sort(key=lambda r: -r["fark"])
        sonuc[kod] = dict(taban=round(taban, 2), parametreler=satir,
                          aralik=[round(min(min(r["alt"], r["ust"]) for r in satir), 2),
                                  round(max(max(r["alt"], r["ust"]) for r in satir), 2)])
    # sıralama kararlılığı: her parametre değerinde T3 > T2 mi?
    kararli = True
    for ad, anahtar, alt, ust in PARAMETRELER:
        for v in (alt, ust):
            if esik(TAS["T3"], **{anahtar: v}) <= esik(TAS["T2"], **{anahtar: v}):
                kararli = False
    sonuc["T3_her_durumda_T2den_iyi"] = kararli
    return sonuc


if __name__ == "__main__":
    os.makedirs("cikti", exist_ok=True)
    s = calistir()
    json.dump(s, open("cikti/duyarlilik.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(s, ensure_ascii=False, indent=1))
    from matplotlib.ticker import FuncFormatter
    virgul = FuncFormatter(lambda v, _: f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ","))
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.2), dpi=150, sharey=False)
    for ax, kod in zip(axs, ("T2", "T3")):
        d = s[kod]; taban = d["taban"]; rows = d["parametreler"][::-1]
        y = np.arange(len(rows))
        for i, r in enumerate(rows):
            lo, hi = min(r["alt"], r["ust"]), max(r["alt"], r["ust"])
            ax.barh(i, hi - lo, left=lo, color="#1EBE9B" if kod == "T3" else "#E58C9F", height=0.55)
        ax.axvline(taban, color="#262626", lw=1, ls="--")
        ax.set_yticks(y, [r["parametre"] for r in rows], fontsize=8)
        ax.set_xlabel("6 °C'ye kadar geçen süre (saat)"); ax.xaxis.set_major_formatter(virgul)
        ax.set_title(f"{TAS[kod].ad} · varsayılan {taban:.1f} sa".replace(".", ","), fontsize=9)
        ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout(); plt.savefig("cikti/duyarlilik.png")
