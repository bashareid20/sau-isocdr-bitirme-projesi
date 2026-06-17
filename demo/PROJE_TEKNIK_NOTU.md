# IsoCDR — Proje Teknik Notu

**Proje:** Zero-Trust Content Disarm & Reconstruction Platformu  
**Geliştiriciler:** Bashar Eid (G221210585) · Mohamed Alkerdi (G211210585)  
**Danışman:** Prof. Dr. Ahmet Zengin

---

## 1. IsoCDR Ne Anlama Gelir?

**IsoCDR** iki kavramın birleşiminden oluşur:

| Parça | Anlam |
|-------|-------|
| **Iso** | *Isolation* (izolasyon) — Dosyalar işlenene kadar ana sistemden ayrı tutulur |
| **CDR** | *Content Disarm and Reconstruction* — İçeriği silahsızlandırma ve yeniden yapılandırma |

Tam açılım: **Zero-Trust Content Disarm and Reconstruction Engine**  
(Türkçe: *Sıfır Güven İçerik Ayırma ve Yeniden Yapılandırma Motoru*)

### Temel felsefe

Geleneksel antivirüs şu soruyu sorar:  
> *"Bu dosya zararlı mı?"*

IsoCDR şu soruyu sorar:  
> *"Bu dosyayı nasıl tamamen güvenli hale getirebilirim?"*

Bu yaklaşım **CDR (Content Disarm & Reconstruction)** metodolojisine dayanır. CDR, özellikle kurumsal e-posta geçitleri, dosya paylaşım sistemleri ve SOC (Security Operations Center) ortamlarında kullanılan proaktif bir güvenlik tekniğidir. Bilinmeyen veya sıfır-gün tehditlerine karşı bile çalışır; çünkü dosyayı çalıştırmaya çalışmaz, **yapısını parçalar ve yürütülebilir bileşenleri çıkarır**.

---

## 2. Projede Kullanılan Yöntemler

### 2.1 Zero-Trust (Sıfır Güven) Mimarisi

Sistemde uygulanan 6 ilke:

1. **Asla güvenme** — Her dosya potansiyel tehdit kabul edilir
2. **İzole et** — Dosya karantina alanına alınır, işlem bitene kadar ayrı tutulur
3. **Parçala** — Dosya türüne göre XML/ZIP/PDF yapısı açılır (deconstruction)
4. **Doğrula** — Yalnızca beyaz listedeki güvenli yapılar korunur
5. **Yeniden inşa et** — Temiz bileşenlerden yeni dosya oluşturulur (reconstruction)
6. **Temizle** — İşlem sonrası karantina dosyaları silinebilir

### 2.2 Üç Aşamalı CDR Pipeline

Tüm dosya işleme `ProcessingPipeline` sınıfı tarafından yönetilir:

```
Aşama 1: Karantina & Tehdit Analizi
    ↓
Aşama 2: Yapı Açma (Deconstruction) & Sanitizasyon
    ↓
Aşama 3: Yeniden Yapılandırma (Reconstruction) & Raporlama
```

| Aşama | Durum kodu | İlerleme | Yapılan iş |
|-------|-----------|----------|------------|
| 1 | `quarantined` → `processing` | %10 | Dosya karantinada; `ThreatAnalyzer` ön analiz yapar |
| 2 | `deconstructing` → `sanitizing` | %30–%50 | Dosya türüne özel sanitizer devreye girer |
| 3 | `reconstructing` → `completed` | %80–%100 | Temiz dosya yazılır, hash hesaplanır, rapor üretilir |

### 2.3 Dosya Türüne Özel Sanitizasyon (Polymorphic Sanitizer Pattern)

Her dosya formatı için ayrı bir sanitizer modülü vardır. Hepsi `BaseSanitizer` soyut sınıfından türer:

| Sanitizer | Desteklenen format | Temizleme yöntemi |
|-----------|-------------------|-------------------|
| `PDFSanitizer` | `.pdf` | JavaScript, OpenAction, gömülü dosya anahtar kelimeleri tespit; PyPDF2 ile sayfa yeniden yazımı |
| `DOCXSanitizer` | `.docx` | ZIP açılır; VBA, OLE, ActiveX, embedding parçaları silinir; XML temizlenir |
| `XLSXSanitizer` | `.xlsx` | Tehlikeli formüller (`=CMD`, `=HYPERLINK` vb.) ve makro parçaları kaldırılır |
| `PPTXSanitizer` | `.pptx` | Makro, script, OLE nesneleri ZIP seviyesinde çıkarılır |
| `ImageSanitizer` | `.png`, `.jpg`, `.gif`… | EXIF/metadata silinir; piksel verisi yeniden kodlanır (re-encode) |

