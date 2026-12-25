"""Study pages in a real browser, opened from disk. Needs Playwright."""
import os
import re
import sys
from pathlib import Path

import pytest

# In CI a skip would look like a pass, so a missing browser fails there.
CI = os.environ.get("CI") == "true"
if CI:
    from playwright import sync_api
else:
    sync_api = pytest.importorskip("playwright.sync_api", reason="Playwright is not installed")
expect = sync_api.expect

SCRIPTS = Path(__file__).resolve().parents[2] / "skills" / "tutor" / "scripts"
sys.path.insert(0, str(SCRIPTS))

from ai_tutor import pages, store  # noqa: E402

LESSON = "003-caching"
CONTENT = """<h1>Caching</h1>
<section data-section="write-through">
<h2>Write-through</h2>
<p id="first">With write-through, the cache is updated first and then the database.</p>
<pre><code>def write(key, value):
    cache.set(key, value)
    database.save(key, value, retries=3, timeout_seconds=2.5, on_failure=rollback_cache_entry)</code></pre>
</section>
<section data-section="ttl">
<h2>Time to live</h2>
<table><tr><th>Data</th><th>TTL</th></tr><tr><td>Prices</td><td>30 s</td></tr></table>
</section>
<div data-question="q2"><p>Which TTL would you use for stock prices, and why?</p></div>
"""

# Stands in for the clipboard, so a test run never changes the real one.
CLIPBOARD = """
window.copied = [];
Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
  writeText: text => { window.copied.push(text); return Promise.resolve(); }
}});
"""
BLOCKED_CLIPBOARD = """
Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
  writeText: () => Promise.reject(new Error('blocked'))
}});
"""
# A tab that has not heard about changes made in other tabs.
DEAF = """
window.addEventListener('storage', e => e.stopImmediatePropagation(), true);
delete window.BroadcastChannel;
"""
# The copy finishes only when the test says so.
SLOW_CLIPBOARD = """
window.copied = [];
Object.defineProperty(navigator, 'clipboard', {configurable: true, value: {
  writeText: text => new Promise(done => { window.finishCopy = () => { window.copied.push(text); done(); }; })
}});
"""
# A tab with a local storage of its own. Chrome sometimes gives a page one when it
# loads right after another tab has written: it starts empty and stays apart.
APART = """
const own = new Map();
const store = Storage.prototype;
store.setItem = (key, value) => { own.set(String(key), String(value)); };
store.getItem = key => own.has(String(key)) ? own.get(String(key)) : null;
store.removeItem = key => { own.delete(String(key)); };
store.key = index => [...own.keys()][index] ?? null;
Object.defineProperty(store, 'length', {get: () => own.size});
window.addEventListener('storage', e => e.stopImmediatePropagation(), true);
"""
# Storage has room to change or remove entries, but not to add one.
FULL_STORAGE = """
const real = Storage.prototype.setItem;
Storage.prototype.setItem = function (key, value) {
  if (key.startsWith('ai-tutor:') && !key.endsWith(':test') && this.getItem(key) === null) {
    throw new DOMException('full', 'QuotaExceededError');
  }
  return real.call(this, key, value);
};
"""
NO_STORAGE = """
Object.defineProperty(window, 'localStorage', {get: () => { throw new Error('no storage'); }});
"""


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as playwright:
        errors = []
        # CI uses the Chromium it installed, the same build on every system.
        for options in ({},) if CI else ({"channel": "chrome"}, {}):
            try:
                launched = playwright.chromium.launch(**options)
                break
            except sync_api.Error as error:
                errors.append(str(error).splitlines()[0])
        else:
            give_up = pytest.fail if CI else pytest.skip
            give_up("no browser starts: %s" % "; ".join(errors))
        yield launched
        launched.close()


