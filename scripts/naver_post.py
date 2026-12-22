"""네이버 블로그에 글을 올리는 브라우저 자동화.

네이버에는 블로그 글쓰기 API 가 없어서(개발자센터 API 목록에 블로그는 검색뿐이다)
사람이 하는 일을 그대로 흉내 낸다 — 에디터를 열고, 제목을 넣고, 변환본을 붙여넣고,
발행을 누른다. 그래서 에디터 화면이 바뀌면 깨진다. 깨지면 probe 로 구조를 다시 본다.

  python scripts/naver_post.py login    # 처음 한 번. 열린 창에서 직접 로그인한다
  python scripts/naver_post.py probe    # 에디터 구조 확인 (셀렉터가 맞는지)
  python scripts/naver_post.py post     # 다음 글 하나를 채우고 발행 직전에 멈춘다
  python scripts/naver_post.py post --submit --visibility 비공개

지키는 것:
  - 비밀번호를 다루지 않는다. 로그인은 사람이 창에서 한다.
  - 로그인 세션은 저장소 밖(~/.tech_blog_naver)에 둔다. 공개 저장소에 올라가면 안 된다.
  - 캡차나 추가 인증이 뜨면 멈춘다. 우회하지 않는다.
  - 기본은 발행 직전에 멈추고, 발행하더라도 기본 공개 범위는 비공개다.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import blog  # noqa: E402  (같은 폴더의 blog.py — 변환·대장 로직을 그대로 쓴다)

STATE_DIR = Path.home() / ".tech_blog_naver"
PROFILE_DIR = STATE_DIR / "profile"
CONFIG_PATH = STATE_DIR / "config.json"

LOGIN_WAIT_SECONDS = 300
EDITOR_WAIT_SECONDS = 40

# 네이버는 클래스 이름 뒤에 해시를 붙이는 곳이 있어 앞부분만 비교한다.
# probe 가 이 후보 중 무엇이 실제로 맞는지 보여 준다.
TITLE_SELECTORS = [".se-documentTitle .se-text-paragraph", ".se-title-text", ".se-documentTitle"]
BODY_SELECTORS = [".se-component.se-text .se-text-paragraph", ".se-section-text .se-text-paragraph"]


def load_config() -> dict:
    if CONFIG_PATH.exists():
        return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    return {}


def save_config(config: dict) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def open_context(playwright):
    """로그인 세션이 남는 전용 프로필로 이 PC 의 Edge 를 연다."""
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    return playwright.chromium.launch_persistent_context(
        str(PROFILE_DIR), channel="msedge", headless=False, no_viewport=True,
    )


def is_logged_in(context) -> bool:
    return any(c["name"] == "NID_SES" for c in context.cookies("https://naver.com"))


def needs_human(page) -> str | None:
    """사람이 해야 하는 화면이면 이유를 돌려준다. 우회하지 않고 멈추기 위한 검사다."""
    url = page.url
    if "nid.naver.com" in url:
        return "로그인 화면이다 (세션이 끊겼다). login 을 다시 한다."
    body = ""
    try:
        body = page.inner_text("body", timeout=2000)
    except Exception:
        pass
    for word in ("자동입력 방지", "보안문자", "캡차", "추가 인증"):
        if word in body:
            return f"'{word}' 가 보인다. 직접 풀어야 한다."
    return None


def wait_for_login(context, page) -> bool:
    """로그인이 안 돼 있으면 로그인 화면을 띄우고 사람이 끝낼 때까지 기다린다.

    어느 명령에서든 부른다. 로그인 쿠키가 세션 쿠키라 창을 닫으면 사라지기 때문에,
    login 을 따로 돌리고 창을 닫았다가 다시 여는 방식으로는 이어지지 않는다.
    같은 창에서 로그인하고 그대로 이어가야 한다.
    """
    if is_logged_in(context):
        return True
    page.goto("https://nid.naver.com/nidlogin.login")
    print("열린 Edge 창에서 네이버에 로그인한다. 비밀번호는 이 스크립트가 보지 않는다.")
    print("'로그인 상태 유지'를 체크하면 다음부터 이 단계를 건너뛴다.")
    print(f"로그인이 확인되면 자동으로 이어간다. (최대 {LOGIN_WAIT_SECONDS}초)")

    deadline = time.time() + LOGIN_WAIT_SECONDS
    try:
        while time.time() < deadline and not is_logged_in(context):
            time.sleep(2)
        logged_in = is_logged_in(context)
    except Exception:
        # 로그인 전에 창을 닫으면 쿠키를 읽는 순간 연결이 끊겨 있다
        print("[NG] 로그인이 끝나기 전에 창이 닫혔다. 창을 닫지 말고 로그인한 뒤 기다린다.")
        return False
    if not logged_in:
        print("[NG] 시간 안에 로그인이 확인되지 않았다.")
    return logged_in


def login_survives_restart(context) -> bool:
    """로그인 쿠키에 만료일이 있는가. 없으면 창을 닫는 순간 로그인이 풀린다."""
    for cookie in context.cookies("https://naver.com"):
        if cookie["name"] == "NID_AUT":
            return cookie.get("expires", -1) > 0
    return False


def cmd_login(args) -> int:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        context = open_context(pw)
        page = context.pages[0] if context.pages else context.new_page()
        if not wait_for_login(context, page):
            return 1
        if login_survives_restart(context):
            print("로그인이 창을 닫아도 유지된다.")
        else:
            print("[주의] '로그인 상태 유지' 없이 로그인했다. 창을 닫으면 풀리므로,")
            print("       probe·post 를 돌릴 때마다 그 창에서 다시 로그인하게 된다.")

        # 내 블로그 주소로 보내면 blog.naver.com/<아이디> 로 이동한다. 거기서 아이디를 읽는다.
        page.goto("https://blog.naver.com/MyBlog.naver")
        page.wait_for_load_state("domcontentloaded")
        match = re.search(r"blog\.naver\.com/([A-Za-z0-9_.-]+)", page.url)
        blog_id = match.group(1) if match else None
        if blog_id and blog_id not in ("MyBlog.naver", "PostList.naver"):
            config = load_config()
            config["blog_id"] = blog_id
            save_config(config)
            print(f"로그인 확인. 블로그 아이디를 저장했다: {blog_id}")
        else:
            print(f"로그인은 확인됐지만 블로그 아이디를 못 읽었다 (주소: {page.url}).")
            print("  python scripts/naver_post.py post --blog-id <아이디> 로 직접 준다.")
        context.close()
    return 0


def write_url(blog_id: str) -> str:
    return f"https://blog.naver.com/{blog_id}/postwrite"


def find_editor_frame(page):
    """에디터가 iframe 안에 있을 수도 바로 페이지에 있을 수도 있어 둘 다 본다."""
    deadline = time.time() + EDITOR_WAIT_SECONDS
    while time.time() < deadline:
        for frame in page.frames:
            for selector in TITLE_SELECTORS:
                try:
                    if frame.locator(selector).count():
                        return frame
                except Exception:
                    continue
        time.sleep(1)
    return None


def dismiss_popups(frame) -> None:
    """'작성 중인 글이 있습니다' 복구 창과 도움말 패널이 입력을 가로챈다. 있으면 닫는다."""
    for selector in (".se-popup-button-cancel", ".se-help-panel-close-button",
                     "button[class*=close]"):
        try:
            button = frame.locator(selector).first
            if button.count() and button.is_visible():
                button.click(timeout=1500)
        except Exception:
            continue


def first_matching(frame, selectors: list[str]):
    for selector in selectors:
        locator = frame.locator(selector).first
        try:
            if locator.count():
                return locator
        except Exception:
            continue
    return None


def cmd_probe(args) -> int:
    """에디터가 열리는지, 셀렉터가 맞는지만 본다. 아무것도 쓰거나 올리지 않는다."""
    from playwright.sync_api import sync_playwright

    blog_id = args.blog_id or load_config().get("blog_id")
    if not blog_id:
        print("[NG] 블로그 아이디가 없다. login 을 먼저 하거나 --blog-id 를 준다.")
        return 1

    with sync_playwright() as pw:
        context = open_context(pw)
        page = context.pages[0] if context.pages else context.new_page()
        if not wait_for_login(context, page):
            return 1
        page.goto(write_url(blog_id))
        page.wait_for_load_state("domcontentloaded")
        reason = needs_human(page)
        if reason:
            print(f"[멈춤] {reason}")
            context.close()
            return 2

        frame = find_editor_frame(page)
        print(f"주소: {page.url}")
        print(f"프레임 {len(page.frames)}개: " + ", ".join(f.name or "(이름 없음)" for f in page.frames))
        if frame is None:
            print(f"[NG] {EDITOR_WAIT_SECONDS}초 안에 에디터를 못 찾았다.")
            context.close()
            return 1

        dismiss_popups(frame)
        print(f"에디터 프레임: {frame.name or '(페이지 본문)'}")
        print("\n제목 후보:")
        for selector in TITLE_SELECTORS:
            print(f"  {frame.locator(selector).count():>3}개  {selector}")
        print("본문 후보:")
        for selector in BODY_SELECTORS:
            print(f"  {frame.locator(selector).count():>3}개  {selector}")
        # 화면을 못 보는 사람(또는 도구)이 이 출력만으로 셀렉터를 고칠 수 있게 구조를 찍는다.
        # 글 내용은 없고(빈 에디터다) 태그·클래스·안내 문구뿐이다.
        structure = frame.evaluate(
            """() => {
                const short = el => el.tagName.toLowerCase() + '.' +
                    [...el.classList].slice(0, 4).join('.');
                const text = el => (el.innerText || '').trim().replace(/\\s+/g, ' ').slice(0, 30);
                return {
                    editable: [...document.querySelectorAll('[contenteditable=true]')]
                        .slice(0, 10).map(short),
                    placeholders: [...document.querySelectorAll('.se-placeholder')]
                        .slice(0, 10).map(el => short(el.parentElement) + ' → ' + text(el)),
                    components: [...document.querySelectorAll('.se-component')]
                        .slice(0, 10).map(short),
                    buttons: [...document.querySelectorAll('button')]
                        .filter(el => text(el)).slice(0, 40)
                        .map(el => text(el) + ' ← ' + short(el)),
                    popups: [...document.querySelectorAll('[class*=popup], [class*=layer]')]
                        .filter(el => el.offsetParent !== null).slice(0, 10).map(short),
                };
            }"""
        )
        for label, key in (("편집 가능한 곳", "editable"), ("안내 문구", "placeholders"),
                           ("컴포넌트", "components"), ("보이는 팝업·레이어", "popups"),
                           ("버튼", "buttons")):
            print(f"\n{label} {len(structure[key])}개")
            for line in structure[key]:
                print(f"  {line}")
        context.close()
    return 0


def fill_editor(page, frame, title: str, html: str, plain: str) -> bool:
    """제목을 넣고, 본문은 사람이 하듯 클립보드로 붙여넣는다."""
    dismiss_popups(frame)
    title_box = first_matching(frame, TITLE_SELECTORS)
    body_box = first_matching(frame, BODY_SELECTORS)
    if title_box is None or body_box is None:
        print("[NG] 제목 또는 본문 입력칸을 못 찾았다. probe 로 구조를 본다.")
        return False

    title_box.click()
    page.keyboard.insert_text(title)

    if not blog.copy_html_to_clipboard(html, plain):
        print("[NG] 클립보드에 서식을 담지 못했다 (윈도우에서만 된다).")
        return False
    body_box.click()
    page.keyboard.press("Control+V")
    time.sleep(3)  # 이미지가 들어오는 시간. 외부 이미지를 에디터가 처리한다
    return True


def set_publish_options(frame, visibility: str, tags: list[str], category: str | None) -> None:
    """발행 창의 공개 범위·태그·카테고리. 화면 구조가 자주 바뀌는 곳이라 하나씩 시도하고 보고한다."""
    try:
        frame.get_by_role("button", name="발행").first.click(timeout=5000)
    except Exception as error:
        print(f"[주의] 발행 창을 열지 못했다: {error}")
        return
    time.sleep(1.5)

    if category:
        try:
            frame.get_by_role("button", name=re.compile("카테고리")).first.click(timeout=3000)
            frame.get_by_text(category, exact=True).first.click(timeout=3000)
            print(f"  카테고리: {category}")
        except Exception:
            print(f"  [주의] 카테고리 '{category}' 를 못 골랐다. 기본 카테고리로 간다.")

    try:
        frame.get_by_label(visibility, exact=True).first.check(timeout=3000)
        print(f"  공개 범위: {visibility}")
    except Exception:
        try:
            frame.get_by_text(visibility, exact=True).first.click(timeout=3000)
            print(f"  공개 범위: {visibility}")
        except Exception:
            print(f"  [주의] 공개 범위 '{visibility}' 를 못 골랐다. 발행하지 않는다.")
            raise

    if tags:
        try:
            box = frame.locator("input[placeholder*='태그']").first
            box.click(timeout=3000)
            for tag in tags:
                box.press_sequentially(str(tag), delay=20)
                box.press("Enter")
            print(f"  태그 {len(tags)}개")
        except Exception:
            print("  [주의] 태그를 못 넣었다. 발행 후 직접 넣는다.")


def post_one(context, blog_id: str, slug: str, args) -> tuple[bool, str | None]:
    source = blog.find_post(slug)
    prepared = blog.portable_body(source, "cdn")
    if prepared is None:
        return False, None
    meta, text, _figures, _dead = prepared

    import markdown
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    html = markdown.markdown(
        text, extensions=["tables", "fenced_code", "sane_lists", "toc"],
        extension_configs={"toc": {"permalink": False}},
    )
    page_html = f"{blog.NAVER_STYLE}<h1>{meta['title']}</h1>\n{html}</div>"

    page = context.new_page()
    page.goto(write_url(blog_id))
    page.wait_for_load_state("domcontentloaded")
    reason = needs_human(page)
    if reason:
        print(f"[멈춤] {reason}")
        return False, None
    frame = find_editor_frame(page)
    if frame is None:
        print("[NG] 에디터를 못 찾았다. probe 로 구조를 본다.")
        return False, None

    if not fill_editor(page, frame, meta["title"], page_html, text):
        return False, None
    print(f"입력 완료: {meta['title']}")

    if not args.submit:
        print("발행 직전에 멈췄다. 창에서 모습을 확인한다 (그림·표·코드블록).")
        input("확인이 끝나면 Enter (창을 닫는다, 발행하지 않는다) > ")
        page.close()
        return False, None

    set_publish_options(frame, args.visibility, [str(t) for t in meta["tags"]], args.category)
    try:
        frame.get_by_role("button", name="발행").last.click(timeout=5000)
    except Exception as error:
        print(f"[NG] 최종 발행 버튼을 못 눌렀다: {error}")
        return False, None

    # 발행되면 글 주소(.../<아이디>/<글번호>)로 이동한다. 그 주소가 대장에 적힐 값이다.
    deadline = time.time() + 30
    while time.time() < deadline:
        if re.search(rf"blog\.naver\.com/{re.escape(blog_id)}/\d{{6,}}", page.url):
            return True, page.url
        time.sleep(1)
    print(f"[주의] 발행 후 글 주소를 못 읽었다 (현재 {page.url}). 발행 여부를 직접 확인한다.")
    return False, None


def cmd_post(args) -> int:
    from playwright.sync_api import sync_playwright

    blog_id = args.blog_id or load_config().get("blog_id")
    if not blog_id:
        print("[NG] 블로그 아이디가 없다. login 을 먼저 하거나 --blog-id 를 준다.")
        return 1
    if args.visibility == "공개" and not args.submit:
        print("[주의] --visibility 는 --submit 과 함께일 때만 뜻이 있다.")

    done = 0
    with sync_playwright() as pw:
        context = open_context(pw)
        first = context.pages[0] if context.pages else context.new_page()
        if not wait_for_login(context, first):
            return 1
        for turn in range(args.count):
            waiting, posted = blog.naver_waiting()
            if not waiting:
                print("남은 글이 없다.")
                break
            _folder, slug, _path = waiting[0]
            print(f"\n[{len(posted) + 1:,}번째 / 남음 {len(waiting):,}편] {slug}")

            ok, url = post_one(context, blog_id, slug, args)
            if not ok:
                break  # 한 편이라도 막히면 멈춘다. 연달아 실패하며 쏟아내지 않는다
            ledger = blog.load_naver_ledger()
            ledger[slug] = {"url": url, "posted_at": blog.dt.date.today().isoformat()}
            blog.save_naver_ledger(ledger)
            done += 1
            print(f"발행·기록 완료: {url}")

            if turn < args.count - 1:
                wait = random.randint(args.gap, args.gap * 2)
                print(f"다음 글까지 {wait}초 쉰다.")
                time.sleep(wait)
        context.close()
    print(f"\n이번에 올린 글: {done}편")
    return 0 if done or not args.submit else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="네이버 블로그 브라우저 자동화")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("login", help="열린 창에서 직접 로그인 (처음 한 번)").set_defaults(func=cmd_login)

    p_probe = sub.add_parser("probe", help="에디터 구조 확인 (아무것도 올리지 않는다)")
    p_probe.add_argument("--blog-id")
    p_probe.set_defaults(func=cmd_probe)

    p_post = sub.add_parser("post", help="다음 글을 에디터에 채운다")
    p_post.add_argument("--blog-id")
    p_post.add_argument("--submit", action="store_true", help="발행까지 한다 (기본은 직전에서 멈춤)")
    p_post.add_argument("--visibility", default="비공개", choices=["비공개", "공개", "이웃공개"],
                        help="발행 시 공개 범위 (기본 비공개)")
    p_post.add_argument("--category", help="네이버 블로그의 카테고리 이름 (없으면 기본)")
    p_post.add_argument("--count", type=int, default=1, help="이번에 올릴 편수 (기본 1)")
    p_post.add_argument("--gap", type=int, default=120,
                        help="글 사이 최소 대기 초 (실제로는 이 값~2배 사이 무작위, 기본 120)")
    p_post.set_defaults(func=cmd_post)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
