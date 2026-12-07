"""Tüm ön çalışmayı sırayla çalıştırır ve cikti/ klasörünü üretir.

    python calistir_hepsi.py

Sıra: 27 senaryo -> tahmin modelleri (3 model + eksik veri modeli) -> grafikler ->
deneysel doğrulama -> ek analizler (ön koşullandırma, duyarlılık, sensör konumu,
güç bütçesi, panel gecikme testi, PCM erime sıcaklığı,
karar desteği, bağımsız el hesabı).
"""
import runpy, sys, time

ADIMLAR = [
    ("senaryolar.py", "3 tasarım x 3 PCM x 3 ortam = 27 senaryo"),
    ("tahmin.py", "Tahmin modelleri: eğitim + ayrık test + sensör bozulmaları"),
    ("grafikler.py", "Rapor grafikleri"),
    ("dogrulama.py", "Termal modelin açık deney verisiyle doğrulanması"),
    ("on_kosullandirma.py", "PCM ön koşullandırması / aşırı soğuma etkisi"),
    ("duyarlilik.py", "Parametre belirsizliği: duyarlılık analizi"),
    ("sensor_konumu.py", "Çanta içi kritik sensör konumu"),
    ("guc_butcesi.py", "ESP8266 + DS18B20 güç tüketimi ve batarya ömrü"),
    ("gecikme_testi.py", "Panelin yeni kayıttan sonra uyarı üretme süresi"),
    ("pcm_erime.py", "PCM erime sıcaklığı: 5 °C ile 3 °C karşılaştırması"),
    ("karar_destegi.py", "Kalan güvenli süre, histerezisli alarm, ön soğutma kontrolü"),
    ("el_hesabi.py", "Bağımsız el hesabı, güneş etkisi ve U değerleri"),
]

for dosya, aciklama in ADIMLAR:
    t0 = time.time()
    print(f"\n=== {dosya}: {aciklama}")
    sys.argv = [dosya]
    runpy.run_path(dosya, run_name="__main__")
    print(f"--- {dosya} bitti ({time.time() - t0:.1f} sn)")
print("\nTamam. Sonuçlar cikti/ klasöründe. Paneli açmak için: python -m uvicorn panel.app:app --port 8000")
