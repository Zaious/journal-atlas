"""Draw the downloadable share cards: the hero's headline and product shot,
the site address and a QR code, per language, in two sizes. Run after
`npm run build`; the outputs are committed under
public/share/ (English) and public/zh-hant/share/ (zh-Hant).

    python demo/frontend/scripts/make-share-cards.py

Why cards as well as the link preview: a link preview only appears when the
post carries the link, and several networks show fewer people posts that link
off-site; Instagram posts cannot carry a link at all. A card says the address
itself, and the QR code works from a slide, a poster or a printed handout.

The card is drawn by the site's own stylesheet over the built page, so the
product shot is the same component, with the same sample data, as the home
page; nothing on the card is typed in twice. The QR code holds the plain page
address, with no tracking parameters (the site has no analytics to feed).

Needs Playwright (with Chromium) and the qrcode package. Not rebuilt in CI.
"""
from __future__ import annotations

import base64
import io
import json
import socket
import subprocess
import sys
import time
from pathlib import Path

import qrcode
from playwright.sync_api import sync_playwright

FRONTEND = Path(__file__).resolve().parent.parent
PUBLIC = FRONTEND / "public"
SITE = "https://journal-atlas.chroniclecore.com"
SAMPLE = json.loads((FRONTEND / "src" / "sample" / "screening-sample.json").read_text(encoding="utf-8"))

LANGS = {
    "en": {
        "path": "/",
        "out": "share",
        "badge": "Research prototype · AI-assisted",
        "scan": "Scan, or type the address. No sign-up, nothing to install.",
        "shot": f"A real screening run, not a mock-up (corpus {SAMPLE['corpus']}, {SAMPLE['generated']}).",
    },
    "zh-hant": {
        "path": "/zh-hant/",
        # Under the language prefix, beside the pages that link to it.
        "out": "zh-hant/share",
        "badge": "研究原型 · AI 輔助",
        "scan": "掃描或輸入網址即可使用，免註冊、免安裝。",
        "shot": f"真實的篩選輸出，不是示意圖（語料版本 {SAMPLE['corpus']}，{SAMPLE['generated']}）。",
    },
}
SIZES = {"portrait": (1080, 1350), "landscape": (1200, 675)}

CSS = """
html, body { margin: 0; background: var(--bg); }
.card { box-sizing: border-box; display: flex; overflow: hidden; color: var(--text);
        font-family: var(--font); background: var(--bg); border-left: 14px solid var(--accent); }
.card * { box-sizing: border-box; }
.brand { display: flex; align-items: center; gap: 16px; }
.brand img { width: 60px; height: 60px; }
.brand b { font-size: 36px; letter-spacing: -0.01em; }
.brand span { font-size: 18px; font-weight: 600; color: var(--accent-text);
              border: 1px solid var(--accent-line); border-radius: 999px; padding: 4px 14px; }
.kicker { margin: 0; font-size: 20px; font-weight: 700; letter-spacing: .06em; color: var(--accent-text); }
.card h1 { margin: 0; font-weight: 800; line-height: 1.18; letter-spacing: -0.01em; }
.sub { margin: 0; color: var(--muted, #b9b4cc); line-height: 1.5; }
.shotwrap { position: relative; }
.shotwrap .shot-window { margin: 0; }
.shotnote { margin: 10px 0 0; font-size: 15px; color: var(--muted, #9f9ab3); }
.reach { display: flex; align-items: center; gap: 28px; }
.qr { background: #fff; border-radius: 14px; padding: 12px; flex: none; }
.qr img { display: block; image-rendering: pixelated; }
.url { margin: 0; font-weight: 700; color: #fff; white-space: nowrap; line-height: 1.2; }
.scan { margin: 8px 0 0; color: var(--muted, #b9b4cc); line-height: 1.45; }

.portrait { width: 1080px; height: 1350px; padding: 64px 72px 60px 66px; flex-direction: column; gap: 26px; }
.portrait h1 { font-size: 66px; }
.portrait .sub { font-size: 27px; }
.portrait .shotwrap { flex: none; }
.portrait .reach { margin-top: auto; }
.portrait .qr img { width: 200px; height: 200px; }
.portrait .url { font-size: 34px; }
.portrait .scan { font-size: 22px; }

.landscape { width: 1200px; height: 675px; padding: 44px 48px 40px 46px; gap: 40px; }
.landscape .left { width: 560px; display: flex; flex-direction: column; gap: 18px; }
.landscape .brand img { width: 48px; height: 48px; }
.landscape .brand b { font-size: 28px; }
.landscape .brand span { font-size: 15px; }
.landscape .kicker { font-size: 16px; }
.landscape h1 { font-size: 44px; }
.landscape .sub { font-size: 19px; }
.landscape .reach { margin-top: auto; gap: 20px; }
.landscape .qr { padding: 8px; border-radius: 10px; }
.landscape .qr img { width: 132px; height: 132px; }
.landscape .url { font-size: 19px; }
.landscape .scan { font-size: 16px; }
.landscape .shotwrap { flex: 1; min-width: 0; align-self: center; }
"""


