"""Exercise the public site in Edge. Test-only dependency: Python playwright."""
from http.server import ThreadingHTTPServer
from threading import Thread

from playwright.sync_api import sync_playwright
from preview import PAGES, PREFIX, Preview
from releases import latest


def exercise(browser, base):
    errors = []
    page = browser.new_page()
    page.on("pageerror", lambda error: errors.append(str(error)))
    release = latest()
    api = "https://api.github.com/**"
    fake = {"tag_name": release["tag"], "assets": [{"name": release["name"], "download_count": 42}]}
    page.route(api, lambda route: route.fulfill(json=fake))
    for width in (360, 390, 768, 1024, 1280, 1440, 1920, 2560):
        page.set_viewport_size({"width": width, "height": 900})
        for name in PAGES:
            response = page.goto(base + name + ".html")
            assert response.status == 200
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (name, width)
            assert page.locator("h1").count() == 1
            assert page.locator("img:not([loading=lazy])").evaluate_all(
                "imgs => imgs.every(i => i.complete && i.naturalWidth > 0)"), (name, width)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base)
    page.locator(".mobile-menu summary").click()
    assert page.get_by_role("navigation", name="移动主导航").is_visible()
    page.keyboard.press("Escape")
    assert not page.get_by_role("navigation", name="移动主导航").is_visible()
    page.get_by_role("button", name="预览工作日志").click()
    assert "worklog" in page.locator("[data-full]").get_attribute("href")
    page.locator(".theme-toggle").click()
    theme = page.locator("html").get_attribute("data-theme")
    page.reload()
    assert page.locator("html").get_attribute("data-theme") == theme
    for name, query in (("help", "远程"), ("changelog", release["tag"])):
        page.goto(base + name + ".html")
        search = page.locator("[data-search]")
        search.fill(query)
        assert page.locator("[data-search-item]:visible").count() >= 1
        search.fill("missing-term-998")
        assert page.locator("[data-search-item]:visible").count() == 0
        assert "没有匹配" in page.locator("[data-search-status]").inner_text()
        if name == "help":
            page.locator(".help-nav a").first.click()
            assert page.locator("#start").is_visible()
    page.goto(base + "feedback.html")
    page.locator("#feedback-form button").click()
    assert page.locator("#subject:invalid").count() == 1
    page.locator("#subject").fill("布局 & 显示")
    page.locator("#description").fill("窗口缩小后希望保留搜索框。")
    page.locator("#feedback-form button").click()
    assert page.locator("#draft-actions").is_visible()
    assert "%26" in page.locator("#draft-email").get_attribute("href")
    page.locator("#subject").fill("修订标题")
    assert page.locator("#draft-actions").is_hidden()
    page.goto(base + "download.html")
    assert "42" in page.locator("[data-count]").inner_text()
    page.locator("main summary").click()
    page.evaluate("Object.defineProperty(navigator, 'clipboard', {value: undefined, configurable: true})")
    page.locator("[data-copy]").click()
    page.get_by_text("命令已选中", exact=False).wait_for()
    for mode in ("offline", "missing", "limit"):
        page.evaluate("sessionStorage.clear()")
        page.unroute(api)
        def handle(route):
            if mode == "offline":
                route.abort()
            elif mode == "limit":
                route.fulfill(status=403)
            else:
                route.fulfill(json={"assets": []})
        page.route(api, handle)
        page.reload()
        page.get_by_text("下载统计暂不可用", exact=False).wait_for()
        assert page.locator("a[download]").get_attribute("href") == release["url"]
    assert page.goto(base + "missing/deep/link").status == 404
    page.get_by_role("link", name="返回首页").click()
    assert page.locator("[data-gallery]").is_visible()
    assert not errors, errors
    page.close()
    plain = browser.new_context(java_script_enabled=False, viewport={"width": 360, "height": 760})
    page = plain.new_page()
    page.goto(base)
    assert page.locator(".primary-download").is_visible()
    page.locator(".mobile-menu summary").click()
    assert page.get_by_role("navigation", name="移动主导航").is_visible()
    page.goto(base + "feedback.html")
    assert page.locator('main a[href^="mailto:"]').last.is_visible()
    plain.close()


if __name__ == "__main__":
    with ThreadingHTTPServer(("127.0.0.1", 0), Preview) as server, sync_playwright() as playwright:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = playwright.chromium.launch(channel="msedge")
        try:
            exercise(browser, f"http://127.0.0.1:{server.server_port}{PREFIX}")
            print(f"PASS: {len(PAGES)} pages x 8 widths and interactive paths, Edge {browser.version}")
        finally:
            browser.close()
            server.shutdown()
