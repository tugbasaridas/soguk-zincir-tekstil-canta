# Tekstil Tabanlı Soğuk Zincir Çantaları: Termal Simülasyon, Sıcaklık Tahmini ve Web İzleme

Yoğurt taşımacılığı için tasarlanan, faz değiştiren malzeme (PCM) içeren **üç tekstil çanta tasarımının** sıcaklık koruma performansını karşılaştıran, ürün sıcaklığını **30 dakika önceden tahmin eden** ve eşik aşılmadan **uyarı veren** simülasyon ve yazılım prototipi.

> Disiplinler arası mühendislik projesi · Tekstil, Gıda, Elektrik-Elektronik ve Bilgisayar Mühendisliği

![Canlı izleme ekranı](docs/img/panel_canli.png)

## Ne yapıyor?

| Bileşen | Açıklama |
|---|---|
| **Termal model** | 3 düğümlü (iç hava, ürün, PCM) toplu parametreli ısı transferi modeli; PCM için entalpi yöntemi, PCM cepli astar, dağıtım duraklarında kapak açılması |
| **Senaryolar** | 3 tasarım × 3 PCM miktarı (0 / 0,5 / 1 kg) × 3 ortam sıcaklığı (25 / 30 / 35 °C) = **27 senaryo**, her biri 8 saat |
| **Deneysel doğrulama** | Model, PCM’li yalıtımlı kutu için yayımlanmış **açık deney verisiyle** karşılaştırılır (10 koşul) |
| **Sensör modeli** | DS18B20 benzeri sensör: gürültü, 0,0625 °C çözünürlük, ofset + sapma, patlamalı paket kaybı |
| **Veri iyileştirme** | Regresyonla kalibrasyon (ofset düzeltme), eksik verinin kestirimi ve **“tahmini” olarak işaretlenmesi** |
| **Tahmin** | 30 dk ileri ürün sıcaklığı; **3 model** karşılaştırılır: Ridge (doğrusal regresyon), rastgele orman, gradyan artırma. Eğitim ve test koşuları birbirinden ayrıdır |
| **Web paneli** | FastAPI + Chart.js (yedek: Streamlit): canlı izleme, eşik uyarısı, olay kaydı, tasarım karşılaştırma, sensör sağlığı, model seçimi, **CSV ile kayıt yükleme** |

Fiziksel donanım kullanılmaz; sensör ve veri akışı yazılımda modellenir.

## Web uygulamasını çalıştırma

### Seçenek 1 · Tarayıcıda, kurulum olmadan (GitHub Codespaces)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/tugbasaridas/soguk-zincir-tekstil-canta)

Düğmeye basın ve **Create codespace** deyin. Ortam kurulurken bağımlılıklar yüklenir, ön çalışma çalıştırılır ve panel 8000 portunda kendiliğinden açılır (ilk kurulum birkaç dakika sürer). Panel açılmazsa alttaki **Ports** sekmesinde 8000’in yanındaki küre simgesine tıklayın.

### Seçenek 2 · İnternette yayına alma (Render, isteğe bağlı)

