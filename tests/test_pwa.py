"""Browser smoke test. Requires Python Playwright and Chromium (see README)."""
import functools
import http.server
import json
import os
from pathlib import Path
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

handler = functools.partial(QuietHandler, directory=str(ROOT))
with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile, sync_playwright() as playwright:
        kwargs = {"executable_path": os.environ["CHROME_PATH"]} if os.environ.get("CHROME_PATH") else {}
        # Perfil normal: los contextos temporales cuentan como incógnito y Chromium
        # informa "in-incognito" en lugar de evaluar la instalabilidad real.
        context = playwright.chromium.launch_persistent_context(
            profile, viewport={"width":390, "height":844}, is_mobile=True,
            has_touch=True, color_scheme="light", reduced_motion="reduce", **kwargs)
        page = context.new_page()
        page.set_default_timeout(7000)
        errors, external = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda event: errors.append(event.text) if event.type == "error" else None)
        page.on("request", lambda req: external.append(req.url) if not req.url.startswith(url) and req.url.startswith("http") else None)
        page.goto(url)
        expect(page.locator(".mopt")).to_have_count(9)
        page.evaluate("navigator.serviceWorker.ready")
        page.wait_for_function("() => navigator.serviceWorker.controller !== null")
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.fonts.check('400 16px Inter Tight')") 
        manifest = context.request.get(url+"manifest.webmanifest").json()
        assert manifest["display"] == "standalone"
        cache_urls = page.evaluate("async () => {const k = (await caches.keys()).find(k => k.startsWith('gota-pwa:')); return (await (await caches.open(k)).keys()).map(r=>r.url)}")
        assert url+"index.html" in cache_urls
        for icon in manifest["icons"]:
            assert url+icon["src"] in cache_urls
        cdp = context.new_cdp_session(page)
        result = cdp.send("Page.getInstallabilityErrors")
        assert result["installabilityErrors"] == [], result
        print(f"Chrome: manifest instalable; {len(cache_urls)} recursos en caché.")
        if os.environ.get("GOTA_SCREENSHOT_DIR"):
            page.screenshot(path=os.path.join(os.environ["GOTA_SCREENSHOT_DIR"],"gota-metodos.png"))
        page.locator('.mopt[data-v="v60"]').click()
        expect(page.locator("#hero")).to_be_visible()
        expect(page.locator("#h-sr")).to_contain_text("ml de agua")
        coffee = page.get_by_role("slider", name="Café en gramos")
        ratio = page.get_by_role("slider", name="Ratio de agua por gramo de café")
        page.locator("#tab-inter").click(); expect(ratio).to_be_visible()
        coffee.press("End"); ratio.press("Home")
        expect(coffee).to_have_attribute("aria-valuenow","40")
        coffee.press("ArrowLeft")
        expect(coffee).to_have_attribute("aria-valuenow","39.9")
        page.locator("#tgo").click()
        expect(page.locator("#clock")).not_to_have_text("0:00", timeout=5000)
        page.locator("#tgo").click()
        page.locator("#tbtn").click()
        expect(page.locator("html")).to_have_attribute("data-theme","dark")
        context.set_offline(True)
        page.reload()
        expect(page.locator("#mname")).to_have_text("V60")
        expect(coffee).to_have_attribute("aria-valuenow","39.9")
        expect(page.locator("html")).to_have_attribute("data-theme","dark")
        page.evaluate("document.fonts.ready")
        assert page.evaluate("document.fonts.check('400 16px Inter Tight')") 
        page.locator("#tgo").click()
        expect(page.locator("#clock")).not_to_have_text("0:00", timeout=5000)
        page.locator("#tgo").click()
        page.locator("#tab-inter").click()
        expect(page.locator("#tab-inter")).to_have_attribute("aria-selected","true")
        page.locator("#tab-adv").click()
        expect(page.locator("#tab-adv")).to_have_attribute("aria-selected","true")
        page.locator('.mbar button[data-act="metodo"]').click()
        expect(page.locator(".mopt")).to_have_count(9)
        for method in ["v60","aero","prensa","origami","chemex","kalita","b75","melitta","cold"]:
            page.locator(f'.mopt[data-v="{method}"]').click()
            page.locator("#tab-simple").click()
            expect(page.locator("#hero")).to_be_visible()
            expect(page.locator("#h-sr")).to_contain_text("ml")
            page.locator('.mbar button[data-act="metodo"]').click()
        page.locator('.mopt[data-v="b75"]').click()
        page.locator("#tab-simple").click()
        expect(page.locator("#mname")).to_contain_text("Timemore B75")
        if os.environ.get("GOTA_SCREENSHOT_DIR"):
            page.screenshot(path=os.path.join(os.environ["GOTA_SCREENSHOT_DIR"],"gota-offline.png"))
        fresh = context.new_page()
        fresh.goto(url+"?offline=1")
        expect(fresh.locator("#mname")).to_contain_text("Timemore B75")
        assert not external, external
        assert not errors, errors
        print("Offline: recarga, nueva pestaña, 9 métodos, 3 niveles, reglas, tema, persistencia y temporizador OK.")
        print("Sin errores de JavaScript/CSP ni solicitudes externas de la aplicación.")
        context.close()