### 2.4 Ön Tehdit Analizi (ThreatAnalyzer)

Sanitizasyon öncesinde `ThreatAnalyzer` ham dosya baytlarını tarar:

- **Magic byte imzaları:** PE (`MZ`), ELF, shell script (`#!/`)
- **Şüpheli string kalıpları:** `powershell`, `cmd.exe`, `WScript.Shell`, `AutoOpen`, `eval(`, `base64` vb.
- **MIME doğrulama:** Uzantı ile içerik türü uyumu kontrol edilir

Sanitizer'ın bulduğu tehditler ile ön analiz tehditleri birleştirilerek nihai `ThreatReport` oluşturulur.

### 2.5 Risk Skoru Hesaplama

Her tehdidin şiddetine göre puan verilir:

| Şiddet | Puan |
|--------|------|
| LOW | 5 |
| MEDIUM | 15 |
| HIGH | 30 |
| CRITICAL | 50 |

Toplam puan 100 ile sınırlandırılır → **risk_score** (0–100).

---

## 3. Karantina Nasıl Alınıyor?

Karantina süreci `POST /api/upload` endpoint'inde başlar:

### Adım adım akış

```
1. Kullanıcı dosyayı yükler (drag-drop veya API)
        ↓
2. Uzantı kontrolü (.pdf, .docx, .xlsx, .pptx, görüntü)
        ↓
3. MIME türü doğrulaması (Content-Type beyaz listesi)
        ↓
4. Dosya boyutu kontrolü (varsayılan max 50 MB)
        ↓
5. Benzersiz process_id üretilir (UUID)
        ↓
6. Dosya diske yazılır:
   backend/quarantine/{process_id}/{orijinal_dosya_adi}
        ↓
7. Background task olarak pipeline başlatılır
        ↓
8. API anında yanıt döner: status = "queued"
```

### Karantina dizin yapısı

```
backend/
├── quarantine/
│   └── {process_id}/
│       └── orijinal_dosya.docx    ← Güvenilmeyen ham dosya
├── output/
│   └── {process_id}/
│       └── sanitized_orijinal_dosya.docx   ← Temiz çıktı
└── logs/
    └── isocdr.log                 ← Denetim kaydı
```

### Güvenlik kontrolleri (karantina öncesi)

| Kontrol | Amaç |
|---------|------|
| Uzantı beyaz listesi | Desteklenmeyen formatların sisteme girmesini engeller |
| MIME doğrulama | Uzantı sahteciliğini (extension spoofing) önler |
| Boyut limiti | DoS / bellek taşması saldırılarını sınırlar |
| SHA-256 hash | Dosyanın bütünlüğü ve izlenebilirliği |

### Temizlik

`DELETE /api/cleanup/{process_id}` ile karantina klasörü `shutil.rmtree` ile silinir.

---

## 4. Dosya Nasıl Temizleniyor?

### 4.1 Genel mantık: "Sil ve yeniden inşa et"

IsoCDR dosyayı antivirüs gibi "temizle" etiketiyle işaretlemez. Bunun yerine:

1. Dosyanın **iç yapısını açar** (Office dosyaları aslında ZIP arşividir)
2. **Tehlikeli parçaları tamamen çıkarır** (VBA, script, formül, metadata)
3. **Güvenli parçalardan yeni bir dosya yazar**
4. Orijinal ile temiz dosyanın **hash'lerini karşılaştırır**

### 4.2 Format bazında detay

#### PDF
- Ham bayt taraması: `/JavaScript`, `/OpenAction`, `/EmbeddedFile` vb.
- PyPDF2 ile sayfalar kopyalanır; annotasyonlar silinir
- Yedek yöntem: regex ile tehlikeli PDF nesneleri ham bayttan kesilir
- Çıktı metadata'sı `IsoCDR Sanitized` olarak işaretlenir

#### DOCX / PPTX (Office Open XML)
- `zipfile` ile arşiv açılır
- Tehlikeli parçalar atlanır: `vbaProject.bin`, `embeddings/`, `activeX/`, `macros/`
- `[Content_Types].xml` içindeki tehlikeli MIME türleri kaldırılır
- XML dosyalarında dış bağlantılar, OLE nesneleri ve `<script>` etiketleri temizlenir
- Temiz parçalar yeni ZIP olarak paketlenir → geçerli Office dosyası

