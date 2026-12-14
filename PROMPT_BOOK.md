# Yapay zekâ kullanırken unutma
- Prompt Book tut: en az 5 önemli prompt; her birinde araç, amaç, prompt, çıktı özeti ve çıktıyı nasıl doğruladığın. 
- Beyan et: kullandığın her aracı YZ Kullanım Beyanı'na yaz. 
- Kişisel veri girme: ad-soyad, T.C. kimlik no, telefon, adres, fotoğraf, ses kaydı yapay zekâya verilmez.
- Önceden kod yok: açılıştan önce yazılmış kod, tasarım veya sunum kullanılamaz. Kurulum ve deneme yapmak serbesttir. 
- Veri dürüstlüğü: yapay zekânın ürettiği veriyi “örnek/sentetik veri” diye etiketle.

# Önemli Promptlar
İstanbul'daki hava kirliliği verileri ile olası ilişkili etmenlerin (nüfus, motorlu taşıt sayısı, trafik, meteoroloji vb.) yıllar içindeki değişimini aynı grafik üzerinde karşılaştırmaya olanak tanıyan etkileşimli bir web arayüzü oluştur.

İstenen İşlevler:

    Çoklu Değişken Karşılaştırma: Hava kirliliği metriği ile kullanıcının seçtiği bir veya birden fazla etmeni aynı zaman ekseninde görselleştir (farklı ölçekler için çift eksen veya normalize edilmiş görünüm desteği sun).

    Etkileşimli Kontroller: Değişken seçimi (çoklu seçim/checkbox veya filtre), tarih/yıl aralığı seçimi, veri serisi açma-kapama ve üzerine gelindiğinde (hover) yıl bazlı değerleri gösteren tooltip.

    Veri Katmanı: Resmi TÜİK ve İBB verilerini temel al; destekleyici veya tamamlayıcı veri setleri için Kaggle ve Hugging Face kaynaklarını entegre et/uygun veri şemasıyla hazırla. Veri birleştirme ve eksik/farklı frekanstaki (örneğin günlük/aylık/yıllık) verileri yıllık karşılaştırmaya uygun hale getirme mantığını net kurgula.

---

İstanbul'daki hava kirliliğinin yıllar içindeki değişimini, ilişkili olabilecek diğer etmenlerle aynı grafikte karşılaştırabildiğim etkileşimli web arayüzünü genişlet ve şu ek özellikleri dahil et:

    Ayrı "Veri Setleri" Sayfası: Kullanılan tüm veri setlerini (öncelikli resmi TÜİK ve İBB açık verileri ile Kaggle ve Hugging Face kaynakları) detaylı gösteren ayrı bir sayfa/sekme ekle. Bu sayfada her veri setinin kaynağını, kapsamını (yıl aralığı, İstanbul/ilçe/istasyon düzeyi), değişkenlerini, güncelleme/frekans bilgisini ve varsa yapılan ön işleme/birleştirme notlarını kart veya tablo yapısında sun.

    Daha Fazla Animasyon ve Canlı Renk Dili: Arayüze akıcı geçiş animasyonları, grafik çizim/güncelleme animasyonları, hover/seçim mikro-etkileşimleri ve her değişkeni kolay ayırt edilebilir kılan canlı, uyumlu bir renk paleti kazandır (koyu/açık tema veya okunaklı kontrast dengesini koruyarak).

    Grafik Altı Yorum ve Durum Değerlendirmeleri: Seçilen değişkenler ve yıl aralığına göre değişen, grafiklerin altında yer alan dinamik bir yorum ve değerlendirme alanı oluştur. Bu bölümde seçili etmenlerle hava kirliliği arasındaki eğilimleri özetle, öne çıkan sıçrama veya düşüş dönemlerine dikkat çek ve olası ilişkiler hakkında açıklayıcı, veri odaklı değerlendirmeler yaz (korelasyon ile kesin neden-sonuç farkını da gözeterek).