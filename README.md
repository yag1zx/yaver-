# YAVER 0.15.0

Windows 11 için sistem izleme ve bakım. Siyah arayüz, karşılama ekranı ve oturuma özel erişim izni içerir.
Hesap, model veya harici kurulum hazırlama aracı gerekmez.

## Tek dosya üretme

Bu klasörde PowerShell açın (64 bit Python kurulu olmalıdır):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\paketle.ps1
```

**cikti/YAVER.exe** oluşur. Paylaşılacak tek dosya budur.
Kod, simge ve kurulum/kaldırma işlemleri EXE içinde paketlenir.
Geçici derleme dosyaları Windows geçici klasöründe oluşturulup temizlenir.
Kaynak klasöründe yalnızca geliştirme ortamı `.venv` ve çıktı klasörü `cikti` eklenir.
Betik kalıcı yürütme politikasını değiştirmez; belirtilen politika yalnızca bu PowerShell işlemi içindir.

## Kurulum

YAVER.exe dosyasını açın. Karşılama ekranında **Bilgisayara kur** düğmesini seçin.
Kurulum kullanıcı hesabına yapılır, masaüstü/Başlat menüsü kısayolları oluşturulur ve Windows uygulama listesine kayıt eklenir.
Kurulu dizin: `%LOCALAPPDATA%\Programs\YAVER`.

Bu dizinde yalnızca iki dosya bulunur:

- **YAVER.exe**: Uygulama.
- **Kaldir.cmd**: Windows'un kendi PowerShell'i üzerinden kaldırma işlemi.

Yalnızca taşınabilir kullanım için **Çalışma alanını aç** düğmesini seçebilirsiniz.
Taşınabilir kopya kurulum kaydı oluşturmaz; kaldırmak için çalışan uygulamayı kapatıp bu kopyayı silebilirsiniz.

## Kaldırma

Kurulu klasördeki **Kaldir.cmd**, uygulamadaki **Hakkında → YAVER'i kaldır** veya
Windows **Yüklü uygulamalar → YAVER → Kaldır** kullanılabilir.
İşlem onay ister; uygulama açık kalırsa durur. Süreçler zorla kapatılmaz.
Yalnızca YAVER'in bilinen dosyaları, kendisine ait kısayolları ve kaldırma kaydı silinir.
Başlangıç değişiklikleri, sensör bileşeni ve geçmiş korunur.
Başlangıç değişikliklerini geri almak istiyorsanız kaldırmadan önce YAVER'den yeniden açın.

## Geçmiş

Başlangıç sayfasındaki küçük **Geçmiş** düğmesi son 200 başarılı değişikliği gösterir.
Ayrı sekme yoktur. İzin olmadan geçmiş okunmaz. Kayıtlar `%LOCALAPPDATA%\YAVER\startup-history.json` içinde tutulur.
Program adları, tarih, işlem ve kapsam kaydedilir; komut/dosya yolu kaydedilmez.

## Geliştirme

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install "PySide6>=6.6,<7" "psutil>=5.9,<8"
.\.venv\Scripts\python.exe yaver.py
```

Kaynaktan çalıştırılan sürümde **Bilgisayara kur** düğmesi gösterilmez; bu düğme Windows EXE'sinde kullanılabilir.
RAM bakımı geçici çalışma kümesi küçültmesidir. Dosya temizliği seçim/onayla kutuya taşır; kutu boşaltılana kadar alan açılmaz.
CPU sıcaklığı için izin sonrası sensör indirilebilir; Windows/PawnIO onayı gerekebilir.

## Doğrulama

İki dosyalı kurulum hazırlığı ve uygulamanın Windows çağrıları taklit edilerek kontrol edildi.
Karşılama, beş sekme, izin, geçmiş ve kaldırma onay/iptal akışı test edildi.
Gerçek Windows kurulum/kaldırması ve EXE paketlemesi geliştirme ortamında çalıştırılmadı; Windows'ta denenmelidir.

## Lisans ve bağımlılıklar

YAVER kodu ve simgesi [MIT](LICENSE) lisanslıdır. Üçüncü taraf bileşenler kendi lisanslarına tabidir:

- [Python](https://www.python.org/psf/license/)
- [PySide6 / Qt](https://doc.qt.io/qtforpython-6/licenses.html)
- [psutil](https://github.com/giampaolo/psutil)
- [PyInstaller](https://pyinstaller.org/en/stable/license.html)
- [LibreHardwareMonitor](https://github.com/LibreHardwareMonitor/LibreHardwareMonitor) ve [PawnIO](https://github.com/namazso/PawnIO) (ayrıca indirilen sensör bileşeni)

İkili sürüm yayınlarken kullanılan bileşenlerin lisans ve bildirimlerini koruyun.
