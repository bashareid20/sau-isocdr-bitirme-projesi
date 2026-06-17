# -*- coding: utf-8 -*-
"""
IsoCDR Bitirme Poster — ornek_poster-format.pptx (27.56 x 39.38 inç)
Boşlukları dolduran, çakışmasız dikey yerleşim.
v2: Sadece arka plan degradeli — içerik değişmedi.

Çalıştırma: python rapor/build_poster.py
"""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt
from lxml import etree

ROOT = Path(__file__).resolve().parent.parent
SEKIL = ROOT / "rapor" / "sekiller"
TEMPLATE = ROOT / "ornek_poster-format.pptx"
OUTPUT = ROOT / "IsoCDR_Bitirme_Posteri.pptx"

# Poster boyutu = şablon (yaklaşık 70x100 cm dikey)
SLIDE_W_IN = 27.56
SLIDE_H_IN = 39.38

FONT = "Times New Roman"
C_TITLE  = RGBColor(30,  58,  95)
C_ACCENT = RGBColor(14, 116, 144)
C_TEXT   = RGBColor(0,   0,   0)
C_WHITE  = RGBColor(255, 255, 255)
C_PANEL  = RGBColor(245, 247, 250)
C_LINE   = RGBColor(14, 165, 233)

LX, LW = 0.74, 13.04
RX, RW = 13.78, 13.11
Y_TOP_L  = 8.96
Y_TOP_R  = 9.79
Y_BOTTOM = 37.42

STUDENTS = [
    ("G221210585", "BASHAR EID",       "bashar.eid@ogr.sakarya.edu.tr"),
    ("G211210585", "MOHAMED ALKERDI",  "mohamed.alkerdi@ogr.sakarya.edu.tr"),
]
ADVISOR = "Prof. Dr. Ahmet ZENGİN"
DEPT    = "Bilgisayar Mühendisliği Bölümü"
UNI     = "Sakarya Üniversitesi"
TERM    = "2025-2026 Güz Dönemi"


def In(v: float):
    return Inches(v)


# ── Sadece arka plan için degrade ─────────────────────────────────────────────
def _rgb_hex(c: RGBColor) -> str:
    return "{:02X}{:02X}{:02X}".format(c[0], c[1], c[2])


def add_gradient_bg(slide, w_in, h_in,
                    top: RGBColor, bot: RGBColor):
    """Slaydın tamamını kaplayan yukarıdan-aşağıya lineer degrade arka plan."""
    sh = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, In(0), In(0), In(w_in), In(h_in)
    )
    sh.line.fill.background()
    # Önce solid fill API'siyle başla (sonra XML ile override)
    sh.fill.solid()
    sh.fill.fore_color.rgb = top

    NS  = "http://schemas.openxmlformats.org/drawingml/2006/main"
    sp_el = sh._element
    for el in list(sp_el.iter(f"{{{NS}}}solidFill")):
        parent = el.getparent()
        if parent is not None:
            idx = list(parent).index(el)
            parent.remove(el)
            grad = etree.fromstring(
                f'<a:gradFill xmlns:a="{NS}">'
                f'<a:gsLst>'
                f'<a:gs pos="0"><a:srgbClr val="{_rgb_hex(top)}"/></a:gs>'
                f'<a:gs pos="100000"><a:srgbClr val="{_rgb_hex(bot)}"/></a:gs>'
                f'</a:gsLst>'
                f'<a:lin ang="5400000" scaled="0"/>'
                f'</a:gradFill>'
            )
            parent.insert(idx, grad)
            break

    # En arkaya gönder
    tree = slide.shapes._spTree
    tree.remove(sp_el)
    tree.insert(2, sp_el)
# ─────────────────────────────────────────────────────────────────────────────


