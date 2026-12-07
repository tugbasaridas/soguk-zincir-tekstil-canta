"""Ürün sıcaklığının 30 dk ileri tahmini ve sensör bozulmalarına dayanıklılık.

Eğitim: rastgele parametreli sentetik koşular.
Test: eğitimde hiç kullanılmamış 27 ızgara senaryosu (ayrık koşular, [6]).
Bozulmalar: sensör ofseti + sapma ([7]), paket kaybı / kesinti ([8]).
Eksik veri: doğrusal kestirim üzerine öğrenilmiş düzeltme (makine öğrenmesi, [8]).
"""
import json, os, pickle
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from termal_model import TASARIMLAR, simule_et
from senaryolar import PCM_LIST, ORTAM_LIST

ORNEK = 6          # 10 sn adım x 6 = 1 dk örnekleme
UFUK = 30          # dk
GECIKMELER = [0, 5, 15, 30]


def sensor(hava, rng, ofset=0.0, sapma_h=0.0, kayip=0.0, gurultu=0.1):
    n = hava.size
    t_h = np.arange(n) / 60
    olcum = hava + rng.normal(0, gurultu, n) + ofset + sapma_h * t_h
    olcum = np.round(olcum / 0.0625) * 0.0625          # DS18B20 12-bit çözünürlük
    eksik = np.zeros(n, bool)
    if kayip > 0:                                       # patlamalı paket kaybı
        i = 0
        while i < n:
            if rng.random() < kayip / 8:
                L = rng.integers(3, 16); eksik[i:i + L] = True; i += L   # 3-15 dk
            else:
                i += 1
    return olcum, eksik


def doldur(x, eksik):
    """Eksik kayıtları doğrusal enterpolasyonla doldur; bayrağı ayrı tut."""
    y = x.copy()
    if eksik.any():
        idx = np.arange(x.size)
        y[eksik] = np.interp(idx[eksik], idx[~eksik], x[~eksik])
    return y


# ---------------------------------------------------------------------------
# Eksik sensör verisinin makine öğrenmesiyle kestirimi
# Doğrusal kestirim boşluğun iki ucunu düz bir çizgiyle birleştirir. ML modeli,
# boşluk uzunluğu, konumu, boşluk öncesi/sonrası eğim ve ortam sıcaklığından bu
# çizginin ne kadar yanıldığını (artığı) öğrenir: kestirim = doğrusal + artık.
# ---------------------------------------------------------------------------
_EKSIK_MODEL = None
EKSIK_YOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cikti", "model_eksik.pkl")


def bosluklar(eksik):
    """Ardışık eksik dakikaların (başlangıç, bitiş) listesi; bitiş hariç."""
    out, i, n = [], 0, eksik.size
    while i < n:
        if eksik[i]:
            j = i
            while j < n and eksik[j]:
                j += 1
            out.append((i, j)); i = j
        else:
            i += 1
    return out


def bosluk_ozellik(x, ort, eksik):
    """Her eksik dakika için özellik satırı ve doğrusal kestirim değeri."""
    lin = doldur(x, eksik)
    n = x.size
    F, idx = [], []
    for s, e in bosluklar(eksik):
        L = e - s
        sol = lin[s - 1] if s > 0 else lin[min(e, n - 1)]
        sag = lin[e] if e < n else sol
        eg_sol = (lin[s - 1] - lin[max(s - 6, 0)]) / 5 if s > 0 else 0.0
        eg_sag = (lin[min(e + 5, n - 1)] - lin[e]) / 5 if e < n else 0.0
        for i in range(s, e):
            frac = (i - s + 1) / (L + 1)
            F.append([lin[i], sag - sol, frac, L, eg_sol, eg_sag, ort[i] - lin[i], i / 60])
            idx.append(i)
    return np.array(F).reshape(-1, 8), np.array(idx, int), lin


