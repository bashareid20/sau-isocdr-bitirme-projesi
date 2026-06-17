# IsoCDR — Jüri Demo Senaryosu

**Proje:** Zero-Trust Content Disarm & Reconstruction (CDR) Motoru  
**Süre:** 12–15 dakika (soru-cevap hariç)  
**Hazırlayan:** Bashar Eid & Mohamed Alkerdi

---

## Sunum Öncesi Kontrol Listesi (T-30 dk)

| # | Kontrol | Nasıl doğrulanır |
|---|---------|------------------|
| 1 | Python 3.10+ kurulu | `python --version` |
| 2 | Node.js 18+ kurulu | `node --version` |
| 3 | Bağımlılıklar yüklü | `pip install -r backend/requirements.txt` + `cd frontend && npm install` |
| 4 | Demo dosyaları hazır | `python demo/olustur_ornek_dosyalar.py` |
| 5 | Proje çalışıyor | `baslat.bat` veya elle backend + frontend |
| 6 | Tarayıcı | Chrome/Edge — `http://localhost:5173` |
| 7 | Yedek plan | İnternet yoksa IsoAI kapalı kalır; CDR motoru yine çalışır |

**Tek tıkla başlatma:** Proje kökünde `baslat.bat` çalıştırın.

---

## Mimari Özeti (30 sn — sözlü)

> "Klasik antivirüs 'bu dosya zararlı mı?' diye sorar. IsoCDR ise **'bu dosyayı nasıl tamamen güvenli hale getiririm?'** diye sorar. Her dosya **sıfır güven (Zero-Trust)** ilkesiyle karantinaya alınır, parçalanır, tehlikeli bileşenler çıkarılır ve temiz bir çıktı yeniden inşa edilir."

```
Kullanıcı → Upload → Karantina → Tehdit Analizi → Sanitizasyon → İndirilebilir Temiz Dosya
```

---

## Demo Akışı (Adım Adım)

### Bölüm 1 — Giriş ve Arayüz (2 dk)

1. Tarayıcıda **http://localhost:5173** açın.
2. Koyu temalı dashboard'u gösterin.
3. Üst menüden sayfaları kısaca tanıtın:
   - **Upload** — dosya yükleme ve canlı pipeline
   - **Dashboard** — istatistikler ve tehdit dağılımı
   - **History** — işlem geçmişi ve indirme
4. Sağ alttaki **IsoAI** asistanını gösterin (opsiyonel; API anahtarı yoksa kural tabanlı yanıt verir).

**Söylenecek cümle:**
> "Arayüz, SOC operatörü perspektifiyle tasarlandı: yükleme, canlı durum takibi, tehdit raporu ve temiz dosya indirme tek ekranda."

---

### Bölüm 2 — Ana Demo: Tehlikeli DOCX (4 dk) ⭐

**Dosya:** `demo/ornekler/01_tehlikeli_fatura.docx`

1. **Upload** sekmesine geçin.
2. Dosyayı sürükle-bırak ile yükleyin.
3. Canlı pipeline aşamalarını gösterin:
   - Initializing secure container
   - Isolating file
   - Deconstructing document
   - Removing malicious payloads
   - Rebuilding trusted output
   - Threat neutralized
4. Terminal log panelini vurgulayın (karantina, sandbox, sanitizasyon satırları).
5. **Tehdit Raporu** kartını açın (beklenen: **~2 tehdit**, risk skoru **~60**):
   - `word/vbaProject.bin` — makro projesi kaldırıldı
   - `word/embeddings/` — gömülü nesne kaldırıldı
6. **Download Sanitized File** ile temiz dosyayı indirin.

**Söylenecek cümle:**
> "Dosya hiç 'güvenilir' kabul edilmedi. Makro kalıpları ve komut satırı referansları analiz edildi; çıktı dosyası yalnızca güvenli içerikten yeniden oluşturuldu."

---

### Bölüm 3 — Excel Formül Tehdidi (2 dk)

**Dosya:** `demo/ornekler/02_excel_macro_formul.xlsx`

1. Aynı Upload ekranına dosyayı yükleyin.
2. `=CMD`, `=HYPERLINK` formülleri ve `xl/vbaProject.bin` makro bileşeninin tespit/temizlendiğini gösterin (beklenen: **~2 tehdit**, risk **~60**).
3. Dashboard'a geçip dosya türü dağılımının güncellendiğini gösterin.

**Söylenecek cümle:**
> "Excel'de makro dışı saldırı vektörleri — özellikle DDE ve dış formüller — ayrı bir sanitizasyon modülüyle ele alınıyor."