#### XLSX
- Worksheet XML'lerindeki `<f>` (formula) etiketleri taranır
- `=CMD`, `=EXEC`, `=HYPERLINK`, `=WEBSERVICE`, `=DDE` gibi formüller silinir
- Makro bileşenleri (`xl/vbaProject.bin`) kaldırılır

#### Görüntü (PNG, JPEG, GIF…)
- Pillow ile açılır
- EXIF ve özel metadata alanları tespit edilir
- Piksel verisi **sıfırdan yeni bir görüntüye** kopyalanır (re-encode)
- Gizli veri taşıyan metadata tamamen düşer; steganografi anomalisi de raporlanır

### 4.3 İşlem sonrası çıktı

Tamamlanan her işlem için:

| Alan | Açıklama |
|------|----------|
| `original_hash` | Orijinal dosyanın SHA-256 özeti |
| `sanitized_hash` | Temiz dosyanın SHA-256 özeti |
| `threat_report` | Tespit edilen tehditler, şiddet, risk skoru |
| `processing_time_seconds` | İşlem süresi |
| `sanitized_filename` | İndirilebilir temiz dosya adı |

Kullanıcı `GET /api/download/{process_id}` ile temiz dosyayı indirir.

---

## 5. Kullanılan Teknolojiler ve Nedenleri

### Backend

| Teknoloji | Versiyon | Neden seçildi? |
|-----------|----------|----------------|
| **Python 3.10+** | 3.10.11 | Zengin güvenlik/dosya işleme kütüphanesi ekosistemi; hızlı prototipleme |
| **FastAPI** | ≥0.115 | Async destek, otomatik OpenAPI/Swagger, yüksek performans, modern tip sistemi |
| **Uvicorn** | ≥0.30 | ASGI sunucusu; WebSocket ve async pipeline için uygun |
| **Pydantic** | ≥2.9 | API şema doğrulama, tip güvenliği, otomatik JSON serileştirme |
| **PyJWT** | ≥2.9 | Standart JWT kimlik doğrulama (stateless, ölçeklenebilir) |
| **lxml** | ≥5.3 | Office XML dosyalarının güvenli parse ve manipülasyonu |
| **PyPDF2** | ≥3.0 | PDF sayfa düzeyinde yeniden yazım |
| **python-docx** | ≥1.1 | Word belgesi oluşturma/test |
| **openpyxl** | ≥3.1 | Excel dosyası işleme |
| **Pillow** | ≥10.4 | Görüntü re-encode ve metadata temizliği |
| **python-magic** | ≥0.4 | MIME türü tespiti (platform bağımsız dosya kimliği) |

**Neden Python/FastAPI?**  
CDR motoru ağırlıklı olarak dosya parse, XML/ZIP manipülasyonu ve string analizi gerektirir. Python bu işler için endüstri standardıdır (SOC araçları, malware analiz scriptleri). FastAPI ise async background task'lar sayesinde dosya yükleme anında yanıt dönerken pipeline arka planda çalışabilir.

### Frontend

| Teknoloji | Versiyon | Neden seçildi? |
|-----------|----------|----------------|
| **React 19** | ^19.2 | Bileşen tabanlı UI, gerçek zamanlı durum yönetimi |
| **Vite 8** | ^8.0 | Hızlı dev server ve build; modern ESM tabanlı |
| **Framer Motion** | ^12.38 | Pipeline animasyonları, dashboard geçişleri, profesyonel UX |

**Neden React/Vite?**  
SOC operatörü arayüzü için canlı durum takibi (upload progress, threat report, terminal log) gerekiyordu. React'in state yönetimi bu akışı doğal karşılar. Vite, jüri demosunda hızlı başlatma sağlar.

### Altyapı ve Dağıtım

| Teknoloji | Neden seçildi? |
|-----------|----------------|
| **Docker Compose** | Backend + frontend'i tek komutla ayağa kaldırma; üretim benzeri ortam |
| **Docker volume'lar** | Karantina, çıktı ve log verilerinin kalıcılığı |
| **CORS middleware** | Frontend (5173) ↔ Backend (8000) güvenli iletişim |

### Güvenlik

