# Turan Oto Yardım

Bu proje, Windows'ta çalışan Python uygulaması ile Vencord eklentisini
`127.0.0.1` üzerinden konuşturur. Python kuralları uygular ve kalıcı kayıt
tutar; Discord mesajlarını yalnızca Vencord istemcisi gönderir.

## Önemli çalışma kuralları

- Karakter başvurusu otomatik onaylanmaz veya reddedilmez. Uygulama yalnızca
  inceleme sonuçlarını yetkiliye bildirir.
- Destek bileti yanıtı sadece aşağıdaki koşulların tümü sağlanırsa gönderilir:
  aynı sunucu ve kategori, uygulama açıldıktan sonra oluşturulmuş kanal,
  bilet açılış mesajında ayarlı yetkili rolünün etiketlenmesi, yetkili rolüne
  sahip birinin henüz mesaj yazmamış olması, bilinen ve istisna listesinde
  olmayan bir bilet sahibi, eksiksiz mesaj geçmişi ve açık özellik anahtarları.
- Yetkili rolü etiketi hem Discord'un rol-etiketleme bilgisinden hem de mesaj
  içeriği/gömülü mesajlardaki `<@&ROL_ID>` biçiminden aranır.
- Başlangıçta zaten var olan biletler eski sayılır; onlara otomatik yanıt
  gönderilmez. Her kanal için yanıt durumu SQLite dosyasında saklanır.
- Mesaj geçmişi veya kullanıcı/rol bilgisi tam doğrulanamazsa uygulama
  gönderim yapmaz. Başarısız gönderimler kendiliğinden tekrarlanmaz.
- Bağlantı yalnızca `127.0.0.1` adresinde dinler. Gizli anahtar kayda yazılmaz.

## Bildirim kanalı ID'si ne işe yarar?

`Bildirim kanalı ID`, karakter adı kontrolleri, Türkçe harf uyarısı, sunucu
takviyesi ve ünlü kişi araştırması sonuçlarının gönderileceği **metin kanalının
ID'sidir**. Bir rol ID'si veya sunucu ID'si değildir. Discord'da Geliştirici
Modu'nu açın, hedef metin kanalına sağ tıklayın ve **Kanal Kimliğini Kopyala**
seçeneğini kullanın. Örneğin yetkililerin gördüğü özel bir `#karakter-kontrol`
kanalının ID'sini buraya yapıştırabilirsiniz.

Buyrun mesajı bu bildirim kanalına gönderilmez; kuralları sağlayan yeni destek
biletinin kendi kanalına gönderilir.

## Kurulum

### Python uygulaması

1. Tcl/Tk içeren Python 3.10 veya üstü kurun.
2. Proje klasöründe `baslat.bat` dosyasını çalıştırın veya
   `py TuranOtoYardim.py` komutunu kullanın.
3. İlk çalıştırmada ayarlar `%APPDATA%\TuranOtoYardim\config.json` konumuna
   kaydedilir. Eski `settings.json` dosyasındaki özel yanıt, port ve takipçi
   eşiği aktarılır; otomasyon anahtarları kapalı kalır.
4. Vencord eklentisini kurduktan sonra uygulamadaki gizli anahtarı kopyalayıp
   eklenti ayarına yapıştırın. Anahtarı kimseyle paylaşmayın.
5. İsteğe bağlı olarak `exe-yap.bat` ile Windows uygulaması oluşturabilirsiniz.
   Tesseract ve OCR kurulumu gerekmez.

İsteğe bağlı sistem tepsisi ve F6/F7 kısayolları `kur.bat` ile kurulur. Python
testleri:

```powershell
py -m unittest discover -s tests -v
```

### Vencord eklentisi

Vencord deposu `src/userplugins/` klasörünü Git dışında tuttuğu için eklentinin
sürümlenen asıl kopyası bu projedeki `vencord/turanKarakter/` klasöründedir.
Bu klasörün içeriğini Vencord deposundaki
`src/userplugins/turanKarakter/` konumuna kopyalayın:

```powershell
New-Item -ItemType Directory -Force "C:\VencordYolu\src\userplugins\turanKarakter"
Copy-Item -Path .\vencord\turanKarakter\* `
  -Destination "C:\VencordYolu\src\userplugins\turanKarakter" -Recurse -Force
