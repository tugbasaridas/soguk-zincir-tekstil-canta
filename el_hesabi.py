"""Bağımsız el hesabı: simülasyonu basit enerji dengesiyle kontrol etmek ve güneşin etkisi.

Sunumdaki karşılığı:
  - "Simülasyon ve El Hesabı Aynı Sonuca Varmaktadır"
  - "Güneşin etkisi (30 °C, 4 sa, 3 °C PCM ihtiyacı)" ve H3 hedefi
  - "Kalan güvenli süre" örnek hesabı, ATP U değeri kıyası

El hesabı tek bir enerji dengesidir; kapak açılmaları ve ısıl atalet ihmal edilir:
    t = [m_PCM·L + m_ü·cp·(T_eşik - T_0)] / [(A/R)·(T_dış - T_iç)]
Isıl direnç R, simülasyonla AYNI katman hesabından alınır (termal_model.Tasarim.R_toplam;
ISO 6946 yüzey dirençleri Rs = 0,13 + 0,04 = 0,17 m²K/W dahil).

Güneş: dış yüzeyin ortam sıcaklığına eklenen eşdeğer sıcaklık farkı (sol-air yaklaşımı)
    ΔT_güneş = s · α · I / h_dış;  I = 800 W/m², h_dış = 20 W/m²K, s = 0,4 (güneş gören pay)
α (güneş soğurganlığı): koyu 0,90, açık gri 0,50, alüminize 0,25 (tipik değerler, varsayım).

    python el_hesabi.py
"""
import csv, json, os
from termal_model import TASARIMLAR, ALAN, PCM_L, URUN_KG, URUN_CP, ESIK, PCM_TM

TAS = {t.kisa: t for t in TASARIMLAR}
I_GUNES, H_DIS, PAY = 800.0, 20.0, 0.4
YUZEYLER = (("Koyu (siyah PU)", 0.90), ("Açık gri kumaş", 0.50), ("Alüminize", 0.25))
ATP_IN, ATP_IR = 0.70, 0.40


def esik_suresi_el(tas, pcm_kg, T_dis, T_ic=PCM_TM, T0=4.0):
    q = ALAN / tas.R_toplam * (T_dis - T_ic)
    return (pcm_kg * PCM_L + URUN_KG * URUN_CP * (ESIK - T0)) / q / 3600


def pcm_ihtiyaci(tas, T_dis, alfa, sure_h=4.0, T_ic=3.0, T0=4.0):
    dT = PAY * alfa * I_GUNES / H_DIS
    q = ALAN / tas.R_toplam * (T_dis + dT - T_ic)
    return max(0.0, (q * sure_h * 3600 - URUN_KG * URUN_CP * (ESIK - T0)) / PCM_L), dT, q


def kalan_sure_ornek(tas, T_dis, alfa, pcm_kg, f, T_urun, T_ic=3.0):
    dT = PAY * alfa * I_GUNES / H_DIS
    q = ALAN / tas.R_toplam * (T_dis + dT - T_ic)
    return (pcm_kg * PCM_L * (1 - f) + URUN_KG * URUN_CP * (ESIK - T_urun)) / q / 60, q


if __name__ == "__main__":
    os.makedirs("cikti", exist_ok=True)
    sim = {(r["tasarim"], float(r["pcm_kg"]), float(r["ortam"])): float(r["esik_suresi_h"])
           for r in csv.DictReader(open("cikti/senaryo_sonuclari.csv", encoding="utf-8"))}
    kars = []
    for (kod, pcm, amb), s in sim.items():
        if pcm == 0:
            continue
        e = esik_suresi_el(TAS[kod], pcm, amb)
        kars.append(dict(tasarim=kod, pcm_kg=pcm, ortam=amb, simulasyon_h=round(s, 2),
                         el_h=round(e, 2), oran_el_sim=round(e / s, 2)))
    r1 = [k["oran_el_sim"] for k in kars if k["pcm_kg"] == 1.0]
    r05 = [k["oran_el_sim"] for k in kars if k["pcm_kg"] == 0.5]
    gunes = []
    for kod in ("T2", "T3"):
        for ad, a in YUZEYLER:
            m, dT, q = pcm_ihtiyaci(TAS[kod], 30.0, a)
            gunes.append(dict(tasarim=kod, yuzey=ad, alfa=a, ek_dT=round(dT, 1), isi_W=round(q, 1), pcm_kg=round(m, 2)))
    kalan, q = kalan_sure_ornek(TAS["T2"], 30.0, 0.25, 1.0, 0.40, 4.5)
    U = {k: dict(R=round(t.R_toplam, 3), U=round(1 / t.R_toplam, 2), IN_kati=round(1 / t.R_toplam / ATP_IN, 1))
         for k, t in TAS.items()}
    sonuc = dict(karsilastirma=kars, oran_1kg=[min(r1), max(r1)], oran_05kg=[min(r05), max(r05)],
                 gunes_4sa_30C=gunes,
                 kalan_sure_ornek=dict(tasarim="T2", ortam=30, yuzey="Alüminize", pcm_kg=1.0, erimis=0.40,
                                       urun=4.5, isi_W=round(q, 1), kalan_dk=round(kalan)),
                 U_degerleri=U)
    json.dump(sonuc, open("cikti/el_hesabi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))
