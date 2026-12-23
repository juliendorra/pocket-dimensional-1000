"""Export the four-sheet reference. Requires Chromium and Python Playwright."""
from base64 import b64encode
from pathlib import Path
import re
import shutil
import sys

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent


def inline_image(match):
    png = (HERE / match[1]).read_bytes()
    return 'src="data:image/png;base64,' + b64encode(png).decode('ascii') + '"'


def export(destination):
    document = re.sub(r'src="(figures/[a-z-]+\.png)"', inline_image,
                      (HERE / 'RC1.html').read_text(encoding='utf-8'))
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
        page = browser.new_page()
        page.set_content(document)
        assert page.evaluate('document.images.length === 5 && [...document.images].every(i => i.naturalWidth === 320)')
        for width in (320, 390, 650, 651, 820):
            page.set_viewport_size(dict(width=width, height=800))
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        page.emulate_media(media='print')
        gaps = page.evaluate('''[...document.querySelectorAll('article')].map(a =>
            a.getBoundingClientRect().bottom - a.querySelector('footer').getBoundingClientRect().bottom)''')
        print('Space below each footer (px)', gaps)
        assert len(gaps) == 4 and min(gaps) >= 38, 'Content too tall for A4'
        destination.mkdir(exist_ok=True, parents=True)
        stem = destination / 'PD1000-RC1-Reference'
        page.pdf(path=stem.with_suffix('.pdf'), print_background=True, prefer_css_page_size=True)
        stem.with_suffix('.html').write_text(document, encoding='utf-8')
        browser.close()


if __name__ == '__main__':
    export(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE.parents[1] / 'out' / 'reference')
