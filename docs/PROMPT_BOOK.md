# Prompt Book ve YZ Kullanım Beyanı

## Prompt Book

### 1. Etkileşimli karşılaştırma arayüzü

- **Araç:** GitHub Copilot
- **Amaç:** Hava kirliliği ile etmenleri aynı grafikte karşılaştırmak
- **Çıktı özeti:** Değişken ve yıl seçimli Streamlit web arayüzü
- **Doğrulama:**
  - [X] Grafikteki değerler TÜİK/İBB kaynaklarıyla karşılaştırıldı

**Prompt:**

```text
İstanbul'daki hava kirliliği verileri ile olası ilişkili etmenlerin (nüfus, motorlu taşıt sayısı, trafik, meteoroloji vb.) yıllar içindeki değişimini aynı grafik üzerinde karşılaştırmaya olanak tanıyan etkileşimli bir web arayüzü oluştur.

İstenen İşlevler:

    Çoklu Değişken Karşılaştırma: Hava kirliliği metriği ile kullanıcının seçtiği bir veya birden fazla etmeni aynı zaman ekseninde görselleştir (farklı ölçekler için çift eksen veya normalize edilmiş görünüm desteği sun).

    Etkileşimli Kontroller: Değişken seçimi (çoklu seçim/checkbox veya filtre), tarih/yıl aralığı seçimi, veri serisi açma-kapama ve üzerine gelindiğinde (hover) yıl bazlı değerleri gösteren tooltip.

    Veri Katmanı: Resmi TÜİK ve İBB verilerini temel al; destekleyici veya tamamlayıcı veri setleri için Kaggle ve Hugging Face kaynaklarını entegre et/uygun veri şemasıyla hazırla. Veri birleştirme ve eksik/farklı frekanstaki (örneğin günlük/aylık/yıllık) verileri yıllık karşılaştırmaya uygun hale getirme mantığını net kurgula.
```

### 2. Veri Setleri sayfası ve yorum alanı

- **Araç:** GitHub Copilot
- **Amaç:** Arayüzü genişletmek
- **Çıktı özeti:** Veri Setleri sayfası, animasyonlar ve grafik altı dinamik yorumlar
- **Doğrulama:**
  - [X] Kaynaklar ve yorumlar grafiklerle karşılaştırıldı

**Prompt:**

```text
İstanbul'daki hava kirliliğinin yıllar içindeki değişimini, ilişkili olabilecek diğer etmenlerle aynı grafikte karşılaştırabildiğim etkileşimli web arayüzünü genişlet ve şu ek özellikleri dahil et:

    Ayrı "Veri Setleri" Sayfası: Kullanılan tüm veri setlerini (öncelikli resmi TÜİK ve İBB açık verileri ile Kaggle ve Hugging Face kaynakları) detaylı gösteren ayrı bir sayfa/sekme ekle. Bu sayfada her veri setinin kaynağını, kapsamını (yıl aralığı, İstanbul/ilçe/istasyon düzeyi), değişkenlerini, güncelleme/frekans bilgisini ve varsa yapılan ön işleme/birleştirme notlarını kart veya tablo yapısında sun.

    Daha Fazla Animasyon ve Canlı Renk Dili: Arayüze akıcı geçiş animasyonları, grafik çizim/güncelleme animasyonları, hover/seçim mikro-etkileşimleri ve her değişkeni kolay ayırt edilebilir kılan canlı, uyumlu bir renk paleti kazandır (koyu/açık tema veya okunaklı kontrast dengesini koruyarak).

    Grafik Altı Yorum ve Durum Değerlendirmeleri: Seçilen değişkenler ve yıl aralığına göre değişen, grafiklerin altında yer alan dinamik bir yorum ve değerlendirme alanı oluştur. Bu bölümde seçili etmenlerle hava kirliliği arasındaki eğilimleri özetle, öne çıkan sıçrama veya düşüş dönemlerine dikkat çek ve olası ilişkiler hakkında açıklayıcı, veri odaklı değerlendirmeler yaz (korelasyon ile kesin neden-sonuç farkını da gözeterek).
```

### 3. Tahmin modeli ve iklim cezası

- **Araç:** GitHub Copilot
- **Amaç:** Sıcaklığın ozona etkisini modellemek
- **Çıktı özeti:** Bayesyen/bootstrap tahmin modeli ve +1/+2/+3 °C senaryoları
- **Doğrulama:**
  - [X] Katsayı, aralıklar ve aşım günü sayıları kontrol edildi

**Prompt:**

```text
1. Gelecek Projeksiyonu ve İstatistiksel / Bayesyen Modelleme:

    Geçmiş yıllara ait hava kirliliği ve ilişkili değişken verileriyle eğitilmiş bir tahmin modeli kur.

    Bayesyen yaklaşım ve katsayı belirleme ile sıcaklık ve ilişkili etmenlerin ozon (ve diğer kirleticiler) üzerindeki etkisini olasılıksal olarak modelle.

    "1°C ısınma = +k µg/m³ ozon" dönüşüm katsayısını nokta değerin yanı sıra güven/inanılırlık aralığıyla (örneğin alt-üst aralık / posterior dağılım) tahmin et.

    Tahmin ve projeksiyonlardaki belirsizlik aralıklarını bootstrap yöntemiyle hesapla ve arayüzde görselleştirilebilir çıktı formatında sun.

2. "Isınan İstanbul Bize Ne Kadar Ceza Kesecek?" Simülasyonu:

    Eğitilmiş model üzerinden yaz günlerinin sıcaklık değerlerini +1°C, +2°C ve +3°C senaryolarında kaydır.

    Her senaryo için DSÖ (WHO) ozon sınırını (8 saatlik ortalama 100 µg/m³) aşan gün sayısındaki artışı hesapla ve bunu "iklim cezası" metriği olarak raporla.

    Senaryolar arasındaki farkları, belirsizlik/bootstrap aralıklarını ve elde edilen sonuçların ne anlama geldiğini açık, anlaşılır ve veri odaklı yorumlarla sun.

3. Web Arayüzü Entegrasyonu ve Çıktı Yapısı:

    Senaryo seçimi (+1°C, +2°C, +3°C), katsayı (k) aralığı, bootstrap belirsizlik bantları ve DSÖ 100 µg/m³ eşik aşımı gün sayısı artışını grafiklere ve özet kartlara aktaracak net bir veri/API çıktısı kurgula.

    Model varsayımlarını, belirsizlik kaynaklarını ve istatistiksel sınırları şeffaf biçimde açıkla.
```