def qr_data_uri(url: str) -> str:
    code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=10, border=0)
    code.add_data(url)
    code.make(fit=True)
    buf = io.BytesIO()
    code.make_image(fill_color="black", back_color="white").save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


BUILD = """
([layout, text, qr, url, shotZoom]) => {
  const hero = document.querySelector('.hero');
  const kicker = hero.querySelector('.hero-kicker').textContent;
  const title = hero.querySelector('h1').textContent;
  // Break the headline after its first comma, as the home page's wide layout does.
  const cut = title.search(/[，,]/);
  const titleHtml = (s) => cut < 0 ? s : s.slice(0, cut + 1) + '<br>' + s.slice(cut + 1).trimStart();
  const sub = hero.querySelector('.hero-sub').textContent;
  const shot = document.querySelector('.hero-shot .shot-window').cloneNode(true);
  document.documentElement.dataset.theme = 'dark';
  const style = document.createElement('style');
  style.textContent = text.css;
  document.head.appendChild(style);
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const brand = `<div class="brand"><img src="/favicon.svg" alt=""><b>Journal Atlas</b><span>${esc(text.badge)}</span></div>`;
  const reach = `<div class="reach"><div class="qr"><img src="${qr}" alt=""></div>
      <div><p class="url">${esc(url)}</p><p class="scan">${esc(text.scan)}</p></div></div>`;
  const copy = `<p class="kicker">${esc(kicker)}</p><h1>${titleHtml(esc(title))}</h1><p class="sub">${esc(sub)}</p>`;
  const shotHtml = `<div class="shotwrap"><div class="zoom" style="zoom:${shotZoom}"></div><p class="shotnote">${esc(text.shot)}</p></div>`;
  document.body.innerHTML = layout === 'portrait'
    ? `<div class="card portrait">${brand}${copy}${shotHtml}${reach}</div>`
    : `<div class="card landscape"><div class="left">${brand}${copy}${reach}</div>${shotHtml}</div>`;
  const zoomBox = document.querySelector('.zoom');
  zoomBox.appendChild(shot);
  // Fit the shot: the largest zoom (up to shotZoom) at which neither the shot
  // nor the address block runs past the card's bottom padding or right edge.
  const card = document.querySelector('.card');
  const pad = parseFloat(getComputedStyle(card).paddingBottom);
  const limitB = card.getBoundingClientRect().bottom - pad;
  const limitR = card.getBoundingClientRect().right - parseFloat(getComputedStyle(card).paddingRight);
  const fits = () => [...card.querySelectorAll('.shotwrap, .reach')].every(
    (e) => e.getBoundingClientRect().bottom <= limitB + 0.5) && shot.getBoundingClientRect().right <= limitR + 0.5;
  let z = shotZoom;
  zoomBox.style.zoom = z;
  while (!fits() && z > 0.5) { z -= 0.01; zoomBox.style.zoom = z; }
  return Math.round(z * 100) / 100;
}
"""


def main() -> int:
    if not (FRONTEND / "dist" / "index.html").exists():
        print("dist/ is missing: run `npm run build` first", file=sys.stderr)
        return 1
    port = free_port()
    server = subprocess.Popen(["node", "scripts/preview.mjs", str(port)], cwd=FRONTEND,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(1.5)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            for lang, text in LANGS.items():
                url = SITE + text["path"]
                shown = url.removeprefix("https://").rstrip("/")
                for layout, (w, h) in SIZES.items():
                    # bypass_csp: the site's CSP rightly forbids inline styles,
                    # and the card layout is one. Only this local render is
                    # affected; the served headers are unchanged.
                    ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                              color_scheme="dark", bypass_csp=True)
                    page = ctx.new_page()
                    page.goto(f"http://127.0.0.1:{port}{text['path']}", wait_until="networkidle")
                    page.evaluate("document.fonts.ready.then(() => true)")
                    # The shot is laid out at its home-page width (about 520px)
                    # and zoomed to fill the card's column.
                    zoom = page.evaluate(BUILD, [layout, {**text, "css": CSS}, qr_data_uri(url), shown, 1.8])
                    overflow = page.evaluate(
                        "(() => { const c = document.querySelector('.card');"
                        " return [...c.querySelectorAll('.shotwrap, .reach, h1')]"
                        ".filter(e => e.getBoundingClientRect().bottom > c.getBoundingClientRect().bottom + 1)"
                        ".map(e => e.className || e.tagName); })()")
                    out = PUBLIC / text["out"] / f"journal-atlas-{layout}.png"
                    out.parent.mkdir(parents=True, exist_ok=True)
                    page.locator(".card").screenshot(path=str(out))
                    print(f"{out.relative_to(FRONTEND)}  {out.stat().st_size} bytes  shot zoom {zoom}"
                          + (f"  OVERFLOW: {overflow}" if overflow else ""))
                    ctx.close()
            browser.close()
    finally:
        server.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
