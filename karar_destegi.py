"""Kurye için karar desteği: kalan güvenli süre, histerezisli alarm, PCM ön soğutma kontrolü.

Sunumdaki karşılığı:
  - "Kalan Güvenli Süre ve PCM Ön Soğutma Kontrolü" (yeni eklenen iki özellik)
  - Riskler (Bilgisayar): "Yanlış alarm ya da geç uyarı → alarm/sıfırlama histerezisi"
  - EEM-3: "Alarm 6,0 °C'de açılır, 5,5 °C'de kapanır"

Panel bu fonksiyonları kullanır; doğruluk sınaması `python karar_destegi.py` ile yapılır.
"""
import json, os
import numpy as np
from termal_model import (TASARIMLAR, Parametre, VARSAYILAN, ALAN, ESIK, PCM_TM,
                          simule_et, esik_suresi)

ALARM_AC, ALARM_KAPA = 6.0, 5.5


# ---------------------------------------------------------------------------
# 1) Kalan güvenli süre
#    t_kalan = [m_PCM·L·(1-f) + m_ü·cp·(T_eşik - T_ü)] / [(A/R)·(T_dış - T_iç)]
#    f: yola çıkıştan beri duvardan giren ısının PCM'in toplam gizli ısısına oranı
# ---------------------------------------------------------------------------
def urun_simdi(tahmin, ufuk=30):
    """Ürünün şimdiki sıcaklığının kestirimi: modelin 30 dk önce bu an için yaptığı tahmin."""
    return [None] * ufuk + list(tahmin[:-ufuk]) if len(tahmin) > ufuk else [None] * len(tahmin)


def kalan_birlesik(ic_hava, ortam, tahmin, UA, pcm_kg, ufuk=30, p=VARSAYILAN, esik=ESIK):
    """Panelde gösterilen kalan süre: ısı dengesi (kalan_guvenli_sure) ile tahmin modelinin
    30 dk ileri öngörüsünden gelen sürenin KÜÇÜĞÜ. Tahmin eşiği 30 dk içinde aşıyorsa süre
    doğrusal olarak (30 x pay / artış) hesaplanır; böylece gösterge alarmla çelişmez."""
    simdi = urun_simdi(tahmin, ufuk)
    isi, f = kalan_guvenli_sure(ic_hava, ortam, simdi, UA, pcm_kg, p, esik)
    out = isi.copy()
    for i, (tf, tn) in enumerate(zip(tahmin, simdi)):
        tn = ic_hava[i] if tn is None else tn
        if tf is not None and tf >= esik:
            out[i] = min(out[i], 0.0 if tn >= esik else ufuk * (esik - tn) / max(tf - tn, 1e-6))
    return out, f


def kalan_guvenli_sure(ic_hava, ortam, urun_tahmini, UA, pcm_kg, p=VARSAYILAN, esik=ESIK, dt_dk=1.0):
    """Her dakika için eşiğe kalan güvenli süre (dk). urun_tahmini: ürünün şimdiki sıcaklığının
    kestirimi (urun_simdi()); None olan yerlerde iç hava sıcaklığı kullanılır (temkinli).
    Kapak açılmaları ihmal edilir."""
    ic = np.asarray(ic_hava, float); dis = np.asarray(ortam, float)
    tu = np.array([h if u is None else u for u, h in zip(urun_tahmini, ic)], float)
    q = np.clip(UA * (dis - ic), 0, None)                       # W, duvardan giren ısı
    Q = np.concatenate([[0.0], np.cumsum(q[:-1] * dt_dk * 60)])  # J, şu ana kadar giren ısı
    gizli = pcm_kg * p.pcm_L
    f = np.clip(Q / gizli, 0, 1) if gizli > 0 else np.ones_like(Q)
    kapasite = gizli * (1 - f) + p.urun_kg * p.urun_cp * np.clip(esik - tu, 0, None)
    with np.errstate(divide="ignore"):
        t = np.where(q > 1e-6, kapasite / np.maximum(q, 1e-6) / 60, np.inf)
    t[tu >= esik] = 0.0
    return np.minimum(t, 24 * 60), f


# ---------------------------------------------------------------------------
# 2) Histerezisli alarm
# ---------------------------------------------------------------------------
def alarm_histerezis(tahmin, ac=ALARM_AC, kapa=ALARM_KAPA):
    """tahmin: dakikalık ürün tahmini (None olabilir). Dönüş: alarm durumu listesi.
    Alarm tahmin >= ac olunca açılır, ancak tahmin < kapa olunca kapanır."""
    durum, acik = [], False
    for v in tahmin:
        if v is not None:
            if not acik and v >= ac:
                acik = True
            elif acik and v < kapa:
                acik = False
        durum.append(acik)
    return durum


def gecis_sayisi(durum):
    """Alarmın kaç kez açıldığı."""
    return int(sum(1 for a, b in zip([False] + list(durum[:-1]), durum) if b and not a))