```

Ardından Vencord yönergelerine göre eklentiyi derleyip Discord'u yeniden
başlatın. Eklenti ayarlarına Python uygulamasındaki **yerel bağlantı portu**
ve **gizli anahtarı** girin. Uygulama ve eklenti aynı anda açık olmalıdır.

## Uygulama ayarları

Discord'da Geliştirici Modu'nu açarak gerekli ID'leri kopyalayın:

- **Sunucu ID:** hedef Discord sunucusunun ID'si.
- **Destek bileti kategori ID:** otomatik yanıt verilecek yeni kanalların
  altında açıldığı kategori.
- **Yetkili rol ID:** yeni biletin açılış mesajında etiketlenmesi gereken rol.
  Aynı role sahip biri bilet kanalına daha önce yazdıysa buyrun gönderilmez.
- **Bildirim kanalı ID:** karakter ve kullanıcı kontrolü bildirimlerinin
  gideceği metin kanalı (ticket yanıtının gideceği yer değildir).
- **Karakter başvuru kanalı ID:** normal mesajlarda ve Discord gömülü
  mesajlarında `Karakter Adı` aranacak kanal.
- **Sunucu takviyesi rol ID:** sunucuda takviye yapanları belirtmek için
  kullanılıyorsa ilgili rolün ID'si. Boş bırakılırsa istemcinin takviye bilgisi
  kullanılır.

### Buyrun mesajını etkinleştirme

Yapılandırma sayfasındaki şu **üç** seçeneğin tümünü açıp **Ayarları kaydet**
düğmesine basın:

1. Destek bileti takibi
2. Buyrun otomatik yanıtı
3. Destek bileti açılışında özel buyrun kuralı

Ayrıca Sunucu, Kategori ve Yetkili rolü ID'lerini girip özel buyrun metnini
ayarlayın. Eklenti bundan sonra yeni kanal oluşturulmasını izler. Kanal doğru
kategorideyse, ilk mesajlarında yetkili rolü etiketlenmişse ve yetkili henüz
yazmamışsa bir kez yanıt verir. Yetkili rolü etiketi yoksa yeni mesajları
izlemeye devam eder. Başlangıçtan önce açılmış kanallara yanıt göndermez.

### Karakter adı incelemesi

1. **Karakter başvuru kanalı ID** alanına başvuru mesajlarının geldiği kanalı,
   **Bildirim kanalı ID** alanına da yetkili uyarılarının gideceği kanalı girin.
2. Vencord, ayarlanan başvuru kanalındaki normal mesajları ve Discord gömülü
   mesajlarının başlık/açıklama/alan metinlerini tarar. `Karakter Adı` etiketi
   bulunduğunda yanındaki adı veya sonraki satırdaki değeri okur.
3. **Ad biçimi ve diğer kuralları bildir** seçeneği açıksa isim-soyisim,
   rakam, uzunluk ve yasaklı sözcük kurallarını kontrol eder. **Türkçe karakter
   bildirimi** açıksa `ç, ğ, ı, İ, ö, ş, ü` harflerinin küçük ve büyük
   biçimlerini ayrıca bildirir.
4. Sorun tespit edilirse bildirim kanalına yetkili kontrolü için mesaj gider.
   Bunlar otomatik karar değildir. Geçerli isim için ayrıca “onay” mesajı
   üretilmez.

Bu iki kontrolün çalışması için ilgili özellik anahtarlarını açın. Ünlü kişi ve
sunucu takviyesi bildirimleri de ayrı ayrı açılabilir. Ünlü kişi/takipçi
araştırması için Meta'nın resmi Instagram Graph API erişimi ve geçerli
hesap bilgileri gerekir; bu bilgiler olmadan takipçi sayısı uydurulmaz.

## Bağlantı ve hata ayıklama

- Python uygulamasında **Bağlantı testi** sekmesine gidip **Bağlantıyı sına**
  düğmesine basın.
- Eklenti 401 hatası veriyorsa port ve gizli anahtarın iki tarafta aynı
  olduğunu doğrulayın.
- Buyrun gitmiyorsa üç anahtarın da açık olduğunu, sunucu/kategori/rol
  ID'lerini, biletin gerçekten yeni olduğunu ve açılış mesajında doğru rolün
  etiketlendiğini kontrol edin.
- Yetkili mesajı, eksik mesaj geçmişi, bilinmeyen bilet sahibi veya istisna
  listesindeki kullanıcı varsa otomatik yanıt gönderilmez.
- Karakter uyarısı gelmiyorsa başvuru kanalının doğru ID olduğunu, mesajın
  `Karakter Adı` etiketini içerdiğini ve ilgili kontrol anahtarlarının açık
  olduğunu doğrulayın.
- Uygulama kayıtları `%APPDATA%\TuranOtoYardim\turanoto.log` dosyasındadır.
  Gizli anahtarlar, kullanıcı ID'leri ve karakter adları kayda yazılmaz.

## Modüller

Python tarafı `turanoto/` altında bağlantı, bilet, karakter, sunucu takviyesi,
kalıcı kayıt ve arayüz modüllerine ayrılmıştır. Vencord eklentisi
`vencord/turanKarakter/` altında bağlantı, bilet, karakter kontrolü, ayarlar
ve kayıt modüllerinden oluşur.
