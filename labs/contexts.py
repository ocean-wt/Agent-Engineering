from contextlib import contextmanager


@contextmanager
def workspace(browser):
    context = browser.new_context(service_workers="block")
    try:
        context.route("**/*", lambda route: route.fulfill(
            status=200, content_type="text/html", body="<title>Demo</title>"))
        yield context
    finally:
        context.close()


def open_page(context):
    page = context.new_page()
    page.goto("https://lesson.invalid/")
    return page


def inspect(browser):
    with workspace(browser) as a, workspace(browser) as b:
        first = open_page(a)
        first.evaluate("localStorage.setItem('draft', 'pages=25')")
        same = open_page(a)
        other = open_page(b)
        query = "localStorage.getItem('draft')"
        return same.evaluate(query), other.evaluate(query)


if __name__ == "__main__":
    from playwright.sync_api import sync_playwright

    with sync_playwright() as api:
        browser = api.chromium.launch(channel="msedge")
        try:
            print(inspect(browser))
            print("open contexts", len(browser.contexts))
        finally:
            browser.close()