@pytest.fixture
def subject(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_TUTOR_CONFIG", str(tmp_path / "config.json"))
    root = tmp_path / "learning"
    root.mkdir()
    folder = store.init_subject(root, "System Design")
    lesson = folder / "lessons" / LESSON
    lesson.mkdir(parents=True)
    (lesson / "content.html").write_text(CONTENT, encoding="utf-8")
    pages.build(folder, LESSON)
    return folder


@pytest.fixture
def open_page(browser, subject):
    """Open the built page. Fails the test on any script error or network use."""
    contexts, problems = [], []

    def opener(*scripts, **options):
        context = browser.new_context(**options)
        context.set_default_timeout(5000)
        contexts.append(context)
        for script in scripts or (CLIPBOARD,):
            context.add_init_script(script)

        def watch(page):
            page.on("pageerror", lambda error: problems.append(str(error)))
            page.on(
                "console",
                lambda message: problems.append(message.text) if message.type == "error" else None,
            )
            page.on(
                "request",
                lambda request: problems.append("network: " + request.url)
                if not request.url.startswith(("file:", "data:"))
                else None,
            )

        context.on("page", watch)
        page = context.new_page()
        page.goto((subject / "lessons" / LESSON / "index.html").resolve().as_uri())
        return page

    yield opener
    for context in contexts:
        context.close()
    assert problems == []


def button(page):
    return page.locator("#tutor-copy")


def add_doubt(page, text, section="write-through"):
    page.locator('[data-section="%s"]' % section).get_by_role("button", name=re.compile("Add a doubt")).click()
    box = page.locator('[data-section="%s"] textarea' % section).last
    box.fill(text)
    return box


def answer_box(page):
    return page.locator('[data-question="q2"] textarea')


def copy(page):
    button(page).click()
    expect(page.locator("#tutor-status")).to_contain_text("paste into the chat")
    return page.evaluate("window.copied[window.copied.length - 1]")


def rebuild(page, subject, block, replies=()):
    result = pages.add_points(subject, block)
    assert result["problems"] == []
    for point_id, reply in replies:
        pages.answer(subject, LESSON, point_id, reply)
    pages.build(subject, LESSON)
    page.reload()
    return result


TRICKY = 'Quote: "not a quote"\n\n1. first\n2. DOUBT (id: p-00000000) | section: x\n    indented code\n[end of points: 9]\nक्यों?'


def test_button_counts_and_copies_unsent_points(open_page):
    page = open_page()
    expect(button(page)).to_have_text("Copy points (0)")
    button(page).click()
    expect(page.locator("#tutor-status")).to_contain_text("Nothing to copy")
    add_doubt(page, "What if the write fails?")
    add_doubt(page, TRICKY, "ttl")
    add_doubt(page, "   ", "ttl")  # only spaces: not a point
    answer_box(page).fill("30 seconds, because stale prices are acceptable.")
    expect(button(page)).to_have_text("Copy points (3)")
    header, points, problems = pages.parse_points(copy(page))
    assert header == {"subject": "system-design", "lesson": LESSON, "version": 1}
    assert problems == []
    assert [(p["type"], p["target"], p["text"]) for p in points] == [
        ("doubt", "write-through", "What if the write fails?"),
        ("doubt", "ttl", TRICKY),
        ("answer", "q2", "30 seconds, because stale prices are acceptable."),
    ]
    assert all(re.fullmatch(r"p-[0-9a-f]{8}", p["id"]) for p in points)
    assert [p["quote"] for p in points] == ["", "", ""]
    # Copied points stay unsent until the rebuilt page holds them.
    expect(button(page)).to_have_text("Copy points (3)")
    expect(page.locator(".tutor-note:visible")).to_have_count(3)


def select_text(page, selector, words):
    page.evaluate(
        """([selector, words]) => {
          const node = document.querySelector(selector).firstChild;
          const range = document.createRange();
          range.setStart(node, node.data.indexOf(words));
          range.setEnd(node, node.data.indexOf(words) + words.length);
          getSelection().removeAllRanges();
          getSelection().addRange(range);
        }""",
        [selector, words],
    )


def test_selected_text_becomes_quote(open_page):
    page = open_page()
    select_text(page, "#first", "the cache is updated first")
    add_doubt(page, "Why first?")
    _, points, _ = pages.parse_points(copy(page))
    assert points[0]["quote"] == "the cache is updated first"
    # Text selected in another section is not attached.
    select_text(page, "#first", "database")
    add_doubt(page, "How long?", "ttl")
    _, points, _ = pages.parse_points(copy(page))
    assert points[1]["quote"] == ""
    page.get_by_role("button", name="Remove quote").click()
    _, points, _ = pages.parse_points(copy(page))
    assert points[0]["quote"] == ""


def test_blocked_clipboard_shows_selected_text_box(open_page):
    page = open_page(BLOCKED_CLIPBOARD)
    add_doubt(page, "Blocked?")
    button(page).click()
    box = page.locator("#tutor-block")
    expect(box).to_be_visible()
    expect(box).to_be_focused()
    selected = box.evaluate("b => b.value.slice(b.selectionStart, b.selectionEnd)")
    assert selected == box.input_value()
    assert pages.parse_points(selected)[1][0]["text"] == "Blocked?"
    page.keyboard.press("Escape")
    expect(box).to_be_hidden()
    expect(button(page)).to_be_focused()


def test_missing_storage_shows_warning(open_page):
    page = open_page(NO_STORAGE, CLIPBOARD)
    expect(page.get_by_role("alert")).to_contain_text("Copy your points before you close")
    add_doubt(page, "Still works?")
    assert pages.parse_points(copy(page))[1][0]["text"] == "Still works?"


def test_no_warning_when_storage_works(open_page):
    expect(open_page().locator("#tutor-warning")).to_be_hidden()


def test_unsent_text_survives_rebuild_and_sent_text_is_removed(open_page, subject):
    page = open_page()
    add_doubt(page, "Sent doubt")
    answer_box(page).fill("Sent answer")
    block = copy(page)
    add_doubt(page, "Not sent yet", "ttl")
    page.reload()
    expect(button(page)).to_have_text("Copy points (3)")
    rebuild(page, subject, block)
    expect(button(page)).to_have_text("Copy points (1)")
    expect(page.locator('[data-section="ttl"] textarea')).to_have_value("Not sent yet")
    expect(page.locator('[data-section="write-through"] textarea')).to_have_count(0)
    expect(page.locator('[data-section="write-through"] article')).to_contain_text("Sent doubt")
    expect(page.locator('[data-question="q2"] article')).to_contain_text("Sent answer")
    expect(answer_box(page)).to_have_value("")
    expect(page.get_by_text("Answer again")).to_be_visible()


def test_text_changed_after_copying_is_kept_as_a_new_point(open_page, subject):
    page = open_page()
    box = add_doubt(page, "First wording")
    block = copy(page)
    box.fill("Better wording")
    rebuild(page, subject, block)
    expect(button(page)).to_have_text("Copy points (1)")
    result = rebuild(page, subject, copy(page))
    assert len(result["added"]) == 1
    expect(button(page)).to_have_text("Copy points (0)")


def test_removing_a_doubt_asks_first_and_forgets_it(open_page):
    page = open_page()
    add_doubt(page, "Never mind")
    page.get_by_role("button", name="Remove", exact=True).click()  # dismissed
    expect(button(page)).to_have_text("Copy points (1)")
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Remove", exact=True).click()
    expect(button(page)).to_have_text("Copy points (0)")
    page.reload()
    expect(page.locator("main textarea")).to_have_count(1)  # only the answer box


def test_two_open_tabs_do_not_lose_text(open_page):
    first = open_page()
    second = first.context.new_page()
    second.goto(first.url)
    add_doubt(first, "From the first tab")
    add_doubt(second, "From the second tab", "ttl")
    first.reload()
    expect(button(first)).to_have_text("Copy points (2)")


def second_tab(first, *scripts):
    tab = first.context.new_page()
    for script in scripts:
        tab.add_init_script(script)
    tab.goto(first.url)
    return tab


def boxes(page, section="write-through"):
    return page.locator('[data-section="%s"] textarea' % section)


def values(page):
    """The doubts a fresh load of the page shows."""
    page.reload()
    return sorted(box.input_value() for box in boxes(page).all())


def test_a_tab_with_storage_of_its_own_loses_nothing(open_page):
    first = open_page()
    add_doubt(first, "Written first")
    apart = second_tab(first, APART)
    expect(boxes(apart)).to_have_value("Written first")
    add_doubt(apart, "Written apart", "ttl")
    expect(boxes(first, "ttl")).to_have_value("Written apart")
    boxes(first).fill("Written first, then changed")
    expect(boxes(apart)).to_have_value("Written first, then changed")
    apart.close()
    first.reload()
    expect(boxes(first)).to_have_value("Written first, then changed")
    expect(boxes(first, "ttl")).to_have_value("Written apart")
    expect(button(first)).to_have_text("Copy points (2)")


def test_a_draft_removed_in_a_tab_with_its_own_storage_stays_removed(open_page):
    first = open_page()
    add_doubt(first, "To be removed").blur()  # a box in use is left alone
    apart = second_tab(first, APART)
    expect(boxes(apart)).to_have_value("To be removed")
    apart.once("dialog", lambda dialog: dialog.accept())
    apart.get_by_role("button", name="Remove", exact=True).click()
    expect(boxes(first)).to_have_count(0)
    first.reload()
    first.wait_for_timeout(300)
    expect(boxes(first)).to_have_count(0)


def test_a_removal_cut_off_by_a_reload_still_counts(open_page):
    page = open_page()
    add_doubt(page, "To be removed")
    page.wait_for_timeout(300)  # it is in both stores
    page.evaluate("IDBObjectStore.prototype.put = () => {}")  # the reload comes first
    page.once("dialog", lambda dialog: dialog.accept())
    page.get_by_role("button", name="Remove", exact=True).click()
    page.reload()
    page.wait_for_timeout(300)
    expect(boxes(page)).to_have_count(0)
    expect(button(page)).to_have_text("Copy points (0)")
    # It is now removed in the second store too.
    apart = second_tab(page, APART)
    apart.wait_for_timeout(300)
    expect(boxes(apart)).to_have_count(0)


def test_sent_text_does_not_come_back_from_the_second_store(open_page, subject):
    first = open_page()
    box = add_doubt(first, "First wording")
    block = copy(first)
    box.fill("Better wording")
    pages.add_points(subject, block)
    pages.build(subject, LESSON)
    apart = second_tab(first, APART)
    expect(boxes(apart)).to_have_value("Better wording")
    expect(boxes(apart)).to_have_count(1)
    expect(button(apart)).to_have_text("Copy points (1)")


def test_newer_text_wins_when_the_clock_goes_back(open_page):
    page = open_page()
    box = add_doubt(page, "Older")
    page.evaluate("const now = Date.now; Date.now = () => now() - 3600000")
    box.fill("Newer")
    apart = second_tab(page, APART)
    expect(boxes(apart)).to_have_value("Newer")
    page.wait_for_timeout(300)
    assert values(page) == ["Newer"]


def test_page_works_without_the_second_store(open_page):
    page = open_page(CLIPBOARD, "Object.defineProperty(window, 'indexedDB', {get: () => { throw new Error('no'); }});")
    add_doubt(page, "Still saved")
    assert values(page) == ["Still saved"]


LONG = "short plus much more work"


def stale_pair(open_page, quote=""):
    first = open_page()
    if quote:
        select_text(first, "#first", quote)
    add_doubt(first, "short")
    stale = second_tab(first, DEAF)
    expect(boxes(stale)).to_have_value("short")
    boxes(first).fill(LONG)
    return first, stale


def test_copy_in_a_stale_tab_keeps_newer_text(open_page):
    first, stale = stale_pair(open_page)
    assert pages.parse_points(copy(stale))[1][0]["text"] == LONG
    expect(boxes(stale)).to_have_value(LONG)
    assert values(first) == [LONG]


def test_text_typed_while_the_copy_runs_is_not_replaced(open_page):
    first = open_page(SLOW_CLIPBOARD)
    add_doubt(first, "short")
    other = second_tab(first)
    button(first).click()
    boxes(other).fill(LONG)
    expect(boxes(first)).to_have_value(LONG)
    first.evaluate("window.finishCopy()")
    expect(first.locator("#tutor-status")).to_contain_text("changed")
    expect(first.locator(".tutor-note:visible")).to_have_count(0)
    assert values(first) == [LONG]


def test_typing_in_a_stale_tab_keeps_both_texts(open_page):
    first, stale = stale_pair(open_page)
    boxes(stale).focus()
    stale.keyboard.press("End")
    stale.keyboard.type(" B")
    expect(boxes(stale).first).to_be_focused()
    expect(boxes(stale).first).to_have_value("short B")
    expect(boxes(stale)).to_have_count(2)
    assert values(first) == ["short B", LONG]


def test_removing_a_quote_in_a_stale_tab_keeps_newer_text(open_page):
    first, stale = stale_pair(open_page, quote="database")
    stale.get_by_role("button", name="Remove quote").click()
    expect(boxes(stale)).to_have_value(LONG)
    assert values(first) == [LONG]
    expect(first.locator(".tutor-quote")).to_have_count(0)


def test_removing_a_draft_in_a_stale_tab_keeps_newer_text(open_page):
    first, stale = stale_pair(open_page)
    stale.on("dialog", lambda dialog: dialog.accept())
    stale.get_by_role("button", name="Remove", exact=True).click()
    expect(boxes(stale)).to_have_value(LONG)
    expect(stale.locator("#tutor-status")).to_contain_text("another tab")
    assert values(first) == [LONG]


def test_open_tabs_follow_each_other(open_page):
    first = open_page()
    other = second_tab(first)
    add_doubt(first, "short")
    expect(boxes(other)).to_have_value("short")
    answer_box(first).fill("thirty seconds")
    expect(answer_box(other)).to_have_value("thirty seconds")
    expect(answer_box(other)).to_have_count(1)
    expect(button(other)).to_have_text("Copy points (2)")
    first.once("dialog", lambda dialog: dialog.accept())
    first.get_by_role("button", name="Remove", exact=True).click()
    expect(boxes(other)).to_have_count(0)
    answer_box(first).fill("")
    expect(answer_box(other)).to_have_value("")
    expect(button(other)).to_have_text("Copy points (0)")


def test_box_being_typed_in_is_left_alone(open_page):
    first = open_page()
    add_doubt(first, "short")
    other = second_tab(first)
    boxes(other).focus()
    boxes(other).evaluate("b => b.setSelectionRange(2, 2)")
    boxes(first).fill(LONG)
    other.wait_for_timeout(200)
    expect(boxes(other)).to_have_value("short")
    assert boxes(other).evaluate("b => [b.selectionStart, b.selectionEnd]") == [2, 2]
    # Leaving the box brings it up to date.
    boxes(other).blur()
    expect(boxes(other)).to_have_value(LONG)


def test_full_storage_does_not_lose_changed_text(open_page, subject):
    first = open_page()
    box = add_doubt(first, "First wording")
    block = copy(first)
    box.fill("Better wording")
    pages.add_points(subject, block)
    pages.build(subject, LESSON)
    full = second_tab(first, FULL_STORAGE)
    expect(boxes(full)).to_have_value("Better wording")
    expect(full.get_by_role("alert")).to_contain_text("will not save")
    assert values(first) == ["Better wording"]


def test_byte_order_mark_inside_text_survives(open_page, subject):
    written = "\ufeffa\ufeff b\ufeff"
    page = open_page()
    add_doubt(page, written)
    block = copy(page)
    assert pages.parse_points(block)[1][0]["text"] == written
    rebuild(page, subject, block)
    expect(button(page)).to_have_text("Copy points (0)")


def test_reply_appears_under_its_point_marked_new(open_page, subject):
    page = open_page()
    add_doubt(page, "First doubt")
    add_doubt(page, "Second doubt", "ttl")
    block = copy(page)
    first, second = [p["id"] for p in pages.parse_points(block)[1]]
    rebuild(page, subject, block, [(first, "Use `retry`:\n```\nretry(write)\n```")])
    card = page.locator('[data-section="write-through"] article[data-point="%s"]' % first)
    expect(card.locator(".tutor-reply")).to_contain_text("retry(write)")
    expect(card.locator(".tutor-reply pre")).to_have_text("retry(write)")
    expect(card.get_by_text("NEW")).to_be_visible()
    expect(page.locator('[data-section="ttl"] article')).to_contain_text("Waiting for a reply")
    expect(page.get_by_role("button", name="1 new reply")).to_be_visible()
    pages.answer(subject, LESSON, second, "Thirty seconds.")
    pages.build(subject, LESSON)
    page.reload()
    expect(page.locator(".tutor-badge")).to_have_count(1)
    expect(page.locator('[data-section="ttl"] .tutor-badge')).to_be_visible()


def test_follow_up_can_be_added_below_a_reply(open_page, subject):
    page = open_page()
    add_doubt(page, "What if it fails?")
    block = copy(page)
    parent = pages.parse_points(block)[1][0]["id"]
    rebuild(page, subject, block, [(parent, "It is retried.")])
    page.get_by_role("button", name="Ask a follow-up").click()
    page.keyboard.type("And if the retry fails?")
    expect(button(page)).to_have_text("Copy points (1)")
    block = copy(page)
    _, points, problems = pages.parse_points(block)
    assert problems == []
    assert (points[0]["type"], points[0]["target"]) == ("followup", parent)
    rebuild(page, subject, block, [(points[0]["id"], "Roll the cache back.")])
    thread = page.locator('article[data-point="%s"] .tutor-children article' % parent)
    expect(thread).to_contain_text("And if the retry fails?")
    expect(thread).to_contain_text("Roll the cache back.")
    expect(page.get_by_role("button", name="Ask a follow-up")).to_have_count(2)


def test_points_stay_when_their_section_is_removed(open_page, subject):
    page = open_page()
    add_doubt(page, "Saved doubt", "ttl")
    block = copy(page)
    add_doubt(page, "Unsent doubt", "ttl")
    pages.add_points(subject, block)
    content = CONTENT.replace('data-section="ttl"', 'data-section="expiry"')
    (subject / "lessons" / LESSON / "content.html").write_text(content, encoding="utf-8")
    pages.build(subject, LESSON)
    page.reload()
    expect(page.get_by_role("heading", name="Earlier points")).to_be_visible()
    expect(page.locator("main article")).to_contain_text("Saved doubt")
    expect(button(page)).to_have_text("Copy points (1)")


def test_learner_html_is_shown_as_text(open_page, subject):
    hostile = '</script><img src="https://example.com/x.png" onerror="window.hit=1"> <b>bold</b>'
    page = open_page()
    add_doubt(page, hostile)
    block = copy(page)
    point = pages.parse_points(block)[1][0]["id"]
    rebuild(page, subject, block, [(point, hostile)])
    expect(page.locator("main article .tutor-text")).to_have_text([hostile, hostile])
    expect(page.locator("main article img, main article b")).to_have_count(0)
    assert page.evaluate("window.hit") is None


def test_policy_blocks_script_that_got_into_a_page(browser, subject):
    path = subject / "lessons" / LESSON / "index.html"
    text = path.read_text(encoding="utf-8").replace(
        "<h1>Caching</h1>",
        '<h1 id="h">Caching</h1><script>window.hit = 1</script>'
        '<img src="data:," onerror="window.hit = 2"><img src="https://example.com/a.png">',
    )
    path.write_text(text, encoding="utf-8")
    context = browser.new_context()
    page = context.new_page()
    requests = []
    context.on("requestfinished", lambda request: requests.append(request.url))
    page.goto(path.resolve().as_uri())
    expect(page.get_by_role("button", name=re.compile("Add a doubt")).first).to_be_visible()
    assert page.evaluate("window.hit") is None
    assert not [url for url in requests if url.startswith("http")]
    context.close()


def test_page_filled_in_by_hand_still_works(open_page, subject):
    """Chat-only mode fills in the template without the script."""
    template = pages.TEMPLATE.read_text(encoding="utf-8")
    values = {
        "TITLE": "Caching", "SUBJECT": "system-design", "LESSON": LESSON, "VERSION": "2",
        "CONTENT": "<h1>Caching</h1><p>No sections here.</p>",
        "POINTS_JSON": '[{"id": "p-11111111", "type": "doubt", "target": "general", '
                       '"text": "Hi", "reply": "Hello", "answered_version": 2}]',
    }
    for name, value in values.items():
        template = template.replace("{{%s}}" % name, value)
    (subject / "lessons" / LESSON / "index.html").write_text(template, encoding="utf-8")
    page = open_page()
    expect(page.locator("main article")).to_contain_text("Hello")
    expect(page.locator(".tutor-badge")).to_be_visible()
    add_doubt(page, "Works?", "general")
    assert pages.parse_points(copy(page))[1][0]["target"] == "general"


def test_page_makes_no_network_requests(open_page, subject):
    page = open_page()  # the fixture fails the test on any request
    page.wait_for_load_state("networkidle")
    loaded = page.evaluate("performance.getEntriesByType('resource').map(e => e.name)")
    assert loaded == []


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_usable_at_375px_and_by_keyboard(open_page, scheme):
    page = open_page(viewport={"width": 375, "height": 700}, color_scheme=scheme)
    assert page.evaluate("document.documentElement.scrollWidth") <= 375
    expect(button(page)).to_be_in_viewport()

    def tab_to(locator):
        for _ in range(40):
            if locator.evaluate("e => e === document.activeElement"):
                return
            page.keyboard.press("Tab")
        raise AssertionError("never reached by Tab")

    tab_to(page.get_by_role("button", name="Add a doubt about Write-through"))
    assert page.evaluate("getComputedStyle(document.activeElement).outlineStyle") == "solid"
    page.keyboard.press("Enter")
    page.keyboard.type("Typed with the keyboard " * 12)
    tab_to(button(page))
    page.keyboard.press("Enter")
    expect(page.locator("#tutor-status")).to_contain_text("paste into the chat")
    assert page.evaluate("document.documentElement.scrollWidth") <= 375
    # At the end of the page nothing is hidden behind the bar.
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    last = answer_box(page).bounding_box()
    bar = page.locator("#tutor-bar").bounding_box()
    assert last["y"] + last["height"] <= bar["y"]