---

### Bölüm 4 — PDF JavaScript Temizliği (2 dk)

**Dosya:** `demo/ornekler/03_javascript_pdf.pdf`

1. PDF'i yükleyin.
2. `/JavaScript`, `/OpenAction` gibi aktif içerik imzalarının raporlandığını gösterin (beklenen: **~3 tehdit**, risk **~75**).
3. Temiz PDF'in indirilebildiğini gösterin.

**Söylenecek cümle:**
> "PDF'lerdeki otomatik çalışan scriptler ve gömülü eylemler kaldırılıyor; görsel içerik korunurken yürütülebilir yüzey sıfırlanıyor."

---

### Bölüm 5 — Dashboard ve Geçmiş (2 dk)

1. **Dashboard** sekmesine geçin.
2. Gösterilecek metrikler:
   - Toplam işlenen dosya
   - Tespit edilen tehdit sayısı
   - Dosya türü dağılımı grafiği
   - Son işlemler listesi
3. **History** sekmesinde önceki yüklemeleri ve indirme butonlarını gösterin.

---

### Bölüm 6 — API ve Teknik Derinlik (2 dk) — İsteğe bağlı

1. Yeni sekmede **http://localhost:8000/docs** açın (Swagger UI).
2. `POST /api/upload` endpoint'ini gösterin.
3. `GET /api/status/{id}` ve `GET /api/download/{id}` akışını anlatın.
4. `GET /health` ile servis sağlığını gösterin.

**Söylenecek cümle:**
> "Sistem REST API ile entegre edilebilir; SIEM, e-posta gateway veya dosya paylaşım sistemlerine takılabilir."

---

### Bölüm 7 — IsoAI Asistan (1 dk) — Opsiyonel

1. Sağ alttaki **IsoAI** panelini açın.
2. Şu soruyu yazın: *"Son yüklediğim dosyada hangi tehditler vardı?"*
3. Bağlamın (dosya adı, tehdit sayısı) asistana aktarıldığını gösterin.

> **Not:** `GEMINI_API_KEY` veya `AI_API_KEY` tanımlı değilse asistan kural tabanlı kısa yanıt verir; bu demo akışını bozmaz.

---

## Jüriye Yönelik Beklenen Sorular ve Kısa Yanıtlar

| Soru | Yanıt özeti |
|------|-------------|
| Antivirüsten farkı nedir? | AV imza/t davranış arar; CDR dosyayı yeniden inşa ederek aktif içeriği kaldırır. |
| Hangi formatlar destekleniyor? | PDF, DOCX, XLSX, PPTX, PNG/JPG/GIF/BMP/TIFF |
| Gerçek sandbox var mı? | Docker tabanlı izole konteyner desteği mevcut; demo modunda pipeline doğrudan çalışır. |
| Veri nerede saklanıyor? | Karantina ve çıktı klasörleri; işlem sonrası temizlik politikası uygulanır. |
| Ölçeklenebilir mi? | FastAPI async mimari, Docker Compose ile yatay ölçekleme planlanmıştır. |

---

## Sorun Giderme (Canlı Sunumda)

| Problem | Çözüm |
|---------|--------|
| Port 8000 meşgul | `netstat -ano \| findstr :8000` → ilgili PID'i kapatın |
| Port 5173 meşgul | Frontend'i `npm run dev -- --port 5174` ile başlatın |
| Upload takılıyor | Backend penceresinde hata var mı bakın; `backend/logs/isocdr.log` |
| MIME hatası | Dosya uzantısı desteklenen listede mi kontrol edin |
| Demo dosyası yok | `python demo/olustur_ornek_dosyalar.py` |

---

## Kapanış Cümlesi (30 sn)

> "IsoCDR, kurumsal dosya alışverişinde **proaktif güvenlik** sağlayan bir CDR platformudur. Zero-Trust yaklaşımıyla her dosyayı potansiyel tehdit kabul ediyor, çok aşamalı pipeline ile temizliyor ve operatöre şeffaf bir tehdit raporu sunuyoruz. Teşekkür ederiz — sorularınızı yanıtlamaya hazırız."

---

## Hızlı Referans

| Bileşen | URL / Komut |
|---------|-------------|
| Arayüz | http://localhost:5173 |
| API Docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health |
| Başlatma | `baslat.bat` |
| Demo dosyaları | `demo/ornekler/` |
| Log | `backend/logs/isocdr.log` |
