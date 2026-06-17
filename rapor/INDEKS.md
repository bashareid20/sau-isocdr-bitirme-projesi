# IsoCDR Bitirme Raporu — Şekil, Tablo ve Grafik İndeksi

Bu klasör, **IsoCDR** (Zero-Trust Content Disarm & Reconstruction) projesi için bitirme raporunda kullanılacak tüm görsel varlıkları içerir. Örnek rapor yapısı (`ornek_Tasarım_Dersi_ProjesiRaporu_Final_1.pdf`) referans alınmıştır.

## Hazır Word Raporu

| Dosya | Açıklama |
|-------|----------|
| **`IsoCDR_Bitirme_Projesi_Raporu.docx`** | Bitirme raporu taslağı (2 öğrenci, şablon biçimi) |
| Öğrenciler | G221210585 BASHAR EID, G211210585 MOHAMED ALKERDI |

```bash
# Word raporunu yeniden oluştur
python rapor/build_bitirme_raporu.py

# PNG şekiller ve CSV tabloları üret
python rapor/generate_assets.py
```

---

## Şekiller Listesi (21 adet)

| No | Dosya | Tür | Açıklama (Rapor Alt Yazısı) |
|----|-------|-----|----------------------------|
| 1 | `sekiller/sekil_01_sistem_mimarisi.png` | Mimari | IsoCDR Sistem Mimarisi |
| 2 | `sekiller/sekil_02_dagitim_topolojisi.png` | Topoloji | Docker Dağıtım Topolojisi |
| 3 | `mermaid/sekil_03_dosya_is_akisi.mmd` | UML Sequence | Dosya Sanitizasyon Uçtan Uca İş Akışı |
| 4 | `mermaid/sekil_04_use_case.mmd` | UML Use Case | IsoCDR Genel Use Case Diyagramı |
| 5 | `mermaid/sekil_05_sinif_diyagrami.mmd` | UML Class | Backend Sınıf Diyagramı |
| 6 | `mermaid/sekil_06_login_sequence.mmd` | UML Sequence | Kullanıcı Giriş ve Token Alma |
| 7 | `mermaid/sekil_07_upload_sequence.mmd` | UML Sequence | Dosya Yükleme İşlemi |
| 8 | `mermaid/sekil_08_activity.mmd` | UML Activity | Dosya Sanitizasyon İş Akışı |
| 9 | `mermaid/sekil_09_er_diyagram.mmd` | ER | Kavramsal Veri Modeli |
| 10 | *(manuel)* | Ekran Görüntüsü | IDE proje klasör yapısı — `isocdr/` ağacının screenshot'ı |
| 11 | `sekiller/sekil_11_gozlemlenebilirlik.png` | Akış | Log/Metrik/İzleme Akışı |
| 12 | `mermaid/sekil_12_veri_yapilari.mmd` | UML Class | Pydantic Veri Yapıları |
| 13 | `sekiller/sekil_13_api_haritasi.png` | API Haritası | REST API Uç Nokta Haritası |
| 14 | *(manuel)* | Ekran Görüntüsü | Postman/Swagger API istek örneği |
| 15 | `sekiller/sekil_15_jwt_akisi.png` | Akış | JWT Kimlik Doğrulama Akışı |
| 16 | `sekiller/sekil_16_veri_akisi.png` | Akış | Veri Akışı ve Güvenlik Sınırları |
| 17 | *(manuel)* | Ekran Görüntüsü | Dashboard ana ekran |
| 18 | *(manuel)* | Ekran Görüntüsü | Upload + tehdit raporu ekranı |
| 19 | `sekiller/sekil_19_durum_makinesi.png` | Durum Makinesi | Dosya İşleme Durum Makinesi |
| 20 | *(manuel)* | Ekran Görüntüsü | Backend log çıktısı (sanitization) |
| 21 | `sekiller/sekil_21_gantt.png` | Gantt | Proje Zaman Çizelgesi |

### Ek Grafikler (metin içi kullanım için)

| Dosya | Kullanım |
|-------|----------|
| `sekiller/grafik_tehdit_turu_dagilimi.png` | Tehdit türü çubuk grafiği |
| `sekiller/grafik_dosya_turu_pasta.png` | Dosya türü pasta grafiği |
| `sekiller/grafik_performans_karsilastirma.png` | Tablo 8 görselleştirmesi |
| `sekiller/grafik_risk_matrisi.png` | Risk ısı haritası |
| `sekiller/grafik_pipeline_asama_sureleri.png` | CDR aşama süreleri |

---

## Tablolar Listesi (9 adet)

| No | CSV | HTML | İçerik |
|----|-----|------|--------|
| 1 | `tablolar/tablo_01_processing_results.csv` | tablolar.html | ProcessingResult şeması |
| 2 | `tablolar/tablo_02_threat_detail.csv` | | ThreatDetail şeması |
| 3 | `tablolar/tablo_03_file_upload.csv` | | FileUploadResponse şeması |
| 4 | `tablolar/tablo_04_users.csv` | | Users şeması |
| 5 | `tablolar/tablo_05_sanitizer_destek.csv` | | Sanitizer modülleri |
| 6 | `tablolar/tablo_06_birim_test.csv` | | Birim test senaryoları |
| 7 | `tablolar/tablo_07_entegrasyon_test.csv` | | Entegrasyon testleri |
| 8 | `tablolar/tablo_08_performans.csv` | | Performans sonuçları |
| 9 | `tablolar/tablo_09_risk_analizi.csv` | | Risk analizi |

**Word'e aktarma:** `tablolar/tablolar.html` dosyasını tarayıcıda açın, tabloyu seçip kopyalayın.

---

## Manuel Alınması Gereken Ekran Görüntüleri (5 adet)

1. **Şekil 10** — VS Code / IDE'de `isocdr/` proje ağacı
2. **Şekil 14** — `http://localhost:8000/docs` Swagger veya Postman ile `/api/upload`
3. **Şekil 17** — Frontend dashboard (`npm run dev` → localhost:5173)
4. **Şekil 18** — Upload ekranı + tehdit raporu paneli
5. **Şekil 20** — Terminalde uvicorn log çıktısı (sanitization tamamlandı)

```bash
# Uygulamayı çalıştırmak için:
docker-compose up --build
# veya ayrı ayrı backend + frontend
```

---

## Mermaid → PNG Dönüşümü

1. [mermaid.live](https://mermaid.live) sitesini açın
2. `rapor/mermaid/*.mmd` dosya içeriğini yapıştırın
3. **Actions → PNG/SVG** ile indirin
4. `rapor/sekiller/` klasörüne `sekil_03_....png` adıyla kaydedin

---

## Rapor Bölüm Önerisi (IsoCDR)

| Bölüm | İçerik |
|-------|--------|
| 1. Giriş | CDR kavramı, problem tanımı, Zero-Trust |
| 2. Literatür | Antivirüs vs CDR, OWASP dosya güvenliği |
| 3. Gereksinimler | Fonksiyonel / fonksiyonel olmayan |
| 4. Mimari | Şekil 1, 2, 5, 9 |
| 5. CDR Engine | Pipeline, sanitizers, threat analyzer |
| 6. API & Auth | Şekil 13, 15, Tablo 1–5 |
| 7. Frontend | Şekil 17, 18 |
| 8. Güvenlik | Şekil 16, Tablo 9 |
| 9. Test | Tablo 6, 7, 8 + grafikler |
| 10. Sonuç | Gelecek çalışmalar (DB persist, ClamAV entegrasyonu) |
