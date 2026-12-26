# Memorizz: Masaüstü Anı Widget'ı

<p>
  <img src="images/fotograf.png" width="230" alt="Fotoğraf sayfası">
  <img src="images/not.png" width="230" alt="Not sayfası">
</p>

*Görseller örnek veriyle oluşturulmuştur.*

## Projenin Amacı

Fotoğrafları, notları ve müzikleri masaüstünde duran küçük bir **anı kartında** bir araya getirmek. Anılar Google Drive ve Google E-Tablolar'da saklanır; böylece uygulama yeniden paketlenmeden yeni anı eklenebilir, düzenlenebilir veya silinebilir.

## Özellikler

- **Fotoğraf kartları:** Tarih etiketi, favori seçimi ve fotoğrafın oranına göre boyutlanan pencere.
- **Kart çevirme animasyonu:** Fotoğrafın arkasındaki nota geçiş; uzun notlar kendiliğinden kayar.
- **Kilitli anılar:** Belirlenen tarihe kadar gizli kalan ve kalan günü gösteren kartlar.
- **Müzik çalar:** Anıya özel müzik, albüm kapağı, ilerleme çubuğu ve ses ayarı olan ayrı pencere.
- **Sayaç:** Seçilen başlangıç tarihinden bu yana geçen süre.
- **Anı yönetimi:** Uygulama içinden ekleme, düzenleme ve silme.
- **Çerçevesiz pencere:** Sürüklenebilen, kenarlarından boyutlandırılabilen saydam tasarım.

## Kullanılan Teknolojiler

| Alan | Teknoloji | Projedeki kullanımı |
|---|---|---|
| Dil | Python 3 | Uygulamanın tamamı |
| Arayüz | PyQt5 | Pencere, sayfalar, animasyonlar |
| Müzik | Qt Multimedia (`QMediaPlayer`) | Müzik çalma |
| İkonlar | QtAwesome (Font Awesome 5) | Düğme ikonları |
| Dosya depolama | Google Drive API | Fotoğraf, müzik ve albüm kapakları |
| Veri kaydı | Google Sheets API, gspread | Tarih, not, kilit ve dosya bilgileri |
| Kimlik doğrulama | OAuth 2.0 | Google hesabına bağlanma |
| Paketleme | PyInstaller | Windows için `.exe` oluşturma |

## Kurulum

Repoda hiçbir Google anahtarı veya tablo kimliği yoktur; uygulamayı kullanmak için **kendi bilgilerinizi girmeniz gerekir**.

### 1. Kütüphaneler

```bash
pip install -r requirements.txt
```

### 2. Google anahtarı

1. [Google Cloud Console](https://console.cloud.google.com/) üzerinde bir proje oluşturun; **Google Drive API** ve **Google Sheets API** hizmetlerini etkinleştirin.
2. **Desktop app** türünde bir OAuth istemcisi oluşturup JSON dosyasını indirin.
3. Dosyayı `credentials.json` adıyla `main.py` ile aynı klasöre koyun.

### 3. Drive klasörü ve tablo

1. Google Drive'da `Hediye_Uygulamasi` adında bir klasör oluşturun.
2. Yeni bir Google E-Tablo açın ve ilk sayfanın ilk satırına şu başlıkları sırayla yazın:

   | ID | Resim_Adi | Tarih | Not | Kilitli_Mi | Acilis_Tarihi | Muzik_Adi | Album_Kapagi |
   |---|---|---|---|---|---|---|---|

3. Tablo adresinde `/d/` ile `/edit` arasındaki kimliği kopyalayıp `api/google_manager.py` dosyasındaki `BURAYA_TABLO_ID_YAZIN` yerine yazın.

### 4. Çalıştırma

```bash
python main.py
```

İlk açılışta tarayıcıda Google izin ekranı gelir. Uygulama `credentials.json` dosyasının bir kopyasını, oluşan `token.json` dosyasını, ayarları ve indirilen dosyaları `Documents/Hediye_Anilarim` klasöründe tutar.

## Paketleme (isteğe bağlı)

```bash
pip install pyinstaller
pyinstaller main.spec
```

`main.spec`, `credentials.json` ve `token.json` dosyalarını proje klasöründe arar ve `.exe` içine gömer. `token.json` dosyasını ilk açılıştan sonra `Documents/Hediye_Anilarim` klasöründen kopyalayın.

> **Uyarı:** `credentials.json` ve `token.json`, Google Drive'ınıza ve tablolarınıza tam erişim verir. Bu dosyaları veya onları içeren `.exe` dosyasını herkese açık paylaşmayın.

## Dosyalar

```
├── main.py                 # Giriş noktası
├── ui/main_window.py       # Arayüz, animasyonlar, müzik penceresi
├── api/google_manager.py   # Google Drive ve Sheets işlemleri
├── main.spec               # PyInstaller ayarları
├── For_AI.md               # Mimari ve kodlama notları
├── images/                 # README görselleri
└── requirements.txt
```

## Geliştiren

Hansın Evren Taşel
