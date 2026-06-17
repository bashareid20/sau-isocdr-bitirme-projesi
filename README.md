# Sakarya Üniversitesi Bilgisayar Mühendisliği Lisans Bitirme Projesi

## IsoCDR - Sıfır Güven (Zero-Trust) İçerik Arındırma ve Yeniden Yapılandırma Motoru

Bu depo, Sakarya Üniversitesi Bilgisayar Mühendisliği Bölümü lisans bitirme projemin kaynak kodlarını içermektedir. 

### Proje Hakkında

Geleneksel güvenlik sistemleri (antivirüsler vb.) genellikle "Bu dosya zararlı mı?" sorusunu sorarak çalışır ve bilinen tehditleri imza tabanlı arar. Ancak bu yaklaşım, henüz bilinmeyen (zero-day) yeni nesil saldırılara karşı yetersiz kalabiliyor. 

Bu projede geliştirdiğim **IsoCDR** sistemi, farklı bir soru soruyor: "Bu dosyanın güvenli olduğundan nasıl %100 emin olabilirim?" 

Sistem hiçbir dosyaya güvenmiyor (Sıfır Güven / Zero-Trust mantığı). Uygulamaya yüklenen her dosya (PDF, Word, Excel vb.) önce güvenli ve izole bir sanal ortama alınıyor (Docker sandbox). Burada dosya tamamen parçalarına ayrılıyor, içindeki potansiyel olarak tehlikeli olabilecek tüm aktif içerikler (makrolar, JavaScript kodları, gizlenmiş dosyalar, şüpheli linkler) temizleniyor ve dosya en baştan sadece "temiz" parçalar kullanılarak yeniden oluşturuluyor.

### Temel Özellikler

- **PDF Arındırma:** PDF içindeki JavaScript, otomatik çalışan eylemler ve şüpheli eklentiler (embedded files) temizlenir.
- **Office Dosyaları (DOCX, XLSX, PPTX):** Dosyalara gizlenmiş VBA makroları, ActiveX kontrolleri, komut satırı çalıştıran zararlı formüller ve dış bağlantılar engellenir/silinir.
- **Resim Dosyaları:** Görüntü dosyalarının içine steganografi ile gizlenmiş olabilecek zararlı yükleri yok etmek için EXIF vb. meta veriler temizlenir ve dosya yeniden kodlanır.
- **Sıfır Güven & İzolasyon:** Her dosya işleme adımı, dış ağ erişimi olmayan ve kaynakları sınırlandırılmış güvenli Docker konteynerlerinde gerçekleşir. İşlem bitince konteyner yok edilir.
- **Modern Kullanıcı Arayüzü:** Kullanıcıların dosyalarını sürükle-bırak ile yükleyebildiği, işlem sürecini canlı takip edebildiği ve temizlenmiş dosyayı indirebildiği, kullanımı kolay bir web arayüzü tasarladım.

### Mimari ve Kullandığım Teknolojiler

Projeyi iki ana modül halinde tasarladım:

1. **Backend (Python & FastAPI):** Dosya işleme hattı, asıl temizlik motoru (CDR), JWT tabanlı kimlik doğrulama ve API servisleri burada yer alıyor. Hızlı ve asenkron çalıştığı için FastAPI tercih ettim.
2. **Frontend (React & Vite):** Sistemin arayüzü. Tailwind CSS vb. yerine kendi CSS tasarım sistemimi oluşturarak modern, karanlık tema odaklı (cybersecurity temalı) bir arayüz geliştirdim.
3. **İzolasyon & Dağıtım (Docker):** Tüm sistemi, kendi bilgisayarında denemek isteyen herkesin sorunsuz çalıştırabilmesi ve güvenlik izolasyonu sağlamak için Docker ortamına taşıdım (`docker-compose`).

### Nasıl Çalıştırılır?

Projeyi bilgisayarınızda veya sunucunuzda ayağa kaldırmak isterseniz en pratik yol Docker kullanmaktır.

**Gereksinimler:** Bilgisayarınızda [Docker](https://www.docker.com/) ve Docker Compose kurulu olmalıdır.

1. Depoyu klonlayın:
   ```bash
   git clone https://github.com/GITHU_KULLANICI_ADINIZ/sau-isocdr-bitirme-projesi.git
   cd sau-isocdr-bitirme-projesi
   ```

2. Docker ile tüm sistemi (frontend + backend) tek komutla başlatın:
   ```bash
   docker-compose up --build
   ```

3. Kurulum tamamlandıktan sonra tarayıcınızda `http://localhost:5173` adresine giderek sistemi kullanmaya başlayabilirsiniz. (Backend API servisleri arka planda `http://localhost:8000` portunda çalışacaktır.)

### Geliştirici Ortamında Çalıştırma (Kaynak Koddan)

Docker kullanmadan, projeyi yerel geliştirme ortamınızda ayağa kaldırmak isterseniz:

**Backend için (Python 3.10+):**
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Frontend için (Node.js 18+):**
```bash
cd frontend
npm install
npm run dev
```

### Lisans
MIT License - Bilgisayar Mühendisliği eğitim amacı ve siber güvenlik araştırmaları kapsamında geliştirilmiştir.
