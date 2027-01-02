"""Verify a new service worker waits for the old app clients to close."""
import functools
import http.server
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as temp:
    site = Path(temp) / "gota"
    shutil.copytree(ROOT, site, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    handler = functools.partial(QuietHandler, directory=temp)
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/gota/"
        with sync_playwright() as p:
            kwargs = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
            browser = p.chromium.launch(**kwargs)
            context = browser.new_context(reduced_motion="reduce")
            page = context.new_page(); page.goto(url)
            page.evaluate("navigator.serviceWorker.ready")
            page.wait_for_function("() => navigator.serviceWorker.controller !== null")
            old_cache = page.evaluate("async () => (await caches.keys())[0]")
            # Build a new version in the temporary copy, never in the real project.
            html = site / "index.html"
            html.write_text(html.read_text().replace("</head>", '<meta name="test-release" content="v2"></head>'))
            subprocess.run([sys.executable, str(site / "scripts/update_pwa.py")], check=True)
            expect(page.locator("#aviso-version")).to_be_hidden()
            page.evaluate("async () => (await navigator.serviceWorker.getRegistration()).update()")
            page.wait_for_function("async () => !!(await navigator.serviceWorker.getRegistration()).waiting")
            page.locator("#b-saltar").click()
            expect(page.locator("#b-actualizar")).to_be_visible()
            page.reload()
            expect(page.locator('meta[name="test-release"]')).to_have_count(0)
            expect(page.locator("#b-actualizar")).to_be_visible()
            for w, h in ((320, 568), (390, 844), (667, 375), (844, 390), (820, 1180), (1180, 820)):
                page.set_viewport_size({"width": w, "height": h})
                cajas = [page.locator(x).bounding_box() for x in (".home h1", "#aviso-version", "#b-preparar", "#tabbar")]
                assert all(c["x"] >= 0 and c["y"] >= 0 and c["x"] + c["width"] <= w and c["y"] + c["height"] <= h for c in cajas), (w, h, cajas)
                for i, a in enumerate(cajas):
                    for b in cajas[i + 1:]:
                        assert min(a["x"] + a["width"], b["x"] + b["width"]) - max(a["x"], b["x"]) <= 1 or min(a["y"] + a["height"], b["y"] + b["height"]) - max(a["y"], b["y"]) <= 1, (w, h, a, b)
            assert old_cache in page.evaluate("caches.keys()")
            page.close()
            # Use a page outside the worker scope to observe activation without
            # keeping any Gota clients alive.
            observer = context.new_page(); observer.goto(url.replace("/gota/", "/"))
            observer.wait_for_function("(old) => caches.keys().then(keys => !keys.includes(old))", arg=old_cache)
            context.set_offline(True)
            observer.goto(url)
            expect(observer.locator('meta[name="test-release"]')).to_have_attribute("content", "v2")
            print("Actualización: versión anterior intacta mientras estaba abierta; nueva versión activa offline tras cerrar.")

            # Con la app abierta: «Actualizar» cambia la versión y conserva lo guardado.
            context.set_offline(False)
            page = observer; page.evaluate("localStorage.setItem('gota-prueba', 'sigue')")
            html.write_text(html.read_text().replace('content="v2"', 'content="v3"'))
            subprocess.run([sys.executable, str(site / "scripts/update_pwa.py")], check=True)
            page.reload()
            expect(page.locator('meta[name="test-release"]')).to_have_attribute("content", "v2")
            page.locator("#b-actualizar").click()
            expect(page.locator('meta[name="test-release"]')).to_have_attribute("content", "v3")
            expect(page.locator("#aviso-version")).to_be_hidden()
            assert page.evaluate("localStorage.getItem('gota-prueba')") == "sigue"
            print("Aviso de versión nueva: aparece en Inicio, actualiza al tocar y conserva los datos.")
            browser.close()