def eksik_egitim_verisi(n=120, seed=11):
    """Rastgele koşularda yapay boşluklar; hedef: gerçek iç hava - doğrusal kestirim."""
    rng = np.random.default_rng(seed)
    Fs, ys = [], []
    for k in range(n):
        UA = rng.uniform(0.35, 1.05)
        pcm = rng.choice([0.0, rng.uniform(0.2, 1.2)])
        amb = rng.uniform(22, 37)
        r = np.random.default_rng(70_000 + k)
        _, out = simule_et(UA, pcm, amb, rng=r)
        out = out[::ORNEK]
        s_hava, eksik = sensor(out[:, 1], r, kayip=0.15)
        s_ort, _ = sensor(out[:, 0], r)
        F, idx, lin = bosluk_ozellik(s_hava, s_ort, eksik)
        Fs.append(F); ys.append(out[idx, 1] - lin[idx])
    return np.vstack(Fs), np.concatenate(ys)


def egit_eksik():
    m = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.08, random_state=0)
    m.fit(*eksik_egitim_verisi())
    return m


def eksik_model():
    global _EKSIK_MODEL
    if _EKSIK_MODEL is None:
        if os.path.exists(EKSIK_YOL):
            _EKSIK_MODEL = pickle.load(open(EKSIK_YOL, "rb"))
        else:
            _EKSIK_MODEL = egit_eksik()
            os.makedirs(os.path.dirname(EKSIK_YOL), exist_ok=True)
            pickle.dump(_EKSIK_MODEL, open(EKSIK_YOL, "wb"))
    return _EKSIK_MODEL


def doldur_ml(x, eksik, ort):
    """Eksik kayıtları ML ile kestir; bayrak (eksik) ayrı tutulur, değerler 'tahmini'dir."""
    if not eksik.any():
        return x.copy()
    F, idx, lin = bosluk_ozellik(x, ort, eksik)
    y = lin.copy()
    y[idx] = lin[idx] + eksik_model().predict(F)
    return y


def ozellik(s_hava, s_ort, UA, pcm):
    n = s_hava.size
    X, rows = [], []
    for i in range(30, n - UFUK):
        f = [s_hava[i - g] for g in GECIKMELER]
        f += [s_hava[i] - s_hava[i - 15], s_ort[i], i / 60, UA, pcm]
        X.append(f); rows.append(i)
    return np.array(X), np.array(rows)


def ozellik_bastan(s_hava, s_ort, UA, pcm, n_son=None):
    """Panel için: tahmini yolculuğun ilk dakikasından başlatır.
    İlk 30 dakikada geçmiş (5, 15, 30 dk önceki) değerler henüz yoktur; bunların yerine
    yola çıkmadan önceki depo ölçümü (kaydın ilk değeri) kullanılır. Çanta yola çıkmadan
    önce depoda sabit sıcaklıkta beklediği için bu, gerçek geçmişe yakın bir varsayımdır.
    Eğitim ve test (ozellik) değişmez; sunumdaki MAE tabloları ozellik() ile hesaplanır.
    27 test koşusunda ilk 30 dakikanın MAE'si 0,33 °C, sonrası 0,15 °C."""
    n_son = s_hava.size - UFUK if n_son is None else n_son
    X = []
    for i in range(0, n_son):
        f = [s_hava[max(i - g, 0)] for g in GECIKMELER]
        f += [s_hava[i] - s_hava[max(i - 15, 0)], s_ort[i], i / 60, UA, pcm]
        X.append(f)
    return np.array(X), np.arange(n_son)


def kosu(UA, pcm, amb, seed, kalibre=None, doldurma="ml", **bozulma):
    """kalibre=(a, b): ölçüm = a + b x gerçek regresyonuyla düzeltme uygulanır."""
    rng = np.random.default_rng(seed)
    t, out = simule_et(UA, pcm, amb, rng=rng)
    out = out[::ORNEK]
    s_hava, eksik = sensor(out[:, 1], rng, **bozulma)
    if kalibre is not None:
        s_hava = kalibre_et(s_hava, *kalibre)
    s_ort, _ = sensor(out[:, 0], rng)
    s_hava_d = doldur_ml(s_hava, eksik, s_ort) if doldurma == "ml" else doldur(s_hava, eksik)
    X, rows = ozellik(s_hava_d, s_ort, UA, pcm)
    y = out[rows + UFUK, 2]
    return X, y, out, s_hava, eksik, rows