# ---------------------------------------------------------------------------
# 3) PCM ön soğutma kontrolü
#    Donma sırasında açığa çıkan gizli ısı, aşırı soğumadan sonra sıcaklıkta kısa bir
#    sıçrama yaratır. Modül bunu yakalayarak donmanın gerçekten olduğunu doğrular.
# ---------------------------------------------------------------------------
def on_sogutma_simule(T_erime=PCM_TM, T_dondurucu=-8.0, kutle=1.0, T0=20.0, asiri_soguma=3.0,
                      donar=True, sure_dk=600, hA=1.2, p=VARSAYILAN):
    """Dondurucudaki PCM paketinin sıcaklık eğrisi (dakikalık).
    donar=False: aşırı soğuma çözülmez, PCM sıvı kalır (başarısız ön soğutma)."""
    Ts, Tl = T_erime - p.pcm_aralik / 2, T_erime + p.pcm_aralik / 2
    H = p.pcm_L + (T0 - Tl) * p.pcm_cp_l           # enerji (J/kg), katı Ts'den ölçülür
    sivi_asiri = True                               # aşırı soğumuş sıvı mı
    T_list = []
    for _ in range(sure_dk * 6):                    # 10 sn adım
        if sivi_asiri:
            T = Tl + (H - p.pcm_L) / p.pcm_cp_l     # sıvı fazın sıcaklığı (erime altına inebilir)
            if donar and T <= T_erime - asiri_soguma:
                sivi_asiri = False                  # çekirdeklenme: donma başlar
        if not sivi_asiri:
            if H > p.pcm_L:
                T = Tl + (H - p.pcm_L) / p.pcm_cp_l
            elif H >= 0:
                T = Ts + p.pcm_aralik * H / p.pcm_L
            else:
                T = Ts + H / p.pcm_cp_s
        H -= hA * (T - T_dondurucu) * 10 / kutle
        T_list.append(T)
    return np.array(T_list[::6])


def on_sogutma_durumu(T_pcm, T_erime=PCM_TM, pay=2.0, kararli_dk=15, sicrama=0.5):
    """Her dakika için 'soğutuluyor' ya da 'hazır'.
    Hazır: donmaya özgü sıçrama görüldü VE T_PCM <= T_erime - pay, en az 15 dk kararlı."""
    durum, sicrama_dk, alt_sayac = [], None, 0
    for i, T in enumerate(T_pcm):
        if sicrama_dk is None and i >= 5 and T - min(T_pcm[i - 5:i]) >= sicrama:
            sicrama_dk = i
        alt_sayac = alt_sayac + 1 if T <= T_erime - pay else 0
        durum.append("hazır" if (sicrama_dk is not None and alt_sayac >= kararli_dk) else "soğutuluyor")
    return durum, sicrama_dk


# ---------------------------------------------------------------------------
# Sınama
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import tahmin as T
    from senaryolar import PCM_LIST, ORTAM_LIST
    os.makedirs("cikti", exist_ok=True)

    # Kalan süre doğruluğu: 27 test koşusu, gerçek kalan süreyle karşılaştırma
    import pickle
    m = pickle.load(open("cikti/model_gbr.pkl", "rb"))
    hatalar, temkinli, ornek = [], [], None
    ac_h, ac_y = 0, 0
    for ti, tas in enumerate(TASARIMLAR):
        for pcm in PCM_LIST:
            for amb in ORTAM_LIST:
                seed = 9_000 + ti * 100 + int(pcm * 10) * 10 + int(amb)
                X, y, out, s_hava, _, rows = T.kosu(tas.UA, pcm, amb, seed)
                s_ort = out[:, 0]
                pr = m.predict(X)
                tah = [None] * out.shape[0]
                for r, v in zip(rows, pr):
                    tah[int(r)] = float(v)
                kalan, _ = kalan_birlesik(s_hava, s_ort, tah, tas.UA, pcm)
                urun = out[:, 2]
                asim = next((i for i in range(urun.size) if urun[i] > ESIK), None)
                if asim is None or pcm == 0:
                    continue
                for i in range(30, asim):
                    gercek = asim - i
                    hatalar.append(kalan[i] - gercek); temkinli.append(kalan[i] <= gercek)
                a = alarm_histerezis(tah)
                b = [v is not None and v >= ALARM_AC for v in tah]
                ac_h += gecis_sayisi(a); ac_y += gecis_sayisi(b)
                if tas.kisa == "T2" and pcm == 1.0 and amb == 30.0:
                    ornek = dict(t_dk=[60, 120, 180], kalan_dk=[round(float(kalan[i])) for i in (60, 120, 180)],
                                 gercek_dk=[asim - i for i in (60, 120, 180)])
    h = np.array(hatalar)
    # Ön soğutma: başarılı ve başarısız (donmayan) iki örnek
    T_ok = on_sogutma_simule(T_erime=3.0, donar=True)
    T_no = on_sogutma_simule(T_erime=3.0, donar=False)
    d_ok, s_ok = on_sogutma_durumu(T_ok, T_erime=3.0)
    d_no, s_no = on_sogutma_durumu(T_no, T_erime=3.0)
    sonuc = dict(
        kalan_sure=dict(koşu=18, ornek_sayisi=int(h.size), MAE_dk=round(float(np.abs(h).mean()), 1),
                        medyan_hata_dk=round(float(np.median(h)), 1),
                        temkinli_oran=round(float(np.mean(temkinli)), 3), ornek_T2_1kg_30C=ornek),
        alarm=dict(histerezisli_acilma=ac_h, histerezissiz_acilma=ac_y),
        on_sogutma=dict(
            basarili=dict(sicrama_dk=s_ok, hazir_dk=d_ok.index("hazır") if "hazır" in d_ok else None,
                          min_T=round(float(T_ok.min()), 2)),
            donmayan=dict(sicrama_dk=s_no, hazir_dk=d_no.index("hazır") if "hazır" in d_no else None,
                          T_120dk=round(float(T_no[120]), 2),
                          yalniz_sicaklik_kurali_hazir_dk=next((i for i in range(15, T_no.size)
                              if all(x <= 3.0 - 2 for x in T_no[i - 15:i])), None))))
    json.dump(sonuc, open("cikti/karar_destegi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(sonuc, ensure_ascii=False, indent=1))
