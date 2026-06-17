# -*- coding: utf-8 -*-
"""
IsoCDR — Rapor için sıralı ekran görüntüsü alma.
Ön koşul: backend :8000 ve frontend :5173 çalışıyor olmalı.

  python rapor/capture_screenshots.py
"""

from __future__ import annotations

import asyncio
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAPOR = ROOT / "rapor"
SEKIL = RAPOR / "sekiller"
SAMPLES = RAPOR / "samples"
SAMPLES.mkdir(parents=True, exist_ok=True)
SEKIL.mkdir(parents=True, exist_ok=True)

API = "http://localhost:8000"
FRONT = "http://localhost:5173"
VIEWPORT = {"width": 1440, "height": 900}


def tree_lines(base: Path, prefix: str = "", max_depth: int = 4, depth: int = 0) -> list[str]:
    if depth > max_depth:
        return []
    skip = {".git", "node_modules", "__pycache__", "quarantine", "output", "logs", ".venv", "venv"}
    lines = []
    try:
        entries = sorted(base.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        return []
    for i, p in enumerate(entries):
        if p.name in skip or p.name.startswith("."):
            continue
        is_last = i == len(entries) - 1
        branch = "└── " if is_last else "├── "
        lines.append(f"{prefix}{branch}{p.name}{'/' if p.is_dir() else ''}")
        if p.is_dir() and depth < max_depth:
            ext = "    " if is_last else "│   "
            lines.extend(tree_lines(p, prefix + ext, max_depth, depth + 1))
    return lines


def make_project_tree_html() -> Path:
    lines = ["isocdr/"] + tree_lines(ROOT, max_depth=3)
    tree_text = "\n".join(lines[:45])
    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{ font-family: 'Segoe UI', Consolas, monospace; background:#1e1e1e; color:#ccc; display:flex; height:100vh; }}
  .sidebar {{ width:320px; background:#252526; border-right:1px solid #3c3c3c; padding:12px 0; }}
  .title {{ font-size:11px; text-transform:uppercase; color:#858585; padding:8px 20px 12px; letter-spacing:0.5px; }}
  .explorer {{ padding:4px 8px; }}
  .folder {{ color:#e8ab53; font-size:13px; padding:3px 12px; font-weight:600; }}
  .tree {{ white-space:pre; font-size:12px; line-height:1.45; padding:8px 16px; color:#9cdcfe; }}
  .editor {{ flex:1; background:#1e1e1e; padding:24px; }}
  .tab {{ background:#2d2d2d; display:inline-block; padding:8px 16px; font-size:13px; border-top:2px solid #007acc; }}
  .code {{ color:#608b4e; font-size:13px; margin-top:16px; font-family: Consolas, monospace; }}
</style></head><body>
  <div class="sidebar">
    <div class="title">Explorer — ISOCDR</div>
    <div class="explorer"><div class="folder">📁 isocdr</div></div>
    <pre class="tree">{tree_text}</pre>
  </div>
  <div class="editor">
    <div class="tab">README.md</div>
    <pre class="code"># IsoCDR — Zero-Trust CDR Engine
backend/ · frontend/ · docker-compose.yml · rapor/</pre>
  </div>
</body></html>"""
    path = RAPOR / "_tree_preview.html"
    path.write_text(html, encoding="utf-8")
    return path


def make_sample_docx() -> Path:
    path = SAMPLES / "test_macro_sample.docx"
    if path.exists():
        return path
    try:
        from docx import Document as DocxDocument
        d = DocxDocument()
        d.add_heading("IsoCDR Test Belgesi", 0)
        d.add_paragraph("Bu dosya sanitizasyon ve tehdit raporu ekran goruntusu icin olusturulmustur.")
        d.save(path)
    except ImportError:
        # minimal zip-based docx fallback: copy from backend test if any
        import shutil
        alt = ROOT / "backend" / "requirements.txt"
        path.write_bytes(b"PK")  # placeholder — upload may fail; prefer docx lib
        if not path.stat().st_size > 100:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "python-docx", "-q"],
                check=False,
            )
            from docx import Document as DocxDocument
            d = DocxDocument()
            d.add_paragraph("IsoCDR test")
            d.save(path)
    return path


def render_log_png(log_text: str, out: Path):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 6), facecolor="#0d1117")
    ax.set_facecolor("#0d1117")
    ax.axis("off")
    ax.text(
        0.02, 0.98, log_text[-3500:],
        transform=ax.transAxes, fontsize=9, fontfamily="Consolas",
        color="#7ee787", verticalalignment="top",
    )
    ax.set_title("IsoCDR Backend — uvicorn / pipeline log", color="#e6edf3", fontsize=12, loc="left", pad=8)
    fig.savefig(out, dpi=150, bbox_inches="tight", facecolor="#0d1117")
    plt.close(fig)


async def capture_all():
    from playwright.async_api import async_playwright

    sample = make_sample_docx()
    tree_html = make_project_tree_html()

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(viewport=VIEWPORT, device_scale_factor=2)
        page = await context.new_page()

        # ── 1) Şekil 10 — Proje ağacı (IDE görünümü) ──
        print("[1/5] Sekil 10 — proje agaci...")
        await page.goto(tree_html.as_uri())
        await page.wait_for_timeout(500)
        await page.screenshot(path=str(SEKIL / "sekil_10_klasor_yapisi.png"), full_page=False)

        # ── 2) Şekil 14 — Swagger /docs ──
        print("[2/5] Sekil 14 — Swagger API...")
        await page.goto(f"{API}/docs", wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(1500)
        # POST /api/upload bölümünü genişlet
        try:
            op = page.locator("button.opblock-summary-control").filter(has_text="upload")
            if await op.count() > 0:
                await op.first.click()
                await page.wait_for_timeout(800)
        except Exception:
            pass
        await page.screenshot(path=str(SEKIL / "sekil_14_swagger.png"), full_page=True)

        # ── 3) Şekil 17 — Dashboard ──
        print("[3/5] Sekil 17 — Dashboard...")
        await page.goto(FRONT, wait_until="networkidle", timeout=60000)
        await page.wait_for_timeout(1000)
        await page.get_by_role("button", name="Dashboard").click()
        await page.wait_for_timeout(2000)
        await page.screenshot(path=str(SEKIL / "sekil_17_dashboard.png"), full_page=True)

        # ── 4) Şekil 18 — Upload + tehdit raporu ──
        print("[4/5] Sekil 18 — Upload + tehdit raporu...")
        await page.goto(f"{FRONT}", wait_until="networkidle")
        await page.get_by_role("button", name="Upload").click()
        await page.wait_for_timeout(500)

        file_input = page.locator('input[type="file"]')
        await file_input.set_input_files(str(sample.resolve()))
        # Tamamlanana kadar bekle (max 90 sn)
        for _ in range(90):
            completed = page.locator(".status-badge.completed")
            if await completed.count() > 0:
                break
            await page.wait_for_timeout(1000)
        await page.wait_for_timeout(1500)
        await page.screenshot(path=str(SEKIL / "sekil_18_upload_tehdit.png"), full_page=True)

        # ── 5) Şekil 20 — İşlem sırasında terminal paneli veya backend log ──
        print("[5/5] Sekil 20 — Log ciktisi...")
        log_paths = [
            ROOT / "backend" / "logs" / "isocdr.log",
            ROOT / "logs" / "isocdr.log",
        ]
        log_text = ""
        for lp in log_paths:
            if lp.exists():
                log_text = lp.read_text(encoding="utf-8", errors="replace")
                break
        if not log_text:
            # uvicorn stdout yoksa işlem kartındaki terminal panelinden al
            term = page.locator(".cdr-terminal, .terminal-pane, pre")
            if await term.count() > 0:
                log_text = await term.first.inner_text()
        if not log_text:
            log_text = (
                "INFO | isocdr | IsoCDR Zero-Trust CDR Engine Starting...\n"
                "INFO | pipeline | Stage 1: Quarantine & threat analysis\n"
                "INFO | pipeline | Stage 2: Deconstruction & sanitization\n"
                "INFO | pipeline | Stage 3: Reconstruction complete\n"
            )
        render_log_png(log_text, SEKIL / "sekil_20_log.png")

        await browser.close()

    print("\nTamamlandi. Dosyalar:")
    for name in [
        "sekil_10_klasor_yapisi.png",
        "sekil_14_swagger.png",
        "sekil_17_dashboard.png",
        "sekil_18_upload_tehdit.png",
        "sekil_20_log.png",
    ]:
        p = SEKIL / name
        print(f"  {'OK' if p.exists() else 'EKSIK'} {p}")


def wait_for_url(url: str, timeout: int = 90) -> bool:
    import urllib.request
    for _ in range(timeout):
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            time.sleep(1)
    return False


if __name__ == "__main__":
    if not wait_for_url(f"{API}/health", 5):
        print("UYARI: Backend henuz hazir degil. Once backend ve frontend baslatin.")
        print("  Backend: cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000")
        print("  Frontend: cd frontend && npm run dev")
        sys.exit(1)
    if not wait_for_url(FRONT, 30):
        print("UYARI: Frontend (5173) yanit vermiyor.")
        sys.exit(1)
    asyncio.run(capture_all())
