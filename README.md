# YAVER

Windows 11 için açık kaynaklı sistem izleme ve bakım uygulaması.

**Sürüm: 0.15.0**

YAVER; sistem bilgilerini görüntüleme, geçici dosyaları temizleme, bellek bakımı ve başlangıç uygulamalarını yönetme araçlarını sade bir arayüzde sunar. Sistem bilgilerine erişim, karşılama ekranında verdiğiniz izne bağlıdır.

## İndirme ve kullanım

GitHub deposunun **Releases** bölümünden güncel `YAVER.exe` dosyasını indirip çalıştırın. Hazır EXE sürümünü kullanmak için Python kurulumu gerekmez.

Karşılama ekranında iki seçenek bulunur:

- **Çalışma alanını aç:** Uygulamayı taşınabilir olarak kullanır.
- **Bilgisayara kur:** Uygulamayı kullanıcı hesabınıza kurar.

## Özellikler

- İşlemci, bellek ve disk bilgilerinin görüntülenmesi.
- Geçici dosyaların taranması ve seçilen dosyaların Geri Dönüşüm Kutusu'na taşınması.
- Seçilen süreçler için bellek bakımı.
- Başlangıç uygulamalarının etkinleştirilmesi ve devre dışı bırakılması.
- Başlangıç uygulamalarında yapılan son 200 başarılı değişikliğin görüntülenmesi.
- Siyah ve gri tonlarında arayüz, genişleyen yan menü ve karşılama ekranı.

Bellek bakımı, süreçlerin çalışma kümesini geçici olarak küçültür; kalıcı performans veya FPS artışı garantisi vermez. Geri Dönüşüm Kutusu'na taşınan dosyalar, kutu boşaltılana kadar diskte yer kaplamaya devam eder.

## Kurulum

Karşılama ekranındaki **Bilgisayara kur** düğmesini seçin.

Kurulum kullanıcı hesabına yapılır. Masaüstü ve Başlat menüsü kısayolları oluşturulur; Windows'un yüklü uygulamalar listesine YAVER kaydı eklenir.

Kurulum dizini:

```text
%LOCALAPPDATA%\Programs\YAVER
```

Bu dizinde iki dosya bulunur:

| Dosya | Açıklama |
| --- | --- |
| `YAVER.exe` | Uygulama |
| `Kaldir.cmd` | Kaldırma işlemini başlatan dosya |

## Kaldırma

Aşağıdaki yöntemlerden birini kullanabilirsiniz:

- Uygulamada **Hakkında → YAVER'i kaldır**.
- Windows'ta **Ayarlar → Uygulamalar → Yüklü uygulamalar → YAVER → Kaldır**.
- Kurulum dizinindeki `Kaldir.cmd` dosyası.

Kaldırma işlemi onay ister. Uygulama açık kalırsa işlem durur; süreçler zorla kapatılmaz. YAVER'in uygulama dosyaları, kendisine ait kısayolları ve kaldırma kaydı silinir.

Başlangıç uygulamalarına yapılan değişiklikler, işlem geçmişi ve ayrıca kurulan sensör bileşenleri korunur. Başlangıç değişikliklerini geri almak istiyorsanız kaldırmadan önce ilgili uygulamaları YAVER üzerinden yeniden etkinleştirin.

Taşınabilir sürümü kaldırmak için uygulamayı kapatıp `YAVER.exe` dosyasını silebilirsiniz.

## Erişim izni ve işlem geçmişi

Sistem bilgilerine erişim izni her oturumda kullanıcı tarafından verilir. İzin verilmeden ilgili özellikler kullanılamaz.

Başlangıç uygulamaları bölümündeki **Geçmiş** düğmesi, son 200 başarılı değişikliği gösterir. Kayıtlarda uygulama adı, tarih, işlem ve kapsam bulunur; çalıştırma komutu veya dosya yolu kaydedilmez.

Geçmiş dosyasının konumu:

```text
%LOCALAPPDATA%\YAVER\startup-history.json
```

CPU sıcaklığı ölçümü için kullanıcı izniyle ek sensör bileşenleri indirilebilir. Bu işlem sırasında Windows veya PawnIO onayı gerekebilir.

## Kaynaktan çalıştırma

64 bit Python kurulu bir Windows ortamında, proje klasöründe PowerShell açın:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe yaver.py
```

**Bilgisayara kur** seçeneği yalnızca paketlenmiş Windows EXE sürümünde kullanılabilir.

## EXE oluşturma

Proje klasöründe aşağıdaki komutu çalıştırın:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\exe-olustur.ps1
```

Betik, gerekli Python ortamını ve paketleri hazırlar. `YAVER.exe` doğrudan proje klasöründe oluşturulur.

Geçici derleme dosyaları Windows'un geçici dizininde oluşturulur ve işlem sonunda temizlenir. Geliştirme ortamı `.venv` klasöründe tutulur.

Komutta belirtilen yürütme politikası yalnızca başlatılan PowerShell işlemi için geçerlidir; sistemin kalıcı yürütme politikasını değiştirmez.

## Doğrulama kapsamı

Karşılama ekranı, sayfa geçişleri, erişim izni, işlem geçmişi ve kaldırma onay akışları geliştirme ortamında kontrol edilmiştir. Windows'a özgü kurulum ve kaldırma çağrıları taklit edilerek sınanmıştır.

Bu kontroller, gerçek Windows ortamındaki uçtan uca kurulum ve kaldırma testlerinin yerine geçmez.

## Lisans

YAVER kaynak kodu ve simgesi [MIT lisansı](LICENSE) kapsamında yayımlanır.

Üçüncü taraf bileşenler kendi lisans koşullarına tabidir. Bileşenlerin listesi ve resmî kaynakları [THIRD_PARTY.md](THIRD_PARTY.md) dosyasında yer alır. İkili dağıtımlarda gerekli lisans metinleri ve bildirimleri korunmalıdır.
