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
        context.add_init_script("localStorage.setItem('gota-bienvenida', '1')")
        page = context.new_page()
        page.set_default_timeout(7000)
        errors, external = [], []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("console", lambda event: errors.append(event.text) if event.type == "error" else None)
        page.on("request", lambda req: external.append(req.url) if not req.url.startswith(url) and req.url.startswith("http") else None)
        page.goto(url)
        expect(page.locator("#b-preparar")).to_be_visible()
        page.evaluate("navigator.serviceWorker.ready")
        page.wait_for_function("() => navigator.serviceWorker.controller !== null")
        page.evaluate("document.fonts.load('400 16px Inter Tight')")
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
        def tap(sel):
            page.wait_for_timeout(320)
            page.locator(sel).click()

        tap("#b-preparar"); tap(".mitem[data-v=v60]"); tap("#tab-inter")
        coffee = page.get_by_role("slider", name="Café en gramos")
        ratio = page.get_by_role("slider", name="Ratio de agua por gramo de café")
        expect(ratio).to_be_visible()
        coffee.press("End"); ratio.press("Home")
        expect(coffee).to_have_attribute("aria-valuenow","40")
        coffee.press("ArrowLeft")
        expect(coffee).to_have_attribute("aria-valuenow","39.9")
        context.set_offline(True)
        page.reload()
        expect(page.locator("#u-nom")).to_have_text("V60")
        page.evaluate("document.fonts.load('400 16px Inter Tight')")
        assert page.evaluate("document.fonts.check('400 16px Inter Tight')")
        tap("#b-ultimo")
        expect(page.locator("#s-receta")).to_be_visible()
        tap("#b-empezar")
        page.locator("#cuenta").click()
        expect(page.locator("#br-reloj")).not_to_have_text("0:00", timeout=5000)
        fresh = context.new_page()
        fresh.goto(url+"?offline=1")
        expect(fresh.locator("#u-info")).to_contain_text("39,9 g")
        if os.environ.get("GOTA_SCREENSHOT_DIR"):
            fresh.screenshot(path=os.path.join(os.environ["GOTA_SCREENSHOT_DIR"],"gota-offline.png"))
        assert not external, external
        assert not errors, errors
        print("Offline: recarga, nueva pestaña, reglas, persistencia y temporizador OK.")
        print("Sin errores de JavaScript/CSP ni solicitudes externas de la aplicación.")
        context.close()