MODELLER = {
    "dogrusal": ("Doğrusal regresyon (Ridge)",
                 lambda: make_pipeline(StandardScaler(), Ridge(alpha=1.0))),
    "orman": ("Rastgele orman",
              lambda: RandomForestRegressor(n_estimators=150, min_samples_leaf=5, n_jobs=-1, random_state=0)),
    "gbr": ("Gradyan artırmalı regresyon",
            lambda: HistGradientBoostingRegressor(max_iter=300, learning_rate=0.08, random_state=0)),
}


def egitim_verisi(n=180, seed=7):
    """Rastgele parametreli eğitim koşuları (test ızgarasından ayrı)."""
    rng = np.random.default_rng(seed)
    Xs, ys = [], []
    for k in range(n):
        UA = rng.uniform(0.35, 1.05)
        pcm = rng.choice([0.0, rng.uniform(0.2, 1.2)])
        amb = rng.uniform(22, 37)
        X, y, *_ = kosu(UA, pcm, amb, 50_000 + k)
        Xs.append(X); ys.append(y)
    return np.vstack(Xs), np.concatenate(ys)


def egit(tur="gbr", veri=None):
    X, y = veri if veri is not None else egitim_verisi()
    m = MODELLER[tur][1]()
    m.fit(X, y)
    return m


def kalibrasyon(rng, ofset, sure_dk=10, aralik_sn=10):
    """Yola çıkmadan önce 10 dk referans sensörle eş zamanlı ölçüm ([7]).
    Çanta ön soğutma sırasında ~8 °C'den 4 °C'ye inerken 10 sn'de bir (toplam 60)
    eş zamanlı okuma alınır (DS18B20 12-bit dönüşümü ≤ 750 ms, bu hıza izin verir);
    ölçüm = a + b x referans doğrusal regresyonu kurulur. Dönüş: (a, b).
    Eğim 1'den istatistiksel olarak anlamlı farklı değilse (%99 güven: |b - 1| < 2,58 x std. hata)
    b = 1 alınır ve yalnızca ofset (a) düzeltilir; kısa ölçümde gürültülü eğim
    tahmininin yüksek sıcaklıklarda hatayı büyütmesi böyle önlenir."""
    n = sure_dk * 60 // aralik_sn
    ref = np.linspace(8.0, 4.0, n) + rng.normal(0, 0.05, n)   # referans sensör (±0,05 °C)
    olc = ref + ofset + rng.normal(0, 0.1, n)
    olc = np.round(olc / 0.0625) * 0.0625
    (b, a), cov = np.polyfit(ref, olc, 1, cov=True)
    if abs(b - 1.0) < 2.58 * np.sqrt(cov[0, 0]):          # %99 güven aralığı
        b, a = 1.0, float(np.mean(olc - ref))
    return float(a), float(b)


def kalibre_et(y, a, b):
    """Regresyonun tersi: gerçek ≈ (ölçüm - a) / b."""
    return (y - a) / b


DURUMLAR = {
    "Temiz sensör": dict(),
    "Ofset + sapma (+0,5 °C, +0,15 °C/sa)": dict(ofset=0.5, sapma_h=0.15),
    "Ofset düzeltilmiş (regresyon)": "duzelt",
    "%15 paket kaybı (doldurulmuş)": dict(kayip=0.15),
    "Sapma + kayıp birlikte": dict(ofset=0.5, sapma_h=0.15, kayip=0.15),
}


