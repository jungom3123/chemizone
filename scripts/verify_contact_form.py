"""Exercise inquiry types, consent, validation and previews in a local browser.

Run: python scripts/verify_contact_form.py
Requires Playwright with Chromium. Starts and stops its own local HTTP server.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import quote

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "production_artifacts" / "contact-qa"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def verify(browser, origin):
    errors, alerts, submissions = [], [], []
    page = browser.new_page(viewport={"width": 1440, "height": 1000})
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("request", lambda request: submissions.append(request.url)
            if request.method == "POST" else None)

    def accept_alert(dialog):
        alerts.append(dialog.message)
        dialog.accept()

    page.on("dialog", accept_alert)
    # Avoid a remote font request making this local regression test network-dependent.
    page.route("https://cdn.jsdelivr.net/**", lambda route: route.abort())
    product = 'APP101 <img src=x onerror="alert(1)">'
    page.goto(origin + "/contact.html?product=" + quote(product))
    submit = page.locator("#inquiry-submit-btn")
    consent = page.locator("#inquiry-privacy-consent")
    preview = page.locator("#inquiry-preview-modal")

    expect(submit).to_be_enabled()
    expect(consent).not_to_be_checked()
    expect(page.locator(".inquiry-fields:visible")).to_have_count(0)
    expect(page.locator("#inquiry-product")).to_have_value(product)

    def check_consent_notice():
        notice = page.locator('#privacy-consent-modal')
        expect(notice).to_be_visible()
        expect(notice).to_contain_text('동의에 체크해야')
        notice.locator('[data-close-modal]').click()
        expect(consent).to_be_focused()

    # Consent notice takes priority even when other required fields are empty.
    submit.click()
    check_consent_notice()
    expect(consent).to_be_focused()
    expect(preview).to_have_count(0)
    page.locator("#inquiry-email").press("Enter")
    check_consent_notice()
    expect(consent).to_be_focused()

    consent.check()
    submit.click()
    expect(page.locator("#inquiry-type-quote")).to_be_focused()
    expect(page.locator("#inquiry-type-error")).to_be_visible()
    page.locator("#inquiry-type-quote").check()
    expect(page.locator('[data-inquiry-type="quote"]')).to_be_visible()
    expect(page.locator("#inquiry-sample-material")).to_be_disabled()
    expect(page.locator("#inquiry-technical-material")).to_be_disabled()
    page.locator("#inquiry-name").fill("   ")
    page.locator("#inquiry-email").fill("qa@example.com")
    page.locator("#inquiry-message").fill("검토 요청드립니다.\n추가 안내를 부탁드립니다.")
    submit.click()
    expect(page.locator("#inquiry-name")).to_be_focused()
    page.locator("#inquiry-name").fill("테스트 담당자")
    page.locator("#inquiry-email").fill("invalid-email")
    submit.click()
    expect(page.locator("#inquiry-email")).to_be_focused()
    page.locator("#inquiry-email").fill("qa@example.com")
    submit.click()
    expect(page.locator("#inquiry-quantity")).to_be_focused()
    page.locator("#inquiry-quantity").fill("100 kg")
    submit.click()
    expect(page.locator("#inquiry-delivery")).to_be_focused()
    page.locator("#inquiry-delivery").fill("2026년 10월 중")
    submit.click()
    expect(preview).to_be_visible()
    for value in ["견적 문의", "100 kg", "2026년 10월 중", "qa@example.com", product, "동의함"]:
        expect(preview).to_contain_text(value)
    expect(preview.locator("img")).to_have_count(0)
    expect(preview).not_to_contain_text("시험 목적")
    expect(preview).to_contain_text("실제로 전송되지 않습니다")
    expect(preview.locator("#inquiry-preview-title")).to_be_focused()
    assert preview.locator('[role="dialog"]').evaluate("el => el.scrollTop") == 0
    # Shared dialog keeps focus inside, then returns to the triggering button.
    page.keyboard.press("Tab")
    expect(preview.locator('a[href^="mailto:"]')).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(preview.locator("[data-close-modal]")).to_be_focused()
    page.keyboard.press("Escape")
    expect(preview).not_to_be_visible()
    expect(submit).to_be_focused()
    expect(page.locator("#inquiry-quantity")).to_have_value("100 kg")

    # Switching types must not submit old values or validate hidden required fields.
    page.locator("#inquiry-type-sample").check()
    expect(page.locator("#inquiry-quantity")).to_be_disabled()
    submit.click()
    expect(page.locator("#inquiry-sample-material")).to_be_focused()
    page.locator("#inquiry-sample-material").fill("PP 수지")
    submit.click()
    expect(page.locator("#inquiry-test-purpose")).to_be_focused()
    page.locator("#inquiry-test-purpose").fill("난연 성능 평가")
    page.locator("#inquiry-email").press("Enter")
    expect(preview).to_be_visible()
    for value in ["샘플 신청", "PP 수지", "난연 성능 평가"]:
        expect(preview).to_contain_text(value)
    expect(preview).not_to_contain_text("100 kg")
    expect(preview).not_to_contain_text("희망 납기")
    preview.locator("[data-close-modal]").click()

    page.locator("#inquiry-type-technical").check()
    submit.click()
    expect(page.locator("#inquiry-technical-material")).to_be_focused()
    page.locator("#inquiry-technical-material").fill("ABS 수지")
    # The process field is optional.
    submit.click()
    expect(preview).to_be_visible()
    expect(preview).to_contain_text("기술 문의")
    expect(preview).to_contain_text("ABS 수지")
    expect(preview).not_to_contain_text("PP 수지")
    page.keyboard.press("Escape")
    page.locator("#inquiry-process").fill("사출 온도 220℃")
    submit.click()
    expect(preview).to_contain_text("사출 온도 220℃")
    page.keyboard.press("Escape")

    # Development cooperation uses the common fields and excludes previous type drafts.
    page.locator("#inquiry-type-technical").press("ArrowRight")
    expect(page.locator("#inquiry-type-development")).to_be_checked()
    expect(page.locator(".inquiry-fields:visible")).to_have_count(0)
    expect(page.locator("#inquiry-message")).to_have_attribute("placeholder", "개발하려는 제품이나 적용 분야, 협력 목표, 희망 일정 등을 입력해 주세요.")
    submit.click()
    expect(preview).to_be_visible()
    expect(preview).to_contain_text("개발 협력")
    expect(preview).not_to_contain_text("ABS 수지")
    expect(preview).not_to_contain_text("사출 온도 220℃")
    page.keyboard.press("Escape")

    # Revoking consent must block subsequent previews as well.
    consent.uncheck()
    submit.click()
    check_consent_notice()
    expect(preview).not_to_be_visible()
    consent.check()
    page.locator("#inquiry-type-quote").check()
    expect(page.locator("#inquiry-quantity")).to_have_value("100 kg")
    expect(page.locator("#inquiry-delivery")).to_have_value("2026년 10월 중")
    page.locator("#inquiry-message").fill("  ")
    submit.click()
    expect(page.locator("#inquiry-message")).to_be_focused()
    page.locator("#inquiry-message").fill("검토 요청드립니다.\n추가 안내를 부탁드립니다.")
    # Clear the injection fixture for human-readable screenshots.
    page.locator("#inquiry-product").fill("APP101")

    for width in [1440, 390, 320]:
        page.set_viewport_size({"width": width, "height": 1000})
        for kind in ["quote", "sample", "technical", "development"]:
            page.locator(f"#inquiry-type-{kind}").check()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            expect(page.locator(".inquiry-fields:visible")).to_have_count(0 if kind == "development" else 1)
            page.evaluate("window.scrollTo(0, 0)")
            page.screenshot(path=str(ARTIFACTS / f"{kind}-{width}.png"), full_page=True)
            submit.click()
            expect(preview).to_be_visible()
            assert preview.locator('[role="dialog"]').evaluate("el => el.scrollWidth <= el.clientWidth")
            assert preview.locator('[role="dialog"]').evaluate("el => el.scrollTop") == 0
            if width == 390 and kind == "sample":
                page.screenshot(path=str(ARTIFACTS / "sample-preview-mobile.png"))
            page.keyboard.press("Escape")

    # The research CTA preselects cooperation, but never preselects privacy consent.
    page.goto(origin + "/rnd.html")
    page.get_by_role("link", name="개발 협력 문의하기", exact=True).click()
    expect(page).to_have_url(origin + "/contact.html?type=development")
    expect(page.locator("#inquiry-type-development")).to_be_checked()
    expect(page.locator("#inquiry-privacy-consent")).not_to_be_checked()
    expect(page.locator(".inquiry-fields:visible")).to_have_count(0)
    page.goto(origin + "/contact.html?type=unknown&product=APP101")
    expect(page.locator('input[name="inquiryType"]:checked')).to_have_count(0)
    expect(page.locator("#inquiry-product")).to_have_value("APP101")

    assert not errors, errors
    assert not submissions, submissions
    assert not alerts, "User input must be escaped, never executed"
    page.close()

    context = browser.new_context(java_script_enabled=False)
    page = context.new_page()
    page.route("https://cdn.jsdelivr.net/**", lambda route: route.abort())
    page.goto(origin + "/contact.html")
    expect(page.locator("#inquiry-submit-btn")).to_be_disabled()
    # Playwright's text matcher deliberately skips noscript elements.
    assert "JavaScript" in page.locator("noscript:not([data-font])").text_content()
    expect(page.locator("noscript:not([data-font]) p")).to_be_visible()
    context.close()


def main():
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(ROOT / "web_build")))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            try:
                verify(browser, f"http://127.0.0.1:{server.server_port}")
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
        worker.join()
    print("PASS: 4 inquiry types; development CTA and unknown-type fallback; consent click/Enter/revocation; required/whitespace/email validation; "
          "active-only escaped previews; preserved drafts; keyboard focus; 1440/390/320px layouts; "
          "no POST; safe JavaScript-disabled fallback.")


if __name__ == "__main__":
    main()
