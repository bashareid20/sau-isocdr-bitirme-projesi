# -*- coding: utf-8 -*-
"""
IsoCDR Bitirme Projesi Raporu — Word (.docx) oluşturucu
Şablon: ornek_Tasarım_Dersi_ProjesiRaporu_Final_1.pdf yapısı
Çalıştırma: python rapor/build_bitirme_raporu.py
"""

from __future__ import annotations

import csv
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
SEKIL = ROOT / "sekiller"
TABLO = ROOT / "tablolar"
OUTPUT = ROOT / "IsoCDR_Bitirme_Projesi_Raporu.docx"

STUDENTS = [
    ("G221210585", "BASHAR EID"),
    ("G211210585", "MOHAMED ALKERDI"),
]
ADVISOR = "Prof. Dr. Ahmet ZENGİN"
DEPT = "BİLGİSAYAR MÜHENDİSLİĞİ"
TERM = "2025-2026 Güz Dönemi"
PROJECT_TITLE = "ZERO-TRUST İÇERİK AYRIŞTIRMA VE YENİDEN YAPILANDIRMA (CDR) PLATFORMU"
PROJECT_SUB = "(IsoCDR)"


def set_doc_defaults(doc: Document):
    sec = doc.sections[0]
    sec.page_height = Cm(29.7)
    sec.page_width = Cm(21.0)
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.5)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.first_line_indent = Cm(1.0)


def para(doc, text: str, bold=False, size=12, align=None, indent=True, space_after=0):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    if align:
        pf.alignment = align
    else:
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf.first_line_indent = Cm(1.0) if indent and align != WD_ALIGN_PARAGRAPH.CENTER else Cm(0)
    pf.space_after = Pt(space_after)
    return p


def _style_heading(doc: Document, level: int):
    """Word içindekiler alanı için Başlık 1/2/3 stillerini Times New Roman yap."""
    name = f"Heading {level}"
    style = doc.styles[name]
    style.font.name = "Times New Roman"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    style.font.color.rgb = RGBColor(0, 0, 0)
    if level == 1:
        style.font.size = Pt(14)
        style.font.bold = True
    else:
        style.font.size = Pt(12)
        style.font.bold = True
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.first_line_indent = Cm(0)
    if level == 1:
        pf.space_before = Pt(12)
        pf.space_after = Pt(6)


def heading1(doc, text: str):
    p = doc.add_paragraph(text, style="Heading 1")
    return p


def heading2(doc, text: str):
    p = doc.add_paragraph(text, style="Heading 2")
    return p


def heading3(doc, text: str):
    p = doc.add_paragraph(text, style="Heading 3")
    return p


def insert_table_of_contents(doc):
    """Word otomatik içindekiler alanı (Başlık 1–3). Açılışta F9 ile güncellenir."""
    p = doc.add_paragraph()
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-3" \\h \\z \\u '
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE


def page_break(doc):
    doc.add_page_break()


