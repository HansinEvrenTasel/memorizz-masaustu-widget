1. Proje Genel Bakış
Uygulama; masaüstünde şeffaf, çerçevesiz (borderless), sürüklenebilir ve boyutlandırılabilir bir widget'tır. Kişisel anıları göstermek için tasarlanmıştır. Görsel estetik, akıcı animasyonlar ve kullanıcı etkileşimi ön plandadır.

2. Klasör Hiyerarşisi
Yeni kodlar bu hiyerarşiye uygun eklenmelidir:

Plaintext
HediyeWidget/
├── main.py                # Giriş noktası (Uygulamayı başlatır)
├── ui/                    # Arayüz mantığı
│   ├── __init__.py        
│   └── main_window.py     # Ana pencere, animasyonlar, olay yakalama
├── api/                   # Google Drive/Sheets entegrasyonu (Planlanan)
│   └── __init__.py        
└── assets/                # Medya dosyaları
3. Temel Teknik Kurallar (Zorunlu)
Kütüphaneler: Sadece PyQt5 kullanılacaktır. Google API için gspread ve google-api-python-client önceden kurulmuştur.

Boyutlandırma: Uygulama FramelessWindowHint ile çalışır. Kenarlardan boyutlandırma için eventFilter ve get_resize_dir metotları kullanılmaktadır. QSizeGrip kullanılmaz.

Tıklama Mantığı: Global bir eventFilter mevcuttur. Tıklamaların butona mı yoksa pencere sürüklemeye mi ait olduğunu anlamak için _is_interactive kontrolü her zaman aktif edilmelidir.

Animasyon: Sayfa geçişlerinde QPropertyAnimation kullanılır. Sıkışmaları/titremeleri engellemek için "Snapshot (Grab)" tekniği uygulanır; arayüzün fotoğrafı çekilip bükülür, canlı öğeler bükülmez.

Kullanıcı Deneyimi:

_is_animating bayrağı ile spam tıklamalar engellenmelidir.

Pencere üzerinde fare yaklaştığında imleç (cursor) otomatik olarak SizeVerCursor, SizeHorCursor gibi uygun şekillere dönüşmelidir.

4. Mevcut Durum ve Yol Haritası
Tamamlananlar: Şeffaf çerçevesiz pencere, macOS tarzı kapatma butonu, tüm kenarlardan boyutlandırma, sayfa arası animasyonlu geçiş (snapshot tekniği), Ayarlar menüsü (QFileDialog ile), "⋮" butonu (çeyrek daire arka planlı).

Sıradaki Adımlar (Yapılacaklar):

Google Drive/Sheets bağlantısı için api/ modülünün entegrasyonu.

Google'dan gelen verilerle "Kilit" (Geri sayım/Tarih) mekanizmasının UI'a yansıtılması.

Fotoğrafların assets/ klasörüne cache'lenmesi ve stream edilmesi.

Kendi bilgisayarımızdan verilerin güncellenmesi için otomatik senkronizasyon.

5. Kodlama Standartları
Kodlar her zaman modüler ve temiz olmalıdır.

Mümkün olduğunca main_window.py içerisinde initUI metodunu düzenli tut.

Yapay zeka, kullanıcıya kodu bloklar halinde ve açıklayarak vermelidir.

Tüm değişikliklerde mevcut eventFilter ve boyutlandırma mantığı korunmalıdır.