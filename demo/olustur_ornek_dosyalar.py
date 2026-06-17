# -*- coding: utf-8 -*-
"""
IsoCDR — Jüri demo dosyalarını oluşturur.
Tehdit tespiti ve sanitizasyonun canlı demo'da görünmesi için
dosyalara bilinçli olarak zararlı bileşenler eklenir.

Çalıştırma: python demo/olustur_ornek_dosyalar.py
"""

from __future__ import annotations

import re
import zipfile
from io import BytesIO
from pathlib import Path

DEMO_DIR = Path(__file__).resolve().parent / "ornekler"
DEMO_DIR.mkdir(parents=True, exist_ok=True)


def _patch_zip_add(path: Path, entries: dict[str, bytes]) -> None:
    """Mevcut zip arşivine yeni tehlikeli parçalar ekler."""
    buf = BytesIO()
    with zipfile.ZipFile(path, "r") as zin:
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                zout.writestr(item, zin.read(item.filename))
            for name, data in entries.items():
                zout.writestr(name, data)
    path.write_bytes(buf.getvalue())


def _patch_xlsx_formulas(path: Path) -> None:
    """Worksheet XML'e tehlikeli formül etiketleri ekler."""
    sheet = "xl/worksheets/sheet1.xml"
    buf = BytesIO()
    with zipfile.ZipFile(path, "r") as zin:
        data = zin.read(sheet).decode("utf-8")
        if "<f>" not in data:
            insert = (
                '<row r="8"><c r="A8" t="str"><f>=CMD|"/c calc.exe"!A0</f>'
                "<v>tehlikeli</v></c></row>"
                '<row r="9"><c r="A9" t="str"><f>=HYPERLINK("http://evil.example","Tikla")</f>'
                "<v>link</v></c></row>"
            )
            data = data.replace("</sheetData>", insert + "</sheetData>")
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                payload = data.encode("utf-8") if item.filename == sheet else zin.read(item.filename)
                zout.writestr(item, payload)
    path.write_bytes(buf.getvalue())


def _write_docx(path: Path) -> None:
    from docx import Document

    doc = Document()
    doc.add_heading("Gizli Fatura — ACME Ltd.", 0)
    doc.add_paragraph(
        "Bu belge, kurumsal e-posta ile gelen şüpheli bir ek dosyasını simüle eder. "
        "İçerikte makro ve komut satırı kalıpları bulunmaktadır."
    )
    doc.add_paragraph("Referans: AutoOpen makrosu — Document_Open tetikleyicisi")
    doc.add_paragraph("Gizli yük: powershell -enc base64 WScript.Shell CreateObject")
    doc.add_paragraph("Not: Bu dosya yalnızca IsoCDR demo/test amaçlıdır.")
    doc.save(path)

    _patch_zip_add(path, {
        "word/vbaProject.bin": b"VBA\x00DEMO\x00AutoOpen\x00Document_Open\x00",
        "word/embeddings/malware_stub.bin": b"MZ\x90\x00shellcode-demo-payload",
    })


def _write_xlsx(path: Path) -> None:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Bordro"
    ws["A1"] = "Çalışan"
    ws["B1"] = "Maaş"
    ws["A2"] = "Demo Kullanıcı"
    ws["B2"] = 15000
    ws["A4"] = "Tehlikeli formül örnekleri (sanitizer tarafından temizlenecek):"
    wb.save(path)

    _patch_xlsx_formulas(path)
    _patch_zip_add(path, {
        "xl/vbaProject.bin": b"VBA\x00XLS\x00Workbook_Open\x00",
    })


def _write_pdf(path: Path) -> None:
    content = b"""%PDF-1.4
1 0 obj
<< /Type /Catalog /Pages 2 0 R /OpenAction 3 0 R >>
endobj
2 0 obj
<< /Type /Pages /Kids [4 0 R] /Count 1 >>
endobj
3 0 obj
<< /S /JavaScript /JS (app.alert('IsoCDR demo - zararli JS kaldirildi');) >>
endobj
4 0 obj
<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 5 0 R >>
endobj
5 0 obj
<< /Length 44 >>
stream
BT /F1 12 Tf 100 700 Td (IsoCDR Demo PDF) Tj ET
endstream
endobj
xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000074 00000 n 
0000000131 00000 n 
0000000228 00000 n 
0000000325 00000 n 
trailer
<< /Size 6 /Root 1 0 R >>
startxref
420
%%EOF
"""
    path.write_bytes(content)


def _write_png_with_comment(path: Path) -> None:
    from PIL import Image, PngImagePlugin

    img = Image.new("RGB", (640, 360), color=(18, 24, 38))
    meta = PngImagePlugin.PngInfo()
    meta.add_text("Author", "IsoCDR Demo")
    meta.add_text("Comment", "EXIF/metadata strip demo - hidden payload marker")
    meta.add_text("Software", "powershell.exe simulation tag")
    img.save(path, "PNG", pnginfo=meta)


def main() -> None:
    files = {
        "01_tehlikeli_fatura.docx": _write_docx,
        "02_excel_macro_formul.xlsx": _write_xlsx,
        "03_javascript_pdf.pdf": _write_pdf,
        "04_metadata_gorsel.png": _write_png_with_comment,
    }

    print("IsoCDR demo dosyalari olusturuluyor...")
    for name, builder in files.items():
        target = DEMO_DIR / name
        builder(target)
        print(f"  OK  {target.name} ({target.stat().st_size:,} byte)")

    print(f"\nHazir: {DEMO_DIR}")
    print("Juri sunumunda sirayla yukleyin: DOCX -> XLSX -> PDF -> PNG")


if __name__ == "__main__":
    main()
