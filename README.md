# EcoCAL

İstanbul hava kalitesi verilerini nüfus, araç sayısı ve diğer çevresel etmenlerle karşılaştıran basit bir web arayüzü.

## Çalıştırma

Proje statik HTML, CSS ve JavaScript kullanır; paket kurulumu gerekmez. Proje klasöründe yerel sunucu başlatın:

```bash
python3 -m http.server 8000
```

Ardından `http://localhost:8000` adresini açın.

## Klasör yapısı

- `index.html`: Ana sayfa ve uygulamanın giriş noktası.
- `pages/`: Veri setleri ve ilçe haritası sayfaları.
- `assets/css/`, `assets/js/`: Arayüz stilleri ve JavaScript.
- `data/`, `ibb_hava/`, `veri/`: Sınırlar, kaynak/işlenmiş hava kalitesi ve model verileri.
- `scripts/`: Veri indirme ve üretim betikleri.
- `docs/`: Proje PDF'i ve çalışma notları.

## Kullanım

- Hava kalitesi metriğini ve karşılaştırılacak değişkenleri seçin.
- Yıl aralığını değiştirin.
- Çift eksen veya normalize görünümü kullanın.
- Grafikteki serilere tıklayarak görünürlüklerini değiştirin; noktaların üzerine gelerek değerleri inceleyin.
- Veri kataloğu için **Veri setleri** sekmesini açın.
- **İlçe haritası** sayfasında İBB istasyon ölçümlerinin ilçe bazlı yıllık ortalamalarını inceleyin.

## Veri

İBB’nin saatlik ölçümleri yıllık ortalamalara dönüştürülür. Kaggle’daki Kandilli veri seti destekleyici kaynak olarak kullanılır. İşlenmiş yıllık veriler `ibb_hava/` ve `data/kandilli/` klasörlerindedir.

İBB 2026 verisi yılın tamamını kapsamaz. Gösterilen demo değerleri ve uzun vadeli projeksiyonlar kesin ölçüm veya tahmin değildir; projeksiyonlar basit doğrusal eğilime dayanır.

İlçe haritası yalnızca İBB istasyon adlarıyla ilçesi belirlenebilen ölçüm noktalarını içerir. Ölçüm olmayan ilçeler için değer üretilmez. Harita sınırları geoBoundaries / OpenStreetMap kaynaklıdır.

## Ozon ve sıcaklık senaryosu

Ana sayfadaki iklim-cezası bölümü, `veri/model_gunluk.csv` içindeki 2013–2025 yaz kayıtlarından Bayesyen regresyonla hesaplanır. Ozon ve meteoroloji serileri Open-Meteo üzerinden alınan CAMS/ERA5 model çıktılarıdır; istasyon ölçümü değildir. Kartal'ın eksik yılları nedeniyle yalnızca dört ilçenin ortak kapsamı kullanılır.

`data/ozone_climate_projection.json`, sayfanın okuduğu statik model/API çıktısıdır. Yenilemek için NumPy kurulu Python ortamında:

```bash
python3 scripts/build_ozone_climate_projection.py
```

Çıktı `metadata`, `temperatureEffect`, `baseline`, `validation` ve `scenarios` alanlarını taşır; her senaryoda tahmini ozon değişimi ile eşik aşım günü artışı ve bootstrap %95 aralıkları bulunur. Betik katsayı için posterior inanılırlık aralığı, yaz yıllarını blok olarak yeniden örnekleyen bootstrap aralıkları ve +1/+2/+3°C senaryolarının beklenen WHO eşik aşım günü farklarını üretir. Sonuçlar diğer meteorolojik ve kimyasal girdileri sabit tutan koşullu senaryolardır; nedensellik, resmi uyum değerlendirmesi veya uzun vadeli iklim tahmini değildir.

Saatlik kaynak verilerini yeniden indirmek için proje kökünde `python3 scripts/veri_cek.py model` veya `python3 scripts/veri_cek.py harita` komutlarını kullanın. Kartal verisini tamamlamak için `python3 scripts/kartal_ekle.py` çalıştırılır.