def tb(slide, l, t, w, h, text, size=16, bold=False, color=C_TEXT, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(In(l), In(t), In(w), In(h))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return box


def panel_bg(slide, l, t, w, h):
    sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, In(l), In(t), In(w), In(h))
    sh.fill.solid()
    sh.fill.fore_color.rgb = C_PANEL
    sh.line.color.rgb = C_LINE
    sh.line.width = Pt(0.75)


def hdr(slide, l, t, w, title) -> float:
    tb(slide, l, t, w, 0.52, title, size=22, bold=True, color=C_TITLE)
    return t + 0.58


def body(slide, l, t, w, lines, size=15) -> float:
    lh = 0.36 if size >= 15 else 0.32
    h = max(0.55, len(lines) * lh + 0.15)
    box = slide.shapes.add_textbox(In(l), In(t), In(w), In(h))
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = Pt(4)
        r = p.add_run()
        r.text = line
        r.font.name = FONT
        r.font.size = Pt(size)
        r.font.color.rgb = C_TEXT
    return t + h + 0.12


def cap(slide, l, t, w, text):
    tb(slide, l, t, w, 0.42, text, size=13, bold=True, align=PP_ALIGN.CENTER)


def aspect(path: Path) -> float:
    try:
        from PIL import Image
        with Image.open(path) as im:
            return im.height / im.width
    except Exception:
        return 0.62


def fig(slide, path: Path, l, t, w, max_h) -> float:
    if not path.exists():
        return t + 0.5
    ar = aspect(path)
    h = min(w * ar, max_h)
    w = h / ar
    slide.shapes.add_picture(str(path), In(l), In(t), width=In(w), height=In(h))
    return t + h


def fig_cap(slide, path, l, t, w, max_h, caption) -> float:
    b = fig(slide, path, l, t, w, max_h)
    cap(slide, l, b + 0.06, w, caption)
    return b + 0.5


def two_figs(slide, items, l0, t, col_w, max_h) -> float:
    gap = 0.28
    w1, w2 = 5.2, col_w - 5.2 - gap - 0.35
    l1, l2 = l0 + 1.15, l0 + 1.15 + w1 + gap
    b1 = fig(slide, items[0][0], l1, t, w1, max_h)
    b2 = fig(slide, items[1][0], l2, t, w2, max_h)
    h = max(b1, b2) - t
    cap(slide, l1, t + h + 0.05, w1, items[0][1])
    cap(slide, l2, t + h + 0.05, w2, items[1][1])
    return t + h + 0.48


def table(slide, l, t, w, h, headers, rows) -> float:
    tbl = slide.shapes.add_table(len(rows) + 1, len(headers), In(l), In(t), In(w), In(h)).table
    for j, hd in enumerate(headers):
        c = tbl.cell(0, j)
        c.text = hd
        for p in c.text_frame.paragraphs:
            for r in p.runs:
                r.font.name = FONT
                r.font.bold = True
                r.font.size = Pt(12)
                r.font.color.rgb = C_WHITE
        c.fill.solid()
        c.fill.fore_color.rgb = C_TITLE
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            c = tbl.cell(i + 1, j)
            c.text = val
            for p in c.text_frame.paragraphs:
                for r in p.runs:
                    r.font.name = FONT
                    r.font.size = Pt(11)
                    r.font.color.rgb = C_TEXT
    return t + h + 0.14