Depodaki `render.yaml` hazırdır: [render.com](https://render.com) → **New → Blueprint** → bu depoyu seçin. Herkesin açabileceği bir bağlantı verir. Ücretsiz planda servis bir süre kullanılmazsa uykuya geçer; ilk açılış yaklaşık 1 dakika sürebilir.

### Seçenek 3 · Kendi bilgisayarınızda

Python 3.10 veya üzeri gerekir.

```bash
git clone https://github.com/tugbasaridas/soguk-zincir-tekstil-canta.git
cd soguk-zincir-tekstil-canta

python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 1) Tüm ön çalışmayı çalıştır (~30 sn) -> cikti/ klasörü
python calistir_hepsi.py

# 2) Web panelini aç
python -m uvicorn panel.app:app --port 8000
# Tarayıcı: http://localhost:8000

# Yedek panel (Streamlit), ana panel açılamazsa:
python -m streamlit run panel/streamlit_app.py
# Tarayıcı: http://localhost:8501
```

Panel ilk açılışta, `cikti/` içinde eğitilmiş model yoksa varsayılan modeli (gradyan artırma) kendisi eğitir; diğer modeller panelde ilk seçildiklerinde eğitilir.

### Panel kısayolları

Ekran görüntüsü ya da sunumda doğrudan bir duruma gitmek için URL parametreleri:

```
http://localhost:8000/?tab=canli&tasarim=T2&pcm=1&ortam=30&bozulma=kayip&model=gbr&t=150
http://localhost:8000/?tab=karsilastirma&pcm=1&ortam=30
http://localhost:8000/?tab=sensor&tasarim=T2&pcm=1&ortam=30
http://localhost:8000/?tab=canli&kayit=ornek&t=170
```

| Parametre | Değerler |
|---|---|
| `tab` | `canli`, `karsilastirma`, `sensor` |
| `tasarim` | `T1`, `T2`, `T3` |
| `pcm` | `0`, `0.5`, `1` |
| `ortam` | `25`, `30`, `35` |
| `bozulma` | `temiz`, `sapma`, `duzeltilmis`, `kayip`, `hepsi` |
| `model` | `dogrusal`, `orman`, `gbr` |
| `t` | dakika (kaydırıcının konumu) |
| `kayit=ornek` | örnek CSV kaydını yükler |

## Klasör yapısı

```
├── termal_model.py        # Çanta tasarımları ve 3 düğümlü ısı transferi modeli
├── senaryolar.py          # 27 senaryonun simülasyonu, eşik süreleri
├── tahmin.py              # Sensör modeli, bozulmalar, 3 tahmin modeli, ayrık test
├── dogrulama.py           # Açık deney verisiyle model doğrulama
├── grafikler.py           # Rapor grafikleri (PNG)
├── on_kosullandirma.py    # PCM ön koşullandırması / aşırı soğuma analizi
├── duyarlilik.py          # Parametre belirsizliği: duyarlılık (tornado) analizi
├── sensor_konumu.py       # Çanta içi kritik sensör konumu
├── guc_butcesi.py         # ESP8266 + DS18B20 güç tüketimi ve batarya ömrü
├── gecikme_testi.py       # Panelin yeni kayıttan sonra uyarı üretme süresi (≤ 5 sn)
├── pcm_erime.py           # PCM erime sıcaklığı: 5 °C ile 3 °C karşılaştırması
├── karar_destegi.py       # Kalan güvenli süre, histerezisli alarm, PCM ön soğutma kontrolü
├── el_hesabi.py           # Bağımsız el hesabı, güneş etkisi, U değerleri, duvar profili ve çiğ noktası
├── calistir_hepsi.py      # Hepsini sırayla çalıştırır
├── ornek_kayit_uret.py    # CSV yükleme için örnek biçim dosyası üretir
├── ornek_kayit_formati.csv
├── panel/
│   ├── app.py             # FastAPI arka uç (REST API)
│   ├── streamlit_app.py   # Yedek panel (Streamlit): aynı hesaplar, sade arayüz
│   └── static/            # Arayüz: index.html, app.js, style.css, Chart.js
├── veri/                  # Doğrulama veri seti (CC BY 4.0, bkz. veri/README.md)
├── docs/img/              # README görselleri
├── .devcontainer/         # GitHub Codespaces ayarı (tek tıkla çalıştırma)
└── render.yaml            # Render.com'da yayına alma ayarı
```

## Çanta tasarımları

Hepsi 30 × 20 × 25 cm; iç astara 0 / 0,5 / 1 kg PCM cebi dikilir.

| Tasarım | Katmanlar (dıştan içe) | Toplam ısıl direnç |
|---|---|---|
| **T1** · İnce yansıtıcı nonwoven | Polyester (1 mm) + nonwoven keçe (5 mm) + alüminize yansıtıcı astar | ≈ 0,40 m²K/W |
| **T2** · Elyaf dolgulu çok katmanlı | PU kaplı polyester oxford (1 mm) + silikonize elyaf dolgu (15 mm) + alüminize astar | ≈ 0,65 m²K/W |
| **T3** · 3B aralıklı kumaş + dolgu | T2 + 3B aralıklı (spacer) kumaş (10 mm) | ≈ 0,87 m²K/W |

Toplam ısıl direnç R = Rs + Σ(d/k) + R_astar üç mekanizmadan hesaplanır (Rs: ISO 6946 iç ve dış yüzey dirençleri, 0,13 + 0,04 = 0,17 m²K/W; k: dış kumaş 0,05, keçe ve elyaf 0,04, spacer kumaş 0,045 W/mK): kumaş katmanlarında **iletim** (d/k), yüzeylerde ve astar arkasındaki 2 mm hava boşluğunda **taşınım**, aynı boşlukta **ışınım**. Alüminize astarın düşük yayıcılığı (ε ≈ 0,05) ışınım katsayısını 4,3'ten 0,26 W/m²K'ye düşürür; astar katmanının direnci bu sayede 0,061'den 0,082 m²K/W'ye çıkar (`yansitici_astar_R()`).

Kumaş, yoğurt ve PCM parametreleri literatür aralıklarından seçilmiş **varsayımlardır** (aralıkların etkisi `duyarlilik.py` ile ölçülür); `termal_model.py` dosyasının başındaki sabitlerden değiştirilebilir.

## Ön çalışma sonuçları

**Model doğrulama:** 10 deney koşulunda, modele hiçbir ayar yapılmadan **MAE 0,86 °C, RMSE 1,14 °C**.

![Model doğrulama](docs/img/model_dogrulama.png)

**30 °C ortam, 1 kg PCM:** Ürünün 6 °C’yi aşma süresi T1 2,1 sa · T2 3,3 sa · T3 5,0 sa. PCM’siz hiçbir tasarım 1 saatten fazla dayanmıyor.

![Ürün sıcaklığı](docs/img/urun_sicakligi_30C_1kgPCM.png)

**Tahmin modelleri:** en iyi model (gradyan artırma) temiz veride 30 dk ileri tahminde **0,15 °C** ortalama hata yapıyor. Ayrıntılar [Makine öğrenmesi](#makine-öğrenmesi) bölümünde.

| Tasarım karşılaştırma | Sensör sağlığı |
|---|---|
| ![](docs/img/panel_karsilastirma.png) | ![](docs/img/panel_sensor.png) |

## Makine öğrenmesi

### Problem

Sahada ürünün (yoğurdun) iç sıcaklığı ölçülmez; yalnızca çanta içindeki **hava sensörü** ve dış **ortam sensörü** vardır. Amaç, bu ölçümlerden ürünün **30 dakika sonraki sıcaklığını** tahmin edip eşik (6 °C) aşılmadan uyarı vermektir. Bu bir **regresyon** problemidir: hem “sanal sensör” (ölçülmeyen ürün sıcaklığı) hem de ileriye dönük tahmin.

### Veri

| | Eğitim | Test |
|---|---|---|
| Kaynak | Termal modelden **180 rastgele taşıma koşusu** | **27 senaryo ızgarası** (3 tasarım × 3 PCM × 3 ortam) |
| Parametreler | Isıl geçirgenlik UA 0,35–1,05 W/K, PCM 0 ya da 0,2–1,2 kg, ortam 22–37 °C (sürekli, rastgele) | Sabit ızgara değerleri, farklı rastgele tohumlar |
| Örnek sayısı | 75 780 (dakikalık) | 11 367 (her sensör durumu için) |

Eğitim ve test **koşu bazında** ayrıdır: bir taşıma koşusunun hiçbir dakikası hem eğitimde hem testte yer almaz. Literatür, sentetik veride rastgele satır bölmenin başarıyı şişirdiğini gösterdiği için ([6] Loisel vd.) bu yol seçildi.

### Girdi özellikleri (her dakika için 9 özellik)

| Özellik | Açıklama |
|---|---|
| `T_hava(t)`, `T_hava(t−5)`, `T_hava(t−15)`, `T_hava(t−30)` | İç hava sensörünün şimdiki ve geçmiş değerleri (dakika) |
| `T_hava(t) − T_hava(t−15)` | Son 15 dakikadaki ısınma hızı |
| `T_ortam(t)` | Dış ortam sensörü |
| `t` | Taşımanın başından beri geçen süre (saat) |
| `UA` | Çanta tasarımının toplam ısıl geçirgenliği (W/K) |
| `PCM kütlesi` | kg |

**Hedef:** `T_ürün(t + 30 dk)`.

### Sensör bozulmaları ve ön işleme

| Durum | Nasıl üretiliyor? | Nasıl işleniyor? |
|---|---|---|
| Temiz | σ = 0,1 °C gürültü + 0,0625 °C çözünürlük (DS18B20, 12 bit) | — |
| Ofset + sapma | +0,5 °C ofset, saatte +0,15 °C kayma | Yola çıkmadan 10 dk (10 sn'de bir, 60 okuma) referans sensörle **doğrusal regresyon kalibrasyonu** `ölçüm = a + b·referans`; düzeltme `(ölçüm − a)/b`. Eğim 1'den anlamlı farklı değilse (%99 güven) yalnızca ofset düzeltilir |
| Paket kaybı | %15, 3–15 dakikalık kesintiler halinde | **Makine öğrenmesiyle kestirilir** (aşağıya bakın), `doldurulmus=True` bayrağıyla "tahmini" olarak ayrı tutulur |
| Sapma + kayıp | İkisi birlikte | — |

**Eksik veri kestirimi (ML):** Doğrusal kestirim boşluğun iki ucunu düz çizgiyle birleştirir. Ayrı bir gradyan artırma modeli (`doldur_ml`), boşluk uzunluğu, boşluktaki konum, boşluk öncesi/sonrası eğim ve ortam sıcaklığından bu çizginin hatasını öğrenir; kestirim = doğrusal + öğrenilen düzeltme. 120 ayrı eğitim koşusunda eğitildi, 27 test koşusundaki 1946 eksik dakikada sınandı:

| Yöntem | Eksik dakikalarda MAE (gerçek iç havaya göre) |
|---|---|
| Doğrusal kestirim | 0,27 °C |
| **ML kestirimi** | **0,18 °C** |

Kestirilen dakikaların %100'ü "tahmini" bayrağı taşır.

Modeller **yalnızca temiz veriyle** eğitilir; bozulmalar sadece testte uygulanır. Böylece “model hiç görmediği sensör hatalarına ne kadar dayanıklı?” sorusu ölçülür.

### Modeller

| Model | scikit-learn | Ayarlar |
|---|---|---|
| Ridge (doğrusal regresyon) | `Ridge` (`StandardScaler` ile) | `alpha=1.0` |
| Rastgele orman | `RandomForestRegressor` | `n_estimators=150, min_samples_leaf=5` |
| Gradyan artırma | `HistGradientBoostingRegressor` | `max_iter=300, learning_rate=0.08` |
| Naif (karşılaştırma) | — | “30 dk sonraki ürün sıcaklığı = şimdiki iç hava sıcaklığı” |

### Sonuçlar (eğitimde kullanılmayan 27 koşu)

MAE: ortalama mutlak hata · P95: hataların %95’inin altında kaldığı değer (°C)

| Model | Temiz MAE / P95 | Ofset + sapma | Ofset düzeltilmiş | %15 paket kaybı | Sapma + kayıp |
|---|---|---|---|---|---|
| Ridge (doğrusal regresyon) | 0,46 / 1,19 | 1,04 / 2,18 | 0,73 / 1,75 | 0,46 / 1,18 | 1,04 / 2,17 |
| Rastgele orman | 0,15 / 0,43 | 0,98 / 1,67 | 0,57 / 1,23 | 0,16 / 0,44 | 0,99 / 1,67 |
| **Gradyan artırma** | **0,15 / 0,40** | **0,94 / 1,60** | **0,56 / 1,19** | **0,15 / 0,40** | **0,95 / 1,61** |
| Naif | 1,55 | 2,63 | 2,16 | 1,55 | 2,63 |

**Yorum**
- **Gradyan artırma** her durumda en iyi; panelde varsayılan model odur. Rastgele orman çok yakın ama dosyası çok daha büyük (~165 MB) ve eğitimi daha yavaş.
- **Ridge (doğrusal regresyon)** temiz veride 3 kat fazla hata yapıyor: PCM eridikçe oluşan sıcaklık platosu ve PCM bitince başlayan hızlı yükseliş doğrusal değil.
- **Sensör sapması** üç modeli de bozuyor (0,15 → 0,94 °C). Sorun modelde değil veride; regresyon kalibrasyonu hatayı %40 azaltıyor (0,94 → 0,56 °C), saatlik kayma ise kalıyor. Kalibrasyon bu yüzden elektrik-elektronik iş paketinin kritik adımı.
- **%15 paket kaybı**, eksik veriler ML ile kestirildiğinde tahmin hatasını neredeyse hiç artırmıyor (0,15 → 0,15 °C).
- Panelde, ofsetli sensör uyarıyı çok erken veriyor (örnek senaryoda 1:33 yerine 2:39’da gelmesi gereken uyarı). Bu “erken uyarı” iyi görünse de **yanlış alarm** demektir.

**Sınır:** Modeller sentetik veriyle eğitilip sentetik veriyle test edilmiştir; gerçek ölçümlerde başarı daha düşük olabilir. Termal modelin kendisi açık deney verisiyle doğrulanmıştır (yukarıda), ancak tahmin modelleri henüz gerçek bir taşıma kaydıyla sınanmamıştır. Panelin **CSV yükleme** özelliği bunun için hazırdır.

### Yeniden üretme ve yeni model ekleme

```bash
python tahmin.py      # 3 modeli eğitir, 27 koşuda 5 sensör durumunda test eder
                      # -> cikti/tahmin_sonuclari.json, cikti/model_*.pkl
```

Yeni bir model eklemek için `tahmin.py` içindeki `MODELLER` sözlüğüne bir satır eklemek yeterlidir; panel ve karşılaştırma tablosu onu otomatik olarak gösterir:

```python
MODELLER = {
    ...
    "mlp": ("Yapay sinir ağı", lambda: make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(64, 32), max_iter=300))),
}
```

## Ek analizler

Sunumda yöntem ya da risk tedbiri olarak geçen her analiz kodda ayrı bir dosyadır ve `calistir_hepsi.py` ile yeniden üretilir.

### PCM ön koşullandırması ve aşırı soğuma (`on_kosullandirma.py`)

PCM paketleri taşımadan önce 3 °C'de tamamen dondurulur (protokol). Aşırı soğuma (supercooling) ya da yetersiz soğutma yüzünden PCM'in bir kısmı sıvı kalırsa gizli ısının o kısmı kullanılamaz. 1 kg PCM, 30 °C ortam:

| Başlangıç durumu | T2: 6 °C'ye kadar | T3: 6 °C'ye kadar |
|---|---|---|
| Protokol: 3 °C, tamamen katı | 3,7 sa | 4,9 sa |
| %25 sıvı (kısmi donma) | 3,0 sa | 3,9 sa |
| %50 sıvı (kısmi donma) | 2,1 sa | 2,9 sa |
| %75 sıvı (aşırı soğuma) | 1,5 sa | 1,7 sa |
| Tamamen sıvı (donmamış) | 0,6 sa | 0,8 sa |

PCM'in yarısı sıvı kalırsa koruma süresi yaklaşık **%40** kısalır; tamamen sıvı PCM neredeyse PCM'siz çanta gibi davranır. Ön koşullandırma protokolünün önemi buradan gelir.

![Ön koşullandırma](docs/img/on_kosullandirma.png)

### Duyarlılık analizi (`duyarlilik.py`)

Literatürden alınan değerler belirsiz olduğu için her parametre tek tek alt ve üst değerine çekildi (1 kg PCM, 30 °C):

| Parametre | T3: 6 °C'ye kadar (alt → üst) |
|---|---|
| Kumaş/dolgu ısıl iletkenliği k (±%20) | 5,91 → 4,49 sa |
| PCM gizli ısısı (150 – 210 kJ/kg) | 4,38 → 5,73 sa |
| Katman kalınlıkları (±%20) | 4,40 → 5,71 sa |
| Yüzey film direnci (0,13 – 0,21 m²K/W) | 4,55 → 5,18 sa |
| Kapak açılma etkisi (4× – 8×) | 5,10 → 4,54 sa |
| Astar yayıcılığı ε (0,03 – 0,20) | 4,89 → 4,84 sa |

T3'ün süresi bu aralıkta **4,4–5,9 saat** arasında değişiyor (varsayılan 4,9 sa). En etkili parametreler kumaş ısıl iletkenliği, PCM gizli ısısı ve katman kalınlığı. Tüm değerlerde **T3 > T2 sıralaması korunuyor**: tasarım kararı parametre belirsizliğine dayanıklı.

![Duyarlılık](docs/img/duyarlilik.png)

### Sensör konumu (`sensor_konumu.py`)

Farklı konumlardaki sensörün okuması, modeldeki hava / ürün / PCM sıcaklıklarının ağırlıklı karışımı olarak hesaplandı (ağırlıklar **varsayımdır**, prototipte ölçülmelidir). 27 senaryo ortalaması:

| Konum | Ürünle korelasyon | Ürünle ortalama fark |
|---|---|---|
| Ürün kabı yanı | 0,998 | 0,80 °C |
| PCM cebi yanı | 0,986 | 1,87 °C |
| Orta hava (mevcut) | 0,981 | 2,66 °C |
| Kapak altı (üst bölge) | 0,967 | 2,72 °C |

En yüksek termal korelasyon **ürün kabının yanında**: sensör buraya yerleştirilmeli. Kapak altı en kötü konum; kapak açılmalarındaki sıçramalar yanlış alarm üretir.

### Güç tüketimi (`guc_butcesi.py`)

ESP8266 ve DS18B20 veri sayfası akımlarıyla, dakikada bir ölçüm, 2000 mAh batarya:

| Çalışma modu | Ortalama akım | 8 saatlik sefer | Batarya ömrü |
|---|---|---|---|
| A · Wi-Fi sürekli bağlı (modem-sleep), her dk gönder | 16,44 mA | 131,5 mAh | ≈ 122 sa (15 sefer) |
| B · Light-sleep ile bağlı kal, her dk gönder | 2,52 mA | 20,2 mAh | ≈ 792 sa (99 sefer) |
| C · Deep-sleep, her dk uyan-bağlan-gönder | 3,56 mA | 28,5 mAh | ≈ 562 sa (70 sefer) |
| D · Deep-sleep, her dk ölç, 10 dk'da bir toplu gönder | 0,56 mA | 4,5 mAh | ≈ 3568 sa (445 sefer) |

Öneri: **D modu** (derin uyku, her dakika ölçüm, 10 dakikada bir toplu gönderim; eşiğe yaklaşınca hemen gönderim). Wi-Fi sürekli açık moda göre yaklaşık 29 kat az enerji harcar. Uyanma/bağlanma süresi ve akımı varsayımdır, prototipte ölçülmelidir.

### Panel gecikmesi (`gecikme_testi.py`)

Örnek kayıt dakika dakika panele gönderildi (60 istek, her seferinde kaydın tamamı baştan işlendi). Yanıt süresi her istekte **0,1 sn'nin altında** (ölçüm makineye göre birkaç ms değişir; `cikti/gecikme_testi.json`); uyarıyı tetikleyen kayıt geldiğinde uyarı aynı yanıtta üretildi. Hedef (≤ 5 sn) sağlanıyor.

### Kurye için karar desteği (`karar_destegi.py`, panelde)

**Kalan güvenli süre.** Kuryeye sıcaklık yerine eşiğe kalan süre gösterilir:

    t_kalan = [m_PCM·L·(1−f) + m_ü·cp·(T_eşik − T_ü)] / [(A/R)·(T_dış − T_iç)]

f, yola çıkıştan beri duvardan giren ısının PCM'in gizli ısısına oranıdır (panelde "PCM erimiş: %…"). T_ü, ürünün şimdiki sıcaklığının kestirimidir (modelin 30 dk önce bu an için yaptığı tahmin). Formül kapak açılmalarını görmediği için panel, bu süre ile tahmin modelinin "30 dk içinde eşik" öngörüsünden çıkan sürenin **küçüğünü** gösterir; gösterge alarmla çelişmez. PCM'li 18 test koşusunda (2036 dakika) gerçek kalan süreye göre ortalama mutlak hata **14,3 dk**, medyan hata -2,0 dk.

**Histerezisli alarm.** Alarm tahmin 6,0 °C'ye ulaşınca açılır, 5,5 °C'nin altına inince kapanır. 27 test koşusunda alarm **43** yerine **18** kez açıldı; eşik çevresindeki aç-kapa titreşimi ortadan kalktı.

**İki bildirim: erken uyarı ve eşik aşıldı.** Panel iki ayrı olay kaydeder:

| Bildirim | Ne zaman | Neye göre |
|---|---|---|
| **Erken uyarı** | 30 dk sonrası tahmini 6 °C'ye ulaşınca | Tahmin modeli (+30 dk) |
| **Eşik aşıldı** | Ürünün şimdiki sıcaklık kestirimi 6 °C'yi geçince | Modelin 30 dk önce bu an için yaptığı tahmin (sahada ürün ölçülmez) |

Alarm açıldığında ürün kestirimi zaten eşiğin üzerindeyse kayıt "bekleniyor" yerine "ürün eşiğin üzerinde" yazar. Simülasyon modunda gerçek aşım anı ayrıca "simülasyon referansı" olarak gösterilir.

**Tahmin ilk dakikadan başlar.** Model 5, 15 ve 30 dk önceki iç hava değerlerini kullandığı için ilk 30 dakikada geçmiş yoktur. Panel bu sürede geçmiş yerine yola çıkmadan önceki depo ölçümünü (kaydın ilk değeri) kullanır (`tahmin.ozellik_bastan`). Böylece PCM'siz çantalarda da erken uyarı ürün ısınmadan gelir: 27 senaryonun 27'sinde uyarı gerçek aşımdan önce (12–105 dk). İlk 30 dakikanın tahmin hatası 0,33 °C, sonrası 0,15 °C. "Eşik aşıldı" kestirimi gerçek aşım anından ortalama 13 dk sapar; PCM'siz çantalarda 4–17 dk geç kalır. Sunumdaki ML tabloları (`tahmin.py`) bu değişiklikten etkilenmez.

**PCM ön soğutma kontrolü.** PCM paketindeki sensör, donmanın gerçekten olduğunu doğrular: aşırı soğumadan sonra donma başlayınca açığa çıkan gizli ısı sıcaklıkta kısa bir **sıçrama** yaratır. "Hazır" (yeşil LED) için hem bu sıçrama görülmeli hem de sıcaklık 15 dk boyunca erime noktasının 2 K altında kalmalı. 3 °C PCM, −8 °C dondurucu simülasyonunda:

| Durum | Donma sıçraması | "Hazır" |
|---|---|---|
| Normal donma | 39. dk | 275. dk |
| Aşırı soğumuş, donmamış sıvı | yok | hiçbir zaman (sadece sıcaklığa bakan kural 50. dk'da yanlışlıkla "hazır" derdi) |

### PCM erime sıcaklığı: 5 °C ve 3 °C (`pcm_erime.py`)

Simülasyon 5 °C PCM ile yapıldı; 3 °C PCM 6 °C eşiğe daha fazla pay bırakır. Her iki PCM de erime noktasının 2 K altında, tamamen donmuş başlar:

| Senaryo (30 °C) | 5 °C PCM | 3 °C PCM | Kazanç |
|---|---|---|---|
| T1 · 0.5 kg | 0,7 sa | 1,0 sa | 1,35× |
| T1 · 1 kg | 2,1 sa | 2,5 sa | 1,15× |
| T2 · 0.5 kg | 1,2 sa | 1,6 sa | 1,39× |
| T2 · 1 kg | 3,3 sa | 3,7 sa | 1,12× |
| T3 · 0.5 kg | 1,4 sa | 2,8 sa | 1,99× |
| T3 · 1 kg | 5,0 sa | 5,0 sa | 1,00× |

3 °C PCM'in kazancı **az PCM'de belirgin** (0,5 kg: 1,28–2,15 kat), 1 kg'da küçüktür (0,98–1,31 kat). 3 °C PCM ürünü en çok 3,35 °C'ye soğutur; donma riski yoktur.

### Bağımsız el hesabı (`el_hesabi.py`)

Simülasyon, tek satırlık enerji dengesiyle kontrol edildi (kapak açılması ve ısıl atalet ihmal; R simülasyondakiyle aynı katman hesabından, ISO 6946 yüzey dirençleriyle):

| | 1 kg PCM | 0,5 kg PCM |
|---|---|---|
| El hesabı / simülasyon oranı (9 senaryo) | 0,98–1,26 | 1,70–2,14 |

1 kg PCM'de iki yöntem uyumlu. 0,5 kg'da simülasyon el hesabının yaklaşık yarısını veriyor: az PCM'de iç hava, 5 °C PCM'in bıraktığı 1 K payı hızla aşıyor ve kapak açılmaları baskın hâle geliyor. Bu bulgu 3 °C PCM önerisini destekliyor.

**Güneş etkisi ve 4 saatlik PCM ihtiyacı** (30 °C, 3 °C PCM; güneş, dış yüzeye ΔT = 0,4·α·800/20 eklenerek):

| Dış yüzey | α | Ek ΔT | T2 | T3 |
|---|---|---|---|---|
| Koyu (siyah PU) | 0,90 | +14,4 K | 1,81 kg | 1,33 kg |
| Açık gri kumaş | 0,50 | +8,0 K | 1,52 kg | 1,11 kg |
| Alüminize | 0,25 | +4,0 K | 1,34 kg | 0,97 kg |

Alüminize dış yüzeyle T2 ve T3 için PCM ihtiyacı 1,5 kg sınırının altında. Absorptivite değerleri tipik değerlerdir, varsayımdır.

**Buhar kesicinin yeri: T2 duvarında sıcaklık profili** (dış 30 °C ve %60 bağıl nem, iç 3 °C; ISO 6946: dışta Rse = 0,04, içte Rsi = 0,13 m²K/W; ısı akısı 41,8 W/m²):

| Konum (dıştan) | Sıcaklık |
|---|---|
| Dış kumaş yüzeyi | 28,3 °C |
| Kumaş arkası, 1 mm | 27,5 °C |
| Çiğ noktası düzlemi, ≈ 6,9 mm | 21,4 °C |
| Vatka iç yüzü, 16 mm | 11,8 °C |

Çiğ noktası Magnus bağıntısıyla (17,62 ve 243,12 °C) 21,4 °C bulunur. Buhar kesici iç astarda olsaydı nem vatkaya girip dış yüzeyden yaklaşık 6,9 mm içeride yoğuşur, ıslanan elyafın yalıtımı azalırdı. Bu nedenle PU kaplama (buhar kesici) dış katmandadır.

**ATP sınırlarıyla kıyas:** çanta U değerleri T1 2,52 · T2 1,55 · T3 1,15 W/m²K; bu, soğutmalı araçlar için tanımlı ATP IN sınırının (0,70 W/m²K) 3,6 · 2,2 · 1,6 katıdır. Çanta yalıtımı tek başına araç sınıfına yaklaşamaz; koruma süresini asıl olarak PCM sağlar. (ATP araç kasaları içindir; kıyas yalnızca mertebe gösterir.)

### Hedef donanım güç bütçesi (`guc_butcesi.py`)

XIAO nRF52840 + 3 × TMP117 + SHT31, dakikada bir ölçüm, BLE: ortalama **28,1 µA** (hedef ≤ 110 µA). 1000 mAh pille teorik ömür ≈ 4,1 yıl. BLE reklam akımı tahminidir; Nordic güç profili aracıyla doğrulanmalıdır.

**Veri akışı (hedef tasarım):** Mobil uygulama yoktur. Modül kaydı kendi belleğinde tutar (8 sa ≈ 7,7 kB); yolda kuryeyi çanta dış yüzündeki LED ve buzzer uyarır. Kayıt teslimattan sonra USB-C ile (depoda BLE ağ geçidi planlı) CSV olarak alınır ve panelin **Hazır kayıt / CSV yükle** özelliğiyle analiz edilir. Sistem konum ve kurye kimliği tutmaz. Güç bütçesindeki BLE satırları temkinli bırakılmıştır.

## Sunumdaki hedefler ve sonuçlar

| Genel hedef (sunum) | Sonuç | Kaynak |
|---|---|---|
| Termal model açık deney verisinde RMSE ≤ 1,5 °C | **1,14 °C** ✓ | `dogrulama.py` |
| En iyi PCM'li tasarım, PCM'siz tasarıma göre koruma süresini en az 3 kat artırmalı | aynı tasarım ve ortamda 1 kg PCM ile **5,0–8,4 kat** ✓ (0,1 saate yuvarlanmış tablo sürelerinden) | `senaryolar.py` → `cikti/senaryo_ozet.json` |
| Ayrık testte 30 dk ileri tahmin MAE ≤ 0,5 °C | **0,15 °C** ✓ | `tahmin.py` |
| Sapma düzeltmesi tahmin hatasını en az %40 azaltmalı | **%40** (0,94 → 0,56 °C) ✓ | `tahmin.py` |
| %15 paket kaybında hata artışı ≤ 0,1 °C, kestirilenlerin %100'ü işaretli | artış **0,002 °C**, işaretli **%100** ✓ | `tahmin.py` |
| Yeni kayıttan sonra ≤ 5 sn içinde eşik uyarısı | en kötü **< 0,1 sn** ✓ | `gecikme_testi.py` |
| 30 °C, güneşte, 4 sa: ürün ≤ 6 °C, PCM ≤ 1,5 kg | alüminize yüzeyle T2 **1,34 kg**, T3 **0,97 kg** ✓ (el hesabı) | `el_hesabi.py` |
| Hedef donanımda ortalama akım ≤ 110 µA | **28,1 µA** ✓ (veri sayfası hesabı, ölçülmedi) | `guc_butcesi.py` |

Kalite göstergesi olarak her senaryoda ürünün **6 °C üstünde geçirdiği süre** ve **derece-saat** (°C·sa) de hesaplanır (`senaryo_sonuclari.csv`, `esik_ustu_h` ve `derece_saat` sütunları). Örneğin 30 °C'de T3 + 1 kg PCM ile ürün 8 saatin 3,0 saatini eşik üstünde geçirirken PCM'siz T1'de bu süre 7,7 saattir.

## Hazır kayıt (CSV) yükleme

Panelde **“CSV yükle”** ile bir sıcaklık kaydı yüklenip aynı tahmin ve uyarı akışından geçirilebilir. Ayırıcı `;` ya da `,`, ondalık `,` ya da `.` olabilir.

| Sütun | Açıklama |
|---|---|
| `zaman` | `2026-07-15 08:00` biçiminde tarih-saat ya da başlangıçtan itibaren dakika |
| `ic_hava` | Çanta içi hava sıcaklığı (°C). Boş hücre ya da eksik dakika = alınamayan ölçüm |
| `ortam` | Dış ortam sıcaklığı (°C) |
| `urun` (isteğe bağlı) | Doğrulama için ürün sıcaklığı |

`ornek_kayit_formati.csv` yalnızca **biçim örneğidir**; simülasyondan üretilmiştir, gerçek ölçüm değildir.

## API

| Uç nokta | Açıklama |
|---|---|
| `GET /api/secenekler` | Tasarımlar, PCM ve ortam değerleri, bozulma türleri, modeller |
| `GET /api/kosu` | Bir senaryonun dakikalık simülasyonu + sensör verisi + tahmin (`tasarim, pcm, ortam, bozulma, model`) |
| `POST /api/kayit` | CSV kaydı yükle; gövde: CSV metni (`tasarim, pcm, model`) |
| `GET /api/karsilastirma` | 27 senaryonun eşik süreleri ve eğrileri |
| `GET /api/sensor_karsilastirma` | Bir senaryoda bozulma türüne göre hata ve uyarı zamanı |
| `GET /api/model_karsilastirma` | 3 modelin 27 test koşusundaki sonuçları |

Etkileşimli API belgesi: `http://localhost:8000/docs`

## Sınırlar

- Bulgular **simülasyon koşullarıyla sınırlıdır**. Sentetik veriyle test edilen modeller gerçekte daha düşük başarı gösterebilir (Loisel vd., 2022).
- Doğrulama verisi sert yalıtımlı bir kutudan, 0 °C’de eriyen PCM’den ve Tylose test ürününden gelir. Doğrulanan şey modelin fiziğidir; tekstil katman değerleri hâlâ literatür varsayımıdır.
- Panelde ilk 30 dakikanın tahmini, gerçek geçmiş yerine depo ölçümüne dayanır; bu sürede tahmin hatası daha yüksektir (0,33 °C).
- Model tek noktalıdır: kutu içindeki sıcaklık dağılımını değil, ortalamayı tahmin eder. Sensör konumu analizi bu yüzden konum ağırlıklarına (varsayım) dayanır.
- Güç analizi veri sayfası değerleri ve varsayılan uyanma süreleriyle yapılmış bir hesaptır; ölçüm değildir.
- Aşırı soğuma, PCM'in başlangıçta kısmen sıvı olmasıyla temsil edilir; donma kinetiği modellenmez.
- Kesin raf ömrü tayini ve standart uygunluk iddiası kapsam dışıdır.

## Kaynaklar

Numaralar sunumdaki kaynakçayla aynıdır.

1. J. Rattanakaran vd., “Performance of thermal insulation covering materials to reduce postharvest losses in okra,” *Horticulturae*, 7(10), 392, 2021.
2. L. Huang ve U. Piontek, “Improving performance of cold-chain insulated container with phase change material: An experimental investigation,” *Appl. Sci.*, 7(12), 1288, 2017.
3. M. Aguiar, P. D. Gaspar ve P. D. da Silva, “Thermal management of short-range distribution of perishable food products using phase change materials in packaging: Real-time field data acquisition,” *Energies*, 16(13), 5191, 2023.
4. S. Mondal, “Phase change materials for smart textiles – An overview,” *Appl. Therm. Eng.*, 28(11–12), 1536–1550, 2008.
5. T. Leungtongkum, O. Laguerre ve D. Flick, “The code of simplified heat transfer model for temperature prediction in an insulated box equipped with phase change material,” *Softw. Impacts*, 17, 100538, 2023.
6. J. Loisel vd., “Machine learning for temperature prediction in food pallet along a cold chain: Comparison between synthetic and experimental training dataset,” *J. Food Eng.*, 335, 111156, 2022.
7. K. Koritsoglou vd., “Improving the accuracy of low-cost sensor measurements for freezer automation,” *Sensors*, 20(21), 6389, 2020.
8. M. B. Ayanoglu ve I. Uysal, “ML approach to improve the costs and reliability of a wireless sensor network,” *Sensors*, 23(9), 4303, 2023.
9. J. Ramírez-Faz vd., “Monitoring of temperature in retail refrigerated cabinets applying IoT over open-source hardware and software,” *Sensors*, 20(3), 846, 2020.
10. N.-N. Zhi vd., “Development of a dynamic prediction model for shelf-life evaluation of yogurt by using physicochemical, microbiological and sensory parameters,” *CyTA – J. Food*, 16(1), 42–49, 2018.
11. S. Mercier, S. Villeneuve, M. Mondor ve I. Uysal, “Time–temperature management along the food cold chain: A review of recent developments,” *Compr. Rev. Food Sci. Food Saf.*, 16(4), 647–667, 2017.
12. N. Ndraha, W.-C. Sung ve H.-I. Hsiao, “Evaluation of the cold chain management options to preserve the shelf life of frozen shrimps: A case study in the home delivery services in Taiwan,” *J. Food Eng.*, 242, 21–30, 2019.
13. T. Yang vd., “Theoretical and experimental studies on thermal properties of polyester nonwoven fibrous material,” *Materials*, 13(12), 2882, 2020.
14. J.-J. Meng, J. Qian, S. W. Jung ve S. J. Lee, “Practicability of TTI application to yogurt quality prediction in plausible scenarios of a distribution system with temperature variations,” *Food Sci. Biotechnol.*, 27(5), 1333–1342, 2018.
15. E. Oró, A. de Gracia, A. Castell, M. M. Farid ve L. F. Cabeza, “Review on phase change materials (PCMs) for cold thermal energy storage applications,” *Appl. Energy*, 99, 513–533, 2012.

**Standart, veri, mevzuat ve teknik kaynaklar**

- S1. UNECE, Agreement on the International Carriage of Perishable Foodstuffs (ATP), ECE/TRANS/347, 2024 sürümü.
- S2. FAO, “Food loss and food waste,” Policy Support and Governance Gateway.
- S3. UNEP, *Food Waste Index Report 2024*, 2024.
- S4. T. Leungtongkum vd., deney veri seti, *Data in Brief*, 2022, doi:10.1016/j.dib.2022.108696.
- S5. T. Leungtongkum vd., deney veri seti, *Data in Brief*, 2024, doi:10.1016/j.dib.2023.109934 · veri: doi:10.17632/sz5dgkz7k8.1
- S6. Türk Gıda Kodeksi Gıda ile Temas Eden Madde ve Malzemelere Dair Yönetmelik, Resmî Gazete 30382, 2018.
- S7. 6698 sayılı Kişisel Verilerin Korunması Kanunu, Resmî Gazete 29677, 2016.
- S8. Türk Gıda Kodeksi Fermente Süt Ürünleri Tebliği (2022/44), Resmî Gazete 32029, 2022.
- S9. GCCA/WFLO, *Commodity Storage Manual: Yogurt and Yogurt Products*, 2018; piyasadaki yoğurt ürün etiketleri.
- S10. TI TMP117, Nordic nRF52840, Sensirion SHT3x-DIS veri sayfaları; Seeed Studio XIAO nRF52840 belgeleri.
- S11. Battery University, “BU-410: Charging at high and low temperatures.”

## Ekip

| Ad | Bölüm |
|---|---|
| Sude Işık | Elektrik-Elektronik Mühendisliği |
| Erdem Özel | Elektrik-Elektronik Mühendisliği |
| Fahrettin Buğra Korkmaz | Elektrik-Elektronik Mühendisliği |
| Tuğba Sarıdaş | Bilgisayar Mühendisliği |
| Özen Güçlüses | Gıda Mühendisliği |
| İpek Toprak | Tekstil Mühendisliği |

## Lisanslar

- `veri/` klasöründeki veri seti **CC BY 4.0** lisanslıdır; atıf bilgisi `veri/README.md` dosyasındadır.
- `panel/static/vendor/chart.umd.js`: [Chart.js](https://www.chartjs.org/), MIT lisansı.