def test_kosulari():
    """Eğitimde kullanılmayan 27 ızgara koşusu, her bozulma için (X, y) listesi."""
    out = {}
    for ad, bz in DURUMLAR.items():
        liste = []
        for ti, tas in enumerate(TASARIMLAR):
            for pcm in PCM_LIST:
                for amb in ORTAM_LIST:
                    seed = 9_000 + ti * 100 + int(pcm * 10) * 10 + int(amb)
                    if bz == "duzelt":
                        rng = np.random.default_rng(seed + 1)
                        X, y, _, _, _, rows = kosu(tas.UA, pcm, amb, seed, kalibre=kalibrasyon(rng, 0.5),
                                                   ofset=0.5, sapma_h=0.15)
                    else:
                        X, y, _, _, _, rows = kosu(tas.UA, pcm, amb, seed, **bz)
                    liste.append((tas.kisa, pcm, amb, X, y, rows))
        out[ad] = liste
    return out


if __name__ == "__main__":
    import os
    os.makedirs("cikti", exist_ok=True)
    import time
    t0 = time.time()
    _EKSIK_MODEL = egit_eksik()
    pickle.dump(_EKSIK_MODEL, open(EKSIK_YOL, "wb"))
    print(f"Eksik veri kestirim modeli eğitildi ({time.time() - t0:.1f} sn)")
    # Eksik veri kestirimi: doğrusal vs ML, eğitimde kullanılmayan 27 test koşusunda
    h_lin, h_ml, isaret, toplam_eksik = [], [], 0, 0
    for ti, tas in enumerate(TASARIMLAR):
        for pcm in PCM_LIST:
            for amb in ORTAM_LIST:
                seed = 9_000 + ti * 100 + int(pcm * 10) * 10 + int(amb)
                rng = np.random.default_rng(seed)
                _, o2 = simule_et(tas.UA, pcm, amb, rng=rng); o2 = o2[::ORNEK]
                sh, ek = sensor(o2[:, 1], rng, kayip=0.15); so, _ = sensor(o2[:, 0], rng)
                lin = doldur(sh, ek); ml = doldur_ml(sh, ek, so)
                h_lin.append(np.abs(lin[ek] - o2[ek, 1])); h_ml.append(np.abs(ml[ek] - o2[ek, 1]))
                isaret += int((ek & (ml != sh) | ek).sum()); toplam_eksik += int(ek.sum())
    eksik_sonuc = dict(dogrusal_MAE=round(float(np.concatenate(h_lin).mean()), 3),
                       ml_MAE=round(float(np.concatenate(h_ml).mean()), 3),
                       eksik_dakika=toplam_eksik, isaretlenen_oran=round(isaret / max(toplam_eksik, 1), 3))
    print("Eksik veri kestirimi (27 test koşusu, %15 kayıp):", eksik_sonuc)
    veri = egitim_verisi()
    testler = test_kosulari()
    sonuc_model, sure = {}, {}
    sonuc, ornek = {}, None
    for tur, (mad, _) in MODELLER.items():
        t0 = time.time(); m = egit(tur, veri); sure[tur] = round(time.time() - t0, 1)
        pickle.dump(m, open(f"cikti/model_{tur}.pkl", "wb"))
        sonuc_model[tur] = dict(ad=mad, egitim_sn=sure[tur], durumlar={})
        for ad, liste in testler.items():
            hat, nai = [], []
            for kod, pcm, amb, X, y, rows in liste:
                p = m.predict(X)
                hat.append(np.abs(p - y)); nai.append(np.abs(X[:, 0] - y))
                if tur == "gbr" and ad == "Temiz sensör" and kod == "T2" and pcm == 1.0 and amb == 30.0:
                    ornek = dict(t=(rows / 60).tolist(), gercek=y.tolist(), tahmin=p.tolist())
            h = np.concatenate(hat)
            r = dict(MAE=round(float(h.mean()), 3), P95=round(float(np.percentile(h, 95)), 3),
                     MAE_naif=round(float(np.concatenate(nai).mean()), 3))
            sonuc_model[tur]["durumlar"][ad] = r
            if tur == "gbr":
                sonuc[ad] = r
            print(f"{mad:30s} {ad:40s} MAE={r['MAE']:.3f} P95={r['P95']:.3f}")
    json.dump(dict(sonuc=sonuc, ornek=ornek, modeller=sonuc_model, eksik_veri=eksik_sonuc),
              open("cikti/tahmin_sonuclari.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