def kpi_strip(slide, y: float):
    items = [
        ("5",        "Dosya formatı",  "PDF·Office·Görüntü"),
        ("3",        "CDR aşaması",    "Karantina·Sanitize·İnşa"),
        ("142 ms",   "Upload p95",     "Hedef ≤500 ms"),
        ("Zero-Trust","Güvenlik",      "Her dosya zararlı"),
    ]
    x0, total_w, gap = 0.74, 26.16, 0.2
    cw = (total_w - gap * 3) / 4
    h = 0.95
    for i, (v, lbl, sub) in enumerate(items):
        x = x0 + i * (cw + gap)
        sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, In(x), In(y), In(cw), In(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = C_TITLE
        sh.line.fill.background()
        tb(slide, x + 0.05, y + 0.08, cw - 0.1, 0.38, v,  size=18, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)
        tb(slide, x + 0.05, y + 0.46, cw - 0.1, 0.22, lbl, size=10, color=C_WHITE, align=PP_ALIGN.CENTER)
        tb(slide, x + 0.05, y + 0.68, cw - 0.1, 0.22, sub, size=9,  color=RGBColor(200, 230, 255), align=PP_ALIGN.CENTER)
    return y + h + 0.15


class Col:
    def __init__(self, slide, x, w, y0, y1):
        self.slide = slide
        self.x = x
        self.w = w
        self.y = y0
        self.y1 = y1

    @property
    def rem(self) -> float:
        return max(0.05, self.y1 - self.y)

    def title(self, t: str):
        self.y = hdr(self.slide, self.x, self.y, self.w, t)

    def text(self, lines, size=15):
        self.y = body(self.slide, self.x + 0.12, self.y, self.w - 0.24, lines, size)

    def image(self, path, h: float, caption: str):
        self.y = fig_cap(self.slide, path, self.x + 0.25, self.y, self.w - 0.5, h, caption)

    def pair(self, items, h: float):
        self.y = two_figs(self.slide, items, self.x, self.y, self.w, h)

    def tbl(self, headers, rows, h: float):
        self.y = table(self.slide, self.x + 0.55, self.y, self.w - 1.1, h, headers, rows)


def build():
    tmpl = Presentation(str(TEMPLATE))
    prs  = Presentation()
    prs.slide_width  = tmpl.slide_width
    prs.slide_height = tmpl.slide_height
    assert abs(prs.slide_width / 914400 - SLIDE_W_IN) < 0.1
    slide = prs.slides.add_slide(prs.slide_layouts[6])

    # ── SADECE ARKA PLAN degradesi (koyu lacivert → açık deniz mavisi) ─────
    add_gradient_bg(
        slide, SLIDE_W_IN, SLIDE_H_IN,
        top=RGBColor(15,  35,  80),   # koyu lacivert
        bot=RGBColor(10,  90, 130),   # koyu teal/deniz mavisi
    )

    # ── Üst ──────────────────────────────────────────────────────────────────
    tb(slide, 0.74, 1.32, 26.16, 3.5,
       "ZERO-TRUST İÇERİK AYRIŞTIRMA VE\nYENİDEN YAPILANDIRMA (CDR) PLATFORMU (IsoCDR)",
       size=34, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

    for i, (no, name, mail) in enumerate(STUDENTS):
        lx, lw = (0.74, 13.04) if i == 0 else (13.78, 13.11)
        tb(slide, lx, 4.85, lw, 2.5, f"{name}\n{UNI} — {DEPT}\n{mail}", size=17, color=C_WHITE)

    tb(slide, 5.96, 7.55, 13.77, 0.7, f"Danışman: {ADVISOR}", size=19, bold=True,
       color=C_WHITE, align=PP_ALIGN.CENTER)

    kpi_y = kpi_strip(slide, 8.35)

    # Sütun panelleri (içerik alanı tam dolum — beyaz/açık renk)
    panel_bg(slide, LX - 0.08, Y_TOP_L - 0.12, LW + 0.16, Y_BOTTOM - Y_TOP_L + 0.2)
    panel_bg(slide, RX - 0.08, Y_TOP_R - 0.12, RW + 0.16, Y_BOTTOM - Y_TOP_R + 0.2)

    left  = Col(slide, LX, LW, max(Y_TOP_L, kpi_y + 0.35), Y_BOTTOM)
    right = Col(slide, RX, RW, Y_TOP_R, Y_BOTTOM)

    H_L = left.y1  - left.y
    H_R = right.y1 - right.y

    # ── SOL SÜTUN ─────────────────────────────────────────────────────────────
    left.title("GİRİŞ")
    left.text([
        "Amaç: Zero-Trust ilkesiyle çok formatlı CDR platformu (IsoCDR) geliştirmek.",
        "Problem: E-posta/bulut ekleri makro, script ve zero-day tehditleri taşır; "
        "klasik antivirüs yetersiz kalır.",
        "Çözüm: Karantina → tehdit analizi → sanitizasyon → güvenli yeniden inşa.",
    ], 15)

    left.title("SİSTEM MİMARİSİ")
    arch = SEKIL / "sekil_01_poster.png"
    if not arch.exists():
        arch = SEKIL / "sekil_01_sistem_mimarisi.png"
    left.image(arch, 3.8, "Şekil 1: Sistem mimarisi")          # sabit 3.8 inç

    left.title("DOCKER DAĞITIM")
    left.image(SEKIL / "sekil_02_dagitim_topolojisi.png", 2.8,
               "Şekil 2: Docker Compose topolojisi")            # sabit 2.8 inç

    left.title("GELİŞTİRİLEN YAZILIM")
    left.pair([
        (SEKIL / "sekil_17_dashboard.png",    "Şekil 3: Dashboard"),
        (SEKIL / "sekil_18_upload_tehdit.png","Şekil 4: Upload & tehdit raporu"),
    ], 3.2)                                                      # sabit 3.2 inç

    left.title("KULLANILAN YÖNTEM VE TEKNOLOJİLER")
    left.text([
        "• Mimari: REST API, WebSocket, üç katmanlı istemci-sunucu",
        "• Backend: Python 3.10+, FastAPI, Pydantic, JWT, Uvicorn",
        "• CDR Engine: Strategy sanitizer, ThreatAnalyzer, SHA-256",
        "• Frontend: React 19, Vite, bileşen tabanlı karanlık UI",
        "• DevOps: Docker Compose, CORS, MIME doğrulama, karantina",
        "• Standartlar: OWASP File Upload, NIST SP 800-207 Zero-Trust",
        "• Test: Birim + entegrasyon + 100 eşzamanlı performans (p95)",
    ], 14)

    # CDR iş akışı — kalan alanın tamamını kullan (max 4.5 inç)
    if left.rem > 1.5:
        left.title("CDR İŞ AKIŞI")
        cdr_flow = SEKIL / "sekil_poster_cdr_akis.png"
        if not cdr_flow.exists():
            cdr_flow = SEKIL / "sekil_03_dosya_is_akisi.png"
        flow_h = min(4.5, left.rem - 0.55)
        left.image(cdr_flow, flow_h, "Şekil 5: Uçtan uca CDR iş akışı (3 aşama)")

    # Kalan alan varsa — performans grafiği ekle
    if left.rem > 2.5:
        left.title("PERFORMANS SONUÇLARI")
        left.image(SEKIL / "grafik_performans_karsilastirma.png",
                   min(3.0, left.rem - 0.55),
                   "Şekil 6: API p95 karşılaştırması")

    # Hâlâ alan varsa — özet metin
    if left.rem > 1.0:
        left.text([
            "IsoCDR — Trust Nothing. Rebuild Everything.",
            "Sürüm 1.0.0 · MIT License · Sakarya Üniversitesi Bitirme Projesi",
        ], 14)

    # ── SAĞ SÜTUN ─────────────────────────────────────────────────────────────
    right.title("ZERO-TRUST İLKELERİ")
    right.text([
        "① Asla güvenme — varsayılan: zararlı dosya",
        "② İzole et — karantina ve Docker sandbox",
        "③ Yapıyı çöz — güvenli bileşenlere ayır",
        "④ Doğrula — MIME, uzantı, boyut ≤50 MB",
        "⑤ Yeniden inşa — temiz dosya üret",
        "⑥ İmha et — işlem sonrası cleanup",
    ], 14)

    right.title("YÖNTEM — CDR PİPELİNE")
    right.text([
        "Aşama 1: Karantina + ThreatAnalyzer | Aşama 2: Format sanitizers | "
        "Aşama 3: Güvenli yeniden inşa + hash doğrulama.",
    ], 14)
    right.image(SEKIL / "grafik_pipeline_asama_sureleri.png", 2.8,
                "Şekil 6: Pipeline süreleri")                   # sabit 2.8 inç

    right.title("ARAŞTIRMA BULGULARI")
    right.tbl(
        ["Modül", "Format", "Temizlenen tehdit"],
        [
            ["PDF",   ".pdf",     "JS, gömülü dosya, auto-action"],
            ["DOCX",  ".docx",    "VBA, OLE, ActiveX"],
            ["XLSX",  ".xlsx",    "Tehlikeli formül, makro"],
            ["PPTX",  ".pptx",    "Makro, script"],
            ["Image", ".png/.jpg","EXIF metadata"],
        ],
        3.2,                                                     # sabit 3.2 inç
    )

    right.title("PERFORMANS & TEHDİT ANALİZİ")
    right.pair([
        (SEKIL / "grafik_performans_karsilastirma.png","Şekil 7: API p95"),
        (SEKIL / "grafik_tehdit_turu_dagilimi.png",    "Şekil 8: Tehdit türü"),
    ], 3.0)                                                      # sabit 3.0 inç

    right.title("REST API ÖZETİ")
    right.tbl(
        ["Metot", "Uç nokta", "Görev"],
        [
            ["POST", "/api/upload",        "Dosya yükle"],
            ["GET",  "/api/status/{id}",   "Durum sorgula"],
            ["GET",  "/api/download/{id}", "Temiz indir"],
            ["GET",  "/api/dashboard",     "İstatistik"],
            ["WS",   "/api/ws/{id}",       "Canlı durum"],
            ["POST", "/auth/login",        "JWT token"],
        ],
        3.0,                                                     # sabit 3.0 inç
    )

    right.title("SONUÇLAR VE ÖNERİLER")
    right.text([
        "Sonuç: Uçtan uca IsoCDR tamamlandı — 5 format, modüler sanitizer, web panosu. "
        "Upload p95=142 ms, status p95=38 ms.",
        "Katkı: Proaktif CDR referans implementasyonu; eğitim ve KOBİ pilotu için altyapı.",
        "Öneri: ClamAV hibrit, PostgreSQL, kurumsal SSO, bulut SaaS dağıtımı.",
    ], 15)

    if right.rem > 2.0:
        right.title("EK — DOSYA TÜRÜ DAĞILIMI")
        right.image(SEKIL / "grafik_dosya_turu_pasta.png", min(right.rem - 0.5, 3.5),
                    "Şekil 9: İşlenen dosya türleri")

    tb(slide, 0.74, 37.48, 26.16, 0.5,
       f"{UNI} — {DEPT}  |  IsoCDR Bitirme Projesi  |  {TERM}  |  "
       f"Poster: {SLIDE_W_IN}×{SLIDE_H_IN} inç",
       size=13, bold=True, color=C_WHITE, align=PP_ALIGN.CENTER)

    for path in [OUTPUT, ROOT / "IsoCDR_Bitirme_Posteri_DOLU.pptx"]:
        try:
            prs.save(path)
            print(f"Kaydedildi: {path}")
            print(f"Boyut: {SLIDE_W_IN} x {SLIDE_H_IN} inç (A0 benzeri dikey)")
            print(f"Sol  doluluk: y={left.y:.2f} / {Y_BOTTOM}  kalan={Y_BOTTOM-left.y:.2f}")
            print(f"Sag  doluluk: y={right.y:.2f} / {Y_BOTTOM}  kalan={Y_BOTTOM-right.y:.2f}")
            break
        except PermissionError:
            continue


if __name__ == "__main__":
    build()
