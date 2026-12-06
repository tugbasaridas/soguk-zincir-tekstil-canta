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


if __name__ == "__main__":
    os.makedirs("cikti", exist_ok=True)
    o = senaryolar()
    json.dump(o, open("cikti/guc_butcesi.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for r in o:
        print(r)
    print("\nÖneri: D modu. 6 °C eşiğine yaklaşıldığında (ör. 5,5 °C) toplu gönderim beklenmeden "
          "anında gönderilir; panel uyarıyı eşikten yaklaşık 1 saat önce ürettiği için (örnek senaryoda 64 dk) 10 dk gecikme kabul edilebilir.")
