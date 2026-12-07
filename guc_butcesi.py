"""Düşük güç tüketimi ve batarya ömrü analizi (ESP8266 + DS18B20).

Sunumdaki karşılığı:
  - Disiplinlerin rolleri (EE): "... düşük güç tüketimi analizlerini yürütmektedir"
  - İş planı (17): "Düşük güç tüketimi ve batarya verimlilik analizi"

Akım değerleri üretici veri sayfalarından alınmıştır:
  - ESP8266EX (Espressif datasheet ve "ESP8266 Low Power Solutions"):
      Wi-Fi TX (802.11b) ~170 mA, Modem-sleep ~15 mA, Light-sleep ~0,9 mA (DTIM3),
      Deep-sleep ~20 µA
  - DS18B20 (Maxim/Analog Devices datasheet): dönüşüm sırasında en çok 1,5 mA,
      12-bit dönüşüm süresi en çok 750 ms, bekleme ~1 µA
VARSAYIMLAR (prototipte ölçülmeli): derin uykudan uyanıp Wi-Fi'ye bağlanma + gönderme
ortalama 80 mA'de 2,5 sn; 2000 mAh Li-ion batarya, regülatör kaybı ihmal edildi.

    python guc_butcesi.py
"""
import json, os

TX, MODEM, LIGHT, DEEP = 170.0, 15.0, 0.9, 0.020          # mA
DS_AKTIF, DS_SURE, DS_BEKLE = 1.5, 0.75, 0.001             # mA, sn, mA
UYAN_BAGLAN_mA, UYAN_BAGLAN_sn = 80.0, 2.5                 # varsayım
GONDER_sn = 0.5                                            # bağlıyken bir paketin gönderimi (varsayım)
BATARYA_mAh = 2000.0
OLCUM_ARALIK_sn = 60                                       # 1 dk'da bir ölçüm (sunumdaki gibi)


def senaryolar():
    T = OLCUM_ARALIK_sn
    ds = DS_AKTIF * DS_SURE / T + DS_BEKLE
    s = {
        "A · Wi-Fi sürekli bağlı (modem-sleep), her dk gönder":
            MODEM + TX * GONDER_sn / T + ds,
        "B · Light-sleep ile bağlı kal, her dk gönder":
            LIGHT + TX * GONDER_sn / T + MODEM * DS_SURE / T + ds,
        "C · Deep-sleep, her dk uyan-bağlan-gönder":
            DEEP + UYAN_BAGLAN_mA * UYAN_BAGLAN_sn / T + MODEM * DS_SURE / T + ds,
        "D · Deep-sleep, her dk ölç, 10 dk'da bir toplu gönder":
            DEEP + UYAN_BAGLAN_mA * UYAN_BAGLAN_sn / (10 * T) + MODEM * DS_SURE / T + ds,
    }
    out = []
    for ad, I in s.items():
        out.append(dict(senaryo=ad, ort_akim_mA=round(I, 2),
                        sefer_8sa_mAh=round(I * 8, 1),
                        batarya_omru_sa=round(BATARYA_mAh / I, 0),
                        sefer_sayisi=int(BATARYA_mAh / (I * 8))))
    return out


# ---------------------------------------------------------------------------
# Hedef donanım: Seeed XIAO nRF52840 + 3 x TMP117 + SHT31 + reed anahtar + buzzer
# (sunumdaki "Kuryeye Uygun Sensör Modülü"). Dakikada bir ölçüm, kayıt modül belleğinde;
# teslimattan sonra USB-C ile aktarım (depoda BLE ağ geçidi planlı). Mobil uygulama yoktur.
# BLE satırları temkinli bırakıldı: telefona sürekli bağlantı gerekmediği için gerçek akım daha düşük olabilir.
# Kaynak: TI TMP117, Sensirion SHT3x, Nordic nRF52840 ve Seeed XIAO belgeleri.
# BLE reklam ortalaması TAHMİNİDİR (Nordic güç profili aracıyla doğrulanmalı).
# ---------------------------------------------------------------------------
HEDEF = [  # (bileşen, ortalama akım µA, açıklama)
    ("XIAO nRF52840 kart uyku (RTC açık)", 5.0, "5 µA sürekli"),
    ("BLE reklam, 1 s aralık (tahmini)", 15.0, "ortalama"),
    ("BLE veri aktarımı", 6400 * 0.050 / 60, "6,4 mA x 50 ms / dk"),
    ("MCU ölçüm ve işlem", 3000 * 0.020 / 60, "3 mA x 20 ms / dk"),
    ("SHT31 ölçüm + bekleme", 800 * 0.015 / 60 + 0.2, "800 µA x 15 ms / dk + 0,2 µA"),
    ("3 x TMP117 tek ölçüm + kapalı", 3 * (135 * 0.0155 / 60 + 0.15), "135 µA x 15,5 ms / dk + 0,15 µA, x3"),
    ("Reed anahtar ve çekme direnci", 0.3, "tahmini"),
    ("Buzzer, ihlalde 2 s/gün", 20000 * 2 / 86400, "20 mA x 2 s / gün"),
]
HEDEF_PIL_mAh, HEDEF_SINIR_uA = 1000.0, 110.0


def hedef_donanim():
    toplam = sum(a for _, a, _ in HEDEF)
    return dict(kalemler=[dict(bilesen=b, ort_uA=round(a, 2), aciklama=c) for b, a, c in HEDEF],
                toplam_uA=round(toplam, 1), hedef_uA=HEDEF_SINIR_uA, hedef_saglandi=toplam <= HEDEF_SINIR_uA,
                teorik_omur_yil=round(HEDEF_PIL_mAh * 1000 / toplam / 8760, 1))


if __name__ == "__main__":
    os.makedirs("cikti", exist_ok=True)
    o = senaryolar()
    json.dump(o, open("cikti/guc_butcesi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    h = hedef_donanim()
    json.dump(h, open("cikti/guc_hedef_donanim.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Hedef donanım:", h["toplam_uA"], "µA, teorik ömür", h["teorik_omur_yil"], "yıl")
    for r in o:
        print(r)
    print("\nÖneri: D modu. 6 °C eşiğine yaklaşıldığında (ör. 5,5 °C) toplu gönderim beklenmeden "
          "anında gönderilir; panel uyarıyı eşikten yaklaşık 1 saat önce ürettiği için (örnek senaryoda 64 dk) 10 dk gecikme kabul edilebilir.")
