# YAVER

Windows için açık kaynaklı sistem izleme ve yerel yapay zekâ asistanı.
Python, PySide6 ve psutil ile geliştirilmiştir. Sürüm: **0.9.1**.

## Özellikler

- Canlı CPU, RAM ve sistem diski kullanımı.
- Desteklenen donanımda CPU sıcaklığı, Windows'un bildirdiği RAM hızı.
- Seçilen kullanıcı süreçlerinde çalışma kümesini azaltma.
- Geçici klasördeki eski dosyaları tarama; seçim ve onayla Geri Dönüşüm Kutusu'na taşıma.
- Run kayıtlarını ve başlangıç kısayollarını listeleme, yedekleyerek kapatma ve geri açma.
- Ollama üzerinden yerel Türkçe sohbet ve sistem özeti.
- Oturuma özel veri erişim izni; siyah–bordo arayüz.

## Gereksinimler

Windows 11 hedeflenir. Python 3.10 veya üzeri ve bu Python sürümüyle uyumlu
PySide6/psutil paketleri gerekir. Tüm Windows ve donanım birleşimleri
test edilmiş değildir. Windows dışındaki sistemler destek hedefi değildir.
Sohbet için Ollama ve `qwen3:8b` modeli ayrıca kurulmalıdır.

## Kaynaktan çalıştırma

Depoyu indirip ZIP'ten çıkarın. Projenin README dosyasını içeren ana klasöründe
PowerShell açın:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe kaynak\yaver.py
```

## Yerel yapay zekâ

[Ollama'yı](https://ollama.com/download/windows) kurduktan sonra yeni terminalde:

```powershell
ollama pull qwen3:8b
```

Ollama'nın çalışıyor olması gerekir. YAVER `http://127.0.0.1:11434` adresine
bağlanır; model adı `kaynak/yaver.py` içindeki `MODEL` sabitindedir.
Model indirmesi için internet gerekir. Model hazır olduğunda sohbet yerel
sunucu üzerinden çalışır; performans donanıma bağlıdır.

## CPU sıcaklığı

Veri erişim izni verildiğinde YAVER, sensör servisi hazır değilse sabitlenmiş
LibreHardwareMonitor paketini resmî sürüm adresinden indirip SHA-256 değerini
kontrol eder. İlk kurulum internet, Windows yönetici onayı ve gerektiğinde
PawnIO onayı isteyebilir. Dosyalar `%LOCALAPPDATA%\YAVER\Sensors` altında tutulur.
Sensör yoksa veya donanım desteklenmiyorsa sıcaklık okunamayabilir.

## Windows EXE oluşturma

YAVER'i kapatın; proje ana klasöründe çalıştırın:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name YAVER-Asistan --icon kaynak\yaver.ico kaynak\yaver.py
```

Çıktı: `dist/YAVER-Asistan.exe`. Alternatif olarak `scripts/build.ps1`
dosyasını PowerShell üzerinden çalıştırabilirsiniz. Bu çıktı taşınabilir
uygulamadır; kurulum/kaldırma sihirbazı içermez. Windows çıktısı Windows'ta
üretilmelidir. EXE kullanıcısının Python kurması gerekmez; Ollama/model ve
sensör bileşeni ayrıca gereklidir.

## Davranışlar ve sınırlar

- İzin başlangıçta kapalıdır; sistem verisi ve dosya işlemleri izne bağlıdır.
- Sohbet, izin varsa sistem özeti ve süreç adlarını yerel Ollama sunucusuna iletir.
- Dosya taraması tüm bilgisayarı kapsamaz; geçici klasördeki 7 günden eski adayları inceler.
- Kutuya taşımak, Geri Dönüşüm Kutusu boşaltılana kadar diskte alan açmaz.
- RAM bakımı uygulamaları kapatmaz; azalış geçicidir ve hız artışı garantisi değildir.
- Başlangıç yönetimi tüm hizmetleri, görevleri ve mağaza uygulamalarını kapsamaz.
- YAVER ile kapatılan kayıtlar geri açılmak için yedeklenir. YAVER'i silmek
  kapatılan kayıtları kendiliğinden geri getirmez; kaldırmadan önce geri açın.
- “Kapalı (Windows)” kayıtları Windows ayarlarından açılır. Tanınmayan Windows
  durum bayraklarında “Bilinmiyor” gösterilir.
- Donanım ve yetki nedeniyle bir özellik kullanılamıyorsa arayüzde hata/durum gösterilir.

## Depo düzeni

| Yol | İçerik |
|---|---|
| `kaynak/yaver.py` | Uygulama kodu |
| `kaynak/yaver.ico` | Windows simgesi |
| `scripts/build.ps1` | Windows paketleme komutları |
| `requirements.txt` | Çalışma bağımlılıkları |
| `requirements-dev.txt` | Paketleme bağımlılıkları |
| `LICENSE` | YAVER için MIT lisansı |
| `THIRD_PARTY.md` | Bağımsız bileşen kaynakları ve lisans notları |

`.venv`, `build`, `dist`, günlükler ve kişisel yapılandırmalar depoya alınmaz.
Hazır EXE dosyalarını kaynak kod deposu yerine GitHub Releases üzerinden
paylaşabilirsiniz. İkili sürüm yayınlamadan önce üçüncü taraf lisanslarını kontrol edin.

## Katkı ve hata bildirimi

Issue açarken Windows ve YAVER sürümünü, sorunu tekrar oluşturma adımlarını
ve kişisel bilgi içermeyen hata metnini ekleyin. Değişiklikleri pull request
ile gönderebilirsiniz. Gerçek sistem değişikliklerini kendi test ortamınızda
doğrulayın; ekran görüntülerindeki özel dosya yollarını gizleyin.

## Lisans

YAVER kaynak kodu ve simgesi [MIT](LICENSE) lisanslıdır.
Üçüncü taraf bileşenler için [THIRD_PARTY.md](THIRD_PARTY.md) dosyasına bakın.
