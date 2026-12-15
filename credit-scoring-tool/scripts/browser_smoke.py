"""Optional real-browser integration test. Install playwright and its Chromium first."""
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


def main():
    if "--in-process" in sys.argv:
        # Browser renders local assets; fetch calls go to the actual ASGI app,
        # avoiding network navigation in restricted development environments.
        with tempfile.TemporaryDirectory() as temp:
            os.environ["JWT_SECRET"] = secrets.token_urlsafe(48)
            os.environ["DATABASE_URL"] = f"sqlite:///{Path(temp, 'test.db').as_posix()}"
            sys.path.insert(0, str(ROOT))
            from fastapi.testclient import TestClient
            from main import app
            with TestClient(app) as client:
                run_browser(None, client)
        return
    with tempfile.TemporaryDirectory() as temp, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        base = f"http://127.0.0.1:{port}"
        env = dict(os.environ, JWT_SECRET=secrets.token_urlsafe(48),
                   DATABASE_URL=f"sqlite:///{Path(temp, 'test.db').as_posix()}")
        with subprocess.Popen([sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", str(port)], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as server:
            try:
                for _ in range(100):
                    if server.poll() is not None:
                        raise RuntimeError("FastAPI exited before startup")
                    try:
                        with urlopen(base + "/health", timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise RuntimeError("Server did not start")
                run_browser(base)
            finally:
                server.terminate()


def run_browser(base, client=None):
    with sync_playwright() as p:
        executable = os.getenv("CHROMIUM_PATH")
        browser = p.chromium.launch(**({"executable_path": executable} if executable else {}))
        page = browser.new_page(viewport={"width": 1440, "height": 1050})
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "Content Security Policy" in m.text else None)
        password = "test-password-123"
        screenshot = os.getenv("SCREENSHOT_DIR")
        def capture(name):
            if screenshot:
                page.screenshot(path=str(Path(screenshot, name)), full_page=True, animations="disabled")
        def register(email):
            page.locator("#register-tab").click()
            page.locator("#email").fill(email)
            page.locator("#password").fill(password)
            page.locator("#auth-submit").click()
            expect(page.locator("#auth-message")).to_contain_text("Account created")
        def login(email, value=password):
            page.locator("#email").fill(email)
            page.locator("#password").fill(value)
            page.locator("#auth-submit").click()
        def ready():
            expect(page.locator("#refresh-history")).to_be_enabled()
        expired = False
        def request(path, options):
            if expired and path.startswith("/history"):
                return {"status": 401, "body": '{"detail":"Invalid token"}'}
            response = client.request(options.get("method", "GET"), path,
                                      headers=options.get("headers"), content=options.get("body"))
            return {"status": response.status_code, "body": response.text}
        def load():
            if client is None:
                page.goto(base)
            else:
                # Inline the locally served assets in the blank test document only.
                html = client.get("/").text.replace('<link rel="stylesheet" href="/static/styles.css">', "").replace('<script src="/static/app.js" defer></script>', "")
                page.set_content(html)
                page.add_style_tag(content=client.get("/static/styles.css").text)
                page.evaluate("() => {window.fetch = async (path, opts) => {const r = await window.testRequest(path, opts); return new Response(r.body, {status:r.status});};}")
                page.add_script_tag(content=client.get("/static/app.js").text)
        if client is not None:
            page.expose_function("testRequest", request)
        load()
        capture("credit-login.png")
        register("demo@example.com")
        login("demo@example.com", "wrong-password")
        expect(page.locator("#auth-message")).to_contain_text("Invalid credentials")
        login("demo@example.com")
        expect(page.locator("#dashboard-view")).to_be_visible()
        ready()
        expect(page.locator("#history-empty")).to_be_visible()
        page.locator("#load-example").click()
        page.locator("#calculate").click()
        expect(page.locator("#score-number")).to_have_text("908")
        expect(page.locator("#score-band")).to_have_text("Excellent")
        expect(page.locator("#comparison-rule")).to_have_text("908 · Excellent")
        expect(page.locator("#comparison-ml")).to_have_text("6.7%")
        expect(page.locator("#history-rows tr")).to_have_count(1)
        ready()
        page.locator("#missedPayments12m").fill("3")
        page.locator("#calculate").click()
        expect(page.locator("#history-rows tr")).to_have_count(2)
        expect(page.locator("#trend svg")).to_be_visible()
        assert float(page.locator("#comparison-ml").inner_text().rstrip("%")) > 6.7
        ready()
        page.locator("#load-example").click()
        page.locator("#calculate").click()
        expect(page.locator("#history-rows tr")).to_have_count(3)
        ready()
        page.evaluate("window.scrollTo(0,0)")
        capture("credit-dashboard.png")
        page.set_viewport_size({"width":390,"height":844})
        assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), "Mobile page overflows"
        capture("credit-mobile.png")
        page.locator("#logout").click()
        expect(page.locator("#auth-view")).to_be_visible()
        expect(page.locator("#history-rows tr")).to_have_count(0)
        register("second@example.com")
        login("second@example.com")
        expect(page.locator("#dashboard-view")).to_be_visible()
        ready()
        expect(page.locator("#history-empty")).to_be_visible()
        expect(page.locator("#score-number")).to_have_text("—")
        expect(page.locator("#comparison-ml")).to_have_text("—")
        page.locator("#logout").click()
        login("demo@example.com")
        expect(page.locator("#history-rows tr")).to_have_count(3)
        ready()
        # Simulate the server rejecting an expired access token.
        if client is None:
            page.route("**/history?limit=20", lambda route: route.fulfill(status=401, json={"detail":"Invalid token"}))
        else:
            expired = True
        page.locator("#refresh-history").click()
        expect(page.locator("#auth-message")).to_contain_text("session has expired")
        expect(page.locator("#history-rows tr")).to_have_count(0)
        if client is None:
            page.unroute("**/history?limit=20")
        else:
            expired = False
        login("demo@example.com")
        expect(page.locator("#history-rows tr")).to_have_count(3)
        if client is None:
            page.reload()
            expect(page.locator("#auth-view")).to_be_visible()
        else:
            # A new document has no in-memory token.
            page.goto("about:blank")
            load()
            expect(page.locator("#auth-view")).to_be_visible()
        assert not errors, errors
        browser.close()
        print("Browser smoke test passed: registration, login failure/success, scoring, trend, history persistence, logout, account isolation, expired session, reload, mobile overflow, JS error checks.")


if __name__ == "__main__":
    main()