### 4. Model dosyası hatası

- **Araç:** Claude
- **Amaç:** FileNotFoundError hatasını gidermek
- **Çıktı özeti:** Model kayıt ve okuma yolunun düzeltilmesi
- **Doğrulama:**
  - [X] app.py yeniden çalıştırıldı, hatasız açıldı

**Prompt:**

```text
Model eğitimi sorunsuz bitti app.py dosyasını çalıştırınca da böyle oldu: C:\Users\[kullanıcı]\AppData\Local\Programs\Python\Python313\python.exe C:\Users\[kullanıcı]\Desktop\EcoCAL\app.py 
2026-12-14 15:19:51.013 WARNING streamlit.runtime.scriptrunner_utils.script_run_context: Thread 'MainThread': missing ScriptRunContext! This warning can be ignored when running in bare mode.
2026-12-14 15:19:51.034 WARNING streamlit.runtime.caching.cache_data_api: No runtime found, using MemoryCacheStorageManager
2026-12-14 15:19:51.036 WARNING streamlit.runtime.scriptrunner_utils.script_run_context: Thread 'MainThread': missing ScriptRunContext! This warning can be ignored when running in bare mode.
Traceback (most recent call last):
  File "C:\Users\[kullanıcı]\AppData\Local\Programs\Python\Python313\Lib\site-packages\streamlit\elements\spinner.py", line 121, in spinner
    create_transient, clear_transient = self.dg._transient(
                                        ~~~~~~~~~~~~~~~~~~^
        element_proto,
        ^^^^^^^^^^^^^^
        layout_config=layout_config,
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "C:\Users\[kullanıcı]\AppData\Local\Programs\Python\Python313\Lib\site-packages\streamlit\delta_generator.py", line 766, in _transient
    transient_cursor = self._get_transient_cursor()
  File "C:\Users\[kullanıcı]\AppData\Local\Programs\Python\Python313\Lib\site-packages\streamlit\delta_generator.py", line 506, in _get_transient_cursor
    raise NoSessionContext("Cursor is not set")
streamlit.errors.NoSessionContext: Cursor is not set

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "C:\Users\[kullanıcı]\Desktop\EcoCAL\app.py", line 55, in <module>
    P = model_yukle()
  File "C:\Users\[kullanıcı]\AppData\Local\Programs\Python\Python313\Lib\site-packages\streamlit\runtime\caching\cache_utils.py", line 830, in __call__
    return self._get_or_create_cached_value(
           ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~^
        args, kwargs, spinner_message, call_timer
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "C:\Users\[kullanıcı]\AppData\Local\Programs\Python\Python313\Lib\site-packages\streamlit\runtime\caching\cache_utils.py", line 896, in _get_or_create_cached_value
    return self._handle_cache_miss(
           ~~~~~~~~~~~~~~~~~~~~~~~^
        cache, value_key, func_args, func_kwargs, call_timer
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "C:\Users\[kullanıcı]\AppData\Local\Programs\Python\Python313\Lib\site-packages\streamlit\runtime\caching\cache_utils.py", line 966, in _handle_cache_miss
    computed_value = self._info.func(*func_args, **func_kwargs)
  File "C:\Users\[kullanıcı]\Desktop\EcoCAL\app.py", line 24, in model_yukle
    paket = joblib.load("sonuclar/model.joblib")
  File "C:\Users\[kullanıcı]\AppData\Local\Programs\Python\Python313\Lib\site-packages\joblib\numpy_pickle.py", line 650, in load
    with open(filename, 'rb') as f:
         ~~~~^^^^^^^^^^^^^^^^
FileNotFoundError: [Errno 2] No such file or directory: 'sonuclar/model.joblib'

Process finished with exit code 1

Sanırım kayıt sonuçlar klasörüne yapılmamış. Model_egit dosyasının sonuçları nereye kaydettiğini kontrol et ve kodu  ona göre düzenle
```

### 5. Kartal verisini indirme

- **Araç:** Claude
- **Amaç:** Kartal verisini kendi internetimizle çekmek
- **Çıktı özeti:** Kartal verisini indirme yöntemi
- **Doğrulama:**
  - [X] İndirilen verinin istasyonu ve tarih aralığı kontrol edildi

**Prompt:**

```text
Kendi internetimizi kullansak Kartal'ın verilerini de indirebilir miyiz? O da olursa iyi olur çünkü. Şu an çalışan veri_cek.py dosyasını durdurayım mı ne yapayım? Kartal verisini kendi internetimizen nasıl çekerim?
```

## YZ Kullanım Beyanı

| Araç | Kullanım amacı | Prompt |
| --- | --- | --- |
| GitHub Copilot | Arayüz geliştirme ve modelleme | 1, 2, 3 |
| Claude | Hata giderme, veri indirme, Prompt Book düzenleme | 4, 5 |