| Teknoloji | Neden seçildi? |
|-----------|----------------|
| **JWT (HS256)** | API erişim kontrolü; oturumsuz (stateless) mimariye uygun |
| **SHA-256 hash** | Dosya bütünlüğü ve denetim izi (audit trail) |
| **WebSocket** | `/api/ws/{id}` — gerçek zamanlı işlem durumu push |

### Yapay Zeka (IsoAI)

| Teknoloji | Neden seçildi? |
|-----------|----------------|
| **Google Gemini API** | Tehdit raporu bağlamında doğal dil açıklaması |
| **Groq / OpenAI-uyumlu API** | Gemini anahtarı yoksa yedek LLM sağlayıcı |

IsoAI, operatörün "son dosyamdaki tehditler neler?" gibi sorularına bağlam-aware yanıt verir. API anahtarı olmasa bile kural tabanlı yanıt modu devreye girer.

---

## 6. Sistem Mimarisi (Özet)

```
┌─────────────────────────────────────────────────────────┐
│              FRONTEND — React + Vite (:5173)             │
│   Upload │ Dashboard │ History │ IsoAI Asistan           │
└────────────────────────┬────────────────────────────────┘
                         │ REST API + WebSocket
┌────────────────────────┴────────────────────────────────┐
│              BACKEND — FastAPI + Uvicorn (:8000)         │
│                                                          │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Auth/JWT │  │ API Routes   │  │ IsoAI Assistant  │  │
│  └──────────┘  └──────┬───────┘  └──────────────────┘  │
│                       │                                  │
│  ┌────────────────────┴──────────────────────────────┐  │
│  │           ProcessingPipeline (CDR Motoru)          │  │
│  │                                                    │  │
│  │  ThreatAnalyzer → Sanitizer → ThreatReport        │  │
│  │                                                    │  │
│  │  PDF │ DOCX │ XLSX │ PPTX │ Image Sanitizers      │  │
│  └────────────────────────────────────────────────────┘  │
│                       │                                  │
│  ┌────────────────────┴──────────────────────────────┐  │
│  │  quarantine/  │  output/  │  logs/  │  users.json  │  │
│  └────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

## 7. API Uç Noktaları

| Metot | Endpoint | Görev |
|-------|----------|-------|
| POST | `/api/upload` | Dosya yükle → karantina |
| GET | `/api/status/{id}` | İşlem durumu ve tehdit raporu |
| GET | `/api/download/{id}` | Temiz dosyayı indir |
| GET | `/api/history` | Tüm işlem geçmişi |
| GET | `/api/dashboard` | İstatistikler ve grafik verisi |
| WS | `/api/ws/{id}` | Canlı durum güncellemeleri |
| POST | `/auth/register` | Kullanıcı kaydı |
| POST | `/auth/login` | JWT token al |
| POST | `/api/ai/chat` | IsoAI sohbet (SSE stream) |
| GET | `/health` | Servis sağlık kontrolü |

---

## 8. Antivirüs vs IsoCDR Karşılaştırması

| Özellik | Geleneksel Antivirüs | IsoCDR (CDR) |
|---------|---------------------|--------------|
| Yaklaşım | Tespit et → engelle veya temizle | Parçala → silahsızlandır → yeniden inşa et |
| Sıfır-gün tehditleri | Zayıf (imza gerekir) | Güçlü (yürütülebilir içerik kaldırılır) |
| Dosya bütünlüğü | Orijinal korunabilir | Yapı değişir; güvenlik öncelikli |
| Makro/script | Bazen kaçırır | Yapısal olarak çıkarılır |
| Çıktı garantisi | "Temiz" etiketi | Deterministik, inert (etkisiz) belge |

---

## 9. Jüri İçin Tek Cümlelik Özetler

**Proje nedir?**  
IsoCDR, kurumsal dosya alışverişinde her dosyayı düşman kabul ederek CDR yöntemiyle temizleyen bir siber güvenlik platformudur.

**Nasıl çalışır?**  
Yükle → Karantina → Tehdit analizi → Format bazlı sanitizasyon → Temiz dosya + rapor.

**Neden önemli?**  
Antivirüsün yakalayamadığı gömülü makro, PDF JavaScript ve Excel formül saldırıları yapısal olarak nötralize edilir.

**Teknik güçlü yanlar?**  
Modüler sanitizer mimarisi, async pipeline, JWT güvenlik, Docker dağıtımı, canlı dashboard ve IsoAI asistan.

---

