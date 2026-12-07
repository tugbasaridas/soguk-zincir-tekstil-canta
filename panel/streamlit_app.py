"""Yedek panel (Streamlit) — FastAPI + Chart.js paneli açılamazsa kullanılır.

Ana paneldeki hesapları aynen kullanır (panel/app.py içindeki _kosu ve _matris);
yalnızca arayüz farklıdır: canlı izleme, tasarım karşılaştırma ve sensör sağlığı.

Çalıştırma (depo kök klasöründen):
    python -m streamlit run panel/streamlit_app.py
"""
import os, sys

import pandas as pd
import streamlit as st

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
os.chdir(KOK)
from panel.app import _kosu, _matris, model_al, BOZULMALAR, sensor_karsilastirma  # noqa: E402
from senaryolar import PCM_LIST, ORTAM_LIST                                      # noqa: E402
import tahmin as T                                                               # noqa: E402
from termal_model import ESIK                                                    # noqa: E402

st.set_page_config(page_title="Soğuk Zincir İzleme · Yedek Panel", layout="wide")
st.title("Soğuk Zincir İzleme Paneli · yedek (Streamlit)")

with st.sidebar:
    tasarim = st.selectbox("Çanta tasarımı", ["T1", "T2", "T3"], index=1)
    pcm = st.selectbox("PCM (kg)", PCM_LIST, index=2)
    ortam = st.selectbox("Ortam (°C)", ORTAM_LIST, index=1)
    bozulma = st.selectbox("Sensör durumu", list(BOZULMALAR), format_func=lambda k: BOZULMALAR[k][0])
    model = st.selectbox("Tahmin modeli", list(T.MODELLER), index=2, format_func=lambda k: T.MODELLER[k][0])


def sa(dk):
    return "—" if dk is None else f"{int(dk) // 60}:{int(dk) % 60:02d}"


canli, kars, sensor = st.tabs(["Canlı izleme", "Tasarım karşılaştırma", "Sensör sağlığı"])

with canli:
    model_al(model)
    R = _kosu(tasarim, float(pcm), float(ortam), bozulma, model, 4242)
    t = st.slider("Zaman (dk)", 30, R["t_max"], min(150, R["t_max"]))
    tah = R["tahmin"][t]
    if R["alarm"][t]:
        st.warning(f"Uyarı: 30 dk sonra ürün {tah:.2f} °C (eşik {ESIK:g} °C)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("İç hava", f"{R['ic_hava'][t]:.2f} °C", "tahmini kayıt" if R["doldurulmus"][t] else "ölçülen",
              delta_color="off")
    c2.metric("Ürün tahmini (+30 dk)", "—" if tah is None else f"{tah:.2f} °C")
    kl = R["kalan_dk"][t]
    c3.metric("Kalan güvenli süre", "> 24 sa" if kl is None or kl >= 1440 else sa(kl))
    c4.metric("PCM erimiş", f"%{round(100 * R['pcm_erime_orani'][t])}" if pcm > 0 else "PCM yok")
    df = pd.DataFrame({"İç hava (sensör)": R["ic_hava"], "Ortam": R["ortam_sensor"],
                       "Ürün (simülasyon)": R["urun_referans"],
                       "Ürün tahmini (+30 dk)": [None] * T.UFUK + R["tahmin"][:len(R["tahmin"]) - T.UFUK]},
                      index=pd.Index(R["t_dk"], name="dk")).iloc[: t + 1]
    st.line_chart(df)
    st.caption(f"Doldurulan (tahmini) kayıt: {R['ozet']['doldurulan']} · "
               f"ilk uyarı {sa(R['ozet']['ilk_uyari_dk'])} · gerçek aşım {sa(R['ozet']['gercek_asim_dk'])}")

with kars:
    M = _matris()
    tab = pd.DataFrame(M["sonuc"])
    isi = tab.pivot_table(index=["tasarim", "pcm_kg"], columns="ortam", values="esik_suresi_h")
    st.subheader("6 °C eşiğine kadar geçen süre (saat)")
    st.dataframe(isi.style.background_gradient(cmap="RdYlGn").format("{:.1f}"))
    egri = pd.DataFrame({k: M["egriler"][f"{k}|{pcm:g}|{ortam:g}"] for k in ("T1", "T2", "T3")},
                        index=pd.Index(M["t_saat"], name="saat"))
    st.subheader(f"Ürün sıcaklığı · {pcm:g} kg PCM · {ortam:g} °C")
    st.line_chart(egri)

with sensor:
    S = pd.DataFrame(sensor_karsilastirma(tasarim, float(pcm), float(ortam), model))
    for k in ("ilk_uyari_dk", "gercek_asim_dk"):
        S[k] = S[k].map(sa)
    st.subheader("Sensör durumuna göre hata ve uyarı zamanı")
    st.dataframe(S.drop(columns="kod").rename(columns=dict(
        ad="Sensör durumu", mae="MAE (°C)", doldurulan="Doldurulan kayıt", ilk_uyari_dk="İlk uyarı",
        gercek_asim_dk="Gerçek aşım", erken_uyari_dk="Erken uyarı (dk)")), hide_index=True)
