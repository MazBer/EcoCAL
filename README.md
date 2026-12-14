# EcoCAL

İstanbul hava kalitesi verilerini nüfus, araç sayısı ve diğer çevresel etmenlerle karşılaştıran basit bir web arayüzü.

## Çalıştırma

Proje statik HTML, CSS ve JavaScript kullanır; paket kurulumu gerekmez. Proje klasöründe yerel sunucu başlatın:

```bash
python3 -m http.server 8000
```

Ardından `http://localhost:8000` adresini açın.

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