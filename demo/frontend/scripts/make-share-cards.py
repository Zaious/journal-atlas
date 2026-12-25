"""Draw the downloadable share cards: the hero's headline and product shot,
the site address and a QR code, per language, in two sizes. Run after
`npm run build`; the outputs are committed under
public/share/ (English) and public/zh-hant/share/ (zh-Hant).

Also draws the two pictures GitHub shows, under docs/media/ so the site does
not ship them: the README hero (the product shot alone, per language) and the
repository's social preview (English, uploaded by hand in Settings). Neither
carries the QR code or the address: whoever sees them already has the link.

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
DOCS_MEDIA = FRONTEND.parent.parent / "docs" / "media"
SITE = "https://journal-atlas.chroniclecore.com"
SAMPLE = json.loads((FRONTEND / "src" / "sample" / "screening-sample.json").read_text(encoding="utf-8"))

LANGS = {
    "en": {
        "path": "/",
        "out": "share",
        "badge": "Research prototype · AI-assisted",
        "scan": "Scan, or type the address. No\u00a0sign-up, nothing to install.",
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

# layout, viewport, device scale, {language: output file}. The README shows the
# hero at 800px, so it is drawn at twice that; 1280x640 is GitHub's own size.
GITHUB = [
    ("readme", (800, 700), 2, {"en": "readme-hero.png", "zh-hant": "readme-hero.zh-Hant.png"}),
    ("preview", (1280, 640), 1, {"en": "social-preview.png"}),
]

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
/* The page's shadow is mixed from the text colour, which glows on a dark card. */
.shotwrap .shot-window { margin: 0; box-shadow: 0 24px 48px -24px rgb(0 0 0 / .7); }
.shotnote { margin: 10px 0 0; font-size: 15px; color: var(--muted, #9f9ab3); }
.reach { display: flex; align-items: center; gap: 28px; }
.qr { background: #fff; border-radius: 14px; padding: 12px; flex: none; }
.qr img { display: block; image-rendering: pixelated; }
.url { margin: 0; font-weight: 700; color: #fff; white-space: nowrap; line-height: 1.2; }
.scan { margin: 8px 0 0; color: var(--muted, #b9b4cc); line-height: 1.45; text-wrap: balance; }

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
.landscape:lang(zh-Hant) h1 { font-size: 42px; }
.landscape .sub { font-size: 19px; }
.landscape .reach { margin-top: auto; gap: 20px; }
.landscape .qr { padding: 8px; border-radius: 10px; }
.landscape .qr img { width: 132px; height: 132px; }
.landscape .url { font-size: 19px; }
.landscape .scan { font-size: 16px; }
.landscape .shotwrap { flex: 1; min-width: 0; align-self: center; }

/* Chinese has no spaces to break at, so a line would split a word in two. */
.card:lang(zh-Hant) :is(.sub, .scan, .shotnote, .shot-query) { word-break: keep-all; overflow-wrap: anywhere; }
.shotnote .date { white-space: nowrap; }

.readme { width: 800px; border-left: 0; padding: 20px; }
.readme .shotwrap { flex: 1; min-width: 0; }

.preview { width: 1280px; height: 640px; padding: 48px 56px 48px 54px; gap: 34px; }
.preview .left { width: 534px; flex: none; display: flex; flex-direction: column; gap: 26px; }
.preview .brand { gap: 20px; }
.preview .brand img { width: 76px; height: 76px; }
.preview .brand b { font-size: 58px; line-height: 1; }
.preview .kicker { font-size: 24px; }
.preview h1 { font-size: 43px; margin-top: auto; white-space: nowrap; }
.preview .badge { align-self: flex-start; margin-bottom: auto; font-size: 20px; font-weight: 600; color: var(--accent-text);
                  border: 1px solid var(--accent-line); border-radius: 999px; padding: 6px 18px; }
.preview .shotwrap { flex: 1; min-width: 0; align-self: center; }
/* Feeds show the preview at about half size or less, so nothing in the shot is
   smaller than 20px; the topic rows and the note give up their room for that. */
.preview :is(.shot-topics, .shotnote) { display: none; }
.preview .shot-body { padding: 18px 20px 10px; }
.preview .shot-query { font-size: 20px; line-height: 1.4; padding: 12px 16px; margin-bottom: 10px; }
.preview :is(.shot-query-label, .shot-rank, .shot-of, .shot-coverage, .tier-badge) { font-size: 20px; }
.preview .shot-name { font-size: 22px; line-height: 1.3; }
.preview .shot-score { font-size: 24px; margin-left: auto; }
.preview .shot-card { padding: 10px 0; }
.preview .shot-meta { margin: 8px 0 0 24px; }
.preview .shot-meter { width: 76px; height: 9px; }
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


BUILD = r"""
([layout, text, qr, url, shotZoom]) => {
  const hero = document.querySelector('.hero');
  const kicker = hero.querySelector('.hero-kicker').textContent;
  const title = hero.querySelector('h1').textContent;
  // Break the headline after its first comma, as the home page's wide layout does.
  const cut = title.search(/[，,]/);
  const titleHtml = (s) => cut < 0 ? s : s.slice(0, cut + 1) + '<br>' + s.slice(cut + 1).trimStart();
  // Keep the name on one line, and in Chinese with the words it is the subject of.
  const sub = hero.querySelector('.hero-sub').textContent.replace(/Journal Atlas( (?=[\u4e00-\u9fff]))?/, (m, space) =>
    'Journal\u00a0Atlas' + (space ? '\u00a0' : ''));
  const shot = document.querySelector('.hero-shot .shot-window').cloneNode(true);
  // A number stays with the word it counts (9,500 words, 9,500 字).
  const query = shot.querySelector('.shot-query').lastChild;
  query.textContent = query.textContent.replace(/(\d) (?=[\u4e00-\u9fffa-z])/g, '$1\u00a0');
  // In the preview the score sits on the row below, so a long name keeps to one line.
  if (layout === 'preview') for (const c of shot.querySelectorAll('.shot-card'))
    c.querySelector('.shot-meta').appendChild(c.querySelector('.shot-score'));
  document.documentElement.dataset.theme = 'dark';
  const style = document.createElement('style');
  style.textContent = text.css;
  document.head.appendChild(style);
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const brand = `<div class="brand"><img src="/favicon.svg" alt=""><b>Journal Atlas</b><span>${esc(text.badge)}</span></div>`;
  const reach = `<div class="reach"><div class="qr"><img src="${qr}" alt=""></div>
      <div><p class="url">${esc(url)}</p><p class="scan">${esc(text.scan)}</p></div></div>`;
  const copy = `<p class="kicker">${esc(kicker)}</p><h1>${titleHtml(esc(title))}</h1><p class="sub">${esc(sub)}</p>`;
  const note = esc(text.shot).replace(/\d{4}-\d{2}-\d{2}/, '<span class="date">$&</span>');
  const shotHtml = `<div class="shotwrap"><div class="zoom" style="zoom:${shotZoom}"></div><p class="shotnote">${note}</p></div>`;
  const plainBrand = `<div class="brand"><img src="/favicon.svg" alt=""><b>Journal Atlas</b></div>`;
  document.body.innerHTML = {
    portrait: `<div class="card portrait">${brand}${copy}${shotHtml}${reach}</div>`,
    landscape: `<div class="card landscape"><div class="left">${brand}${copy}${reach}</div>${shotHtml}</div>`,
    preview: `<div class="card preview"><div class="left">${plainBrand}<p class="kicker">${esc(kicker)}</p>
      <h1>${titleHtml(esc(title))}</h1><span class="badge">${esc(text.badge)}</span></div>${shotHtml}</div>`,
    readme: `<div class="card readme"><div class="shotwrap"><div class="zoom"></div></div></div>`,
  }[layout];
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
  // The README hero is the shot at its own size, and the preview sets its own
  // type sizes: neither is zoomed.
  if (layout === 'readme' || layout === 'preview') return zoomBox.style.zoom = 1;
  let z = shotZoom;
  zoomBox.style.zoom = z;
  while (!fits() && z > 0.5) { z -= 0.01; zoomBox.style.zoom = z; }
  return Math.round(z * 100) / 100;
}
"""


def draw(browser, port: int, lang: str, layout: str, size: tuple[int, int], scale: int, out: Path) -> None:
    text = LANGS[lang]
    url = SITE + text["path"]
    shown = url.removeprefix("https://").rstrip("/")
    # bypass_csp: the site's CSP rightly forbids inline styles, and the card
    # layout is one. Only this local render is affected; the served headers
    # are unchanged.
    ctx = browser.new_context(viewport={"width": size[0], "height": size[1]}, device_scale_factor=scale,
                              color_scheme="dark", bypass_csp=True)
    page = ctx.new_page()
    page.goto(f"http://127.0.0.1:{port}{text['path']}", wait_until="networkidle")
    page.evaluate("document.fonts.ready.then(() => true)")
    # The shot is laid out at its home-page width (about 520px) and zoomed to
    # fill the card's column.
    zoom = page.evaluate(BUILD, [layout, {**text, "css": CSS}, qr_data_uri(url), shown, 1.8])
    overflow = page.evaluate(
        "(() => { const c = document.querySelector('.card');"
        " return [...c.querySelectorAll('.shotwrap, .reach, h1')]"
        ".filter(e => e.getBoundingClientRect().bottom > c.getBoundingClientRect().bottom + 1)"
        ".map(e => e.className || e.tagName); })()")
    out.parent.mkdir(parents=True, exist_ok=True)
    page.locator(".card").screenshot(path=str(out))
    print(f"{out.relative_to(FRONTEND.parent.parent).as_posix()}  {out.stat().st_size} bytes  shot zoom {zoom}"
          + (f"  OVERFLOW: {overflow}" if overflow else ""))
    ctx.close()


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
                for layout, size in SIZES.items():
                    draw(browser, port, lang, layout, size, 1, PUBLIC / text["out"] / f"journal-atlas-{layout}.png")
            for layout, size, scale, files in GITHUB:
                for lang, name in files.items():
                    draw(browser, port, lang, layout, size, scale, DOCS_MEDIA / name)
            browser.close()
    finally:
        server.terminate()
    return 0


if __name__ == "__main__":
    sys.exit(main())
