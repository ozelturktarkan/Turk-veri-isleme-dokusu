# Türk Veri İşleme Dokusu v3.18

**Türkçe Verileri Türk Halısı Dokur gibi İlmek ilmek dokuyun.**

Doku, Türkçe eğitim verilerini bilgisayarınızda tarar. Birbirine çok benzeyen soruları, kaynaksız iddiaları ve biçim sorunlarını gerekçeleriyle birlikte gösterir. Ön eleme için model, API anahtarı veya ek Python paketi gerekmez.

## v3.18

- Benzerlik denetimi, tanınan p, q ve r önermelerinin işlem sırasını ve sekiz satırlı doğruluk tablolarını karşılaştırır. İki çözüm de doğrulanırsa ve tablolar farklıysa yakınlık puanı eğitim varyantı olarak gösterilir.
- Sonuç denetimi, adım adım çözümlerde alt ifadeleri ve ara doğruluk değerlerini de sınar. Aynı alt ifadeyi bir kez çözmek yeterlidir.
- Genel benzerlik eşiği ve tam tekrar denetimi korunur. Kaynak veride değişiklik yapılmaz.

**Sınama sonuçları** · 105 birim testi geçti. 534 önerme kaydının bellek kopyalarında 2.630 ara değer, 534 sonuç ve 534 parantez örneği ayrı ayrı bozuldu. Doku 3.698 denemenin tamamını incelemeye ayırdı. Aynı 37.079 kaydın 19 denetimle taranmasında, v3.17’deki tek uyarı v3.18’de eğitim varyantı olarak sınıflandırıldı. Hiçbir kayıt atlanmadı.

## v3.17

- Altı yeni Python görev ailesi ve iki elemanlı hareketli ortalama için ikinci bir çözüm yolu tanınır.
- Doku bu yedi durumda işleve ait örnek testlerin sabit girdilerinden beklenen sonuçları bağımsız hesaplar. Veri dosyasındaki kodu veya testleri çalıştırmaz. Yalnızca desteklenen kalıplar doğrulanır.
- Ek kod, beklenmeyen çağrı, yanlış örnek sonuç veya eksik sınama kapsamı incelemeye bırakılır. Ön eleme eğitim dosyasını değiştirmez.

## v3.16

- Doku artık 15 hesap türünde değişen girdileri ve önceki sorudan taşınan koşulları ayırt eder. Üçüncü turda ikinci turun güncel değerlerini kullanır.
- Birimler, işlem sırası, tarih aralıkları ve yuvarlama koşulları desteklenen kalıplarda yeniden denetlenir. Hatalı veya belirsiz bir turdan sonraki soruya bilgi taşınmaz.
- Sonuç doğrulama raporunda her tur için dayanak, beklenen değer ve denetimin kapsamı bulunabilir. Tarama eğitim dosyasını değiştirmez.

## v3.15

**Çok turlu verilerde yanlış alarm sorunu giderilmiştir.** Önceki sürümün incelemeye ayırdığı 13 konuşmadaki 44 tur yeniden sınandı. Doku 37 turda sonucu veya kod yapısını, 7 turda belirtilen koşulların tutarlılığını kontrol etti. Tanımadığı veya çelişkili bir adım varsa inceleme uyarısı vermeyi sürdürür.

- Soru ve yanıtlar içerik sırasıyla karşılaştırılır. Uyarı düzeyindeki yakınlık için ilk gelen kayıtların doldurduğu aday sınırı kaldırıldı. Ayrıntılarda birden çok yakın eşleşme gösterilebilir.
- Çok turlu örneklerde hesap ve bağlam denetimi genişletildi. Doku tanıdığı konuşmalarda yeni miktarları, fiyatları, süreleri, ölçüleri ve kod koşullarını kontrol eder. Öneri niteliğindeki kararlarla hesaplanabilen sonuçları ayrı gösterir.
- Python için sözdizimi ağacı, Excel ve SQL için sınırlı metin kalıpları kullanılır. Örnekler çalıştırılmaz. Belirsiz durumlarda inceleme gerekir.

Ayrıntılar [kullanım rehberinde](KULLANIM.md) bulunur. Önceki raporlar saklanabilir. Yeni kuralları görmek için yeni tarama başlatın.

## v3.14

- **Hesap bağlamı** — Doku, soruda verilen çarpanları ve kaynakta bulunan ilk değeri kullanarak yanıtın başındaki açık çarpımı doğrular. Ondalık ara sonucu işlemde yazıldığı biçimde değerlendirir.
- **Yüzde örnekleri** — Belgede ve yanıtta verilen oranı örnekteki tutarlara uygular. Kaynak %15 diyorsa 200 birimin 30 birime karşılık geldiğini doğrular. Sonuç 31 olursa örneği incelemeye bırakır.
- **Özel adlar** — “Biri Endonezya, diğeri Japonya” gibi cümlelerde zamiri ayırır ve izleyen adı kaynakta veya soruda arar.

Doğrulama yalnızca ilgili metin konumunda geçerlidir. Rapor sonuçları kayıtları veya puanları değiştirmez.

## v3.7’den bu yana

19 yerel denetim, ortak paragraf ve yanıt karşılaştırması, çok turlu hesap denetimi, Python kodunun çalıştırılmadan incelenmesi, yerel model görüşü ve salt okunur MCP inceleme aracı bu dağıtımda bir arada. Önceki sürümler depodaki **Eski Sürümler** klasöründe bulunur.

## İlk tarama

ZIP paketini çıkarın. Python 3.11 veya daha yeni bir sürümle Windows’ta **BASLAT.bat** dosyasını açın. Linux ve macOS’ta proje klasöründen şu komutu çalıştırın.

```bash
python3 -X utf8 doku.py --open
```

Örnek dosyada **Ön eleme → Ön elemeyi başlat** seçeneğini kullanın. 24 kayıt içinde iki biçim uyarısı ve bir boş yanıt göreceksiniz. Gerekçeyi görmek için altıncı satırın **İncele** etiketine tıklayın.
