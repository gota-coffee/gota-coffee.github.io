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
            page.evaluate("async () => (await navigator.serviceWorker.getRegistration()).update()")
            page.wait_for_function("async () => !!(await navigator.serviceWorker.getRegistration()).waiting")
            page.reload()
            expect(page.locator('meta[name="test-release"]')).to_have_count(0)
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
            browser.close()