def caption_figure(doc, label: str, description: str = ""):
    """Şekil alt yazısı + isteğe bağlı 1-2 cümle açıklama."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(label)
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(10)
    run.italic = True
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(4)
    if description:
        dp = doc.add_paragraph()
        dp.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        drun = dp.add_run(description)
        drun.font.name = "Times New Roman"
        drun._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        drun.font.size = Pt(10)
        drun.italic = True
        dp.paragraph_format.first_line_indent = Cm(0)
        dp.paragraph_format.space_after = Pt(12)


def caption_table(doc, num: int, text: str):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"Tablo {num}: {text}")
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(10)
    run.bold = True
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(6)


def add_figure(doc, label: str, filename: str, description: str = "", width=Inches(5.8)):
    """Şekil ekle: resim + başlık + 1-2 cümle açıklama."""
    path = SEKIL / filename
    if path.exists():
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        run = p.add_run()
        run.add_picture(str(path), width=width)
    else:
        para(doc, f"[{label} — {filename} dosyası eklenmelidir]",
             align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    caption_figure(doc, label, description)


def add_csv_table(doc, num: int, caption: str, csv_name: str):
    path = TABLO / csv_name
    caption_table(doc, num, caption)
    if not path.exists():
        para(doc, f"[Tablo {num} verisi bulunamadı: {csv_name}]", indent=False)
        return
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))
    if not rows:
        return
    table = doc.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    for i, row in enumerate(rows):
        for j, cell in enumerate(row):
            c = table.rows[i].cells[j]
            c.text = cell
            for p in c.paragraphs:
                for r in p.runs:
                    r.font.name = "Times New Roman"
                    r.font.size = Pt(10)
                if i == 0:
                    for r in p.runs:
                        r.bold = True
    doc.add_paragraph()


def bullet(doc, text: str):
    p = doc.add_paragraph(style="List Bullet")
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(12)
    p.paragraph_format.first_line_indent = Cm(0)


def build_cover(doc):
    for _ in range(2):
        para(doc, "", indent=False)
    para(doc, "T.C.", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    para(doc, "SAKARYA ÜNİVERSİTESİ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    para(doc, "BİLGİSAYAR VE BİLİŞİM BİLİMLERİ FAKÜLTESİ", bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    for _ in range(3):
        para(doc, "", indent=False)
    para(doc, "BİTİRME PROJESİ", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, size=14)
    for _ in range(2):
        para(doc, "", indent=False)
    para(doc, PROJECT_TITLE, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, size=13)
    para(doc, PROJECT_SUB, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, size=12)
    for _ in range(4):
        para(doc, "", indent=False)
    for no, name in STUDENTS:
        para(doc, f"{no} - {name}", align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    for _ in range(3):
        para(doc, "", indent=False)
    para(doc, f"Bölüm : {DEPT}", align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    para(doc, f"Danışman : {ADVISOR}", align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)
    for _ in range(6):
        para(doc, "", indent=False)
    para(doc, TERM, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)


def build_onsoz(doc):
    heading1(doc, "ÖNSÖZ")
    text = (
        "Günümüzde kurumlar ve bireyler, e-posta ekleri, bulut depolama ve web formları "
        "aracılığıyla sürekli olarak dış kaynaklı dosyalarla etkileşime girmektedir. Geleneksel "
        "antivirüs ve imza tabanlı çözümler, sıfırıncı gün (zero-day) tehditlerine ve polimorfik "
        "zararlı yazılımlara karşı yetersiz kalmaktadır. Bu durum, dosyaların içeriğinin proaktif "
        "olarak güvenli hale getirilmesini sağlayan İçerik Ayırma ve Yeniden Yapılandırma "
        "(Content Disarm and Reconstruction — CDR) yaklaşımını öne çıkarmaktadır.\n\n"
        "Bu bitirme projesi, sıfır güven (Zero-Trust) ilkesine dayanan, çok formatlı dosya "
        "sanitizasyonu gerçekleştiren IsoCDR platformunun analiz, tasarım, geliştirme ve "
        "doğrulama süreçlerini kapsamaktadır. Proje; FastAPI tabanlı arka uç, React tabanlı "
        "ön yüz, Docker ile konteynerleştirilmiş dağıtım ve yapay zeka destekli tehdit "
        "açıklama modülünü bir arada sunan kapsamlı bir mühendislik çalışmasıdır.\n\n"
        "Projenin geliştirilme sürecinde teknik bilgi ve birikimiyle yol gösteren, akademik "
        f"vizyonuyla katkı sağlayan değerli danışmanımız {ADVISOR}'e teşekkürlerimizi sunarız. "
        "Ayrıca test süreçlerinde geri bildirim sağlayan çalışma arkadaşlarımıza ve desteklerini "
        "esirgemeyen ailelerimize minnettarız."
    )
    para(doc, text)
    for _ in range(3):
        para(doc, "", indent=False)
    para(doc, f"{STUDENTS[0][1]} & {STUDENTS[1][1]}", indent=False)
    para(doc, "Sakarya, 2025", indent=False)


def build_symbols(doc):
    heading1(doc, "SİMGELER VE KISALTMALAR LİSTESİ")
    items = [
        ("API", "Application Programming Interface (Uygulama Programlama Arayüzü)"),
        ("CDR", "Content Disarm and Reconstruction (İçerik Ayırma ve Yeniden Yapılandırma)"),
        ("CORS", "Cross-Origin Resource Sharing (Çapraz Kaynak Paylaşımı)"),
        ("DOCX", "Office Open XML Word Document"),
        ("DTO", "Data Transfer Object (Veri Taşıma Nesnesi)"),
        ("ER", "Entity-Relationship (Varlık-İlişki)"),
        ("EXIF", "Exchangeable Image File Format"),
        ("JWT", "JSON Web Token (JSON Web Jetonu)"),
        ("MIME", "Multipurpose Internet Mail Extensions"),
        ("OLE", "Object Linking and Embedding"),
        ("PDF", "Portable Document Format"),
        ("REST", "Representational State Transfer (Temsili Durum Transferi)"),
        ("SHA-256", "Secure Hash Algorithm 256-bit"),
        ("UI/UX", "User Interface / User Experience"),
        ("UML", "Unified Modeling Language (Birleşik Modelleme Dili)"),
        ("VBA", "Visual Basic for Applications"),
        ("WS", "WebSocket"),
        ("Zero-Trust", "Hiçbir dosya veya oturumun varsayılan olarak güvenilmediği güvenlik modeli"),
    ]
    for k, v in items:
        p = doc.add_paragraph()
        r1 = p.add_run(f"{k}\t")
        r1.bold = True
        r1.font.name = "Times New Roman"
        r1.font.size = Pt(12)
        r2 = p.add_run(v)
        r2.font.name = "Times New Roman"
        r2.font.size = Pt(12)
        p.paragraph_format.first_line_indent = Cm(0)


def build_figure_list(doc):
    """
    Şekiller listesi — Bölüme göre X.Y numaralandırma.
    Bölüm 2: Sistem Tasarımı  → Şekil 2.1 – 2.8
    Bölüm 3: Geliştirme       → Şekil 3.1 – 3.11
    Bölüm 4: Test ve Kalite   → Şekil 4.1 – 4.2
    Not: Sayfa numaraları Word'de F9 ile (Şekil TOC) güncellenebilir.
    """
    heading1(doc, "ŞEKİLLER LİSTESİ")
    figures = [
        ("2.1", "IsoCDR Sistem Mimarisi"),
        ("2.2", "Dağıtım / Altyapı Topolojisi (Docker)"),
        ("2.3", "Dosya Sanitizasyon Uçtan Uca İş Akışı (Sequence)"),
        ("2.4", "IsoCDR Genel Use Case Diyagramı"),
        ("2.5", "Backend Sınıf Diyagramı ve İlişkiler"),
        ("2.6", "Kullanıcı Giriş ve Token Alma Sıralama Diyagramı"),
        ("2.7", "Dosya Yükleme İşlemi Sıralama Diyagramı"),
        ("2.8", "Dosya Sanitizasyon İş Akışı (Activity Diagram)"),
        ("3.1", "Dosya İşleme Durum Makinesi"),
        ("3.2", "Gözlemlenebilirlik (Log/Metric/Trace) Akışı"),
        ("3.3", "Kavramsal Veri Modeli (ER Diyagramı)"),
        ("3.4", "Veri Yapıları (Pydantic Şemaları)"),
        ("3.5", "REST API Uç Nokta Haritası"),
        ("3.6", "Swagger / Postman Üzerinden API İstek Örneği"),
        ("3.7", "JWT Kimlik Doğrulama Akışı"),
        ("3.8", "Veri Akışı ve Gizlilik Sınırları"),
        ("3.9", "IsoCDR Proje Klasör Yapısı"),
        ("3.10", "IsoCDR Dashboard Ana Ekran"),
        ("3.11", "Dosya Yükleme ve Tehdit Raporu Arayüzü"),
        ("4.1", "Sanitizasyon İşlem Log Çıktısı"),
        ("4.2", "Proje Zaman Çizelgesi (Gantt)"),
    ]
    for n, t in figures:
        para(doc, f"Şekil {n}: {t} ................................................", indent=False)


def build_table_list(doc):
    heading1(doc, "TABLOLAR LİSTESİ")
    tables = [
        (1, "ProcessingResult — İşlem Sonuçları"),
        (2, "ThreatDetail — Tehdit Detayları"),
        (3, "FileUploadResponse — Yükleme Yanıtı"),
        (4, "Users — Kullanıcılar"),
        (5, "Sanitizer Modülleri ve Desteklenen Formatlar"),
        (6, "Birim Test Senaryoları ve Sonuçları"),
        (7, "Entegrasyon Testleri"),
        (8, "Performans Testi Sonuçları (100 Eşzamanlı Kullanıcı)"),
        (9, "Risk Analiz Tablosu"),
    ]
    for n, t in tables:
        para(doc, f"Tablo {n}: {t} ................................................", indent=False)


def build_abstract(doc):
    heading1(doc, "ÖZET")
    para(doc, "Anahtar Kelimeler: CDR, Zero-Trust, FastAPI, React, Docker, JWT, Dosya Güvenliği, IsoCDR.",
         indent=False)
    para(doc,
         "Bu bitirme projesi, kurumlara ve son kullanıcılara güvenli dosya alışverişi sağlamak amacıyla "
         "geliştirilen IsoCDR (Zero-Trust Content Disarm & Reconstruction) platformunu konu almaktadır. "
         "Geleneksel antivirüs çözümlerinin imza tabanlı sınırlamalarına karşılık; her yüklenen dosyanın "
         "zararlı kabul edildiği, üç aşamalı CDR boru hattı (pipeline) ile yapılandırılmış içeriğin "
         "temizlenip yeniden inşa edildiği proaktif bir güvenlik mimarisi önerilmektedir.\n\n"
         "Sistemin arka ucu Python FastAPI framework'ü ile geliştirilmiştir. PDF, DOCX, XLSX, PPTX ve "
         "görüntü formatları için özelleştirilmiş sanitizer modülleri; ThreatAnalyzer bileşeni ile "
         "entegre çalışmaktadır. Ön yüz React ve Vite ile oluşturulmuş olup karanlık temalı siber "
         "güvenlik panosu sunmaktadır. Kimlik doğrulama JWT standardı ile sağlanmış; dağıtım Docker "
         "Compose ile konteyner ortamına taşınmıştır.\n\n"
         "Sonuç olarak, uçtan uca çalışan, ölçeklenebilir ve modern yazılım prensiplerine uygun bir "
         "CDR mühendislik ürünü ortaya konulmuştur.")


# ─────────────────────────────────────────────────────────────────────────────
# 5 ANA BÖLÜM
# ─────────────────────────────────────────────────────────────────────────────

def build_chapter1(doc):
    """Bölüm 1: GİRİŞ VE GEREKSİNİM ANALİZİ (eski Bölüm 1 + 2)"""
    heading1(doc, "1 GİRİŞ VE GEREKSİNİM ANALİZİ")

    # ── 1.1 Dosya Tabanlı Tehditler
    heading2(doc, "1.1 Dosya Tabanlı Tehditler ve Güvenlik Açıkları")
    para(doc,
         "Kurumsal ağlara ve kişisel cihazlara ulaşan dosyalar; makro içeren Office belgeleri, "
         "JavaScript gömülü PDF'ler, zararlı Excel formülleri ve metadata taşıyan görüntüler "
         "aracılığıyla saldırı vektörü oluşturabilir. Bu tehditler, kullanıcı etkileşimi "
         "gerektirmeden otomatik çalışan bileşenler içerebilir.")

    # ── 1.2 CDR ve Zero-Trust
    heading2(doc, "1.2 CDR ve Zero-Trust Yaklaşımı")
    para(doc,
         "CDR (Content Disarm and Reconstruction), dosyanın şüpheli öğelerini kaldırarak yalnızca "
         "güvenli yapı taşlarından yeni bir dosya üretir. Zero-Trust modeli ise hiçbir dosyanın "
         "veya oturumun varsayılan olarak güvenilir sayılmamasını esas alır.")

    # ── 1.3 Projenin Amacı
    heading2(doc, "1.3 Projenin Amacı ve Kapsamı")
    para(doc,
         "Bu projenin amacı; çok formatlı dosya sanitizasyonu, tehdit analizi, REST API, web arayüzü "
         "ve Docker tabanlı dağıtımı kapsayan IsoCDR platformunu tasarlamak, geliştirmek ve "
         "doğrulamaktır. Kapsam dışında kalan unsurlar: ticari antivirüs motoru lisanslaması ve "
         "kurumsal SSO entegrasyonlarıdır.")

    # ── 1.4 Kullanıcı Profilleri (eski Bölüm 2.1)
    heading2(doc, "1.4 Kullanıcı Profilleri ve Aktörler")
    bullet(doc, "Son Kullanıcı: Dosya yükler, tehdit raporunu inceler, temiz dosyayı indirir.")
    bullet(doc, "Sistem Yöneticisi: Dashboard istatistiklerini izler, karantina/çıktı temizliği yapar.")

    # ── 1.5 Fonksiyonel Gereksinimler (eski Bölüm 2.2)
    heading2(doc, "1.5 Fonksiyonel Gereksinimler")
    heading3(doc, "1.5.1 Kimlik Doğrulama Modülü")
    bullet(doc, "Kullanıcı kaydı ve JWT tabanlı oturum açma.")
    heading3(doc, "1.5.2 CDR İşleme Modülü")
    bullet(doc, "Desteklenen formatlarda dosya yükleme, karantina, sanitizasyon ve indirme.")
    bullet(doc, "Tehdit raporu ve risk skoru üretimi.")
    bullet(doc, "WebSocket ile canlı işlem durumu bildirimi.")
    heading3(doc, "1.5.3 IsoAI Modülü")
    bullet(doc, "Tespit edilen tehditlerin yapay zeka ile açıklanması (Gemini/Groq).")

    # ── 1.6 Fonksiyonel Olmayan Gereksinimler (eski Bölüm 2.3)
    heading2(doc, "1.6 Fonksiyonel Olmayan Gereksinimler")
    bullet(doc, "Performans: API yanıt süresi p95 ≤ 500 ms (upload hariç).")
    bullet(doc, "Güvenlik: HTTPS, JWT, MIME doğrulama, dosya boyutu sınırı (50 MB).")
    bullet(doc, "Ölçeklenebilirlik: Docker ile yatay ölçekleme uyumu.")
    bullet(doc, "Kullanılabilirlik: Sürükle-bırak yükleme, gerçek zamanlı ilerleme çubuğu.")


def build_chapter2(doc):
    """Bölüm 2: SİSTEM TASARIMI (eski Bölüm 3 + 4) — Şekil 2.1–2.8"""
    heading1(doc, "2 SİSTEM TASARIMI")

    # ── 2.1 Genel Sistem Mimarisi
    heading2(doc, "2.1 Genel Sistem Mimarisi")
    para(doc,
         "IsoCDR üç katmanlı mimariye sahiptir: React ön yüz, FastAPI arka uç ve CDR Engine. "
         "Şekil 2.1'de genel bileşen ilişkileri gösterilmektedir.")
    add_figure(doc,
               "Şekil 2.1: IsoCDR Sistem Mimarisi",
               "sekil_01_sistem_mimarisi.png",
               "Bu şekil IsoCDR platformunun React ön yüz, FastAPI arka uç ve CDR Engine olmak üzere "
               "üç katmanlı bileşen ilişkilerini ve veri akışını göstermektedir.")

    # ── 2.2 Dağıtım Topolojisi
    heading2(doc, "2.2 Dağıtım ve Altyapı Topolojisi")
    para(doc,
         "Üretim ortamında docker-compose ile frontend, backend ve kalıcı volume'lar aynı "
         "bridge ağı üzerinde çalıştırılır (Şekil 2.2).")
    add_figure(doc,
               "Şekil 2.2: Dağıtım / Altyapı Topolojisi (Docker)",
               "sekil_02_dagitim_topolojisi.png",
               "Docker Compose ortamında frontend, backend ve kalıcı volume'ların aynı bridge ağı "
               "üzerinde nasıl konuşlandırıldığı ve birbirleriyle nasıl haberleştiği gösterilmektedir.")

    # ── 2.3 Uçtan Uca Pipeline
    heading2(doc, "2.3 Uçtan Uca İletişim Hattı (Pipeline)")
    para(doc,
         "Dosya yükleme süreci; doğrulama, karantina, arka planda CDR pipeline çalıştırma ve "
         "WebSocket üzerinden durum bildirimi aşamalarından oluşur (Şekil 2.3).")
    add_figure(doc,
               "Şekil 2.3: Dosya Sanitizasyon Uçtan Uca İş Akışı (Sequence)",
               "sekil_03_dosya_is_akisi.png",
               "Dosyanın yüklenmesinden sanitize edilmiş çıktının indirilmesine kadar uçtan uca CDR "
               "boru hattı aşamaları sıralı mesajlaşma diyagramı olarak aktarılmaktadır.",
               Inches(6.0))

    # ── 2.4 Use Case
    heading2(doc, "2.4 Kullanım Durumu (Use Case) Diyagramı")
    add_figure(doc,
               "Şekil 2.4: IsoCDR Genel Use Case Diyagramı",
               "sekil_04_use_case.png",
               "Sistem aktörleri (Son Kullanıcı ve Yönetici) ile desteklenen kullanım senaryoları "
               "arasındaki ilişkiler UML use case notasyonuyla özetlenmektedir.")

    # ── 2.5 Sınıf Diyagramı
    heading2(doc, "2.5 Sınıf (Class) Diyagramı")
    add_figure(doc,
               "Şekil 2.5: Backend Sınıf Diyagramı ve İlişkiler",
               "sekil_05_sinif_diyagrami.png",
               "Backend bileşenlerinin (Router, Service, Engine, Sanitizer, Model) sınıf yapısı ve "
               "aralarındaki bağımlılık ile kalıtım ilişkileri gösterilmektedir.",
               Inches(6.2))

    # ── 2.6 Sıralama Diyagramları
    heading2(doc, "2.6 Sıralama (Sequence) Diyagramları")
    heading3(doc, "2.6.1 Kullanıcı Giriş (Login) Süreci")
    add_figure(doc,
               "Şekil 2.6: Kullanıcı Giriş ve Token Alma Sıralama Diyagramı",
               "sekil_06_login_sequence.png",
               "Kullanıcının kimlik bilgilerini gönderdiği andan JWT token alarak oturumu başlattığı "
               "ana kadar gerçekleşen mesajlaşma sırası aktarılmaktadır.")
    heading3(doc, "2.6.2 Dosya Yükleme Süreci")
    add_figure(doc,
               "Şekil 2.7: Dosya Yükleme İşlemi Sıralama Diyagramı",
               "sekil_07_upload_sequence.png",
               "Dosya yükleme isteğinin doğrulanmasından CDR işleminin tamamlanıp WebSocket bildirimi "
               "gönderilmesine kadar olan adım adım süreç görülmektedir.")

    # ── 2.7 Aktivite Diyagramı
    heading2(doc, "2.7 Aktivite (Activity) Diyagramı")
    add_figure(doc,
               "Şekil 2.8: Dosya Sanitizasyon İş Akışı (Activity Diagram)",
               "sekil_08_activity.png",
               "Yüklenen bir dosyanın sanitizasyon sürecindeki karar noktaları (format geçerliliği, "
               "tehdit tespiti, sanitizasyon uygunluğu) ve olası çıktı durumları modellenmiştir.",
               Inches(5.5))


def build_chapter3(doc):
    """Bölüm 3: GELİŞTİRME VE UYGULAMA (eski 5+6+7+8+9) — Şekil 3.1–3.11"""
    heading1(doc, "3 GELİŞTİRME VE UYGULAMA")

    # ── 3.1 CDR Motoru
    heading2(doc, "3.1 CDR Motoru ve Sanitizasyon")
    para(doc,
         "ProcessingPipeline sınıfı; (1) Karantina ve tehdit analizi, (2) Yıkım ve sanitizasyon, "
         "(3) Yeniden inşa aşamalarını yürütür. Her aşama ProcessingStatus enum değeri ile izlenir.")
    add_figure(doc,
               "Şekil 3.1: Dosya İşleme Durum Makinesi",
               "sekil_19_durum_makinesi.png",
               "CDR motorunun dosyayı hangi durumlar üzerinden işlediği (Pending → Processing → "
               "Completed / Failed) durum makinesi diyagramıyla gösterilmektedir.",
               Inches(6.2))
    add_figure(doc,
               "Şekil 3.2: Gözlemlenebilirlik (Log/Metric/Trace) Akışı",
               "sekil_11_gozlemlenebilirlik.png",
               "Sistem genelinde üretilen log, metrik ve iz (trace) verilerinin toplanma ve "
               "görselleştirilme akışı şematize edilmiştir.")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if (SEKIL / "grafik_pipeline_asama_sureleri.png").exists():
        p.add_run().add_picture(str(SEKIL / "grafik_pipeline_asama_sureleri.png"), width=Inches(5.0))
    caption_figure(doc, "CDR Pipeline Aşama Süreleri (Ortalama)")

    # ── 3.2 Sanitizer Modülleri
    heading2(doc, "3.2 Sanitizer Modülleri")
    para(doc, "Desteklenen formatlar ve temizlenen tehdit türleri Tablo 5'te özetlenmiştir.")
    add_csv_table(doc, 5, "Sanitizer Modülleri ve Desteklenen Formatlar", "tablo_05_sanitizer_destek.csv")

    # ── 3.3 Veritabanı ve Veri Modelleri
    heading2(doc, "3.3 Veritabanı ve Veri Modelleri")
    heading3(doc, "3.3.1 Kavramsal Veri Modeli")
    add_figure(doc,
               "Şekil 3.3: Kavramsal Veri Modeli (ER Diyagramı)",
               "sekil_09_er_diyagram.png",
               "ProcessingResult, ThreatDetail ve Users varlıkları arasındaki kavramsal ilişkiler "
               "ER diyagramı notasyonuyla aktarılmaktadır.",
               Inches(6.0))
    heading3(doc, "3.3.2 Pydantic Şemaları")
    add_figure(doc,
               "Şekil 3.4: Veri Yapıları (Pydantic Şemaları)",
               "sekil_12_veri_yapilari.png",
               "API katmanında kullanılan başlıca Pydantic şemalarının alanları, türleri ve "
               "doğrulama kuralları tablo biçiminde gösterilmektedir.",
               Inches(6.0))
    heading3(doc, "3.3.3 Veri Tabloları")
    add_csv_table(doc, 1, "ProcessingResult — İşlem Sonuçları", "tablo_01_processing_results.csv")
    add_csv_table(doc, 2, "ThreatDetail — Tehdit Detayları", "tablo_02_threat_detail.csv")
    add_csv_table(doc, 3, "FileUploadResponse — Yükleme Yanıtı", "tablo_03_file_upload.csv")
    add_csv_table(doc, 4, "Users — Kullanıcılar", "tablo_04_users.csv")

    # ── 3.4 API Tasarımı ve Güvenlik
    heading2(doc, "3.4 API Tasarımı ve Güvenlik")
    heading3(doc, "3.4.1 RESTful API Uç Noktaları")
    add_figure(doc,
               "Şekil 3.5: REST API Uç Nokta Haritası",
               "sekil_13_api_haritasi.png",
               "IsoCDR'ın tüm RESTful uç noktaları (auth, upload, sanitize, history, cleanup) "
               "ve HTTP metotları harita üzerinde özetlenmektedir.",
               Inches(6.5))
    para(doc,
         "Tüm uç noktalar FastAPI OpenAPI (Swagger) dokümantasyonu ile otomatik üretilmektedir. "
         "Şekil 3.6'da örnek bir API isteği gösterilmektedir.")
    add_figure(doc,
               "Şekil 3.6: Swagger / Postman Üzerinden API İstek Örneği",
               "sekil_14_swagger.png",
               "Swagger arayüzü üzerinden gerçekleştirilen örnek bir API isteği ve dönen JSON "
               "yanıtının yapısı ekran görüntüsü olarak aktarılmaktadır.",
               Inches(6.2))
    heading3(doc, "3.4.2 JWT Kimlik Doğrulama")
    add_figure(doc,
               "Şekil 3.7: JWT Kimlik Doğrulama Akışı",
               "sekil_15_jwt_akisi.png",
               "Kullanıcı kimlik doğrulama sürecinde JWT oluşturma, imzalama ve doğrulama adımları "
               "akış diyagramıyla gösterilmektedir.")
    heading3(doc, "3.4.3 Veri Akışı ve Gizlilik Sınırları")
    add_figure(doc,
               "Şekil 3.8: Veri Akışı ve Gizlilik Sınırları",
               "sekil_16_veri_akisi.png",
               "Sistem sınırları içindeki kişisel ve işlem verilerinin akış yönleri ile gizlilik "
               "sınırları işaretlenmiştir.")

    # ── 3.5 Kullanıcı Arayüzü
    heading2(doc, "3.5 Kullanıcı Arayüzü")
    heading3(doc, "3.5.1 React ve Vite Altyapısı")
    para(doc,
         "Ön yüz; Upload, Dashboard, History ve IsoAI bileşenlerinden oluşur. Glassmorphism "
         "kart tasarımı ve karanlık tema siber güvenlik estetiğini yansıtır.")
    add_figure(doc,
               "Şekil 3.9: IsoCDR Proje Klasör Yapısı",
               "sekil_10_klasor_yapisi.png",
               "IsoCDR proje deposunun backend, frontend ve yapılandırma dosyalarını kapsayan "
               "dizin ağacı IDE görünümüyle aktarılmaktadır.",
               Inches(5.8))
    heading3(doc, "3.5.2 Dashboard ve Yükleme Ekranları")
    add_figure(doc,
               "Şekil 3.10: IsoCDR Dashboard Ana Ekran",
               "sekil_17_dashboard.png",
               "IsoCDR web arayüzünün ana ekranında yer alan istatistik kartları, son işlemler "
               "listesi ve hızlı erişim bölümleri gösterilmektedir.",
               Inches(6.2))
    add_figure(doc,
               "Şekil 3.11: Dosya Yükleme ve Tehdit Raporu Arayüzü",
               "sekil_18_upload_tehdit.png",
               "Dosya yükleme paneli ve işlem tamamlandıktan sonra kullanıcıya sunulan tehdit "
               "raporu arayüzü yan yana görülmektedir.",
               Inches(6.2))

    # ── 3.6 IsoAI
    heading2(doc, "3.6 IsoAI ve Yapay Zeka Desteği")
    para(doc,
         "IsoAI modülü, tespit edilen tehditlerin son kullanıcıya anlaşılır dilde açıklanmasını "
         "sağlar. Google Gemini veya Groq (OpenAI uyumlu) API'leri yapılandırma dosyası "
         "üzerinden seçilebilir.")


def build_chapter4(doc):
    """Bölüm 4: TEST, KALİTE VE PROJE YÖNETİMİ (eski 10+11+12+13) — Şekil 4.1–4.2"""
    heading1(doc, "4 TEST, KALİTE VE PROJE YÖNETİMİ")

    # ── 4.1 Test Stratejisi
    heading2(doc, "4.1 Test Stratejisi")
    para(doc, "Birim, entegrasyon ve performans testleri uygulanmıştır.")

    heading2(doc, "4.2 Birim (Unit) Testleri")
    add_csv_table(doc, 6, "Birim Test Senaryoları ve Sonuçları", "tablo_06_birim_test.csv")

    heading2(doc, "4.3 Entegrasyon Testleri")
    add_csv_table(doc, 7, "Entegrasyon Testleri", "tablo_07_entegrasyon_test.csv")

    heading2(doc, "4.4 Performans ve Yük Testleri")
    add_csv_table(doc, 8, "Performans Testi Sonuçları (100 Eşzamanlı Kullanıcı)", "tablo_08_performans.csv")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if (SEKIL / "grafik_performans_karsilastirma.png").exists():
        p.add_run().add_picture(str(SEKIL / "grafik_performans_karsilastirma.png"), width=Inches(5.5))
    caption_figure(doc, "API Performans Karşılaştırması (Tablo 8 görselleştirmesi)")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if (SEKIL / "grafik_tehdit_turu_dagilimi.png").exists():
        p.add_run().add_picture(str(SEKIL / "grafik_tehdit_turu_dagilimi.png"), width=Inches(5.0))
    caption_figure(doc, "Tehdit Türü Dağılımı (Örnek test verisi)")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if (SEKIL / "grafik_dosya_turu_pasta.png").exists():
        p.add_run().add_picture(str(SEKIL / "grafik_dosya_turu_pasta.png"), width=Inches(4.5))
    caption_figure(doc, "İşlenen Dosya Türü Dağılımı")

    add_figure(doc,
               "Şekil 4.1: Sanitizasyon İşlem Log Çıktısı",
               "sekil_20_log.png",
               "Backend tarafından üretilen yapılandırılmış log çıktısının örnek bir sanitizasyon "
               "işlemine ait satırları ve tehdit bilgi alanları gösterilmektedir.",
               Inches(6.0))

    # ── 4.5 Proje Yönetimi
    heading2(doc, "4.5 Proje Yönetimi ve Süreç")
    heading3(doc, "4.5.1 Yazılım Yaşam Döngüsü (SDLC)")
    para(doc, "Projede çevik (Agile) ve iteratif model birlikte uygulanmıştır.")
    heading3(doc, "4.5.2 Zaman Çizelgesi (Gantt Şeması)")
    add_figure(doc,
               "Şekil 4.2: Proje Zaman Çizelgesi (Gantt)",
               "sekil_21_gantt.png",
               "Projenin analiz, tasarım, geliştirme, test ve raporlama aşamalarını kapsayan "
               "zaman çizelgesi Gantt formatında sunulmaktadır.",
               Inches(6.0))
    heading3(doc, "4.5.3 Risk Analizi")
    add_csv_table(doc, 9, "Risk Analiz Tablosu", "tablo_09_risk_analizi.csv")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if (SEKIL / "grafik_risk_matrisi.png").exists():
        p.add_run().add_picture(str(SEKIL / "grafik_risk_matrisi.png"), width=Inches(4.5))
    caption_figure(doc, "Risk Matrisi Isı Haritası (Tablo 9 görselleştirmesi)")

    # ── 4.6 Değişiklik ve Sürüm Yönetimi
    heading2(doc, "4.6 Değişiklik ve Sürüm Yönetimi")
    heading3(doc, "4.6.1 Sürüm ve Yapılandırma Yönetimi")
    para(doc,
         "IsoCDR projesinde tüm kaynak kod, yapılandırma ve dağıtım tanımları Git sürüm kontrol "
         "sistemi ile yönetilmektedir. Uygulama sürümü settings.APP_VERSION alanında semver "
         "formatında (1.0.0) tanımlıdır; API yanıtları ve /health uç noktası bu sürümü raporlar.")
    heading3(doc, "4.6.2 Yayın (Release) Süreci")
    bullet(doc, "Geliştirme: uvicorn --reload ile yerel backend; npm run dev ile frontend.")
    bullet(doc, "Entegrasyon: docker-compose up --build ile tam yığın doğrulaması.")
    bullet(doc, "Dağıtım: v1.0.0 etiketi, imaj yeniden derleme ve ortam değişkenlerinin güncellenmesi.")
    bullet(doc, "Geri alma: Önceki Docker imajı ve Git etiketi ile bir önceki kararlı sürüme dönüş.")

    # ── 4.7 Mühendislik Standartları
    heading2(doc, "4.7 Mühendislik Standartları")
    heading3(doc, "4.7.1 Yazılım Mühendisliği Standartları")
    para(doc,
         "Proje geliştirme sürecinde modüler mimari, katmanlı ayrım (API / Engine / Auth) ve "
         "tek sorumluluk ilkesi uygulanmıştır. Python kodu PEP 8 uyumlu biçimde yazılmış; "
         "tip ipuçları ve Pydantic modelleri ile sözleşme tabanlı API tasarımı benimsenmiştir.")
    heading3(doc, "4.7.2 Güvenlik ve Sektör Standartları")
    bullet(doc, "OWASP File Upload Cheat Sheet: uzantı, MIME, boyut ve boş dosya doğrulaması.")
    bullet(doc, "NIST SP 800-207 Zero Trust: varsayılan olarak güvensiz dosya ve oturum modeli.")
    bullet(doc, "JWT (RFC 7519): kimlik doğrulama ve yetkilendirme.")
    bullet(doc, "REST/OpenAPI 3: otomatik Swagger dokümantasyonu (/docs, /redoc).")
    heading3(doc, "4.7.3 Kalite, Test ve Dokümantasyon Standartları")
    para(doc,
         "Birim testleri sanitizer ve ThreatAnalyzer bileşenlerini kapsar; entegrasyon testleri "
         "frontend–backend akışını doğrular (Tablo 6–7). Performans hedefleri p95 eşikleri ile "
         "ölçülmüştür (Tablo 8). UML diyagramları ve şekil/tablo numaralandırması bitirme "
         "kitapçığı biçim kurallarına uygundur.")


def build_chapter5(doc):
    """Bölüm 5: SONUÇLAR VE TİCARİLEŞME (eski 14 + 15)"""
    heading1(doc, "5 SONUÇLAR VE TİCARİLEŞME")

    # ── 5.1 Ürün Konumlandırması
    heading2(doc, "5.1 Ürün Konumlandırması ve Hedef Pazar")
    para(doc,
         "IsoCDR, imza tabanlı antivirüsün yetersiz kaldığı sıfırıncı gün tehditlerine karşı "
         "proaktif CDR sunan bir B2B SaaS / kurulum (on-premise) ürünüdür. Birincil hedef kitle: "
         "KOBİ'ler, üniversiteler, kamu kurumları ve güvenlik operasyon ekipleri (SOC). Türkiye "
         "pazarında e-posta eki, portal yükleme ve harici tedarikçi dosya alışverişi yüksek "
         "risk taşıdığından talep artmaktadır.")

    # ── 5.2 Değer Önerisi
    heading2(doc, "5.2 Değer Önerisi ve Rekabet")
    bullet(doc, "Farklılaştırma: çok formatlı sanitizasyon (PDF, Office, görüntü) + IsoAI açıklama.")
    bullet(doc, "Rakipler: Votiro CDR, OPSWAT MetaDefender — yüksek lisans maliyeti.")
    bullet(doc, "IsoCDR avantajı: açık mimari, Docker ile hızlı kurulum, Türkçe arayüz ve yerel destek.")

    # ── 5.3 Gelir Modeli
    heading2(doc, "5.3 Gelir Modeli ve Fiyatlandırma (Taslak)")
    para(doc,
         "Üç katmanlı abonelik önerilmektedir: (1) Starter — aylık 2.500 TL, 500 dosya/ay, "
         "temel dashboard; (2) Professional — aylık 7.500 TL, 5.000 dosya/ay, API + WebSocket; "
         "(3) Enterprise — yıllık lisans + kurulum, sınırsız hacim, SSO ve SLA. On-premise "
         "kurulum için tek seferlik 45.000–90.000 TL implementasyon bedeli hedeflenmektedir "
         "(2026 piyasa tahmini).")

    # ── 5.4 Pazara Giriş
    heading2(doc, "5.4 Pazara Giriş ve Yol Haritası")
    bullet(doc, "Faz 1 (0–6 ay): Sakarya Üniversitesi pilot, demo ortamı ve referans vaka.")
    bullet(doc, "Faz 2 (6–12 ay): KOBİ paket satışı, ISO 27001 uyumlu dokümantasyon seti.")
    bullet(doc, "Faz 3 (12–18 ay): ClamAV hibrit tarama, PostgreSQL, kurumsal SSO (OIDC).")
    bullet(doc, "Faz 4 (18+ ay): Bulut SaaS (AWS/Azure TR bölgesi) ve kanal ortaklıkları.")

    # ── 5.5 Yasal ve Sürdürülebilirlik
    heading2(doc, "5.5 Yasal, Gizlilik ve Sürdürülebilirlik")
    para(doc,
         "KVKK kapsamında yüklenen dosyalar işlem sonrası temizlenebilir (/api/cleanup); "
         "metadata ve kişisel veri minimizasyonu sanitizasyonun doğal sonucudur. Ticari "
         "sürdürülebilirlik için açık kaynak bileşenlerin lisans uyumu (MIT, Apache) korunur; "
         "Gemini/Groq API kullanımında veri işleme sözleşmesi müşteriye bildirilir.")

    # ── 5.6 Sonuçlar
    heading2(doc, "5.6 Sonuçlar")
    para(doc,
         "Bu bitirme projesi sonucunda, Zero-Trust ilkesine dayanan IsoCDR platformu başarıyla "
         "geliştirilmiştir. FastAPI ve React entegrasyonu sorunsuz sağlanmış; çok formatlı CDR "
         "motoru işlevsel hale getirilmiştir.")
    p = doc.add_paragraph()
    r = p.add_run("Elde Edilen Kazanımlar:")
    r.bold = True
    r.font.name = "Times New Roman"
    p.paragraph_format.first_line_indent = Cm(0)
    bullet(doc, "Modüler sanitizer mimarisi ile bakımı kolay kod tabanı.")
    bullet(doc, "Pydantic şemaları ile tip güvenli API sözleşmesi.")
    bullet(doc, "Docker Compose ile tek komutla dağıtım.")

    # ── 5.7 Gelecek Çalışmalar
    heading2(doc, "5.7 Gelecek Çalışmalar")
    bullet(doc, "ClamAV veya benzeri motor ile hibrit tarama.")
    bullet(doc, "PostgreSQL kalıcı veritabanı ve Redis kuyruk entegrasyonu.")
    bullet(doc, "Kurumsal SSO (SAML/OIDC) desteği.")


def build_references(doc):
    heading1(doc, "KAYNAKLAR")
    refs = [
        "[1] OWASP. (2024). File Upload Cheat Sheet. https://cheatsheetseries.owasp.org/",
        "[2] NIST. (2020). Zero Trust Architecture (SP 800-207).",
        "[3] FastAPI. (2025). FastAPI Documentation. https://fastapi.tiangolo.com/",
        "[4] Pydantic. (2025). Pydantic Documentation. https://docs.pydantic.dev/",
        "[5] Docker Inc. (2025). Docker Documentation. https://docs.docker.com/",
        "[6] IETF. (2015). JSON Web Token (RFC 7519).",
        "[7] Sommerville, I. (2016). Software Engineering. Pearson.",
        "[8] Fowler, M. (2002). Patterns of Enterprise Application Architecture. Addison-Wesley.",
        "[9] Votiro. (2023). CDR Technology Overview — Content Disarm and Reconstruction.",
        "[10] React. (2025). React Documentation. https://react.dev/",
        "[11] ISO/IEC 12207. (2017). Systems and software engineering — Software life cycle processes.",
        "[12] KVKK. (2016). Kişisel Verilerin Korunması Kanunu.",
    ]
    for r in refs:
        p = doc.add_paragraph()
        run = p.add_run(r)
        run.font.name = "Times New Roman"
        run.font.size = Pt(12)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE


def build_cv(doc):
    heading1(doc, "EK A: ÖZGEÇMİŞ")
    for no, name in STUDENTS:
        heading2(doc, name)
        para(doc, f"Öğrenci No: {no}", indent=False)
        para(doc, f"E-posta: {name.lower().replace(' ', '.')}@ogr.sakarya.edu.tr", indent=False)
        para(doc, "Bölüm: Sakarya Üniversitesi, Bilgisayar Mühendisliği (Lisans)", indent=False)
        para(doc, "Proje: IsoCDR — Zero-Trust CDR Platformu.", indent=False)
        para(doc, "Yetenekler: Python, JavaScript, React, FastAPI, Docker, Git.", indent=False)
        doc.add_paragraph()


def create_placeholders():
    """Ekran görüntüsü placeholder PNG üret."""
    import matplotlib.pyplot as plt
    placeholders = {
        "sekil_14_swagger.png": "Şekil 3.6\nSwagger\n(capture_screenshots.py)",
        "sekil_17_dashboard.png": "Şekil 3.10\nDashboard\n(capture_screenshots.py)",
        "sekil_18_upload_tehdit.png": "Şekil 3.11\nUpload\n(capture_screenshots.py)",
        "sekil_20_log.png": "Şekil 4.1\nLog\n(capture_screenshots.py)",
    }
    for fname, label in placeholders.items():
        path = SEKIL / fname
        if path.exists():
            continue
        fig, ax = plt.subplots(figsize=(8, 4))
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 5)
        ax.axis("off")
        ax.add_patch(plt.Rectangle((0.5, 0.5), 9, 4, fill=False, linestyle="--", edgecolor="#94a3b8"))
        ax.text(5, 2.5, label, ha="center", va="center", fontsize=11, color="#64748b")
        fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)


def build_toc_page(doc):
    """İçindekiler — Word Başlık stilleri + otomatik TOC alanı."""
    p = doc.add_paragraph()
    run = p.add_run("İÇİNDEKİLER")
    run.bold = True
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(14)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_after = Pt(12)
    insert_table_of_contents(doc)
    para(doc,
         "Not: Belgeyi Word'de açtığınızda içindekiler otomatik güncellenmezse alana sağ tıklayıp "
         "«Alanı Güncelle» veya F9 tuşuna basın.",
         indent=False, size=10)


def main():
    create_placeholders()
    doc = Document()
    set_doc_defaults(doc)
    for lvl in (1, 2, 3):
        _style_heading(doc, lvl)

    # Ön sayfalar
    build_cover(doc)
    page_break(doc)
    build_onsoz(doc)
    page_break(doc)
    build_toc_page(doc)
    page_break(doc)
    build_symbols(doc)
    page_break(doc)
    build_figure_list(doc)
    page_break(doc)
    build_table_list(doc)
    page_break(doc)
    build_abstract(doc)
    page_break(doc)

    # 5 Ana Bölüm — her biri yeni sayfada
    build_chapter1(doc)
    page_break(doc)
    build_chapter2(doc)
    page_break(doc)
    build_chapter3(doc)
    page_break(doc)
    build_chapter4(doc)
    page_break(doc)
    build_chapter5(doc)
    page_break(doc)

    # Kaynaklar ve Ekler
    build_references(doc)
    page_break(doc)
    build_cv(doc)

    doc.save(OUTPUT)
    print(f"Rapor olusturuldu: {OUTPUT}")


if __name__ == "__main__":
    main()
