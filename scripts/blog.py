#!/usr/bin/env python3
"""기술 블로그 운영 CLI.

사용법:
    python scripts/blog.py pick              # 오늘 쓸 주제 선정 (하루 1편)
    python scripts/blog.py new <id> <slug>   # 글 폴더 스캐폴딩
    python scripts/blog.py related [feature] # 같은 기능으로 쓴 글 목록
    python scripts/blog.py relink            # 같은 기능 글끼리 상호 링크 재생성
    python scripts/blog.py lint              # 글 규칙 검사
    python scripts/blog.py index             # 글 목록 페이지(POSTS.md) 재생성
    python scripts/blog.py done <id>         # 주제를 done으로 표시하고 이력 기록
    python scripts/blog.py tistory <slug>    # 티스토리 붙여넣기용 변환
    python scripts/blog.py status            # 백로그 잔량과 발행 현황
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import itertools
import json
import os
import platform
import re
import shutil
import subprocess
import sqlite3
import tempfile
import urllib.error
import urllib.request
import sys
from pathlib import Path

import yaml

if hasattr(sys.stdout, "reconfigure"):  # 윈도우 cp949 콘솔에서 한글이 깨지는 것 방지
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
BACKLOG_PATH = ROOT / "topics" / "backlog.yaml"
PUBLISHED_PATH = ROOT / "topics" / "published.md"
POSTS_DIR = ROOT / "posts"
DIST_DIR = ROOT / "dist" / "tistory"

# 저장소에만 두고 쓰는 도구 — tools/<이름>/ 아래의 실행 파일 (gitignore).
# 시스템 PATH 를 건드리지 않고 blog.py 가 돌리는 명령에서만 보이게 한다.
# 회차는 예제를 blog.py run-example 로 돌리므로 이것으로 충분하다.
# 무엇을 어디서 받았는지는 CLAUDE.md §3 에 적는다. tools/ 는 통째로 gitignore 라
# 그 안에 문서를 둬도 저장소에 올라가지 않는다.
LOCAL_TOOLS_DIR = ROOT / "tools"
if LOCAL_TOOLS_DIR.is_dir():
    _local_tool_dirs = [str(p) for p in sorted(LOCAL_TOOLS_DIR.iterdir()) if p.is_dir()]
    if _local_tool_dirs:
        os.environ["PATH"] = os.pathsep.join(_local_tool_dirs + [os.environ.get("PATH", "")])

FIGURE_IMAGE = re.compile(r"!\[([^\]]*)\]\((fig/[^)]+)\)")
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)

CORE_CATEGORIES = {"Database", "Backend", "Performance"}

# 난이도는 읽는 사람에게 그대로 보이는 값이라 한국어로 쓴다.
# 심화는 "수준이 높다"가 아니라 "더 깊이 들어간다"는 뜻으로 골랐다.
DIFFICULTIES = ("입문", "중급", "심화")

TRACKS = ("basics", "product", "pe", "linux", "general")

# 작성 회차는 하루 1편. DB문법 → 기술사 개념 → 그 외가 사흘 주기로 돌아간다.
# 그 외 날에는 ROTATING_TRACKS 중 지금까지 가장 적게 쓴 트랙이 쓴다.
DAILY_ROTATION = ("basics", "pe", None)  # None 이 그 외 날이다
ROTATING_TRACKS = ("product", "linux", "general")
POSTS_PER_DAY = 1

# 하루 2편 — 기출 1(02시) + 작성 1(19시).
# 개념 루틴(04시)과 금융 루틴(21시)은 쉰다. 다시 켜면 아래 숫자를 1로 돌린다.
# status 의 잔량 계산이 이 숫자를 쓰므로, 스케줄을 바꾸면 여기도 같이 고친다.
DAILY_RUNS_PER_DAY = 1
CONCEPT_RUNS_PER_DAY = 0
CONCEPT_POSTS_PER_DAY = 2 * CONCEPT_RUNS_PER_DAY
EXAM_RUNS_PER_DAY = 1
FINANCE_POSTS_PER_DAY = 0


TRACK_LABEL = {
    "basics": "DB문법",
    "product": "DB기능",
    "pe": "기술사",
    "linux": "리눅스",
    "general": "일반",
    # 아래 둘은 하루 회차의 트랙 배분에 끼지 않는다. 각자 루틴이 따로 있다.
    "exam": "기출문제",
    "finance": "주식·재무",
}


def count_todo(data: dict, track: str) -> int:
    return sum(
        1 for t in data["topics"]
        if t["status"] == "todo" and track_of(t) == track
    )


def count_done(data: dict, track: str) -> int:
    return sum(
        1 for t in data["topics"]
        if t["status"] == "done" and track_of(t) == track
    )


def daily_plan(data: dict, today: dt.date | None = None) -> dict[str, int]:
    """오늘의 트랙별 편수를 정한다. 합은 항상 POSTS_PER_DAY(1편)다.

    DB문법, 기술사 개념, 그 외 트랙이 하루씩 돌아가며 쓴다.
    남은 주제가 없는 트랙은 후보에서 빠지므로, 한 트랙이 소진돼도 편수는 줄지 않는다.
    """
    plan = {track: 0 for track in TRACKS}

    # 날짜로 가른다. 발행 수로 고르면 글이 가장 많은 pe 차례가 영영 오지 않아
    # 기출 답안에서 나온 개념이 백로그에 쌓이기만 한다
    turn = (today or dt.date.today()).toordinal() % len(DAILY_ROTATION)
    track_today = DAILY_ROTATION[turn]
    if track_today and count_todo(data, track_today):
        plan[track_today] = 1

    slots = POSTS_PER_DAY - sum(plan.values())
    for _ in range(slots):
        candidates = [
            track for track in ROTATING_TRACKS
            if count_todo(data, track) > plan[track]
        ]
        if not candidates:  # 그 외 트랙이 다 떨어지면 남은 트랙에서 메운다
            candidates = [t for t in TRACKS if count_todo(data, t) > plan[t]]
        if not candidates:
            break
        # 발행 수가 가장 적은 트랙 → 같으면 ROTATING_TRACKS 순서
        plan[min(candidates, key=lambda t: (count_done(data, t) + plan[t], TRACKS.index(t)))] += 1

    return plan


# 트랙별 본문 길이 기준(공백·코드블록·표·인용·참고자료 제외)
# product 상한은 3,000으로 잡았다가 3,800으로 올렸다. 실행 검증된 제품 글은
# 속성 기본값·에러 코드·실측 출처를 함께 담아야 해서 서술이 길어진다.
# 실제로 첫 제품 글(Tibero 시퀀스)이 군살을 덜어내고도 3,700자를 넘었다.
# exam 은 백로그가 아니라 저장소 밖 기출 데이터에서 온다. TRACKS 에 넣으면
# status/pick 이 백로그에 없는 트랙을 세게 되므로 글 트랙만 따로 둔다.
# 글에만 있고 하루 회차의 트랙 배분(TRACKS)에는 들어가지 않는 트랙들.
# exam 은 기출 루틴이, finance 는 금융 루틴이 따로 쓴다. POSTS.md 의
# 순서도 이 순서를 그대로 따르므로 새 트랙은 뒤에 붙인다.
POST_TRACKS = TRACKS + ("exam", "finance")

# 기출 답안은 배점에 따라 분량이 갈린다. 단답형 A4 1장, 논술형 A4 3장.
EXAM_BODY_CHARS = {"short": (900, 2200), "essay": (2200, 4500)}

BODY_CHARS_BY_TRACK = {
    "basics": (1200, 2500),
    "product": (1500, 3800),
    "pe": (1500, 3000),
    "linux": (1200, 2800),
    "general": (1800, 3500),
    # 금융 트랙은 재무제표 한 장이나 비율 하나를 가상 회사 숫자로 풀어낸다.
    # 계산표는 분량에서 빠지므로 개념 설명만으로 하한을 채워야 한다.
    "finance": (1500, 3500),
}


def track_of(topic: dict) -> str:
    track = topic.get("track") or "general"
    return track if track in POST_TRACKS else "general"


def load_backlog() -> dict:
    return yaml.safe_load(BACKLOG_PATH.read_text(encoding="utf-8"))


def set_status(topic_id: str, new_status: str) -> None:
    """해당 주제의 status 줄만 바꾼다.

    yaml.safe_dump로 전체를 다시 쓰면 주석과 인라인 리스트 표기가 사라진다.
    백로그는 사람이 직접 읽고 고치는 파일이므로 원문 포맷을 보존한다.
    """
    raw = BACKLOG_PATH.read_text(encoding="utf-8")
    block = re.compile(
        rf"(^  - id: {re.escape(topic_id)}\n(?:(?!^  - id: ).*\n)*?    status: )\w+",
        re.MULTILINE,
    )
    patched, hit_count = block.subn(rf"\g<1>{new_status}", raw)
    if hit_count != 1:
        raise SystemExit(f"{topic_id}의 status 줄을 정확히 찾지 못했다 (매칭 {hit_count}건).")
    BACKLOG_PATH.write_text(patched, encoding="utf-8")


def is_core(topic: dict) -> bool:
    return topic["category"] in CORE_CATEGORIES


def count_published(topics: list[dict]) -> tuple[int, int]:
    """이미 발행된 글의 (core, general) 편수."""
    done = [t for t in topics if t["status"] == "done"]
    core = sum(1 for t in done if is_core(t))
    return core, len(done) - core


def pick_general(data: dict, count: int) -> list[dict]:
    """일반 트랙에서 누적 core 비율이 목표(60%)에 가까워지도록 탐욕적으로 고른다."""
    topics = data["topics"]
    target_core = data["meta"]["target_ratio"]["core"]
    core_done, general_done = count_published(topics)

    available = [
        t for t in topics
        if t["status"] == "todo" and track_of(t) == "general"
    ]
    picked: list[dict] = []

    for _ in range(min(count, len(available))):
        core_pool = [t for t in available if is_core(t) and t not in picked]
        plain_pool = [t for t in available if not is_core(t) and t not in picked]
        if not core_pool and not plain_pool:
            break

        total = core_done + general_done + len(picked)
        current_core = core_done + sum(1 for t in picked if is_core(t))
        # 다음 한 편을 core로 뽑았을 때와 아닐 때의 목표 이탈도를 비교
        gap_if_core = abs((current_core + 1) / (total + 1) - target_core)
        gap_if_plain = abs(current_core / (total + 1) - target_core)

        prefer_core = gap_if_core <= gap_if_plain
        pool = (core_pool or plain_pool) if prefer_core else (plain_pool or core_pool)
        picked.append(pool[0])

    return picked


def pick_sequential(data: dict, track: str, count: int) -> list[dict]:
    """백로그 순서대로 고른다.

    제품 시리즈와 기본 문법은 순서대로 쌓아야 시리즈로 읽히므로 비율 계산을 하지 않는다.
    """
    available = [
        t for t in data["topics"]
        if t["status"] == "todo" and track_of(t) == track
    ]
    return available[:count]


def pick_topics(data: dict, counts: dict[str, int] | None = None) -> list[dict]:
    counts = counts or daily_plan(data)
    picked: list[dict] = []
    for track in TRACKS:
        if track == "general":
            continue
        picked += pick_sequential(data, track, counts.get(track, 0))
    return picked + pick_general(data, counts.get("general", 0))


def cmd_pick(args: argparse.Namespace) -> int:
    data = load_backlog()
    counts = daily_plan(data)
    for track in TRACKS:
        override = getattr(args, track, None)
        if override is not None:
            counts[track] = override

    picked = pick_topics(data, counts)
    if not picked:
        print("백로그에 todo 주제가 없다. topics/backlog.yaml을 보충할 것.")
        return 1

    published = published_index()
    today = dt.date.today().isoformat()
    print(f"# {today} 작성 대상 {len(picked)}편\n")

    for i, topic in enumerate(picked, 1):
        area = topic["category"]
        if topic.get("subcategory"):
            area += f"/{topic['subcategory']}"
        label = TRACK_LABEL[track_of(topic)]
        print(f"[{i}] {topic['id']} · {label} · {area} · {topic['difficulty']}")
        print(f"    제목: {topic['title']}")
        print(f"    각도: {topic['angle']}")
        print(f"    예제: {topic['code']}  태그: {', '.join(topic['tags'])}")
        if topic.get("product"):
            print(f"    제품: {topic['product']} {topic['product_version']}"
                  f"  (버전을 본문과 프론트매터에 반드시 명시)")

        feature = topic.get("feature")
        if feature:
            siblings = [p for p in published.get(feature, []) if p["topic_id"] != topic["id"]]
            if siblings:
                print(f"    같은 기능({feature})으로 이미 쓴 글 — 링크와 비교 절을 넣을 것:")
                for sibling in siblings:
                    origin = sibling["product"] or sibling["environment"] or "?"
                    print(f"      · {sibling['title']}  [{origin}]")
                    print(f"        {sibling['path']}")
            else:
                print(f"    같은 기능({feature})으로 쓴 글 없음 — 비교 절 불필요")
        print()

    for track, need in counts.items():
        remaining = sum(
            1 for t in data["topics"]
            if t["status"] == "todo" and track_of(t) == track
        )
        if not need:
            print(f"{track:8s} todo {remaining:3d}개 (오늘은 배정 없음)")
            continue
        flag = "  ← 보충 필요" if remaining <= data["meta"]["low_watermark"] else ""
        print(f"{track:8s} todo {remaining:3d}개 (약 {remaining // need}일분){flag}")
    return 0


# ---------------------------------------------------------------- 제품 간 비교 연결

RELATED_BLOCK = re.compile(
    r"<!-- related:start -->\n.*?<!-- related:end -->\n", re.DOTALL
)


def read_meta(path: Path) -> dict | None:
    fm_match = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    return yaml.safe_load(fm_match.group(1)) if fm_match else None


def published_index() -> dict[str, list[dict]]:
    """feature 키별로 이미 쓴 글 목록을 모은다."""
    index: dict[str, list[dict]] = {}
    for path in sorted(POSTS_DIR.glob("**/index.md")):
        meta = read_meta(path)
        if not meta or not meta.get("feature"):
            continue
        environment = meta.get("environment") or []
        index.setdefault(meta["feature"], []).append({
            "topic_id": meta.get("topic_id", ""),
            "title": meta.get("title", path.parent.name),
            "product": (
                f"{meta['product']} {meta.get('product_version', '')}".strip()
                if meta.get("product") else ""
            ),
            "environment": ", ".join(environment) if environment else "",
            "path": path,
        })
    return index


def cmd_related(args: argparse.Namespace) -> int:
    index = published_index()
    features = [args.feature] if args.feature else sorted(index)
    if not features:
        print("feature가 지정된 글이 없다.")
        return 1

    for feature in features:
        entries = index.get(feature, [])
        print(f"\n[{feature}] {len(entries)}편")
        for entry in entries:
            origin = entry["product"] or entry["environment"] or "?"
            print(f"  {entry['title']}")
            print(f"    {origin}  ·  {entry['path'].relative_to(POSTS_DIR)}")
    return 0


def cmd_relink(args: argparse.Namespace) -> int:
    """feature가 같은 글들끼리 서로를 가리키는 블록을 다시 만든다.

    새 글이 추가되면 기존 글에도 역링크가 생겨야 하므로 매번 전체를 재생성한다.
    """
    index = published_index()
    changed = 0

    for feature, entries in index.items():
        if len(entries) < 2:
            continue
        for entry in entries:
            others = [e for e in entries if e["path"] != entry["path"]]
            rows = []
            for other in others:
                rel = os.path.relpath(other["path"], entry["path"].parent)
                rel = rel.replace(os.sep, "/")
                origin = other["product"] or other["environment"] or ""
                suffix = f" — {origin}" if origin else ""
                rows.append(f"> - [{other['title']}]({rel}){suffix}")

            block = (
                "<!-- related:start -->\n"
                f"> **같은 기능을 다른 환경에서 다룬 글** (`{feature}`)\n"
                + "\n".join(rows)
                + "\n<!-- related:end -->\n"
            )
            text = entry["path"].read_text(encoding="utf-8")
            if RELATED_BLOCK.search(text):
                patched = RELATED_BLOCK.sub(lambda _: block, text)
            else:  # 첫 문단 앞, 프론트매터 바로 뒤에 넣는다
                fm_match = FRONTMATTER.match(text)
                cut = fm_match.end()
                patched = text[:cut] + "\n" + block + text[cut:]
            if patched != text:
                entry["path"].write_text(patched, encoding="utf-8")
                changed += 1
                print(f"갱신: {entry['path'].parent.relative_to(POSTS_DIR)}  ({feature})")

    print(f"\n{changed}개 글의 관련 글 블록을 갱신했다.")
    return 0


TITLE_LINE = re.compile(r'^title:\s*"(.*)"\s*$', re.MULTILINE)


def titles_at(base: str) -> dict[str, str]:
    """git 의 base 시점에 각 글이 달고 있던 제목. 키는 저장소 기준 경로."""
    result = subprocess.run(
        ["git", "grep", "-E", "^title:", base, "--", "posts/**/index.md"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True,
    )
    found: dict[str, str] = {}
    for line in result.stdout.splitlines():
        _, path, rest = line.split(":", 2)
        match = TITLE_LINE.match(rest)
        if match:
            found.setdefault(path, match.group(1))
    return found


def sync_topic_titles() -> int:
    """백로그와 발행 목록의 제목을 topic_id 로 찾아 글의 현재 제목에 맞춘다.

    글을 쓰면서 제목을 다듬으면 목록에는 처음 정한 제목이 남는다. 옛 제목 문구로
    찾아서는 이런 줄이 걸리지 않으므로 번호로 찾는다. 바꾼 줄 수를 돌려준다.
    """
    titles: dict[str, str] = {}
    for path in POSTS_DIR.rglob("index.md"):
        front = FRONTMATTER.match(path.read_text(encoding="utf-8"))
        if not front:
            continue
        title = TITLE_LINE.search(front.group(0))
        topic = re.search(r"^topic_id:\s*(\S+)", front.group(0), re.MULTILINE)
        if title and topic:
            titles[topic.group(1)] = title.group(1)

    count = 0

    def replace(match: re.Match) -> str:
        nonlocal count
        new = titles.get(match["id"])
        if new is None or new == match["title"]:
            return match.group(0)
        count += 1
        return f'{match["head"]}{new}{match["tail"]}'

    rules = [
        (ROOT / "topics" / "backlog.yaml",
         r'(?P<head>^\s*- id: (?P<id>\S+)\n\s*title: ")(?P<title>.*)(?P<tail>"\s*)$'),
        (PUBLISHED_PATH,
         r"(?P<head>^\| \S+ \| (?P<id>\S+) \| [^|]+ \| )(?P<title>.*)(?P<tail> \|)$"),
    ]
    for path, rule in rules:
        text = path.read_text(encoding="utf-8")
        patched = re.sub(rule, replace, text, flags=re.MULTILINE)
        if patched != text:
            path.write_text(patched, encoding="utf-8")
    return count


def sync_link_titles() -> int:
    """제목 모양으로 적힌 글 사이 링크를, 가리키는 글의 현재 제목에 맞춘다.

    제목을 조금 줄여 적은 링크는 옛 제목 문구로 찾아지지 않으므로 경로로 찾는다.
    "앞 글", "보증 글"처럼 문장 안에서 짧게 부른 링크는 일부러 그렇게 쓴 것이라 둔다.
    """
    texts = {p.resolve(): p.read_text(encoding="utf-8") for p in POSTS_DIR.rglob("index.md")}
    titles = {}
    for path, text in texts.items():
        match = TITLE_LINE.search(text)
        if match:
            titles[path] = match.group(1)

    link = re.compile(r"(?<!!)\[(?P<label>[^\[\]\n]+)\]\((?P<target>[^)\s]+/index\.md)\)")
    count = 0
    for path, text in texts.items():
        def replace(match: re.Match) -> str:
            nonlocal count
            label, target = match["label"], match["target"]
            if "://" in target or not (" — " in label or label.startswith("기출문제")):
                return match.group(0)
            title = titles.get((path.parent / target).resolve())
            if title is None or title == label or "[" in title:
                return match.group(0)
            count += 1
            return f"[{title}]({target})"

        patched = link.sub(replace, text)
        if patched != text:
            path.write_text(patched, encoding="utf-8")
    return count


def cmd_sync_titles(args: argparse.Namespace) -> int:
    """글 제목을 고친 뒤, 같은 제목이 적힌 다른 자리를 새 제목으로 맞춘다.

    제목은 백로그·발행 목록·다른 글의 링크·예제 README 에도 적힌다. 손으로 맞추면
    빠뜨린다. 본문에 우연히 같은 문구가 있을 수 있으므로 제목이 놓이는 모양일 때만 바꾼다.
    """
    by_topic = sync_topic_titles()
    print(f"topic_id 로 백로그·발행 목록의 제목 {by_topic}곳을 맞췄다.")
    print(f"경로로 글 사이 링크의 제목 {sync_link_titles()}곳을 맞췄다.")

    renamed = {}
    for path, old in titles_at(args.base).items():
        full = ROOT / path
        if not full.exists():
            continue
        match = TITLE_LINE.search(full.read_text(encoding="utf-8"))
        if match and match.group(1) != old:
            if renamed.get(old, match.group(1)) != match.group(1):
                print(f"[주의] 옛 제목이 같은 글이 둘 이상이다: {old}")
            renamed[old] = match.group(1)
    if not renamed:
        print("바뀐 제목이 없다.")
        return 0

    # 한 번에 훑어 치환한다. 차례로 하면 새 제목이 다른 글의 옛 제목일 때 두 번 바뀐다.
    names = "|".join(re.escape(old) for old in sorted(renamed, key=len, reverse=True))
    pattern = re.compile(
        rf'(?P<head>\[|^\s*title:\s*["\']?|\| |^# 예제 코드 — |^# )(?P<old>{names})'
        rf'(?=\]\(|["\']?\s*$| \|)',
        re.MULTILINE,
    )
    targets = [ROOT / "topics" / "backlog.yaml", ROOT / "topics" / "published.md"]
    targets += sorted(POSTS_DIR.rglob("index.md")) + sorted(POSTS_DIR.rglob("code/README.md"))
    changed = 0
    for path in targets:
        text = path.read_text(encoding="utf-8")
        patched = pattern.sub(lambda m: m["head"] + renamed[m["old"]], text)
        if patched != text:
            path.write_text(patched, encoding="utf-8")
            changed += 1
    print(f"제목 {len(renamed)}개 변경 · 파일 {changed}개를 맞췄다. 이어서 index 를 돌린다.")
    return 0


MD_LINK = re.compile(r"(?P<head>\]\()(?P<target>[^)\s#]+)(?P<tail>[^)]*\))")


def cmd_recategorize(args: argparse.Namespace) -> int:
    """글을 같은 카테고리의 다른 하위 분류로 옮기고, 경로가 적힌 자리를 모두 맞춘다.

    폴더만 옮기면 그 글을 가리키던 링크와 그 글이 걸어 둔 링크가 양쪽 다 끊긴다.
    옮기기 전 위치로 링크를 풀어 실제 파일을 찾은 뒤, 옮긴 위치에서 다시 상대경로로 적는다.
    """
    moves: dict[Path, Path] = {}
    for item in args.post:
        old = Path(item).resolve()
        if not (old / "index.md").exists():
            raise SystemExit(f"글 폴더가 아니다: {item}")
        new = POSTS_DIR / old.relative_to(POSTS_DIR).parts[0] / args.to / old.name
        if new.exists():
            raise SystemExit(f"옮길 자리에 이미 있다: {new.relative_to(ROOT)}")
        moves[old] = new

    def moved(path: Path) -> Path:
        for old, new in moves.items():
            if path == old or old in path.parents:
                return new / path.relative_to(old)
        return path

    # 링크는 옮기기 전 위치를 기준으로 풀어야 하므로 새 내용을 먼저 다 만든다
    patched: dict[Path, str] = {}
    links = 0
    for path in sorted(POSTS_DIR.rglob("*.md")):
        text = path.read_text(encoding="utf-8")

        def relink_one(match: re.Match) -> str:
            nonlocal links
            target = match["target"]
            if "://" in target or target.startswith("mailto:"):
                return match.group(0)
            full = Path(os.path.normpath(path.parent / target))
            if not full.exists() or (moved(full) == full and moved(path) == path):
                return match.group(0)
            rel = os.path.relpath(moved(full), moved(path).parent).replace(os.sep, "/")
            rel += "/" if target.endswith("/") else ""
            if rel == target:
                return match.group(0)
            links += 1
            return match["head"] + rel + match["tail"]

        after = MD_LINK.sub(relink_one, text)
        if path.name == "index.md" and path.parent in moves:
            front = FRONTMATTER.match(after).group(0)
            if re.search(r"^subcategory:", front, re.MULTILINE):
                fixed = re.sub(r"^subcategory:.*$", f"subcategory: {args.to}", front,
                               flags=re.MULTILINE)
            else:
                fixed = re.sub(r"^(categories:.*)$", rf"\1\nsubcategory: {args.to}", front,
                               count=1, flags=re.MULTILINE)
            after = fixed + after[len(front):]
        if after != text:
            patched[moved(path)] = after

    topic_ids = set()
    for old, new in moves.items():
        front = FRONTMATTER.match((old / "index.md").read_text(encoding="utf-8")).group(0)
        topic = re.search(r"^topic_id:\s*(\S+)", front, re.MULTILINE)
        if topic:
            topic_ids.add(topic.group(1))
        new.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "mv", str(old), str(new)], cwd=ROOT, check=True)
        record = new / "code" / OUTPUT_NAME
        if record.exists():  # 머리말의 글 위치만 새 자리로 바꾼다. 결과는 그대로다
            text = record.read_text(encoding="utf-8")
            record.write_text(text.replace(str(old.relative_to(ROOT)),
                                           str(new.relative_to(ROOT)), 1), encoding="utf-8")
    for path, text in patched.items():
        path.write_text(text, encoding="utf-8")

    backlog = ROOT / "topics" / "backlog.yaml"
    blocks = re.split(r"(?m)^(?=  - id: )", backlog.read_text(encoding="utf-8"))
    for i, block in enumerate(blocks):
        head = re.match(r"  - id: (\S+)", block)
        if not head or head.group(1) not in topic_ids:
            continue
        if re.search(r"(?m)^    subcategory:", block):
            blocks[i] = re.sub(r"(?m)^    subcategory:.*$", f"    subcategory: {args.to}", block)
        else:
            blocks[i] = re.sub(r"(?m)^(    category:.*)$", rf"\1\n    subcategory: {args.to}",
                               block, count=1)
    backlog.write_text("".join(blocks), encoding="utf-8")

    print(f"글 {len(moves)}편을 {args.to} 로 옮기고 링크 {links}곳을 맞췄다. 이어서 relink, index 를 돌린다.")
    return 0


def cmd_fill_body(args: argparse.Namespace) -> int:
    """본문에 결과만 실린 블록에, code/output.txt 에서 그 결과를 낸 쿼리를 옮겨 넣는다.

    결과 줄은 고치지 않는다. 기록과 맞춰지지 않는 블록은 사람이 보도록 알려만 준다.
    """
    import query_trace

    posts = ([Path(p).resolve() / "index.md" for p in args.post]
             or sorted(POSTS_DIR.rglob("index.md")))
    total: collections.Counter = collections.Counter()
    for path in posts:
        record = path.parent / "code" / OUTPUT_NAME
        if not record.exists():
            continue
        log = record.read_text(encoding="utf-8")
        text = path.read_text(encoding="utf-8")
        filled, stats = query_trace.fill_body(text, log)
        total.update({kind: len(blocks) for kind, blocks in stats.items()})
        if filled != text:
            total["글"] += 1
            if not args.dry_run:
                path.write_text(filled, encoding="utf-8")
        if stats["tied"]:
            print(f"[직접 확인] {path.parent.relative_to(POSTS_DIR)} — "
                  f"같은 결과가 기록에 여럿인 블록 {len(stats['tied'])}개")
        if stats["mismatch"]:
            print(f"[직접 확인] {path.parent.relative_to(POSTS_DIR)} — "
                  f"기록과 맞지 않는 블록 {len(stats['mismatch'])}개")
    print(f"글 {total['글']}편, 블록 {total['filled']}개에 쿼리를 넣었다. "
          f"이미 있음 {total['has'] + total['shown']} · 낸 쿼리 없음 {total['none']} · "
          f"직접 확인 {total['mismatch'] + total['tied']}")
    return 0


def post_dir_for(topic: dict, day: dt.date, slug: str) -> Path:
    """글이 들어갈 경로를 만든다.

    분야별로 찾아보기 쉽도록 카테고리 폴더 아래에 둔다. 특정 제품·도구에 묶인
    주제는 subcategory를 한 단계 더 둔다 (예: posts/Database/oracle/...).
    """
    parts = [topic["category"]]
    if topic.get("subcategory"):
        parts.append(topic["subcategory"])
    return POSTS_DIR.joinpath(*parts) / f"{day.isoformat()}-{slug}"


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if not slug:
        raise SystemExit("slug는 영문 소문자/숫자로 지정한다.")
    return slug


def cmd_new(args: argparse.Namespace) -> int:
    data = load_backlog()
    topic = next((t for t in data["topics"] if t["id"] == args.topic_id), None)
    if topic is None:
        print(f"주제 {args.topic_id}를 백로그에서 찾을 수 없다.")
        return 1

    today = dt.date.today()
    slug = slugify(args.slug)
    post_dir = post_dir_for(topic, today, slug)
    if post_dir.exists():
        print(f"이미 존재한다: {post_dir}")
        return 1

    # 백로그가 code: none 이라고 한 주제는 실행 예제가 없다. 그런데도 빈 code/ 를
    # 만들어 두면 회차가 rm -rf 로 지우려 하고, rm 은 허용 규칙에 없어 거기서 멈춘다.
    # 만들지 않는 편이 맞다. 나중에 예제가 생기면 그때 만들면 된다.
    needs_code = (topic.get("code") or "none") != "none"
    if needs_code:
        (post_dir / "code").mkdir(parents=True)
    post_dir.mkdir(parents=True, exist_ok=True)
    (post_dir / "fig").mkdir()

    is_product = track_of(topic) == "product"
    product_lines = ""
    if is_product:
        product_lines = (
            f"product: {topic['product']}\n"
            f"product_version: \"{topic['product_version']}\"\n"
        )
    # 제품 글은 기본이 매뉴얼 근거다. 실행 환경이 있으면 executed로 올린다.
    # 제품·기술사 글은 실행할 수 없는 경우가 많다. 기본을 매뉴얼 근거로 두고
    # 실행 환경이 있으면 executed로 올린다.
    verification = "executed" if track_of(topic) in ("basics", "general") else "manual-only"
    environment = f'["{topic["product"]} {topic["product_version"]}"]' if is_product else "[]"

    # 프론트매터도 YAML 이라 null·true 같은 태그는 따옴표가 있어야 문자열로 읽힌다.
    tags = ", ".join(
        str(t) if isinstance(yaml.safe_load(str(t)), str) else f'"{t}"'
        for t in topic["tags"]
    )
    # code/ 가 없으면 그 링크는 깨진 링크다. lint 가 실패로 잡는다.
    example_link = "\n전체 소스: [`code/`](code/)\n" if needs_code else "\n"
    index_md = f"""---
title: "{topic['title']}"
date: {today.isoformat()}
categories: [{topic["category"]}]
subcategory: {topic.get("subcategory") or ""}
track: {track_of(topic)}
tags: [{tags}]
description: ""
difficulty: {topic['difficulty']}
{product_lines}feature: {topic.get("feature") or ""}
environment: {environment}
verification: {verification}
verified: false
topic_id: {topic['id']}
---

## 들어가며

## 개념

## 구조

![](fig/.svg)

> **출처**: 공식 문서 링크 (섹션·앵커까지)

## 동작 원리

## 실습 예제
{example_link}
## 실무에서 주의할 점

## 정리

## 참고 자료
"""
    (post_dir / "index.md").write_text(index_md, encoding="utf-8")
    if needs_code:
        (post_dir / "code" / "README.md").write_text(
            f"# 예제 코드 — {topic['title']}\n\n## 실행\n\n```bash\n```\n",
            encoding="utf-8",
        )

    set_status(topic["id"], "writing")
    print(f"생성: {post_dir.relative_to(ROOT)}")
    if not needs_code:
        print("  code/ 는 만들지 않았다 (백로그가 code: none). 예제가 생기면 그때 만든다.")
    return 0


def cmd_done(args: argparse.Namespace) -> int:
    data = load_backlog()
    topic = next((t for t in data["topics"] if t["id"] == args.topic_id), None)
    if topic is None:
        print(f"주제 {args.topic_id}를 찾을 수 없다.")
        return 1

    set_status(topic["id"], "done")

    today = dt.date.today().isoformat()
    line = f"| {today} | {topic['id']} | {topic['category']} | {topic['title']} |\n"
    if not PUBLISHED_PATH.exists():
        PUBLISHED_PATH.write_text(
            "# 발행 이력\n\n새 주제를 고르기 전 이 목록에서 중복을 확인한다.\n\n"
            "| 날짜 | ID | 카테고리 | 제목 |\n|---|---|---|---|\n",
            encoding="utf-8",
        )
    with PUBLISHED_PATH.open("a", encoding="utf-8") as fp:
        fp.write(line)
    print(f"완료 처리: {topic['id']} — {topic['title']}")
    return 0


# 도식 SVG가 쓰는 font-family 이름들. 이 이름으로 한글 폰트를 등록해야
# reportlab이 한글을 두부(■)로 그리지 않는다.
SVG_FONT_NAMES = ("Segoe UI", "Malgun Gothic", "sans-serif", "Helvetica")

KOREAN_FONT_CANDIDATES = (
    # (일반, 굵게)
    (r"C:\Windows\Fonts\malgun.ttf", r"C:\Windows\Fonts\malgunbd.ttf"),
    ("/usr/share/fonts/truetype/nanum/NanumGothic.ttf",
     "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf"),
    ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
     "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
)

_fonts_ready: bool | None = None


def register_korean_fonts() -> bool:
    """한글이 그려지도록 폰트를 reportlab에 등록한다.

    svglib은 SVG의 font-family 이름을 그대로 reportlab에 넘긴다. 그 이름으로 등록된
    폰트가 없으면 Helvetica로 떨어지고, Helvetica에는 한글 글리프가 없어 ■로 나온다.
    """
    global _fonts_ready
    if _fonts_ready is not None:
        return _fonts_ready

    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    regular = bold = None
    for regular_path, bold_path in KOREAN_FONT_CANDIDATES:
        if Path(regular_path).exists():
            regular = regular_path
            bold = bold_path if Path(bold_path).exists() else regular_path
            break

    if regular is None:
        _fonts_ready = False
        return False

    for name in SVG_FONT_NAMES:
        pdfmetrics.registerFont(TTFont(name, regular))
        pdfmetrics.registerFont(TTFont(f"{name}-Bold", bold))
        pdfmetrics.registerFontFamily(name, normal=name, bold=f"{name}-Bold")

    _fonts_ready = True
    return True


def rasterize(svg_path: Path, out_dir: Path, scale: float = 2.0) -> Path | None:
    """도식 SVG를 PNG로 굽는다.

    티스토리·네이버 에디터는 SVG 업로드를 받아주지 않는 경우가 많다. PNG는 어디서나 된다.
    svglib이 없으면 건너뛰고 None을 돌려준다 (SVG 원본은 그대로 남는다).
    """
    try:
        from reportlab.graphics import renderPM
        from svglib.svglib import svg2rlg
    except ImportError:
        return None

    if not register_korean_fonts():
        raise SystemExit(
            "한글 폰트를 찾지 못했다. 이대로 구우면 한글이 ■로 나온다.\n"
            "KOREAN_FONT_CANDIDATES에 쓸 수 있는 폰트 경로를 추가할 것."
        )

    drawing = svg2rlg(str(svg_path))
    if drawing is None:
        return None

    drawing.scale(scale, scale)  # 2배로 구워야 블로그에서 글자가 또렷하다
    drawing.width *= scale
    drawing.height *= scale

    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{svg_path.stem}.png"
    renderPM.drawToFile(drawing, str(out_path), fmt="PNG", dpi=72)
    return out_path


LOCAL_LINK = re.compile(r"\[([^\]]*)\]\((?!https?:|#)([^)]+)\)")


def github_owner_repo() -> tuple[str, str, str] | None:
    """(소유자, 저장소, 브랜치). origin 이 GitHub 이 아니면 None."""
    try:
        url = subprocess.run(["git", "remote", "get-url", "origin"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.strip()
        branch = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    match = re.search(r"github\.com[:/]([^/]+)/(.+?)(?:\.git)?$", url)
    return (match.group(1), match.group(2), branch) if match else None


def repo_blob_base() -> str | None:
    """소스와 기록 파일을 사람이 읽을 수 있게 가리키는 주소."""
    info = github_owner_repo()
    return None if info is None else f"https://github.com/{info[0]}/{info[1]}/blob/{info[2]}/"


def repo_cdn_base() -> str | None:
    """공개 저장소의 파일을 그대로 가리키는 CDN 주소를 만든다.

    저장소가 공개라서 도식이 이미 인터넷에 올라가 있다. 굳이 PNG로 구워
    에디터에 하나씩 올릴 이유가 없다. jsDelivr 는 image/svg+xml 로 내려주므로
    마크다운 이미지 문법이 그대로 먹는다. raw.githubusercontent.com 도 되지만
    GitHub 이 CDN 용도로 쓰지 말라고 안내하므로 jsDelivr 를 쓴다.
    """
    info = github_owner_repo()
    return None if info is None else f"https://cdn.jsdelivr.net/gh/{info[0]}/{info[1]}@{info[2]}/"


def pushed_state(path: Path) -> str:
    """그 파일이 원격에 그대로 올라가 있는지. CDN 주소는 올라간 것만 가리킨다."""
    rel = path.resolve().relative_to(ROOT).as_posix()
    try:
        in_remote = subprocess.run(["git", "cat-file", "-e", f"origin/HEAD:{rel}"],
                                   cwd=ROOT, capture_output=True).returncode == 0
        dirty = subprocess.run(["git", "status", "--porcelain", "--", rel],
                               cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "확인 불가"
    if not in_remote:
        return "원격에 없음 — 푸시해야 보인다"
    return "원격과 다름 — 푸시해야 최신이 보인다" if dirty else "올라가 있음"


def copy_to_clipboard(text: str) -> bool:
    if platform.system() == "Windows":
        # clip.exe 는 UTF-16LE 를 받는다. UTF-8 로 주면 한글이 깨진다.
        # BOM 은 붙이지 않는다 — 붙이면 클립보드 첫 글자(U+FEFF)로 딸려 들어가,
        # 붙여넣은 글의 첫 줄이 '##' 로 시작하지 않게 되어 제목으로 안 바뀐다.
        command, payload = ["clip"], text.encode("utf-16-le")
    elif platform.system() == "Darwin":
        command, payload = ["pbcopy"], text.encode("utf-8")
    else:
        command, payload = ["xclip", "-selection", "clipboard"], text.encode("utf-8")
    if shutil.which(command[0]) is None:
        return False
    try:
        subprocess.run(command, input=payload, check=True)
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def find_post(slug: str) -> Path | None:
    # slug 가 같은 글이 있을 때는 날짜까지 붙은 폴더 이름으로 가려 부른다
    matches = (sorted(POSTS_DIR.glob(f"**/{slug}/index.md"))
               or sorted(POSTS_DIR.glob(f"**/*-{slug}/index.md")))
    return matches[-1] if matches else None


def portable_body(source: Path, images: str) -> tuple[dict, str, list, int] | None:
    """플랫폼에 붙여넣어도 그림과 링크가 살아 있는 본문을 만든다.

    저장소 안에서만 뜻이 있는 상대 경로가 셋 있다 — 도식, code/, 다른 글.
    그대로 붙여넣으면 그림은 안 뜨고 링크는 전부 죽는다. 저장소가 공개라
    셋 다 인터넷 주소로 바꿀 수 있다.
    """
    raw = source.read_text(encoding="utf-8")
    fm_match = FRONTMATTER.match(raw)
    if not fm_match:
        print("프론트매터가 없다.")
        return None

    meta = yaml.safe_load(fm_match.group(1))
    body = raw[fm_match.end():]
    figures = FIGURE_IMAGE.findall(body)

    cdn = repo_cdn_base() if images == "cdn" else None
    if images == "cdn" and cdn is None:
        print("[NG] origin 이 GitHub 저장소가 아니다. --images png 로 돌린다.")
        return None

    if cdn:
        def to_url(match: re.Match) -> str:
            rel = (source.parent / match.group(2)).resolve().relative_to(ROOT).as_posix()
            return f"![{match.group(1)}]({cdn}{rel})"
        body = FIGURE_IMAGE.sub(to_url, body)
    else:
        # PNG로 구워 하나씩 올리는 길. 자리에 표식을 남겨 빠뜨리지 않게 한다.
        body = FIGURE_IMAGE.sub(
            lambda m: f"[[도식 {m.group(2)} — 업로드 후 이 줄을 이미지로 교체]]", body
        )

    blob = repo_blob_base()
    dead = 0
    if blob:
        def to_blob(match: re.Match) -> str:
            target = (source.parent / match.group(2)).resolve()
            if not target.exists() or not target.is_relative_to(ROOT):
                return match.group(0)
            return f"[{match.group(1)}]({blob}{target.relative_to(ROOT).as_posix()})"
        body, dead = LOCAL_LINK.subn(to_blob, body)

    return meta, body.lstrip(), figures, dead


def report_figures(source: Path, figures: list, cdn: bool, png_dir: Path) -> None:
    if figures and cdn:
        print(f"\n도식 {len(figures)}개 — 저장소 주소로 바꿔 넣었다. 업로드할 것이 없다.")
        stale = 0
        for _alt_text, rel_path in figures:
            state = pushed_state(source.parent / rel_path)
            if state != "올라가 있음":
                stale += 1
            print(f"  {rel_path}  [{state}]")
        if stale:
            print(f"\n  [주의] {stale}개가 아직 원격에 없거나 다르다. "
                  "먼저 푸시해야 블로그에서 그림이 뜬다.")
    elif figures:
        print(f"\n업로드할 도식 {len(figures)}개 (PNG로 구워 둠):")
        missing_converter = False
        for alt_text, rel_path in figures:
            png_path = rasterize(source.parent / rel_path, png_dir)
            if png_path is None:
                missing_converter = True
                print(f"  {source.parent / rel_path}  (PNG 변환 실패 — SVG 원본)")
            else:
                print(f"  {png_path}")
            print(f"      대체 텍스트: {alt_text}")
        print("  변환본의 [[도식 ...]] 표식 자리에 업로드한 이미지를 넣을 것.")
        if missing_converter:
            print("\n  PNG 변환기가 없다: python -m pip install svglib reportlab")


def print_publish_info(meta: dict, platform_name: str) -> None:
    print(f"--- {platform_name} 발행 정보 (에디터에 직접 입력) ---")
    print(f"제목    : {meta['title']}")
    print(f"카테고리: {meta['categories'][0]}")
    print(f"태그    : {','.join(str(t) for t in meta['tags'])}")
    print(f"요약    : {meta.get('description', '')}")


# --- 네이버 이관 대장 --------------------------------------------------------
#
# 1,019 편을 옮기는 일은 한 번에 끝나지 않는다. 어디까지 올렸는지 적어 두지
# 않으면 다음에 어디서 이어야 할지 알 수 없고, 같은 글을 두 번 올리게 된다.
#
# 대장은 저장소 안에 둔다. 네이버 글 주소는 어차피 공개된 것이라 공개 저장소에
# 들어가도 문제가 없고, 이 저장소가 곧 글의 원본이므로 같이 움직이는 편이 낫다.

NAVER_LEDGER_PATH = ROOT / "topics" / "naver.yaml"


def load_naver_ledger() -> dict:
    if not NAVER_LEDGER_PATH.exists():
        return {}
    data = yaml.safe_load(NAVER_LEDGER_PATH.read_text(encoding="utf-8"))
    return data.get("posted", {}) if isinstance(data, dict) else {}


def save_naver_ledger(posted: dict) -> None:
    NAVER_LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    body = yaml.safe_dump({"posted": posted}, allow_unicode=True,
                          sort_keys=True, default_flow_style=False)
    header = (
        "# 네이버 블로그로 옮긴 글의 대장. blog.py naver-done 이 적는다.\n"
        "# 손으로 고치지 않는다 — naver-queue 가 이 파일을 보고 다음 글을 고른다.\n"
    )
    NAVER_LEDGER_PATH.write_text(header + body, encoding="utf-8")


def post_slug(index_md: Path) -> str:
    """폴더 이름 앞의 날짜를 떼어 낸 slug. naver <slug> 가 받는 값과 같다."""
    return re.sub(r"^\d{4}-\d{2}-\d{2}-", "", index_md.parent.name)


def naver_waiting() -> tuple[list[tuple[str, str, Path]], dict]:
    """아직 안 올린 글(오래된 순)과 대장. 커밋되지 않은 글은 올릴 때가 아니라 뺀다."""
    posted = load_naver_ledger()
    tracked = tracked_posts()

    waiting = []
    for path in sorted(POSTS_DIR.rglob("index.md")):
        if tracked is not None:
            rel = path.relative_to(ROOT).as_posix()
            if rel not in tracked:
                continue
        slug = post_slug(path)
        if slug not in posted:
            waiting.append((path.parent.name, slug, path))
    return waiting, posted


def cmd_naver_next(args: argparse.Namespace) -> int:
    """다음 글 하나를 골라 변환하고 클립보드에 담는다. 붙여넣기 직전 상태까지 만든다."""
    waiting, posted = naver_waiting()
    if not waiting:
        print("남은 글이 없다.")
        return 0
    if args.skip >= len(waiting):
        print(f"건너뛸 수 있는 글이 {len(waiting)}편뿐이다.")
        return 1

    folder, slug, _ = waiting[args.skip]
    print(f"[{len(posted) + 1:,}번째 / 남음 {len(waiting):,}편] {folder}\n")
    rc = cmd_naver(argparse.Namespace(slug=slug, copy=not args.no_copy))
    if rc != 0:
        return rc

    print("\n에디터에 붙여넣고 발행한 뒤 아래를 실행한다.")
    print(f"  python scripts/blog.py naver-done {slug} --url <발행된 글 주소>")
    return 0


def cmd_naver_queue(args: argparse.Namespace) -> int:
    waiting, posted = naver_waiting()
    total = len(waiting) + len(posted)
    print(f"네이버 이관 — 올림 {len(posted):,}편 / 남음 {len(waiting):,}편 "
          f"/ 전체 {total:,}편")
    if not waiting:
        print("\n남은 글이 없다.")
        return 0

    print(f"\n다음 {min(args.limit, len(waiting))}편 (오래된 순)\n")
    for folder, slug, path in waiting[:args.limit]:
        print(f"  {folder}")
        print(f"    python scripts/blog.py naver {slug} --copy")
    print("\n붙여넣어 발행한 뒤 주소를 적어 둔다.")
    print("  python scripts/blog.py naver-done <slug> --url <네이버 글 주소>")
    return 0


def cmd_naver_done(args: argparse.Namespace) -> int:
    source = find_post(args.slug)
    if source is None:
        print(f"posts/**/*-{args.slug}/index.md 를 찾을 수 없다.")
        return 1

    posted = load_naver_ledger()
    slug = post_slug(source)
    if slug in posted and not args.force:
        print(f"[주의] 이미 올린 것으로 적혀 있다: {posted[slug].get('url', '(주소 없음)')}")
        print("       다시 적으려면 --force 를 준다.")
        return 1

    posted[slug] = {"url": args.url, "posted_at": dt.date.today().isoformat()}
    save_naver_ledger(posted)
    print(f"적었다: {slug} → {args.url}")
    print(f"남은 글은 blog.py naver-queue 로 본다. (올림 {len(posted):,}편)")
    return 0


NEW_BLOCK = re.compile(r"^\s*(#{1,6}\s|[-*+]\s|\d+[.)]\s|>|\||!\[|<|```|~~~|-{3,}\s*$|\*{3,}\s*$)")
LIST_ITEM = re.compile(r"^\s*([-*+]|\d+[.)])\s")


def unwrap_paragraphs(text: str) -> str:
    """한 문단을 여러 줄로 나눠 쓴 것을 한 줄로 잇는다.

    저장소 원고는 diff 가 읽히도록 문단을 80자 안팎에서 줄바꿈한다. 마크다운
    표준에서는 그 줄바꿈이 화면에 안 보이지만, 티스토리 에디터는 줄바꿈마다
    <br> 을 넣어 문단 중간이 끊겨 보인다.

    잇는 대상은 문단과 목록 항목의 이어지는 줄뿐이다. 코드블록·표·제목·인용은
    줄 단위로 뜻이 있어 건드리지 않는다.
    """
    out: list[str] = []
    in_fence = False
    joinable = False  # 바로 앞줄이 뒤에 이어 붙여도 되는 줄인가
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            out.append(line)
            joinable = False
            continue
        if in_fence:
            out.append(line)
            continue
        if not stripped:
            out.append(line)
            joinable = False
            continue
        if NEW_BLOCK.match(line):
            out.append(line)
            # 목록 항목은 다음 줄이 이어질 수 있다. 표·제목·인용은 아니다.
            joinable = bool(LIST_ITEM.match(line))
            continue
        if joinable and not out[-1].endswith(("  ", "\\")):
            out[-1] = out[-1].rstrip() + " " + stripped
        else:
            out.append(line)
            joinable = True
    return "\n".join(out) + "\n"


CODE_LINK = r"\[[^\]]*\]\([^)]*/code(?:/[^)]*)?\)"
CODE_LINK_ASIDE = re.compile(rf"\s*\((?:{CODE_LINK})(?:\s*[,·]\s*(?:{CODE_LINK}))*\)")
SENTENCE_GAP = re.compile(r"(?<=[.!?])\s+")


def drop_code_links(text: str) -> tuple[str, list[str]]:
    """저장소 code/ 를 가리키는 안내를 뺀 본문과, 통째로 뺀 문장들.

    블로그 글은 그 안의 쿼리만 복사해 따라 할 수 있어야 하므로 저장소로 보내지 않는다.
    괄호로 덧붙인 링크는 괄호째, "전체 소스: …" 같은 안내는 문장째 뺀다. 링크만 떼면
    "전체 소스:" 가 남는다. 문단을 한 줄로 이은 뒤에 불러야 문장이 온전하다.
    """
    out: list[str] = []
    dropped: list[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
        if in_fence or not re.search(CODE_LINK, line):
            out.append(line)
            continue
        line = CODE_LINK_ASIDE.sub("", line)
        if line.lstrip().startswith("|"):
            # 표의 칸은 지우면 열이 어긋난다. 글자는 두고 링크만 푼다
            out.append(re.sub(CODE_LINK, lambda m: m.group(0)[1:].split("](")[0], line))
            continue
        kept = []
        for sentence in SENTENCE_GAP.split(line):
            (dropped if re.search(CODE_LINK, sentence) else kept).append(sentence)
        if kept:
            out.append(" ".join(kept))
    # 문단이 통째로 빠진 자리에 빈 줄이 겹쳐 남는다
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)) + "\n", dropped


def soften_answer_label(text: str) -> str:
    """블로그에서는 기출 답안을 "예상 답변"이라고 부른다.

    공식 답안이 아닌데 "기출 답안"이라고 적으면 채점 기준처럼 읽힌다. 문제가 기출인 것은
    사실이므로 "기출문제에서 …를 묻는다"는 두고, 답을 가리키는 말과 글 제목만 바꾼다.
    """
    # "예상 답변: [예상 답변 — 제목]" 처럼 겹치지 않게 앞에 이미 적힌 링크는 제목만 남긴다
    text = re.sub(r"기출 답안(\*{0,2}): \[기출문제 — ", r"예상 답변\1: [", text)
    return text.replace("기출 답안", "예상 답변").replace("기출문제 — ", "예상 답변 — ")


def cmd_tistory(args: argparse.Namespace) -> int:
    """티스토리 마크다운 에디터에 그대로 붙여넣을 본문을 만든다."""
    source = find_post(args.slug)
    if source is None:
        print(f"posts/**/*-{args.slug}/index.md 를 찾을 수 없다.")
        return 1
    prepared = portable_body(source, args.images)
    if prepared is None:
        return 1
    meta, text, figures, dead = prepared
    text, dropped = drop_code_links(unwrap_paragraphs(text))
    text = soften_answer_label(text)
    meta = {**meta, "title": soften_answer_label(str(meta["title"]))}
    cdn = args.images == "cdn"

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    out = DIST_DIR / f"{source.parent.name}.md"
    out.write_text(text, encoding="utf-8")

    print(f"변환 완료: {out.relative_to(ROOT)}")
    if dead:
        print(f"  상대 경로 링크 {dead}개 — 다른 글은 저장소 주소로 바꾸고 code/ 는 뺐다.")
    for sentence in dropped:
        print(f"  뺀 문장: {sentence[:90]}")
    if args.copy:
        print("클립보드에 담았다. 에디터에서 붙여넣기만 하면 된다."
              if copy_to_clipboard(text) else "[주의] 클립보드 도구가 없어 파일만 만들었다.")
    print()
    print_publish_info(meta, "티스토리")
    category = tistory_category(meta)
    print(f"블로그 분류: {' > '.join(category) if category else '표에 없다 — TISTORY_CATEGORIES 에 넣는다'}")
    report_figures(source, figures, cdn, out.parent / source.parent.name)
    if not meta.get("verified"):
        print("\n경고: verified=false. 예제 코드 실행 검증이 끝나지 않았다.")
    return 0


# --- 티스토리 이관 대장 ------------------------------------------------------
#
# 매일 새벽 1시 회차가 2편씩 옮긴다. 기술사 답안 1편과, 다른 분류의 글 1편이다.
# 답안은 최신 회차부터 써 왔으므로 오래된 글부터 옮기면 올해 시험이 먼저 나간다.

TISTORY_LEDGER_PATH = ROOT / "topics" / "tistory.yaml"
TISTORY_EXAM_PER_DAY = 1
TISTORY_OTHER_PER_DAY = 1
TISTORY_EXAM_CATEGORY = ("정보관리기술사", "예상 답변 만들기")

# 저장소의 (최상위, subcategory) → 블로그의 (상위, 하위) 분류. subcategory 가 표에 없으면
# "*" 를 쓴다. 블로그에 실제로 있는 분류 이름과 글자까지 같아야 한다.
TISTORY_CATEGORIES = {
    "Database": ("Database", {"sql-basics": "SQL 기본", "tibero": "Tibero",
                              "oracle": "Oracle", "*": "SQLite"}),
    "Architecture": ("Backend·Architecture", {"datastructure": "자료구조",
                                              "algorithm": "자료구조", "*": "아키텍처"}),
    "Backend": ("Backend·Architecture", {"*": "백엔드"}),
    "Network": ("Backend·Architecture", {"*": "백엔드"}),
    "Linux": ("Linux·Infra", {"*": "리눅스 명령"}),
    "Infra": ("Linux·Infra", {"linux": "리눅스 명령", "*": "인프라"}),
    "Finance": ("Finance", {"statements": "재무제표", "market": "시장",
                            "valuation": "밸류에이션", "ratios": "비율", "disclosure": "공시"}),
    "Language": ("개발 일반", {"*": "언어"}),
    "Performance": ("개발 일반", {"*": "성능"}),
    "Security": ("개발 일반", {"*": "보안"}),
    "Tooling": ("개발 일반", {"*": "도구"}),
    "PE": ("정보관리기술사", {
        "exam": "예상 답변 만들기", "security": "보안", "software-engineering": "소프트웨어공학",
        "data-analysis": "데이터 분석", "it-management": "IT 경영", "network": "네트워크",
        "system": "시스템", "emerging-tech": "신기술", "database": "데이터베이스", "ai": "AI",
        "computer-architecture": "컴퓨터 구조", "cloud": "클라우드"}),
}


def tistory_category(meta: dict) -> tuple[str, str] | None:
    parent, children = TISTORY_CATEGORIES.get(str(meta["categories"][0]), ("", {}))
    child = children.get(str(meta.get("subcategory") or ""), children.get("*"))
    return (parent, child) if child else None


def load_tistory_ledger() -> dict:
    if not TISTORY_LEDGER_PATH.exists():
        return {}
    data = yaml.safe_load(TISTORY_LEDGER_PATH.read_text(encoding="utf-8"))
    return (data.get("posted") or {}) if isinstance(data, dict) else {}


def pick_tistory(waiting: list[tuple[str, tuple[str, str]]],
                 posted: dict) -> list[tuple[str, tuple[str, str]]]:
    """오늘 옮길 글. waiting 은 (폴더 이름, 분류)를 오래된 순으로 담는다."""
    exam = [w for w in waiting if w[1] == TISTORY_EXAM_CATEGORY]
    concept = [w for w in waiting if w[1][0] == "정보관리기술사" and w not in exam]
    # 답안을 다 옮기면 같은 기술사 분류의 개념 글이 그 자리를 잇는다
    chosen = (exam + concept)[:TISTORY_EXAM_PER_DAY]

    # 나머지는 가장 오래 안 올린 상위 분류부터 한 편씩. 한 회차에 같은 분류가 둘 나오지 않는다
    last: dict[str, str] = {}
    for entry in posted.values():
        parent = entry["category"].split(" > ")[0]
        last[parent] = max(last.get(parent, ""), str(entry["posted_at"]))
    first_of: dict[str, tuple[str, tuple[str, str]]] = {}
    for item in waiting:
        if item[1][0] != "정보관리기술사":
            first_of.setdefault(item[1][0], item)
    order = sorted(first_of, key=lambda parent: (last.get(parent, ""), parent))
    return chosen + [first_of[parent] for parent in order[:TISTORY_OTHER_PER_DAY]]


def cmd_tistory_next(args: argparse.Namespace) -> int:
    """오늘 옮길 글을 고른다. 오늘 이미 옮긴 것이 있으면 남은 편수만 준다."""
    posted = load_tistory_ledger()
    tracked = tracked_posts()
    waiting, paths = [], {}
    for path in sorted(POSTS_DIR.rglob("index.md"), key=lambda p: p.parent.name):
        if tracked is not None and path.relative_to(ROOT).as_posix() not in tracked:
            continue
        name = path.parent.name
        front = FRONTMATTER.match(path.read_text(encoding="utf-8"))
        if name in posted or front is None:
            continue
        category = tistory_category(yaml.safe_load(front.group(1)))
        if category is None:
            print(f"[주의] 블로그 분류를 모른다: {name}")
            continue
        waiting.append((name, category))
        paths[name] = path

    # 회차가 중간에 끊겨 다시 돌아도 하루 편수를 넘지 않도록, 오늘 것까지 넣고 골라 뺀다
    today = dt.date.today().isoformat()
    routine_today = [e for e in posted.values()
                     if str(e["posted_at"]) == today and e.get("by") == "routine"]
    exam_done = sum(e["category"].startswith("정보관리기술사") for e in routine_today)
    other_done = len(routine_today) - exam_done
    chosen = pick_tistory(waiting, posted)
    exam = [c for c in chosen if c[1][0] == "정보관리기술사"]
    other = [c for c in chosen if c not in exam]
    chosen = (exam[:max(0, TISTORY_EXAM_PER_DAY - exam_done)]
              + other[:max(0, TISTORY_OTHER_PER_DAY - other_done)])

    print(f"티스토리 이관 — 올림 {len(posted):,}편 / 남음 {len(waiting):,}편, "
          f"오늘 {len(routine_today)}편 옮김")
    if not chosen:
        print("오늘 옮길 글이 없다.")
        return 0
    for name, category in chosen:
        print(f"\n  {name}")
        print(f"    분류: {' > '.join(category)}")
        print(f"    원고: {paths[name].relative_to(ROOT).as_posix()}")
    return 0


def cmd_tistory_done(args: argparse.Namespace) -> int:
    source = find_post(args.slug)
    if source is None:
        print(f"posts/**/*-{args.slug}/index.md 를 찾을 수 없다.")
        return 1
    posted = load_tistory_ledger()
    name = source.parent.name
    if name in posted:
        print(f"[주의] 이미 적혀 있다: {posted[name]['url']}")
        return 1
    meta = yaml.safe_load(FRONTMATTER.match(source.read_text(encoding="utf-8")).group(1))
    posted[name] = {
        "url": args.url, "posted_at": dt.date.today().isoformat(),
        "category": " > ".join(tistory_category(meta) or (str(meta["categories"][0]),)),
        "by": args.by,
    }
    body = yaml.safe_dump({"posted": posted}, allow_unicode=True, sort_keys=False)
    TISTORY_LEDGER_PATH.write_text(
        "# 티스토리로 옮긴 글의 대장. blog.py tistory-done 이 적는다. 손으로 고치지 않는다 —\n"
        "# tistory-next 가 이 파일을 보고 다음 글을 고른다.\n" + body, encoding="utf-8")
    print(f"적었다: {name} → {args.url} (모두 {len(posted):,}편)")
    return 0


def cmd_tistory_check(args: argparse.Namespace) -> int:
    """본문의 SQL 블록을 이어 돌려 '실행 결과' 블록과 한 글자까지 같은지 본다 (SQLite 글)."""
    source = find_post(args.slug)
    if source is None:
        print(f"posts/**/*-{args.slug}/index.md 를 찾을 수 없다.")
        return 1
    text = source.read_text(encoding="utf-8")
    sql = "".join(re.findall(r"^```sql\n(.*?)^```$", text, re.S | re.M))
    want = "".join(re.findall(r"^\*\*실행 결과\*\*\n\n```text\n(.*?)^```$", text, re.S | re.M))
    if not sql or not want:
        print("[건너뜀] SQL 블록과 '**실행 결과**' 블록이 짝지어 있지 않다.")
        return 2
    try:
        done = subprocess.run(["sqlite3", "-table", "-nullvalue", "NULL"], timeout=60,
                              input=sql.encode("utf-8"), stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT)
    except (OSError, subprocess.SubprocessError) as error:
        print(f"[NG] sqlite3 를 돌리지 못했다: {error}")
        return 1
    got = done.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    if got == want:
        print("[OK] 본문의 SQL 을 차례로 돌린 결과가 '실행 결과' 블록과 같다.")
        return 0
    print("[NG] 결과가 다르다. 처음 갈리는 줄:")
    for mine, theirs in itertools.zip_longest(got.split("\n"), want.split("\n")):
        if mine != theirs:
            print(f"  돌린 값: {mine!r}\n  본문   : {theirs!r}")
            break
    return 1


# --- 네이버 ------------------------------------------------------------------
#
# 네이버 블로그(스마트에디터 ONE)에는 마크다운 에디터가 없다. 마크다운을 그대로
# 붙이면 ## 과 ** 가 글자로 보인다. 그래서 HTML 로 바꿔 서식 있는 붙여넣기를 쓴다.
# 클립보드에 CF_HTML 형식으로 담으면 에디터가 제목·표·목록을 서식으로 받는다.

NAVER_STYLE = (
    "<div style=\"font-family:'맑은 고딕',AppleSDGothicNeo,sans-serif;"
    "font-size:15px;line-height:1.8\">"
)


def copy_html_to_clipboard(html: str, plain: str) -> bool:
    """서식 있는 붙여넣기. 윈도우는 CF_HTML 이라는 별도 형식을 쓴다."""
    if platform.system() != "Windows":
        return False
    script = (
        "Add-Type -AssemblyName System.Windows.Forms;"
        "$html = [IO.File]::ReadAllText($env:NAVER_HTML, [Text.Encoding]::UTF8);"
        "$text = [IO.File]::ReadAllText($env:NAVER_TEXT, [Text.Encoding]::UTF8);"
        "$data = New-Object System.Windows.Forms.DataObject;"
        "$data.SetData([System.Windows.Forms.DataFormats]::Html, $html);"
        "$data.SetData([System.Windows.Forms.DataFormats]::UnicodeText, $text);"
        "[System.Windows.Forms.Clipboard]::SetDataObject($data, $true)"
    )
    with tempfile.TemporaryDirectory() as tmp:
        html_file, text_file = Path(tmp) / "b.html", Path(tmp) / "b.txt"
        html_file.write_text(html, encoding="utf-8")
        text_file.write_text(plain, encoding="utf-8")
        try:
            done = subprocess.run(
                ["powershell", "-NoProfile", "-STA", "-Command", script],
                env={**os.environ, "NAVER_HTML": str(html_file), "NAVER_TEXT": str(text_file)},
                capture_output=True, timeout=60,
            )
        except (OSError, subprocess.SubprocessError):
            return False
    return done.returncode == 0


def cmd_naver(args: argparse.Namespace) -> int:
    """네이버 스마트에디터에 서식 그대로 붙여넣을 HTML 을 만든다."""
    try:
        import markdown
    except ImportError:
        print("[NG] markdown 이 없다. pip install -r requirements.txt")
        return 1

    source = find_post(args.slug)
    if source is None:
        print(f"posts/**/*-{args.slug}/index.md 를 찾을 수 없다.")
        return 1
    prepared = portable_body(source, "cdn")
    if prepared is None:
        return 1
    meta, text, figures, dead = prepared

    # relink 가 넣는 HTML 주석은 에디터에 그대로 남으므로 걷어낸다.
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    html = markdown.markdown(
        text, extensions=["tables", "fenced_code", "sane_lists", "toc"],
        extension_configs={"toc": {"permalink": False}},
    )
    page = f"{NAVER_STYLE}<h1>{meta['title']}</h1>\n{html}</div>"

    DIST_DIR.parent.mkdir(parents=True, exist_ok=True)
    out_dir = DIST_DIR.parent / "naver"
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"{source.parent.name}.html"
    out.write_text(page, encoding="utf-8")

    print(f"변환 완료: {out.relative_to(ROOT)}")
    if dead:
        print(f"  상대 경로 링크 {dead}개를 저장소 주소로 바꿨다 (code/, 다른 글).")
    if args.copy:
        print("클립보드에 서식까지 담았다. 에디터에서 붙여넣기만 하면 된다."
              if copy_html_to_clipboard(page, text)
              else "[주의] 서식 복사에 실패했다 (윈도우에서만 된다). 파일을 브라우저로 열어 복사한다.")
    print()
    print_publish_info(meta, "네이버")
    report_figures(source, figures, True, out_dir / source.parent.name)
    print("\n네이버는 외부 이미지 처리가 티스토리와 다를 수 있다. "
          "첫 글은 발행 전 미리보기로 그림이 뜨는지 확인한다.")
    if not meta.get("verified"):
        print("\n경고: verified=false. 예제 코드 실행 검증이 끝나지 않았다.")
    return 0


CODE_FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)
REFERENCE_SECTION = re.compile(r"^## 참고 자료\n.*", re.MULTILINE | re.DOTALL)
MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
SOURCE_NOTE = re.compile(r"^> \*\*출처\*\*", re.MULTILINE)
# 본문에서 "§3.285는" 처럼 절 번호 뒤에 조사가 바로 붙은 자리를 찾는다.
# 이 글 자체의 절을 가리키는 §4·§11 은 독자가 같은 문서 안에서 찾을 수 있으므로
# 두 자리 이상, 즉 점이 들어간 번호만 본다.
BARE_SECTION = re.compile(r"§\d+(?:\.\d+)+(?=[은는이가을를의에도와과만])")

BODY_MIN_CHARS = 1800
BODY_MAX_CHARS = 3500


def body_length(text: str) -> int:
    """읽는 분량만 센다.

    프론트매터·코드블록·표·인용(출처)·참고 자료·링크 URL은 읽는 분량이 아니므로 제외한다.
    """
    body = FRONTMATTER.sub("", text)
    body = REFERENCE_SECTION.sub("", body)
    body = CODE_FENCE.sub("", body)
    body = "\n".join(
        line for line in body.splitlines()
        if not line.startswith(("|", ">", "!["))
    )
    body = MARKDOWN_LINK.sub(r"\1", body)  # 링크는 표시 텍스트만 남긴다
    return len(re.sub(r"\s", "", body))


HAS_VERSION_NUMBER = re.compile(r"\d")
MANUAL_ONLY_NOTICE = "실행 검증 없음"


def lint_examples(meta: dict, path: Path) -> list[str]:
    """executed 라면 실제로 돌린 기록이 있어야 한다.

    다만 이 환경에서 돌릴 수 없는 예제까지 걸지는 않는다 (tbsql 이 없는 곳의 Tibero 글).
    run-example 이 건너뛰는 것과 같은 기준으로 판단해 둘이 어긋나지 않게 한다.
    """
    code_dir = path.parent / "code"
    if meta.get("verification") != "executed" or not code_dir.is_dir():
        return []
    if (code_dir / OUTPUT_NAME).exists():
        # 기록을 만들어 놓고 글에서 가리키지 않으면 독자는 그런 파일이 있는 줄 모른다.
        if f"code/{OUTPUT_NAME}" not in path.read_text(encoding="utf-8"):
            return [f"본문에서 code/{OUTPUT_NAME} 를 가리키지 않는다 — 수행 기록 링크를 넣는다"]
        return []
    command = example_command(code_dir)
    if not command:
        return [f"code/README.md 에서 실행 명령을 찾을 수 없다 ('## 실행' 절이나 bash 블록)"]
    executable = command.split()[0]
    if executable == "sqlplus":
        # sqlplus 는 로컬에 없어도 원격 설정이 있으면 돌아간다. 설정이 있는 환경에서는
        # 기록이 없는 것을 그냥 둘 이유가 없으므로 걸고, 없으면 넘어간다.
        try:
            import oracle_runner
            if oracle_runner.load_target() is None:
                return []
        except Exception:
            return []
        return [
            f"executed 인데 code/{OUTPUT_NAME} 이 없다 — blog.py run-example 로 남긴다"
            " (원격 Oracle 설정이 있다)"
        ]
    if shutil.which(executable) is None:
        return []  # 이 환경에 없는 도구다. 있는 곳에서 run-example 을 돌린다
    return [f"executed 인데 code/{OUTPUT_NAME} 이 없다 — blog.py run-example 로 남긴다"]


# 본문 코드블록에서 "측정값"으로 볼 숫자. 소수(26.6, 0.0067)와 천 단위를 끊은 수(400,000).
# 둘 다 손으로 옮겨 적다 틀리면 티가 안 나는 자리다. 명령 인자로 쓰이는 맨 정수는 빼 둔다 —
# 포트 번호나 옵션 값까지 걸면 걸리는 글이 너무 많아 신호가 묻힌다.
# 쉼표로 끊은 수를 먼저 본다. 나중에 두면 `1,148.6` 에서 `1,148` 까지만 잡혀
# 소수부가 잘리고, 쉼표를 뗀 기록 쪽 `1148.6` 과 어긋난다.
MEASURED_NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+")
FENCE_LINE = re.compile(r"^```(\w*)\s*$")
# 한 글에서 보고할 최대 개수. 전부 쏟아 내면 어느 블록이 문제인지 안 보인다.
MAX_REPORTED_NUMBERS = 6

# 측정값이 아닌데 숫자 모양인 것들. 블록에서 먼저 지운 뒤 대조한다.
NOT_A_MEASUREMENT = (
    # 셸 프롬프트로 시작하는 줄은 입력이다. `sed -n '1p;675,678p;$p'` 의 675,678 은
    # 주소이지 측정값이 아니다.
    re.compile(r"^\s*[$#>]\s.*$", re.MULTILINE),
    # 교과서·논문 참조. (정의 2.2.2), (정리 2.2.3, 식 2.16), (Blei 식 14, Kingma 식 2.8).
    re.compile(r"\((?:[^()]*(?:식|정의|정리|절|장|쪽|p\.|eq\.)[^()]*)\)"),
    # `명령 → 결과` 요약 줄의 왼쪽은 입력이다. `time sleep 0.5 | sleep 1.2 → real 0m1.248s`
    # 에서 0.5 와 1.2 는 잰 값이 아니라 무엇을 쟀는지를 적은 것이다.
    re.compile(r"^[^→\n]*→", re.MULTILINE),
    # `값 ← 설명` 의 오른쪽은 글쓴이가 붙인 풀이다.
    re.compile(r"←[^\n]*$", re.MULTILINE),
)


def recorded_numbers(text: str) -> set[str]:
    """기록에 찍힌 값들. 쉼표를 뗀 뒤 소수와 네 자리 이상 정수를 모은다.

    본문은 읽기 좋으라고 `6,400,000` 으로 적는데 기록에는 파이썬 튜플이 찍은
    `6400000` 이 들어 있다. 쉼표를 떼고 양쪽을 같은 모양으로 맞춰야 값이 같은데
    표기만 다른 것을 걸지 않는다. 기록 쪽은 "있는 값" 목록이라 넓게 잡는다.
    """
    return set(re.findall(r"\d+\.\d+|\d{4,}", text.replace(",", "")))


def measured_numbers(block: str) -> set[str]:
    """본문 블록에서 측정값으로 볼 숫자들. 입력·참조 표기는 빼고 센다.

    기록 쪽에는 이 걸러내기를 쓰지 않는다. 기록은 "있는 값" 목록이라 넓을수록
    헛경고가 줄기 때문이다.
    """
    for pattern in NOT_A_MEASUREMENT:
        block = pattern.sub(" ", block)
    return {n.replace(",", "") for n in MEASURED_NUMBER.findall(block)}


def text_blocks(body: str) -> list[str]:
    """본문의 ```text 코드블록 내용들. 실행 출력을 붙이는 자리다."""
    found, lang, buf, inside = [], None, [], False
    for line in body.splitlines():
        fence = FENCE_LINE.match(line)
        if fence:
            if inside:
                if lang == "text":
                    found.append("\n".join(buf))
                buf, inside = [], False
            else:
                lang, inside = fence.group(1), True
            continue
        if inside:
            buf.append(line)
    return found


def lint_output_match(meta: dict, path: Path, text: str) -> list[str]:
    """본문에 옮겨 적은 측정값이 code/output.txt 에 실제로 있는 값인지 본다.

    run-example 이 출력을 그대로 기록해 주지만, 본문에 붙일 때는 필요한 표만 손으로
    잘라 넣는다. 그 사이에 숫자가 틀리거나, 예제를 다시 돌려 값이 바뀐 뒤 본문만
    옛 값으로 남는 일이 생긴다. 어느 쪽이든 기록이 정본이므로 본문을 맞춘다.

    블록 전체를 줄 단위로 맞춰 보는 방법도 재 봤지만 620편 중 157편이 걸렸다.
    본문 블록에는 출력 말고 입력 명령과 손으로 정리한 줄이 섞이기 때문이다.
    지어내면 곤란한 것은 결국 숫자이므로 숫자만 본다.
    """
    output_path = path.parent / "code" / OUTPUT_NAME
    if meta.get("verification") != "executed" or not output_path.exists():
        return []

    recorded = recorded_numbers(output_path.read_text(encoding="utf-8"))
    missing: set[str] = set()
    for block in text_blocks(text):
        missing |= measured_numbers(block) - recorded
    if not missing:
        return []

    shown = sorted(missing)[:MAX_REPORTED_NUMBERS]
    more = f" 외 {len(missing) - len(shown)}개" if len(missing) > len(shown) else ""
    return [
        f"본문 코드블록의 측정값이 code/{OUTPUT_NAME} 에 없다: "
        f"{', '.join(shown)}{more} — 기록이 정본이니 본문을 맞추거나, "
        f"예제를 다시 돌렸으면 run-example 로 기록을 갱신한다"
    ]


def lint_versions(meta: dict, text: str) -> list[str]:
    """버전 명시와 검증 방식 표기를 검사한다.

    독자가 "내 버전에서도 그런가"를 판단할 수 있어야 하므로 버전은 필수다.
    """
    problems: list[str] = []

    environment = meta.get("environment") or []
    if not environment:
        problems.append("environment가 비어 있다 — 쓴 도구·DB의 버전을 명시할 것")
    for item in environment:
        if not HAS_VERSION_NUMBER.search(str(item)):
            problems.append(f'environment "{item}"에 버전 숫자가 없다')

    verification = meta.get("verification")
    if verification not in ("executed", "manual-only"):
        problems.append(
            f"verification이 executed/manual-only가 아니다: {verification!r}"
        )
    elif verification == "manual-only" and MANUAL_ONLY_NOTICE not in text:
        problems.append(
            f'verification: manual-only인데 본문에 "{MANUAL_ONLY_NOTICE}" 안내가 없다'
        )

    if meta.get("product"):
        version = str(meta.get("product_version") or "")
        if not version:
            problems.append("product는 있는데 product_version이 없다")
        elif not HAS_VERSION_NUMBER.search(version):
            problems.append(f'product_version "{version}"에 버전 숫자가 없다')
        if version and version not in meta.get("title", ""):
            problems.append(f'제목에 제품 버전("{version}")이 드러나지 않는다')

    return problems


def lint_related(meta: dict, path: Path, text: str) -> list[str]:
    """같은 feature 글이 이미 있으면 상호 링크가 들어 있어야 한다."""
    feature = meta.get("feature")
    if not feature:
        return []

    siblings = [
        entry for entry in published_index().get(feature, [])
        if entry["path"] != path
    ]
    if not siblings:
        return []
    if not RELATED_BLOCK.search(text):
        names = ", ".join(e["title"] for e in siblings)
        return [
            f"같은 기능({feature})의 글이 있는데 관련 글 블록이 없다 "
            f"— blog.py relink 실행 필요 (대상: {names})"
        ]
    return []


def lint_post(path: Path) -> tuple[list[str], list[str]]:
    text = path.read_text(encoding="utf-8")
    problems: list[str] = []   # 고쳐야 하는 것
    notes: list[str] = []      # 알리기만 하는 것

    fm_match = FRONTMATTER.match(text)
    if not fm_match:
        return ["프론트매터가 없다"], []
    meta = yaml.safe_load(fm_match.group(1))

    if not meta.get("verified"):
        problems.append("verified: false — 검증이 끝나지 않았다")
    if not meta.get("description"):
        problems.append("description이 비어 있다")
    if meta.get("difficulty") not in DIFFICULTIES:
        problems.append(
            f"difficulty가 {'·'.join(DIFFICULTIES)} 중 하나가 아니다: {meta.get('difficulty')!r}"
        )
    # YAML 은 따옴표 없는 null·yes·on 을 값으로 읽는다. 태그 "null" 이 None 이 되어
    # 목록·변환에서 조용히 사라지거나 터진다. 따옴표로 묶어야 한다.
    odd = [t for t in (meta.get("tags") or []) if not isinstance(t, str)]
    if odd:
        problems.append(
            f"tags 에 문자열이 아닌 값이 있다: {odd!r} — YAML 이 읽어 버리는 낱말은 따옴표로 묶는다"
        )

    problems += lint_examples(meta, path)
    problems += lint_output_match(meta, path, text)
    problems += lint_versions(meta, text)
    problems += lint_related(meta, path, text)

    track = track_of(meta)
    if track == "exam":
        kind = meta.get("exam_kind")
        if kind not in EXAM_BODY_CHARS:
            problems.append("exam_kind가 short/essay가 아니다")
        low, high = EXAM_BODY_CHARS.get(kind, (900, 4500))
        label = f"exam/{kind}"
    else:
        low, high = BODY_CHARS_BY_TRACK[track]
        label = track
    chars = body_length(text)
    # 하한과 상한은 성격이 다르다. 너무 짧으면 주제를 얕게 다뤘다는 뜻이라 고쳐야 하지만,
    # 길다는 것은 그 자체로 잘못이 아니다. 옵션이 많은 명령을 빠짐없이 다루면 길어진다.
    if chars < low:
        problems.append(f"본문 {chars:,}자 — {label} 하한 {low:,}자에 못 미친다. 얕게 다뤘는지 본다")
    elif chars > high:
        notes.append(f"본문 {chars:,}자 — {label} 기준 {high:,}자를 넘었다. 늘어진 곳이 없는지만 본다")

    # 회차·번호는 글에 남기지 않는다 (CLAUDE.md §11). 프론트매터까지 통째로 본다.
    if track == "exam":
        leak = re.search(r"제?\s*1[0-9]{2}\s*회|[1-4]\s*교시\s*[0-9]+\s*번", text)
        if leak:
            problems.append(f"회차·번호 표기가 남아 있다: {leak.group(0).strip()!r}")

    # 코드 블록 안의 마크다운 예시는 실제 도식·링크가 아니므로 제외한다
    linkable = CODE_FENCE.sub("", text)

    figures = FIGURE_IMAGE.findall(linkable)
    if not figures:
        problems.append("도식이 없다 (최소 1개)")
    source_count = len(SOURCE_NOTE.findall(linkable))
    if source_count < len(figures):
        problems.append(f"도식 {len(figures)}개인데 출처 표기는 {source_count}개")
    if "```mermaid" in text:
        problems.append("mermaid 블록이 남아 있다 (SVG로 바꿀 것)")

    for link in re.findall(r"\]\((?!https?:)([^)#]+)\)", linkable):
        if not (path.parent / link).exists():
            problems.append(f"깨진 링크: {link}")

    # 본문에서 절 번호를 주어로 쓴 자리 (§4). 번호 뒤에 조사가 바로 붙으면
    # 그 절이 무엇인지 모른 채 읽어야 한다. 링크 제목 안의 번호는 이름이
    # 붙어 있으므로 걸리지 않는다 — 조사가 아니라 영문이 뒤따르기 때문이다.
    bare = BARE_SECTION.findall(linkable)
    if bare:
        shown = ", ".join(sorted(set(bare))[:4])
        problems.append(
            f"본문에서 절 번호를 단독으로 썼다 ({len(bare)}곳): {shown} — "
            "무엇인지를 쓰고 번호는 괄호로 붙인다 (§4)"
        )

    return problems, notes


def cmd_lint(args: argparse.Namespace) -> int:
    targets = sorted(POSTS_DIR.glob("**/index.md"))
    if args.slug:
        targets = [p for p in targets if args.slug in p.parent.name]
    if not targets:
        print("검사할 글이 없다.")
        return 1

    failed = noted = 0
    for path in targets:
        rel = path.parent.relative_to(POSTS_DIR)
        problems, notes = lint_post(path)
        chars = body_length(path.read_text(encoding="utf-8"))
        if problems:
            failed += 1
            print(f"[NG] {rel}")
            for problem in problems:
                print(f"     - {problem}")
        elif notes:
            noted += 1
            print(f"[주의] {rel}  본문 {chars:,}자")
        else:
            print(f"[OK] {rel}  본문 {chars:,}자")
        for note in notes:
            print(f"       {note}")
    if noted:
        print(f"\n주의 {noted}편 — 고쳐야 하는 것은 아니다.")
    return 1 if failed else 0


INDEX_PATH = ROOT / "POSTS.md"

VERIFICATION_LABEL = {
    "executed": "실행 검증",
    "manual-only": "문서 근거",
}


def tracked_posts() -> set[str] | None:
    """git 이 추적 중인 index.md 경로들. git 을 못 부르면 None 이다."""
    try:
        done = subprocess.run(["git", "ls-files", "posts/**/index.md"], cwd=ROOT,
                              capture_output=True, text=True, check=True,
                              encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return None  # git 이 없으면 예전처럼 전부 넣는다
    return {line.strip() for line in done.stdout.splitlines() if line.strip()}


def cmd_index(args: argparse.Namespace) -> int:
    """글 목록 페이지를 다시 만든다.

    글이 카테고리 폴더 여러 단계 아래에 흩어져 있어 폴더를 헤집지 않고는 볼 수가 없다.
    GitHub에서 바로 눌러 들어갈 수 있는 목록을 한 장으로 만든다.
    """
    tracked = tracked_posts()
    entries: list[dict] = []
    skipped = []
    for path in POSTS_DIR.glob("**/index.md"):
        meta = read_meta(path)
        if not meta:
            continue
        # 커밋되지 않은 글은 아직 발행된 것이 아니다. 목록에 넣으면 다른 회차가
        # 쓰다 만 글까지 올라가고, 그 회차가 멈추면 "(미완)" 줄이 남는다.
        # 멈춘 회차가 그 줄을 손으로 지우려다 권한 앞에서 선 적이 있다.
        if tracked is not None and path.relative_to(ROOT).as_posix() not in tracked:
            skipped.append(path.parent.relative_to(POSTS_DIR))
            continue
        entries.append({"meta": meta, "path": path})

    if not entries:
        print("아직 작성된 글이 없다.")
        return 1

    entries.sort(key=lambda e: (str(e["meta"].get("date", "")), e["path"].parent.name),
                 reverse=True)

    today = dt.date.today().isoformat()
    lines = [
        "# 글 목록\n\n",
        f"총 **{len(entries)}편** · 갱신 {today}\n\n",
        "> 이 파일은 `python scripts/blog.py index`가 생성한다. 직접 고치지 말 것.\n\n",
    ]

    # 총 편수는 exam 글까지 세므로 목록도 POST_TRACKS 로 돌아야 수가 맞는다.
    for track in POST_TRACKS:
        group = [e for e in entries if track_of(e["meta"]) == track]
        if not group:
            continue
        lines.append(f"## {TRACK_LABEL[track]} ({track}) — {len(group)}편\n\n")
        lines.append("| 날짜 | 제목 | 난이도 | 환경 | 검증 |\n")
        lines.append("|---|---|---|---|---|\n")
        for entry in group:
            meta, path = entry["meta"], entry["path"]
            link = path.relative_to(ROOT).as_posix()
            environment = ", ".join(meta.get("environment") or []) or "—"
            verification = VERIFICATION_LABEL.get(
                meta.get("verification"), meta.get("verification") or "—"
            )
            if not meta.get("verified"):
                verification += " (미완)"
            lines.append(
                f"| {meta.get('date', '')} | [{meta.get('title', path.parent.name)}]({link}) "
                f"| {meta.get('difficulty', '')} | {environment} | {verification} |\n"
            )
        lines.append("\n")

    # 같은 기능을 여러 환경에서 다룬 글 묶음
    index = published_index()
    crossing = {f: e for f, e in index.items() if len(e) > 1}
    if crossing:
        lines.append("## 같은 기능을 여러 환경에서 다룬 글\n\n")
        for feature, group in sorted(crossing.items()):
            lines.append(f"**`{feature}`**\n\n")
            for entry in group:
                link = entry["path"].relative_to(ROOT).as_posix()
                origin = entry["product"] or entry["environment"] or "—"
                lines.append(f"- [{entry['title']}]({link}) — {origin}\n")
            lines.append("\n")

    INDEX_PATH.write_text("".join(lines), encoding="utf-8")
    print(f"생성: {INDEX_PATH.relative_to(ROOT)} ({len(entries)}편)")
    if skipped:
        print(f"  커밋 안 된 글 {len(skipped)}편은 넣지 않았다 — 커밋한 뒤 다시 돌린다")
        for folder in skipped:
            print(f"    {folder}")
    return 0


# 주제를 보충할 때마다 이미 있는 것을 다시 넣었다. 제목이 조금만 달라도
# add-topic 의 정확 일치 검사를 빠져나간다. 꾸밈말을 걷어낸 뒤 비교해 알린다.
TITLE_NOISE = re.compile(r"[—\-·,()\s]|기본$|입문$|비교$|구조$|기준$|차이$|방법$")


def near_duplicates(data: dict) -> list[tuple[dict, dict]]:
    pairs, seen = [], {}
    for topic in data["topics"]:
        track = track_of(topic)
        key = TITLE_NOISE.sub("", topic["title"])
        for other_key, other in seen.get(track, []):
            short, long_ = sorted((key, other_key), key=len)
            if len(short) >= 6 and short in long_:
                pairs.append((other, topic))
        seen.setdefault(track, []).append((key, topic))
    return pairs


def cmd_status(args: argparse.Namespace) -> int:
    data = load_backlog()
    topics = data["topics"]
    by_status: dict[str, int] = {}
    for topic in topics:
        by_status[topic["status"]] = by_status.get(topic["status"], 0) + 1

    core_done, general_done = count_published(topics)
    total_done = core_done + general_done
    ratio = core_done / total_done if total_done else 0.0

    # 쓸 트랙이 날마다 바뀌므로 한 주기의 편성을 하루 평균으로 낸다.
    # 개념 루틴이 켜져 있으면 pe 를 더 가져간다.
    cycle = len(DAILY_ROTATION)
    plans = [daily_plan(data, dt.date.today() + dt.timedelta(days=i)) for i in range(cycle)]
    per_day = {track: sum(p[track] for p in plans) * DAILY_RUNS_PER_DAY / cycle
               for track in TRACKS}
    per_day["pe"] = per_day.get("pe", 0) + CONCEPT_POSTS_PER_DAY
    # finance 는 daily_plan 밖에 있다. 제 루틴이 따로 돈다.
    per_day["finance"] = FINANCE_POSTS_PER_DAY
    total_per_day = sum(per_day.values())
    print(f"백로그   : 전체 {len(topics)}편 (하루 {total_per_day:g}편 기준, 기출 답안 제외)")
    for status in ("todo", "writing", "blocked", "done"):
        count = by_status.get(status, 0)
        hint = "  ← 무인 회차가 건너뛴다. blog.py blocked" if status == "blocked" and count else ""
        print(f"  {status:8s} {count}{hint}")

    print("\n트랙별 잔량")
    for track, need in per_day.items():
        remaining = sum(
            1 for t in topics if t["status"] == "todo" and track_of(t) == track
        )
        if not need:
            print(f"  {track:8s} todo {remaining:3d}개 · 이번 주기에는 차례가 없다")
            continue
        flag = "  ← 보충 필요" if remaining <= data["meta"]["low_watermark"] else ""
        print(f"  {track:8s} todo {remaining:3d}개 · 하루 {need:.1f}편 → 약 "
              f"{round(remaining / need)}일분{flag}")

    print(
        f"\n일반 트랙 비율: core {core_done} / general {general_done} "
        f"= {ratio:.0%} (목표 {data['meta']['target_ratio']['core']:.0%})"
    )

    pairs = near_duplicates(data)
    if pairs:
        print(f"\n겹쳐 보이는 주제 {len(pairs)}쌍 — 재탕이면 한쪽을 지운다 (§13)")
        for first, second in pairs[:8]:
            print(f"  {first['id']} [{first['status'][:4]}] {first['title']}")
            print(f"  {second['id']} [{second['status'][:4]}] {second['title']}\n")
        if len(pairs) > 8:
            print(f"  … {len(pairs) - 8}쌍 더 있다")

    manual_only = 0
    unverified = []
    for path in sorted(POSTS_DIR.glob("**/index.md")):
        meta = read_meta(path) or {}
        if not meta.get("verified"):
            unverified.append(path)
        if meta.get("verification") == "manual-only":
            manual_only += 1

    if manual_only:
        print(f"\n실행 검증 없는 글: {manual_only}편 "
              f"(실행 환경이 있는 곳에서 `blog.py lint` 후 executed로 승격 가능)")
    if unverified:
        print(f"\n미검증 글 {len(unverified)}편:")
        for path in unverified:
            print(f"  {path.parent.relative_to(POSTS_DIR)}")
    return 0


# --- 기출문제 풀이 트랙 (오후 3시 루틴) -------------------------------------
#
# 문제 데이터는 저장소 밖에 둔다. 공공누리는 제140회부터 적용되므로 그 이전 회차의
# 문제 원문을 공개 저장소에 올릴 수 없다. 경로는 EXAM_SRC_DIR로 바꿀 수 있다.

EXAM_DIR = Path(os.environ.get("EXAM_SRC_DIR", ROOT.parent / "tech_blog_exam_src"))
EXAM_PATH = EXAM_DIR / "exam-questions.yaml"

# 한 회차에 한 문제, 하루 두 회차라 배점과 무관하게 하루 2편이다.
EXAM_BATCH = {"short": 1, "essay": 1}
EXAM_KIND_LABEL = {"short": "단답형", "essay": "논술형"}


def load_exam() -> list[dict]:
    if not EXAM_PATH.exists():
        raise SystemExit(
            f"기출 데이터가 없다: {EXAM_PATH}\n"
            "저장소 밖에 두는 파일이다. EXAM_SRC_DIR로 경로를 지정하거나 파일을 복구한다."
        )
    return yaml.safe_load(EXAM_PATH.read_text(encoding="utf-8"))["questions"]


def set_exam_status(question_id: str, new_status: str, reason: str = "") -> None:
    """해당 문제의 status 줄만 바꾼다. 백로그와 같은 이유로 통째로 다시 쓰지 않는다."""
    raw = EXAM_PATH.read_text(encoding="utf-8")
    block = re.compile(
        rf"(^  - id: {re.escape(question_id)}\n(?:(?!^  - id: ).*\n)*?    status: )\w+"
        r"(?:\n    reason: .*)?",
        re.MULTILINE,
    )
    tail = f"\n    reason: \"{reason}\"" if reason else ""
    patched, hit_count = block.subn(rf"\g<1>{new_status}{tail}", raw)
    if hit_count != 1:
        raise SystemExit(f"{question_id}의 status 줄을 정확히 찾지 못했다 (매칭 {hit_count}건).")
    EXAM_PATH.write_text(patched, encoding="utf-8")


def cmd_exam_pick(args: argparse.Namespace) -> int:
    """다음에 풀 문제를 정한다. 최신 회차부터 교시 순서대로 내려간다."""
    pending = [q for q in load_exam() if q["status"] in ("todo", "writing")]
    if not pending:
        print("풀 문제가 없다. 기출 데이터를 확인한다.")
        return 1

    kind = pending[0]["kind"]
    # 단답형과 논술형을 한 회차에 섞지 않는다. 답안 분량과 구조가 다르다.
    batch = [q for q in pending if q["kind"] == kind][: EXAM_BATCH[kind]]

    print(f"{EXAM_KIND_LABEL[kind]} {len(batch)}문제\n")
    for question in batch:
        print(f"  [{question['id']}] {question['question']}")
    print(
        f"\n남은 문제: 단답형 {sum(1 for q in pending if q['kind'] == 'short')}, "
        f"논술형 {sum(1 for q in pending if q['kind'] == 'essay')}"
    )
    print("\n글에는 회차·번호를 쓰지 않는다. 문제 원문도 그대로 옮기지 않는다.")
    return 0


def cmd_exam_done(args: argparse.Namespace) -> int:
    for question_id in args.question_ids:
        set_exam_status(question_id, "done")
        print(f"{question_id} -> done")
    return 0


def cmd_exam_skip(args: argparse.Namespace) -> int:
    """근거를 못 찾아 못 쓴 문제. 이유를 남긴다 — §10."""
    set_exam_status(args.question_id, "skipped", args.reason)
    print(f"{args.question_id} -> skipped ({args.reason})")
    return 0


def cmd_exam_status(args: argparse.Namespace) -> int:
    questions = load_exam()
    print(f"기출 데이터: {EXAM_PATH}")
    print(f"전체 {len(questions)}문제\n")
    for kind in ("short", "essay"):
        subset = [q for q in questions if q["kind"] == kind]
        tally = collections.Counter(q["status"] for q in subset)
        done = tally.get("done", 0)
        runs_left = -(-tally.get("todo", 0) // EXAM_BATCH[kind])  # 올림
        days_left = -(-runs_left // EXAM_RUNS_PER_DAY)
        print(
            f"  {EXAM_KIND_LABEL[kind]:4s} {len(subset):3d}문제 — "
            f"done {done}, todo {tally.get('todo', 0)}, skipped {tally.get('skipped', 0)}"
            f"  (남은 회차 {runs_left} · 약 {days_left}일분)"
        )
    skipped = [q for q in questions if q["status"] == "skipped"]
    if skipped:
        print("\n건너뛴 문제:")
        for question in skipped:
            print(f"  [{question['id']}] {question.get('reason', '이유 없음')}")
    return 0


# --- 백로그에 주제 추가 -------------------------------------------------------
#
# 기출 풀이 루틴이 "블로그에 아직 없는 개념"을 만나면 여기로 등록한다. 답안은 답안대로
# 쓰고, 개념 정리는 작성 루틴(pe 트랙)이 나중에 가져간다. 루틴이 YAML을 직접 편집하면
# 주석과 인라인 표기가 깨지므로 반드시 이 명령을 쓴다.

TRACK_ID_PREFIX = {
    "basics": "db",
    "product": "tb",
    "pe": "pe",
    "linux": "infra",
    "general": "gen",
    "finance": "fin",
}
TRACK_DEFAULT_CATEGORY = {"pe": "PE", "linux": "Infra"}

# 자동 등록분은 파일 끝의 전용 구획에 모은다. 손으로 정리한 위쪽 구획을 건드리지 않는다.
AUTO_SECTION = "  # ========== 기출 풀이에서 등록된 개념 (blog.py add-topic) =========="


def next_topic_id(raw: str, prefix: str) -> str:
    used = [int(n) for n in re.findall(rf"^  - id: {prefix}-(\d+)$", raw, re.MULTILINE)]
    return f"{prefix}-{max(used, default=0) + 1:03d}"


def cmd_pick_concepts(args: argparse.Namespace) -> int:
    """개념 글로 쓸 pe 주제를 고른다. 기출 풀이에서 등록된 것을 먼저 집는다.

    오후 3시에 푼 문제의 개념을 오후 5시에 정리하는 흐름이다. 기출발 주제가
    모자라면 기존 pe 백로그로 채운다 — 루틴이 할 일 없이 도는 것보다 낫다.
    """
    data = load_backlog()
    todo = [
        t for t in data["topics"]
        if t["status"] == "todo" and track_of(t) == "pe"
    ]
    from_exam = [t for t in todo if t.get("origin") == "exam"]
    others = [t for t in todo if t.get("origin") != "exam"]
    picked = (from_exam + others)[: args.count]

    if not picked:
        print("pe 트랙에 todo 주제가 없다. 백로그를 채운다.")
        return 1

    for topic in picked:
        tag = "기출발" if topic.get("origin") == "exam" else "백로그"
        print(f"  [{topic['id']}] ({tag}) {topic['title']}")
        print(f"      각도: {topic['angle']}")
    if len(picked) < args.count:
        print(f"\n{args.count}편을 채우지 못했다 — pe todo가 {len(todo)}개뿐이다.")
    print(f"\n기출발 잔량 {len(from_exam)}개 / pe 전체 todo {len(todo)}개")
    return 0


def cmd_pick_finance(args: argparse.Namespace) -> int:
    """금융 회차가 쓸 주제를 고른다.

    기술 트랙과 달리 배분 계산을 하지 않는다. 주식 용어와 재무제표 읽기는
    쌓는 순서가 곧 학습 순서라, 백로그에 적힌 차례대로 내려가는 편이 낫다.
    """
    data = load_backlog()
    todo = [
        t for t in data["topics"]
        if t["status"] == "todo" and track_of(t) == "finance"
    ]
    picked = todo[: args.count]
    if not picked:
        print("finance 트랙에 todo 주제가 없다. 백로그를 채운다.")
        return 1

    for topic in picked:
        print(f"  [{topic['id']}] ({topic.get('subcategory', '')}) {topic['title']}")
        print(f"      각도: {topic['angle']}")
    if len(picked) < args.count:
        print(f"\n{args.count}편을 채우지 못했다 — finance todo 가 {len(todo)}개뿐이다.")
    print(f"\nfinance 전체 todo {len(todo)}개")
    return 0


def cmd_add_topic(args: argparse.Namespace) -> int:
    raw = BACKLOG_PATH.read_text(encoding="utf-8")

    title = args.title.strip()
    if f'title: "{title}"' in raw:
        print(f"이미 백로그에 있다: {title}")
        return 0
    if PUBLISHED_PATH.exists() and title in PUBLISHED_PATH.read_text(encoding="utf-8"):
        print(f"이미 발행했다: {title}")
        return 0

    category = args.category or TRACK_DEFAULT_CATEGORY.get(args.track)
    if not category:
        raise SystemExit(f"{args.track} 트랙은 --category를 직접 지정해야 한다.")

    topic_id = next_topic_id(raw, TRACK_ID_PREFIX[args.track])
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    # null·true·yes 같은 태그는 따옴표 없이 쓰면 YAML 이 None·bool 로 읽어
    # `blog.py new` 가 깨진다. 문자열로 읽히지 않는 것만 따옴표로 감싼다.
    tags = [t if isinstance(yaml.safe_load(t), str) else f'"{t}"' for t in tags]
    entry = "\n".join(
        [
            f"  - id: {topic_id}",
            f'    title: "{title}"',
            f"    category: {category}",
            f"    subcategory: {args.subcategory}",
            f"    track: {args.track}",
            f"    tags: [{', '.join(tags)}]",
            f"    difficulty: {args.difficulty}",
            f'    angle: "{args.angle}"',
            f"    code: {args.code}",
            f"    origin: {args.origin}",
            f"    status: todo",
        ]
    )

    body = raw.rstrip("\n")
    if AUTO_SECTION not in body:
        body += f"\n\n{AUTO_SECTION}"
    body += f"\n{entry}\n"
    BACKLOG_PATH.write_text(body, encoding="utf-8")

    # 쓴 뒤 반드시 다시 읽어 본다. 백로그가 깨지면 작성 루틴 전체가 멈춘다.
    yaml.safe_load(body)
    print(f"{topic_id} 등록 — {title}")
    return 0


# --- 스케줄 작업 사본 대조 ---------------------------------------------------
#
# 실제 작업은 ~/.claude/scheduled-tasks/<taskId>/SKILL.md 에 있고 머신에 묶여 있다.
# 저장소의 automation/scheduled-tasks/ 는 그 사본이라 한쪽만 고치면 조용히 어긋난다.
# 점검 루틴이 매일 이 명령으로 대조한다. 고치지는 않는다 — 어느 쪽이 맞는지는 사람이 정한다.

TASK_COPY_DIR = ROOT / "automation" / "scheduled-tasks"
LIVE_TASK_DIR = Path(
    os.environ.get("SCHEDULED_TASKS_DIR", Path.home() / ".claude" / "scheduled-tasks")
)


def normalized(path: Path) -> str:
    """줄 끝 차이는 어긋난 것으로 보지 않는다. 저장소는 CRLF, 실제 작업은 LF 일 수 있다."""
    return path.read_text(encoding="utf-8").replace("\r\n", "\n").strip()


def cmd_tasks_diff(args: argparse.Namespace) -> int:
    copies = sorted(TASK_COPY_DIR.glob("tech-blog-*.md"))
    if not copies:
        raise SystemExit(f"사본이 없다: {TASK_COPY_DIR}")

    drifted: list[str] = []
    print(f"사본   {TASK_COPY_DIR}")
    print(f"실제   {LIVE_TASK_DIR}\n")

    for copy_path in copies:
        task_id = copy_path.stem
        live_path = LIVE_TASK_DIR / task_id / "SKILL.md"
        if not live_path.exists():
            print(f"  [없음] {task_id} — 이 머신에 등록되지 않았다")
            drifted.append(f"{task_id}: 미등록")
        elif normalized(copy_path) == normalized(live_path):
            print(f"  [같음] {task_id}")
        else:
            print(f"  [다름] {task_id}")
            drifted.append(f"{task_id}: 내용 불일치")

    strays = {p.name for p in LIVE_TASK_DIR.glob("tech-blog-*") if p.is_dir()}
    strays -= {p.stem for p in copies}
    for task_id in sorted(strays):
        print(f"  [사본없음] {task_id} — 머신에는 있는데 저장소에 사본이 없다.")
        print("      등록된 작업이면 사본을 만들고, 앱에서 지운 작업이면 남은 폴더를 지운다.")
        drifted.append(f"{task_id}: 사본 없음")

    if not drifted:
        print("\n전부 일치한다.")
        return 0

    print("\n어긋난 작업:")
    for line in drifted:
        print(f"  - {line}")
    print(
        "\n어느 쪽이 맞는지 정한 뒤 한쪽을 다른 쪽에 맞춘다.\n"
        "  실제 작업이 맞으면: automation/scheduled-tasks/ 로 복사해 커밋\n"
        "  사본이 맞으면:     그 내용으로 작업 프롬프트를 갱신"
    )
    return 1


# --- 예제 실제 수행 기록 -----------------------------------------------------
#
# 본문에 붙인 출력이 정말 돌려서 나온 것인지는 글만 봐서 알 수 없다. 그래서 예제를
# 실제로 돌리고 그 출력을 code/output.txt 에 남긴다. 검증이 주장이 아니라 기록이 된다.
#
# 명령은 code/README.md 의 "## 실행" 절 첫 bash 블록에서 읽는다. 문서에 적힌 명령과
# 실제로 돌린 명령이 어긋나지 않게 하려는 것이다.

RUN_SECTION = re.compile(r"^##\s*실행\s*$(.*?)(?=^##\s|\Z)", re.MULTILINE | re.DOTALL)
BASH_BLOCK = re.compile(r"```bash\n(.*?)```", re.DOTALL)
OUTPUT_NAME = "output.txt"
RUN_TIMEOUT_SECONDS = 300


def example_command(code_dir: Path) -> str | None:
    """code/README.md 의 '## 실행' 절에서 첫 명령을 뽑는다."""
    readme = code_dir / "README.md"
    if not readme.exists():
        return None
    text = readme.read_text(encoding="utf-8")
    # "## 실행" 절이 있으면 거기서, 없으면 파일의 첫 bash 블록에서 읽는다.
    # README 형식이 글마다 조금씩 다르다.
    section = RUN_SECTION.search(text)
    block = BASH_BLOCK.search(section.group(1) if section else text)
    if not block:
        return None
    for line in block.group(1).splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            return line.split("#")[0].strip()  # 줄 끝 설명 주석을 떼어낸다
    return None


def run_oracle_example(post_dir: Path, code_dir: Path, command: str) -> int:
    """원격 Oracle 에서 돌리고 같은 형식으로 code/output.txt 를 남긴다.

    로컬 실행과 머리말을 맞춘다. 두 기록이 다른 모양이면 §3 의 '본문 숫자를
    기록에 맞춘다' 검사가 글마다 다르게 걸린다.
    """
    import oracle_runner  # 설정이 없는 환경에서도 blog.py 가 떠야 하므로 여기서 들인다
    import query_trace

    try:
        target = oracle_runner.load_target()
    except oracle_runner.OracleRunError as error:
        print(f"[건너뜀] {post_dir}\n  {error}")
        return 2
    if target is None:
        print(f"[건너뜀] {post_dir}")
        print(f"  sqlplus 가 PATH 에 없고 {oracle_runner.CONFIG_PATH} 도 없다.")
        print("  원격 인스턴스를 적어 두면 이 글을 executed 로 쓸 수 있다.")
        return 2

    print(f"[원격 실행] {post_dir}\n  $ {command}")
    started = dt.datetime.now()
    try:
        result = oracle_runner.run_example(code_dir, command)
    except (oracle_runner.OracleRunError, subprocess.SubprocessError) as error:
        print(f"[실패] {post_dir}\n  {error}")
        return 1
    elapsed = (dt.datetime.now() - started).total_seconds()

    meta = read_meta(post_dir / "index.md") or {}
    declared = meta.get("environment") or []
    # 접속 지점(호스트·IP·컨테이너 이름)은 머리말에 쓰지 않는다 — 공개 저장소다 (§6).
    lines_out = [
        "# 이 파일은 예제를 실제로 돌린 기록이다.",
        "# scripts/blog.py run-example 이 만든다. 손으로 고치지 않는다.",
        "#",
        f"# 글        : {post_dir.relative_to(ROOT) if post_dir.is_relative_to(ROOT) else post_dir}",
        f"# 명령      : {command}",
        f"# 수행 시각 : {started:%Y-%m-%d %H:%M} ({dt.datetime.now().astimezone().tzname()})",
        f"# 소요      : {elapsed:.1f}초",
        "# 실행 환경 : 원격 Oracle 인스턴스 (접속 지점은 기록하지 않는다)",
    ]
    if result.banner:
        lines_out.append(f"#             {result.banner}")
    if declared:
        lines_out.append(f"# 선언 환경 : {', '.join(str(v) for v in declared)}")
    lines_out += [
        f"# 올린 파일 : {', '.join(result.uploaded)}",
        f"# 종료 코드 : {result.returncode}",
        "# 수행 쿼리 : '>> ' 로 시작하는 줄",
        "", "",
    ]
    # echo 를 그대로 두면 PROMPT 와 SET 까지 두 번씩 찍힌다. 쿼리만 남긴다.
    body = query_trace.weave(*query_trace.split_echo(result.output))
    (code_dir / OUTPUT_NAME).write_text(
        "\n".join(lines_out) + body.rstrip() + "\n", encoding="utf-8"
    )

    print(f"  종료 코드 {result.returncode} · {result.output.count(chr(10))}줄 "
          f"-> {code_dir/OUTPUT_NAME}")
    if result.container_was_down:
        print("  컨테이너는 내려가 있던 상태로 되돌렸다.")
    errors = sorted(set(re.findall(r"ORA-\d+", result.output)))
    if errors:
        print(f"  출력에 오류 코드가 있다: {', '.join(errors)}")
        print("  일부러 일으킨 것인지 code/README.md 와 대조한다.")
    return 0


def cmd_run_example(args: argparse.Namespace) -> int:
    post_dir = Path(args.post)
    code_dir = post_dir / "code"
    if not code_dir.is_dir():
        raise SystemExit(f"code 폴더가 없다: {code_dir}")

    command = args.command or example_command(code_dir)
    if not command:
        raise SystemExit(
            f"{code_dir/'README.md'} 의 '## 실행' 절에서 명령을 찾지 못했다. "
            "--command 로 직접 지정한다."
        )

    executable = command.split()[0]
    # sqlplus 는 이 PC 에 없다. 원격 인스턴스 설정이 있으면 거기서 돌린다.
    # 설정이 없을 때만 기존처럼 건너뛴다 — 그 환경에서는 manual-only 가 맞다.
    if executable == "sqlplus":
        return run_oracle_example(post_dir, code_dir, command)
    if shutil.which(executable) is None:
        print(f"[건너뜀] {post_dir}")
        print(f"  '{executable}' 가 PATH에 없다. 이 환경에서는 돌릴 수 없다.")
        return 2

    print(f"[실행] {post_dir}\n  $ {command}")
    started = dt.datetime.now()
    completed = subprocess.run(
        command, cwd=code_dir, shell=True, capture_output=True,
        text=True, encoding="utf-8", errors="replace",
        timeout=RUN_TIMEOUT_SECONDS,
        env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"},
    )
    # 첫 줄에 실제로 친 명령을 둔다. 본문에 옮겼을 때 터미널에서 돌린 화면 그대로가 된다.
    # 프롬프트를 흉내 내는 것이 아니라, 이 줄의 명령을 돌려 그 아래가 나왔다는 기록이다.
    body = f"$ {command}\n" + completed.stdout + (
        f"\n--- stderr ---\n{completed.stderr}" if completed.stderr.strip() else ""
    )

    meta = read_meta(post_dir / "index.md") or {}
    declared = meta.get("environment") or []
    elapsed = (dt.datetime.now() - started).total_seconds()

    lines_out = [
        "# 이 파일은 예제를 실제로 돌린 기록이다.",
        "# scripts/blog.py run-example 이 만든다. 손으로 고치지 않는다.",
        "#",
        f"# 글        : {post_dir.relative_to(ROOT) if post_dir.is_relative_to(ROOT) else post_dir}",
        f"# 명령      : {command}",
        f"# 수행 시각 : {started:%Y-%m-%d %H:%M} ({dt.datetime.now().astimezone().tzname()})",
        f"# 소요      : {elapsed:.1f}초",
        f"# 실행 환경 : Python {platform.python_version()} / {platform.system()} {platform.release()}",
    ]
    # SQLite 버전은 파이썬 예제에서만 뜻이 있다. bash 예제 머리말에 끼우면
    # 그 글이 SQLite 를 쓰는 것처럼 보인다.
    if executable.startswith("python"):
        lines_out.append(f"#             SQLite {sqlite3.sqlite_version} (파이썬 내장)")
    elif executable == "sqlite3":
        # 명령줄 도구는 파이썬 내장과 판이 다르다. 글의 environment 는 이 값을 따른다.
        cli_version = tool_version("sqlite3").split()[0]
        lines_out.append(f"#             SQLite {cli_version} (sqlite3 명령줄 도구)")
    # 프론트매터가 선언한 버전과 실제로 돌린 환경이 어긋나면 글이 틀린 것이다 (§5).
    if declared:
        lines_out.append(f"# 선언 환경 : {', '.join(str(v) for v in declared)}")
    lines_out.append(f"# 종료 코드 : {completed.returncode}")
    if executable.startswith("python"):
        merged = trace_queries(code_dir, command, body)
        if merged and merged.how != "none":
            import query_trace
            lines_out.append(query_trace.NOTE)
            body = merged.body
    lines_out += ["", ""]
    header = "\n".join(lines_out)
    (code_dir / OUTPUT_NAME).write_text(header + body, encoding="utf-8")

    lines = body.count("\n")
    print(f"  종료 코드 {completed.returncode} · {lines}줄 -> {code_dir/OUTPUT_NAME}")
    if completed.returncode != 0:
        print("  종료 코드가 0이 아니다. 예제가 의도한 실패인지 확인한다.")
    return 0


def trace_queries(code_dir: Path, command: str, plain: str):
    """예제를 추적하며 한 번 더 돌려 결과 앞에 쿼리를 끼운다. SQLite 를 안 쓰면 None."""
    import query_trace

    if not query_trace.uses_sqlite(code_dir):
        return None
    try:
        traced = query_trace.run_traced(command, code_dir, RUN_TIMEOUT_SECONDS)
    except subprocess.SubprocessError as error:
        print(f"  [주의] 쿼리를 추적하지 못했다: {error}")
        return None
    return query_trace.merge(plain, *query_trace.split_trace(traced, plain))


def cmd_fill_queries(args: argparse.Namespace) -> int:
    """이미 있는 기록에 수행한 쿼리를 채운다. 결과와 측정값은 바꾸지 않는다."""
    import query_trace
    from concurrent.futures import ThreadPoolExecutor

    targets = [Path(p) for p in args.post] or [
        p.parent.parent for p in sorted(POSTS_DIR.rglob(f"code/{OUTPUT_NAME}"))
    ]

    def work(post_dir: Path) -> tuple[Path, str, list]:
        code_dir = post_dir / "code"
        record = code_dir / OUTPUT_NAME
        if not record.exists():
            return post_dir, "기록 없음", []
        text = record.read_text(encoding="utf-8")
        header, plain = query_trace.split_record(text)
        command = example_command(code_dir) or ""
        if args.refresh and command.startswith("python"):
            # 넣어 둔 쿼리만 걷어 내고 다시 채운다. 결과 줄은 그대로다
            header, plain = query_trace.strip_queries(header, plain)
        if query_trace.NOTE in header:
            return post_dir, "이미 있음", []
        oracle = command.startswith("sqlplus")
        if not oracle and not (command.startswith("python")
                               and query_trace.uses_sqlite(code_dir)):
            return post_dir, "대상 아님", []
        if oracle:
            if args.jobs > 1:
                return post_dir, "Oracle 은 --jobs 1 로", []
            if re.search(r"^SQL> \w", plain.replace("SQL> Connected", ""), re.MULTILINE):
                return post_dir, "이미 있음", []
            import oracle_runner
            try:
                echoed = oracle_runner.run_example(code_dir, command).output
            except (oracle_runner.OracleRunError, subprocess.SubprocessError) as error:
                return post_dir, f"실패: {error}", []
            merged = query_trace.merge(plain, *query_trace.split_echo(echoed))
        else:
            merged = trace_queries(code_dir, command, plain)
        if merged is None:
            return post_dir, "실패: 추적하지 못했다", []
        if merged.how != "none" and not args.dry_run:
            record.write_text(f"{header}\n{query_trace.NOTE}\n{merged.body}", encoding="utf-8")
        return post_dir, merged.how, merged.differs

    counts: dict[str, int] = {}
    # 원격 인스턴스는 하나이고 계정을 함께 쓰므로 Oracle 이 섞이면 차례로 돌린다
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for post_dir, how, differs in pool.map(work, targets):
            counts[how.split(":")[0]] = counts.get(how.split(":")[0], 0) + 1
            if how in ("대상 아님", "이미 있음") and not args.post:
                continue
            print(f"[{how}] {post_dir}")
            for before, after in differs[:4]:
                print(f"    기록: {before.strip()[:110]}\n    추적: {after.strip()[:110]}")
    print("\n" + " · ".join(f"{k} {v}" for k, v in sorted(counts.items())))
    return 1 if counts.get("실패") else 0


# --- dbshow 배포 ------------------------------------------------------------
#
# 예제는 그 자체로 돌아가야 하므로(§3) 저장소 어딘가를 import 하지 않는다.
# 그래서 도우미를 글 폴더마다 복사해 두고, 원본이 바뀌면 다시 뿌린다.

DBSHOW_SRC = ROOT / "references/dbshow.py"


def cmd_sync_dbshow(args: argparse.Namespace) -> int:
    if not DBSHOW_SRC.exists():
        print(f"[NG] 원본이 없다: {DBSHOW_SRC}")
        return 1
    source = DBSHOW_SRC.read_text(encoding="utf-8")

    copied = same = 0
    for path in sorted(POSTS_DIR.rglob("code/dbshow.py")):
        if path.read_text(encoding="utf-8") == source:
            same += 1
            continue
        path.write_text(source, encoding="utf-8")
        copied += 1
        print(f"[갱신] {path.relative_to(ROOT)}")

    for name in args.post or []:
        target = Path(name) / "code/dbshow.py"
        if not target.parent.is_dir():
            print(f"[NG] code 폴더가 없다: {target.parent}")
            return 1
        if target.exists() and target.read_text(encoding="utf-8") == source:
            same += 1
            continue
        target.write_text(source, encoding="utf-8")
        copied += 1
        print(f"[복사] {target.resolve().relative_to(ROOT)}")

    print(f"\n갱신 {copied}곳 · 이미 같음 {same}곳")
    return 0


# --- 멈춘 회차가 남긴 것 치우기 ---------------------------------------------
#
# 회차가 중간에 끊기면 뼈대만 있는 글 폴더와 status: writing 인 백로그 항목이 남는다.
# 그대로 두면 다음 회차의 pick 이 그 주제를 건너뛰어, 반쪽짜리 글이 영영 남는다.
# 손으로 치우기에는 항목이 흩어져 있어 빠뜨리기 쉬우므로 명령으로 둔다.


def set_note(topic_id: str, note: str) -> None:
    """주제 블록의 status 줄 아래에 메모 한 줄을 넣는다(있으면 갈아끼운다)."""
    raw = BACKLOG_PATH.read_text(encoding="utf-8")
    raw = re.sub(
        rf"(^  - id: {re.escape(topic_id)}\n(?:(?!^  - id: ).*\n)*?)    blocked_note: .*\n",
        r"\1", raw, count=1, flags=re.MULTILINE,
    )
    block = re.compile(
        rf"(^  - id: {re.escape(topic_id)}\n(?:(?!^  - id: ).*\n)*?    status: \w+\n)",
        re.MULTILINE,
    )
    patched, hits = block.subn(rf"\g<1>    blocked_note: {note}\n", raw)
    if hits != 1:
        raise SystemExit(f"{topic_id}의 status 줄을 찾지 못했다 (매칭 {hits}건).")
    BACKLOG_PATH.write_text(patched, encoding="utf-8")


def cmd_blocked(args: argparse.Namespace) -> int:
    """사람이 있을 때만 다시 시도할 주제. 무인 회차는 이것을 집지 않는다."""
    data = load_backlog()
    held = [t for t in data["topics"] if t["status"] == "blocked"]
    if not held:
        print("보류된 주제가 없다.")
        return 0
    print(f"보류된 주제 {len(held)}개 — 무인 회차는 건너뛴다\n")
    for topic in held:
        print(f"  {topic['id']}  [{track_of(topic)}]  {topic['title']}")
        if topic.get("blocked_note"):
            print(f"      {topic['blocked_note']}")
    print("\n다시 쓰게 하려면:")
    print(f"  python scripts/blog.py unblock {held[0]['id']}       # 하나만")
    print("  python scripts/blog.py unblock --all              # 전부")
    print("\n되돌린 뒤 /blog-daily 를 직접 돌리면 그 자리에서 승인하며 갈 수 있다.")
    return 0


def cmd_unblock(args: argparse.Namespace) -> int:
    data = load_backlog()
    held = [t for t in data["topics"] if t["status"] == "blocked"]
    targets = held if args.all else [t for t in held if t["id"] in set(args.topic_id)]
    unknown = set(args.topic_id) - {t["id"] for t in targets}
    if unknown:
        print(f"[NG] 보류 상태가 아니거나 없는 주제: {', '.join(sorted(unknown))}")
        return 1
    if not targets:
        print("되돌릴 주제가 없다. --all 이나 주제 id 를 준다.")
        return 1
    for topic in targets:
        set_status(topic["id"], "todo")
        print(f"[todo] {topic['id']}  {topic['title']}")
    print(f"\n{len(targets)}개를 todo 로 되돌렸다. 다음 회차가 집어 간다.")
    return 0


def cmd_reset_writing(args: argparse.Namespace) -> int:
    data = load_backlog()
    writing = [t for t in data["topics"] if t["status"] == "writing"]
    if not writing:
        print("writing 상태인 주제가 없다. 치울 것이 없다.")
        return 0

    print(f"writing 상태인 주제 {len(writing)}개")
    skeletons = []
    for topic in writing:
        print(f"  {topic['id']}  {topic['title']}")
        for path in sorted(POSTS_DIR.rglob("index.md")):
            meta = read_meta(path) or {}
            if meta.get("topic_id") != topic["id"]:
                continue
            size = path.stat().st_size
            mark = "뼈대만" if size < SKELETON_BYTES else "본문 있음 — 지우지 않는다"
            print(f"      {path.relative_to(ROOT)}  {size:,} B  [{mark}]")
            if size < SKELETON_BYTES:
                skeletons.append(path.parent)

    # 기본값이 blocked 인 이유. todo 로 되돌리면 다음 무인 회차가 같은 주제를 다시
    # 집고, 멈추게 만든 원인이 그대로라면 같은 자리에서 또 멈춘다. 그러면 그 작업의
    # 다음 회차들까지 계속 막힌다. 사람이 있을 때 다시 시도하도록 옆으로 빼 둔다.
    new_status = args.to
    if args.dry_run:
        print(f"\n--dry-run 이라 아무것도 바꾸지 않았다. "
              f"{new_status} 로 바꿀 주제 {len(writing)}개 · 지울 폴더 {len(skeletons)}개")
        return 0

    # 본문이 있는 글은 건드리지 않는다. 끊긴 회차가 거의 다 써 놓았을 수 있다.
    for folder in skeletons:
        shutil.rmtree(folder)
        print(f"[삭제] {folder.relative_to(ROOT)}")
    for topic in writing:
        set_status(topic["id"], new_status)
        if new_status == "blocked":
            note = args.note or f"{dt.date.today()} 회차가 중간에 멈춰 보류"
            set_note(topic["id"], note)
        print(f"[{new_status}] {topic['id']}")
    print(f"\n주제 {len(writing)}개를 {new_status} 로 바꾸고 뼈대 폴더 {len(skeletons)}개를 지웠다.")
    if new_status == "blocked":
        print("무인 회차는 이 주제를 건너뛴다. `blog.py blocked` 로 목록을 본다.")
    return 0


def cmd_run_examples(args: argparse.Namespace) -> int:
    """executed 로 표시된 글의 예제를 전부 돌린다."""
    ran = skipped = failed = 0
    for path in sorted(POSTS_DIR.rglob("index.md")):
        meta = read_meta(path) or {}
        if meta.get("verification") != "executed" or not (path.parent / "code").is_dir():
            continue
        # 한 글이 실패해도 나머지는 계속 돌린다. 어디가 막혔는지 한 번에 보는 게 낫다.
        try:
            result = cmd_run_example(argparse.Namespace(post=str(path.parent), command=None))
        except (SystemExit, subprocess.SubprocessError) as error:
            print(f"[실패] {path.parent}\n  {error}")
            failed += 1
            continue
        if result == 0:
            ran += 1
        elif result == 2:
            skipped += 1
        else:
            failed += 1
    print(f"\n돌린 예제 {ran}개 · 환경 없어 건너뜀 {skipped}개 · 실패 {failed}개")
    return 1 if failed else 0


# --- 실행 환경 판별 ----------------------------------------------------------
#
# 회차 시작 때 무엇을 실행 검증할 수 있는지 정한다. 예전에는 절차서에서 셸 for 루프로
# 돌렸는데, 복합 명령이라 허용 규칙(앞에서부터 맞추는 방식)에 걸리지 않아 무인 회차가
# 권한 프롬프트 앞에서 멈췄다. 명령 하나로 합쳐 Bash(python *) 하나에 걸리게 한다.

DB_CLIENTS = ("tbsql", "sqlplus", "mysql", "psql")
TOOLCHAINS = ("go", "cargo", "docker", "openssl", "sqlite3", "java", "javac")

# JDK·JRE 가 깔리는 표준 위치. PATH 에 잡힌 한 벌 말고 무엇이 더 있는지 보려면
# 폴더를 훑어야 한다. 회차가 셸로 직접 보려다 멈추므로(아래 java_installs 주석)
# 여기서 같이 준다.
JAVA_ROOTS = (
    r"C:\Program Files\Java",
    r"C:\Program Files\Eclipse Adoptium",
    r"C:\Program Files\Microsoft",
    r"C:\Program Files (x86)\Java",
)
# 리눅스 트랙이 쓰는 조회 도구. Git Bash 에는 일부만 있고, 없는 것을 다루는 주제는
# 이 환경에서 검증할 수 없으므로 todo 로 되돌린다.
LINUX_TOOLS = ("ps", "top", "df", "du", "free", "vmstat", "iostat",
               "ss", "netstat", "lsof", "unshare", "stat", "strace", "systemctl")

# 리눅스 글은 이 도구들의 버전을 environment 에 숫자까지 적어야 한다 (§5).
# 회차가 bash --version 을 직접 부르면 허용 규칙에 없어 멈추므로 여기서 같이 준다.
SHELL_TOOLS = ("bash", "sed", "grep", "awk", "sort", "find", "tar", "curl", "jq",
               "diff", "patch", "split", "csplit", "cut", "tr", "xargs", "openssl")


def tool_version(name: str) -> str:
    """--version 을 물어 첫 줄만 가져온다. 버전은 environment 에 그대로 쓴다 (§5)."""
    path = shutil.which(name)
    if path is None:
        return "없음"
    for flag in ("--version", "-version", "-v"):
        try:
            # 이름이 아니라 which 가 찾은 경로로 부른다. 윈도우는 PATH 해석이
            # 달라서 System32\find.exe 가 Git Bash 의 GNU find 를 가로챈다.
            done = subprocess.run([path, flag], capture_output=True, text=True,
                                  timeout=15, encoding="utf-8", errors="replace")
        except (OSError, subprocess.SubprocessError):
            continue
        line = (done.stdout or done.stderr).strip().splitlines()
        if not line:
            continue
        first = line[0].strip()
        # 버전 숫자가 없으면 이 플래그를 모르는 것이다. 다음 플래그를 더 본다 —
        # 자바 8 은 `--version` 에 사용법만 뱉고 `-version` 에 답한다. 여기서
        # 끊으면 깔려 있는 JDK 가 "GNU 판이 아닐 수 있다"로 잘못 보고된다.
        if not re.search(r"\d+\.\d+", first):
            continue
        return first
    # 어느 플래그로도 버전이 안 나왔다. 윈도우의 find.exe·sort.exe 가 Git Bash 의
    # GNU 판을 가리는 경우가 이렇다. 그대로 쓰면 글이 틀리므로 경로를 같이 준다.
    return f"[주의] 버전을 못 읽었다. 의도한 판이 맞는지 확인 → {path}"


def java_installs() -> list[str]:
    """깔려 있는 JDK·JRE 폴더를 훑는다.

    회차가 이것을 셸로 직접 보려다 멈춘다.

        ls "/c/Program Files/Java/" 2>/dev/null; ls "/c/Program Files/Microsoft" | head

    `2>/dev/null` 의 리다이렉션이 걸린다. `>` 는 Write·Edit 의 경로 제한을
    우회하는 통로라 허용 규칙에 넣지 않기로 한 것이고(§3), 그래서 이 모양은
    앞으로도 안 열린다. 폴더가 없을 때 조용히 넘어가는 일은 파이썬이 한다.

    `C:\\Program Files\\Microsoft` 에는 자바가 아닌 것도 들어 있으므로
    이름에 jdk·jre 가 든 것만 센다.
    """
    found: list[str] = []
    for root in JAVA_ROOTS:
        base = Path(root)
        if not base.is_dir():
            continue
        only_java = base.name == "Microsoft"
        for child in sorted(base.iterdir()):
            if not child.is_dir():
                continue
            if only_java and not re.search(r"jdk|jre", child.name, re.I):
                continue
            found.append(str(child))
    return found


def wsl_usable() -> str:
    """`wsl -l -q` 는 미설치 상태에서도 종료 코드 0 을 준다. 실제로 실행해 봐야 안다."""
    if shutil.which("wsl") is None:
        return "없음"
    try:
        done = subprocess.run(["wsl", "-e", "bash", "-c", "echo ok"],
                              capture_output=True, text=True, timeout=30,
                              encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return "실행 불가"
    return "사용 가능" if "ok" in (done.stdout or "") else "미설치 (명령만 있음)"


def cmd_env(args: argparse.Namespace) -> int:
    print(f"플랫폼   {platform.system()} {platform.release()}")
    print(f"파이썬   {platform.python_version()}")
    print(f"SQLite   {sqlite3.sqlite_version}  (파이썬 내장)")
    print(f"git      {tool_version('git')}")

    print("\nDB 클라이언트 — 있으면 그 제품 글을 executed 로 쓴다 (§6)")
    for name in DB_CLIENTS:
        print(f"  {name:8s} {tool_version(name)}")

    print("\n그 밖의 도구")
    for name in TOOLCHAINS:
        print(f"  {name:8s} {tool_version(name)}")

    installs = java_installs()
    print(f"\n깔려 있는 JDK·JRE — {len(installs)}벌")
    for path in installs:
        print(f"  {path}")
    if not installs:
        print("  없음")

    print("\n셸·텍스트 도구 — 이 줄을 environment 에 그대로 옮긴다 (§5)")
    for name in SHELL_TOOLS:
        print(f"  {name:8s} {tool_version(name)}")

    print("\n리눅스 조회 도구 — 없는 것을 다루는 주제는 이 환경에서 검증할 수 없다")
    missing = []
    for name in LINUX_TOOLS:
        found = shutil.which(name)
        print(f"  {name:10s} {'있음' if found else '없음'}")
        if not found:
            missing.append(name)

    print(f"\nWSL      {wsl_usable()}")
    if missing:
        print(f"없는 도구 {len(missing)}개: {', '.join(missing)}")
    print("\n버전 문자열은 프론트매터 environment 에 그대로 옮긴다 (§5).")
    return 0

# --- PDF 본문 뽑기 ---------------------------------------------------------
#
# 조사 단계에서 표준 문서나 논문이 PDF 로 오는 일이 잦다. WebFetch 가 받아 둔
# 파일을 읽으려고 매번 python -c 로 pypdf 를 부르면, 임의 코드라 허용 규칙에
# 걸리지 않고 무인 회차가 권한 프롬프트 앞에서 멈춘다. 명령으로 고정한다.


def cmd_pdf_text(args: argparse.Namespace) -> int:
    try:
        import pypdf
    except ImportError:
        print("[NG] pypdf 가 없다. pip install -r requirements.txt")
        return 1

    wanted = None
    if args.pages:
        wanted = set()
        for part in args.pages.split(","):
            part = part.strip()
            if "-" in part:
                lo, hi = part.split("-", 1)
                wanted.update(range(int(lo), int(hi) + 1))
            elif part:
                wanted.add(int(part))

    needle = args.find.lower() if args.find else None
    rc = 0
    for name in args.paths:
        path = Path(name)
        if not path.exists():
            print(f"[NG] 파일이 없다: {path}")
            rc = 1
            continue
        try:
            reader = pypdf.PdfReader(str(path))
        except Exception as exc:                       # 손상된 PDF·암호화 등
            print(f"[NG] {path.name}: {exc}")
            rc = 1
            continue

        print(f"=== {path.name} · {len(reader.pages)}쪽 ===")
        hits = 0
        for no, page in enumerate(reader.pages, start=1):
            if wanted and no not in wanted:
                continue
            try:
                text = page.extract_text() or ""
            except Exception as exc:
                text = f"[추출 실패: {exc}]"
            if needle and needle not in text.lower():
                continue
            hits += 1
            print(f"\n--- {no}쪽 ---")
            print(text.strip())
        if needle and hits == 0:
            print(f"\n'{args.find}' 를 담은 쪽이 없다.")
    return rc

# --- 최근에 손댄 글 --------------------------------------------------------
#
# 점검 루틴이 "회차가 진행 중인지, 뼈대만 만들고 멈췄는지"를 판단할 때 쓴다.
# 예전에는 find -exec wc 로 돌렸는데, -exec 는 임의 명령을 실행하는 구문이라
# 무인 회차가 권한을 묻는 자리에서 멈췄다. 명령 하나로 합친다.

SKELETON_BYTES = 800  # 이보다 작으면 프론트매터와 제목만 있는 상태로 본다


def cmd_recent(args: argparse.Namespace) -> int:
    hours = [int(h) for h in str(args.hours).split(",") if h.strip()]
    now = dt.datetime.now().timestamp()

    for limit in hours:
        cutoff = now - limit * 3600
        found = [
            (p, p.stat().st_size)
            for p in sorted(POSTS_DIR.rglob("index.md"))
            if p.stat().st_mtime >= cutoff
        ]
        print(f"최근 {limit}시간 내 수정된 글 — {len(found)}편")
        for path, size in found:
            mark = "   <- 뼈대만" if size < SKELETON_BYTES else ""
            print(f"  {size:>7,} B  {path.parent.relative_to(POSTS_DIR)}{mark}")
        if not found:
            print("  (없음)")
        print()

    print(f"{SKELETON_BYTES:,}바이트 미만은 아직 본문이 없는 상태다.")
    print("회차가 돌고 있지 않은데 뼈대만 남아 있으면 중간에 멈춘 것이다.")
    return 0

# --- 멈춘 회차가 무엇을 기다리는지 ------------------------------------------
#
# 회차가 권한 프롬프트 앞에서 서면 기록에 도구 호출만 남고 결과가 안 붙는다.
# 지금까지는 그 자리를 사람이 대화 기록을 열어 손으로 찾았다. 매번 같은 일이라
# 명령으로 고정한다. 매시 점검 루틴이 이걸 불러 보고에 싣는다.
#
# **터미널에만 찍는다.** 막힌 명령에는 로컬 경로와 사용자 이름이 섞여 들어오고
# 이 저장소는 공개다. 저장소 안 파일로 쓰지 않는다.

TRANSCRIPT_ENV = "CLAUDE_PROJECT_TRANSCRIPTS"


def transcript_dir() -> Path:
    """세션 기록이 쌓이는 폴더. 저장소 경로를 Claude Code 가 쓰는 이름으로 바꾼다."""
    override = os.environ.get(TRANSCRIPT_ENV)
    if override:
        return Path(override)
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(ROOT))
    return Path.home() / ".claude" / "projects" / slug


def pending_call(path: Path) -> tuple[str, str, str, str] | None:
    """결과가 안 붙은 도구 호출 하나를 찾는다. (제목, 시각, 도구, 요약)"""
    uses: dict[str, tuple[str, str, dict]] = {}
    results: set[str] = set()
    title = path.stem[:8]
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None

    for line in lines:
        if not line.startswith("{"):
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("type") in ("custom-title", "agent-name"):
            title = row.get("customTitle") or row.get("agentName") or title
        content = (row.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            kind = block.get("type")
            if kind == "tool_use":
                uses[block["id"]] = (row.get("timestamp", ""), block["name"],
                                     block.get("input") or {})
            elif kind == "tool_result":
                results.add(block.get("tool_use_id"))

    for call_id, (stamp, name, data) in uses.items():
        if call_id in results:
            continue
        if name in ("Bash", "PowerShell", "Monitor"):
            summary = str(data.get("command", ""))
        elif name in ("Write", "Edit"):
            summary = str(data.get("file_path", ""))
        else:
            summary = json.dumps(data, ensure_ascii=False)
        return title, stamp, name, summary.strip()
    return None


def cmd_stalled(args: argparse.Namespace) -> int:
    folder = transcript_dir()
    if not folder.is_dir():
        print(f"[NG] 기록 폴더가 없다: {folder}")
        print(f"     다른 곳이면 {TRANSCRIPT_ENV} 환경변수로 알려준다.")
        return 1

    now = dt.datetime.now(dt.timezone.utc)
    window = now - dt.timedelta(hours=args.hours)
    quiet = dt.timedelta(minutes=args.quiet_minutes)

    found = []
    for path in sorted(folder.glob("*.jsonl")):
        # 파일 수정 시각으로 1차만 거른다. 버려진 세션도 무언가 건드리면
        # 수정 시각이 올라가므로, 판단은 멈춘 호출 자체의 시각으로 한다.
        if dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc) < window:
            continue
        hit = pending_call(path)
        if not hit:
            continue
        stamp = hit[1]
        try:
            called = dt.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        except ValueError:
            continue
        idle = now - called
        # 몇 달 전에 버려진 세션이 아니라 이번 회차여야 하고,
        # 방금까지 움직였으면 멈춘 것이 아니라 일하는 중이다.
        if called < window or idle < quiet:
            continue
        found.append((idle.total_seconds(), path.stem, *hit))

    if not found:
        print(f"최근 {args.hours}시간 · 멈춘 회차 없음")
        return 0

    print(f"최근 {args.hours}시간 · 멈춘 회차 {len(found)}개"
          f" ({args.quiet_minutes}분 넘게 조용하고 결과 없는 호출이 남아 있다)\n")
    for idle, stem, title, stamp, tool, summary in sorted(found, reverse=True):
        print(f"  {title}")
        print(f"    세션    {stem}")
        print(f"    멈춘 지 {int(idle // 60)}분 · 마지막 호출 {stamp}")
        print(f"    도구    {tool}")
        for line in summary.splitlines() or [""]:
            print(f"    명령    {line}")
        print()

    print("이 명령들이 허용 규칙에 안 맞아 서 있는 것이다.")
    print("규칙을 늘리기 전에 그 명령이 꼭 필요한지부터 본다 — 대개는")
    print("blog.py 에 명령을 하나 더 두면 셸을 쓸 일이 없어진다.")
    return 2


# --- 도식 기계 검사 ----------------------------------------------------------
#
# §4 의 규칙 중 기계로 확인할 수 있는 것을 검사한다. 예전에는 로컬 HTTP 서버를 띄우고
# curl 로 200 을 받아 "브라우저로 확인했다"고 처리했는데, 그건 파일이 서빙된다는 뜻일
# 뿐 글자가 잘렸는지 겹쳤는지와 무관하다. 실제로 그 두 가지는 사람이 열어 봐야 잡혔다.
#
# 여기서 잡는 것: 캔버스 폭, 배경 rect, 글자 크기, 박스 수, 글자가 캔버스를 넘어가는지.
# 겹침은 잡지 못한다. 그건 사람이 본다.

VIEWBOX = re.compile(r'viewBox\s*=\s*"([\d.\s-]+)"')
SVG_RECT = re.compile(r"<rect\b[^>]*>")
SVG_TEXT = re.compile(r'<text\b([^>]*)>(.*?)</text>', re.DOTALL)
ATTR = re.compile(r'(\w[\w-]*)\s*=\s*"([^"]*)"')
TAG_INSIDE = re.compile(r"<[^>]+>")

MIN_FONT_SIZE = 13.0
MAX_BOXES = 12
DEFAULT_FONT_SIZE = 16.0
# 한글은 글자폭이 글자크기와 거의 같고 영문·숫자는 그 절반쯤이다. 대략만 잡으면 된다.
WIDE_CHAR = re.compile(r"[가-힣ㄱ-ㅎㅏ-ㅣ一-龥]")


def text_width(content: str, font_size: float) -> float:
    wide = len(WIDE_CHAR.findall(content))
    return wide * font_size + (len(content) - wide) * font_size * 0.55


def check_svg(path: Path) -> list[str]:
    svg = path.read_text(encoding="utf-8")
    problems: list[str] = []   # 고쳐야 하는 것
    notes: list[str] = []      # 알리기만 하는 것

    box = VIEWBOX.search(svg)
    if not box:
        return ["viewBox 가 없다"], []
    numbers = [float(n) for n in box.group(1).split()]
    if len(numbers) != 4:
        return [f"viewBox 값이 4개가 아니다: {box.group(1)}"], []
    width, height = numbers[2], numbers[3]
    if not 700 <= width <= 1000:
        problems.append(f"캔버스 폭 {width:.0f} — 880 안팎을 권한다 (§4)")

    rects = SVG_RECT.findall(svg)
    # x·y 를 생략하면 0 이 기본값이다. 캔버스를 거의 덮는 rect 를 배경으로 본다.
    background = []
    for rect in rects:
        values = dict(ATTR.findall(rect))
        if (float(values.get("x", 0)) <= 1 and float(values.get("y", 0)) <= 1
                and float(values.get("width", 0)) >= width * 0.9):
            background.append(rect)
    if not background:
        problems.append("배경 rect 가 없다 — 다크 모드에서 읽히지 않는다 (§4)")
    boxes = len(rects) - len(background)
    if boxes > MAX_BOXES:
        # 권고 상한이지 못 읽는 문제가 아니다. 게다가 값 칸(150, 300, NULL …)까지
        # 개념 박스와 같은 무게로 세므로 실제보다 많이 나온다. 알리되 실패로 치지 않는다.
        notes.append(f"박스 {boxes}개 — §4 권고는 {MAX_BOXES}개다. 값 칸이 많은 도식이면 넘어간다")

    for attrs, inner in SVG_TEXT.findall(svg):
        values = dict(ATTR.findall(attrs))
        content = TAG_INSIDE.sub("", inner).strip()
        if not content:
            continue
        size = float(values.get("font-size", DEFAULT_FONT_SIZE))
        if size < MIN_FONT_SIZE:
            problems.append(f'글자 크기 {size}px — {MIN_FONT_SIZE}px 이상 (§4): "{content[:24]}"')
        span = text_width(content, size)
        # text-anchor 에 따라 x 가 왼쪽 끝이 아닐 수 있다.
        anchor = values.get("text-anchor", "start")
        origin = float(values.get("x", 0))
        start = origin - span / 2 if anchor == "middle" else (
            origin - span if anchor == "end" else origin)
        end = start + span
        if end > width:
            problems.append(
                f'글자가 캔버스를 {end - width:.0f}px 넘어간다: "{content[:24]}"'
            )
    return problems, notes


def cmd_check_svg(args: argparse.Namespace) -> int:
    # 글 폴더를 그대로 주는 쪽이 자연스럽다. 파일만 받으면 회차가 fig/ 경로를
    # 손으로 조립해야 하고, 그러다 폴더를 주면 예전에는 트레이스백이 났다.
    if not args.target:
        targets = sorted(POSTS_DIR.rglob("fig/*.svg"))
    else:
        targets = []
        for name in args.target:
            target = Path(name)
            if not target.exists():
                print(f"[NG] 경로가 없다: {target}")
                return 1
            targets.extend(sorted(target.rglob("*.svg")) if target.is_dir() else [target])
        if not targets:
            print("검사할 SVG 가 없다.")
            return 0
    bad = 0
    noted = 0
    for path in targets:
        problems, notes = check_svg(path)
        label = path.relative_to(ROOT) if path.is_relative_to(ROOT) else path
        if problems:
            bad += 1
            print(f"[NG] {label}")
            for line in problems:
                print(f"     - {line}")
        elif notes:
            noted += 1
            print(f"[주의] {label}")
        elif args.target:
            print(f"[OK] {label}")
        for line in notes:
            print(f"       {line}")
    print(f"\n도식 {len(targets)}개 · 문제 {bad}개 · 주의 {noted}개")
    print("겹침은 기계로 못 잡는다. 사람이 볼 때 브라우저로 연다 (§4).")
    return 1 if bad else 0

# --- 인용 링크 검사 ----------------------------------------------------------
#
# 두 가지를 본다.
#   1. 링크가 살아 있는가 (상태 코드)
#   2. §4 가 요구한 앵커가 그 페이지에 실제로 있는가
#
# 앵커가 틀리면 독자는 문서 맨 위로 떨어지고, 근거를 적은 의미가 사라진다.
# 페이지 구조가 바뀌어 조용히 깨지기도 한다.
#
# 예전에는 셸 for 루프 + curl 로 돌렸는데 복합 명령이라 무인 회차가 멈췄다. 한 명령으로
# 합치면서 같은 페이지는 한 번만 받고, 앵커가 없는 링크는 본문을 받지 않는다.

EXTERNAL_LINK = re.compile(r"\((https?://[^)\s]+)\)")
LINK_TIMEOUT = 20
USER_AGENT = "tech-blog-link-check/1.0 (+https://github.com/SSongGY/tech-blog)"


def use_os_trust_store() -> None:
    """인증서를 운영체제 저장소로 확인하게 한다.

    파이썬은 자체 인증서 목록만 본다. 사내망이 TLS 를 중계하면 그 CA 를
    윈도우는 신뢰하는데 파이썬은 모르므로 멀쩡한 주소가 전부
    CERTIFICATE_VERIFY_FAILED 로 떨어진다. 실제로 arxiv.org 14건이 그렇게
    끊긴 링크로 잡혔고, 회차가 그걸 고치려 들었다.
    """
    try:
        import truststore
    except ImportError:
        return  # 없으면 기본 목록으로 간다. 이 PC 밖에서는 대개 문제없다
    truststore.inject_into_ssl()


def request_url(url: str, method: str) -> tuple[int | None, str, bytes]:
    """(상태 코드, content-type, 본문). 실패하면 코드가 None 이다."""
    request = urllib.request.Request(
        url, method=method, headers={"User-Agent": USER_AGENT}
    )
    try:
        with urllib.request.urlopen(request, timeout=LINK_TIMEOUT) as response:
            body = b"" if method == "HEAD" else response.read(3_000_000)
            return response.status, response.headers.get("Content-Type", ""), body
    except urllib.error.HTTPError as error:
        return error.code, error.headers.get("Content-Type", "") if error.headers else "", b""
    except Exception as error:
        return None, f"{type(error).__name__}: {error}", b""


def anchor_present(body: bytes, anchor: str) -> bool:
    text = body.decode("utf-8", errors="replace")
    quoted = re.escape(anchor)
    # 압축된 HTML(docs.openssl.org 등)은 따옴표 없이 id=options 로 쓴다
    return bool(re.search(
        rf'(?:id|name)\s*=\s*(?:["\']{quoted}["\']|{quoted}(?=[\s>/]))', text))


def cmd_check_links(args: argparse.Namespace) -> int:
    use_os_trust_store()
    if args.post:
        # 상대경로로 줘도 되게 절대경로로 맞춘다
        posts = [Path(args.post).resolve() / "index.md"]
    else:
        posts = sorted(POSTS_DIR.rglob("index.md"))

    pages: dict[str, tuple[int | None, str, bytes]] = {}
    checked = broken = blocked = missing_anchor = 0

    for post in posts:
        text = CODE_FENCE.sub("", post.read_text(encoding="utf-8"))
        urls = sorted(set(EXTERNAL_LINK.findall(text)))
        if not urls:
            continue
        print(f"\n{post.parent.relative_to(POSTS_DIR)}")

        for url in urls:
            base, _, anchor = url.partition("#")
            # 앵커가 있으면 본문이 필요하고, 없으면 상태 코드만 보면 된다.
            method = "GET" if anchor else "HEAD"
            key = f"{method} {base}"
            if key not in pages:
                status, content_type, body = request_url(base, method)
                # HEAD 가 실패했다고 링크가 죽은 것은 아니다. HEAD 를 제대로
                # 구현하지 않은 서버가 많다 — NIST nvlpubs 는 살아 있는 PDF 에
                # HEAD 로 404 를 준다. 405 만 보고 넘어가면 멀쩡한 링크를
                # 끊겼다고 신고하고, 회차가 고칠 필요 없는 것을 고치려 든다.
                # 판정은 GET 으로만 내린다.
                if method == "HEAD" and (status is None or status >= 400):
                    status, content_type, body = request_url(base, "GET")
                pages[key] = (status, content_type, body)
            status, content_type, body = pages[key]
            checked += 1

            if status is None:
                broken += 1
                print(f"  [실패]     ---  {url}")
                print(f"             {content_type}")
                continue
            if status in (401, 403, 429):
                # 봇 차단·요청 제한이다. 죽은 링크와 구분한다 — iso.org 는 같은 사이트
                # 안에서도 어떤 문서는 200, 어떤 문서는 403 을 주고 매번 달라진다.
                blocked += 1
                print(f"  [차단]     {status}  {url}  (봇 차단으로 보인다. 직접 열어 확인)")
                continue
            if status >= 400:
                broken += 1
                print(f"  [끊김]     {status}  {url}")
                continue
            if not anchor:
                print(f"  [정상]     {status}  {url}")
            elif "html" not in content_type.lower():
                print(f"  [앵커생략] {status}  {url}  (HTML 이 아니라 확인 불가)")
            elif anchor_present(body, anchor):
                print(f"  [정상]     {status}  {url}")
            else:
                missing_anchor += 1
                print(f"  [앵커없음] {status}  {url}")

    print(f"\n링크 {checked}개 · 끊김 {broken}개 · 차단 {blocked}개 · 앵커 없음 {missing_anchor}개")
    if missing_anchor:
        print("앵커가 없으면 독자가 문서 맨 위로 떨어진다. 실제 앵커를 찾아 고친다.")
    if broken:
        print("끊긴 링크는 대체 출처를 찾는다. 근거가 사라졌으면 그 문장도 다시 본다.")
    return 1 if (broken or missing_anchor) else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="기술 블로그 운영 CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    composition = f"하루 {POSTS_PER_DAY}편"
    p_pick = sub.add_parser("pick", help=f"오늘 쓸 주제 선정 ({composition})")
    for track in TRACKS:
        p_pick.add_argument(f"--{track}", type=int, help="이 트랙 편수를 직접 지정")
    p_pick.set_defaults(func=cmd_pick)

    p_related = sub.add_parser("related", help="같은 feature로 쓴 글 목록")
    p_related.add_argument("feature", nargs="?", help="생략하면 전체 feature")
    p_related.set_defaults(func=cmd_related)

    p_relink = sub.add_parser("relink", help="같은 feature 글끼리 상호 링크 블록 재생성")
    p_relink.set_defaults(func=cmd_relink)

    p_titles = sub.add_parser("sync-titles", help="고친 글 제목을 백로그·발행 목록·링크에 맞춘다")
    p_titles.add_argument("--base", default="HEAD", help="옛 제목을 읽을 git 시점 (기본 HEAD)")
    p_titles.set_defaults(func=cmd_sync_titles)

    p_recat = sub.add_parser("recategorize", help="글을 다른 하위 분류로 옮기고 링크를 맞춘다")
    p_recat.add_argument("post", nargs="+", help="글 폴더 경로")
    p_recat.add_argument("--to", required=True, help="옮길 subcategory")
    p_recat.set_defaults(func=cmd_recategorize)

    p_new = sub.add_parser("new", help="글 폴더 스캐폴딩")
    p_new.add_argument("topic_id")
    p_new.add_argument("slug", help="영문 소문자 slug")
    p_new.set_defaults(func=cmd_new)

    p_done = sub.add_parser("done", help="발행 완료 처리")
    p_done.add_argument("topic_id")
    p_done.set_defaults(func=cmd_done)

    p_tistory = sub.add_parser("tistory", help="티스토리용 변환 (도식은 저장소 주소로)")
    p_tistory.add_argument("slug")
    p_tistory.add_argument("--images", choices=("cdn", "png"), default="cdn",
                           help="cdn: 저장소 주소를 넣어 업로드 없이 (기본) / png: 구워서 직접 업로드")
    p_tistory.add_argument("--copy", action="store_true", help="변환본을 클립보드에 담는다")
    p_tistory.set_defaults(func=cmd_tistory)

    p_tn = sub.add_parser("tistory-next", help="오늘 티스토리로 옮길 글 (기술사 1 + 다른 분류 1)")
    p_tn.set_defaults(func=cmd_tistory_next)

    p_td = sub.add_parser("tistory-done", help="티스토리에 올린 글을 대장에 적는다")
    p_td.add_argument("slug")
    p_td.add_argument("--url", required=True, help="올라간 글 주소")
    p_td.add_argument("--by", choices=("routine", "hand"), default="routine",
                      help="routine: 새벽 1시 회차 (하루 2편에 센다) / hand: 따로 요청받은 글")
    p_td.set_defaults(func=cmd_tistory_done)

    p_tc = sub.add_parser("tistory-check", help="본문 SQL 을 돌려 '실행 결과' 블록과 대조 (SQLite)")
    p_tc.add_argument("slug")
    p_tc.set_defaults(func=cmd_tistory_check)

    p_naver = sub.add_parser("naver", help="네이버용 변환 (마크다운 에디터가 없어 HTML 로)")
    p_naver.add_argument("slug")
    p_naver.add_argument("--copy", action="store_true", help="서식까지 클립보드에 담는다")
    p_naver.set_defaults(func=cmd_naver)

    p_nq = sub.add_parser("naver-queue", help="네이버에 아직 안 올린 글과 진행률")
    p_nq.add_argument("--limit", type=int, default=10, help="보여줄 편수 (기본 10)")
    p_nq.set_defaults(func=cmd_naver_queue)

    p_nn = sub.add_parser("naver-next", help="다음 글을 변환하고 클립보드에 담는다")
    p_nn.add_argument("--skip", type=int, default=0,
                      help="앞에서 몇 편을 건너뛸지 (안 올릴 글이 있을 때)")
    p_nn.add_argument("--no-copy", action="store_true", help="클립보드를 건드리지 않는다")
    p_nn.set_defaults(func=cmd_naver_next)

    p_nd = sub.add_parser("naver-done", help="네이버에 올린 글을 대장에 적는다")
    p_nd.add_argument("slug")
    p_nd.add_argument("--url", required=True, help="발행된 네이버 글 주소")
    p_nd.add_argument("--force", action="store_true", help="이미 적힌 것을 덮어쓴다")
    p_nd.set_defaults(func=cmd_naver_done)

    p_run = sub.add_parser("run-example", help="글 하나의 예제를 돌려 code/output.txt 에 기록")
    p_run.add_argument("post", help="글 폴더 경로")
    p_run.add_argument("--command", help="README에서 못 읽을 때 직접 지정")
    p_run.set_defaults(func=cmd_run_example)

    p_fill = sub.add_parser("fill-queries", help="있는 기록에 수행한 쿼리를 채운다 (결과는 그대로)")
    p_fill.add_argument("post", nargs="*", help="글 폴더 (생략하면 전부)")
    p_fill.add_argument("--dry-run", action="store_true", help="쓰지 않고 결과만 본다")
    p_fill.add_argument("--jobs", type=int, default=1, help="동시에 돌릴 예제 수 (Oracle 은 1)")
    p_fill.add_argument("--refresh", action="store_true", help="이미 채운 파이썬 기록의 쿼리를 다시 채운다")
    p_fill.set_defaults(func=cmd_fill_queries)

    p_body = sub.add_parser("fill-body", help="본문 결과 블록에 그 결과를 낸 쿼리를 기록에서 옮긴다")
    p_body.add_argument("post", nargs="*", help="글 폴더. 비우면 전부")
    p_body.add_argument("--dry-run", action="store_true", help="쓰지 않고 센다")
    p_body.set_defaults(func=cmd_fill_body)

    p_dbshow = sub.add_parser("sync-dbshow", help="references/dbshow.py 를 글 폴더에 복사·갱신")
    p_dbshow.add_argument("post", nargs="*", help="새로 넣을 글 폴더 (생략하면 기존 사본만 갱신)")
    p_dbshow.set_defaults(func=cmd_sync_dbshow)

    p_reset = sub.add_parser("reset-writing", help="멈춘 회차가 남긴 뼈대와 writing 상태 정리")
    p_reset.add_argument("--dry-run", action="store_true", help="무엇을 치울지 보기만 한다")
    p_reset.add_argument("--to", choices=("blocked", "todo"), default="blocked",
                         help="blocked: 사람이 있을 때만 다시 (기본) / todo: 다음 회차가 바로 집는다")
    p_reset.add_argument("--note", help="왜 보류하는지 한 줄")
    p_reset.set_defaults(func=cmd_reset_writing)

    p_blocked = sub.add_parser("blocked", help="보류된 주제 — 무인 회차가 건너뛰는 것")
    p_blocked.set_defaults(func=cmd_blocked)

    p_unblock = sub.add_parser("unblock", help="보류를 풀어 다시 쓰게 한다")
    p_unblock.add_argument("topic_id", nargs="*", help="풀 주제 id")
    p_unblock.add_argument("--all", action="store_true", help="보류된 것 전부")
    p_unblock.set_defaults(func=cmd_unblock)

    p_runs = sub.add_parser("run-examples", help="executed 글의 예제를 전부 돌린다")
    p_runs.set_defaults(func=cmd_run_examples)

    p_env = sub.add_parser("env", help="실행 환경 판별 (버전·DB 클라이언트·리눅스 도구)")
    p_env.set_defaults(func=cmd_env)

    p_pdf = sub.add_parser("pdf-text", help="PDF 본문을 쪽 단위로 뽑는다 (조사용)")
    p_pdf.add_argument("paths", nargs="+", help="PDF 파일 경로")
    p_pdf.add_argument("--pages", help="쪽 범위. 예: 1-5,12")
    p_pdf.add_argument("--find", help="이 문자열을 담은 쪽만 출력")
    p_pdf.set_defaults(func=cmd_pdf_text)

    p_recent = sub.add_parser("recent", help="최근 수정된 글과 크기")
    p_recent.add_argument("hours", nargs="?", default="6",
                          help="쉼표로 여러 개 (예: 6,24)")
    p_recent.set_defaults(func=cmd_recent)

    p_stalled = sub.add_parser("stalled", help="멈춘 회차가 기다리는 명령을 찾는다")
    p_stalled.add_argument("--hours", type=float, default=6,
                           help="이 시간 안에 움직인 기록만 본다 (기본 6)")
    p_stalled.add_argument("--quiet-minutes", type=float, default=10,
                           help="이만큼 조용해야 멈춘 것으로 본다 (기본 10)")
    p_stalled.set_defaults(func=cmd_stalled)

    p_svg = sub.add_parser("check-svg", help="도식의 기계 검사 (폭·배경·글자·넘침)")
    p_svg.add_argument("target", nargs="*", help="글 폴더나 SVG 파일. 생략하면 전체")
    p_svg.set_defaults(func=cmd_check_svg)

    p_links = sub.add_parser("check-links", help="인용 링크와 앵커가 살아 있는지 확인")
    p_links.add_argument("--post", help="글 폴더 하나만")
    p_links.set_defaults(func=cmd_check_links)

    p_lint = sub.add_parser("lint", help="글 규칙 검사 (길이·도식·출처·링크·검증)")
    p_lint.add_argument("slug", nargs="?", help="생략하면 전체 검사")
    p_lint.set_defaults(func=cmd_lint)

    p_index = sub.add_parser("index", help="글 목록 페이지(POSTS.md) 재생성")
    p_index.set_defaults(func=cmd_index)

    p_add = sub.add_parser("add-topic", help="백로그에 주제 추가 (기출 풀이에서 나온 개념 등)")
    # finance 도 백로그에 주제를 넣을 수 있어야 한다. exam 은 글만 있고
    # 주제는 저장소 밖 문제 데이터에서 오므로 여기서 뺀다.
    p_add.add_argument("--track", required=True,
                       choices=[t for t in POST_TRACKS if t != "exam"])
    p_add.add_argument("--title", required=True)
    p_add.add_argument("--subcategory", required=True)
    p_add.add_argument("--tags", required=True, help="쉼표로 구분")
    p_add.add_argument("--angle", required=True, help="이 주제를 어느 각도로 쓸지")
    p_add.add_argument("--category", help="생략하면 트랙 기본값")
    p_add.add_argument("--difficulty", default="중급", choices=DIFFICULTIES)
    p_add.add_argument("--code", default="none")
    p_add.add_argument("--origin", default="manual", choices=["manual", "exam"],
                       help="exam: 기출 풀이에서 나온 개념. 개념 루틴이 먼저 집는다")
    p_add.set_defaults(func=cmd_add_topic)

    p_concepts = sub.add_parser("pick-concepts", help="개념 글로 쓸 pe 주제 (기출발 우선)")
    p_concepts.add_argument("--count", type=int, default=2)
    p_concepts.set_defaults(func=cmd_pick_concepts)

    p_finance = sub.add_parser("pick-finance", help="금융 회차가 쓸 주식·재무 주제")
    p_finance.add_argument("--count", type=int, default=1)
    p_finance.set_defaults(func=cmd_pick_finance)

    p_exam_pick = sub.add_parser("exam-pick", help="다음에 풀 기출문제 (한 회차에 1문제)")
    p_exam_pick.set_defaults(func=cmd_exam_pick)

    p_exam_done = sub.add_parser("exam-done", help="기출문제 풀이 완료 처리")
    p_exam_done.add_argument("question_ids", nargs="+")
    p_exam_done.set_defaults(func=cmd_exam_done)

    p_exam_skip = sub.add_parser("exam-skip", help="근거 부족으로 건너뛴 기출문제")
    p_exam_skip.add_argument("question_id")
    p_exam_skip.add_argument("--reason", required=True, help="왜 못 썼는지")
    p_exam_skip.set_defaults(func=cmd_exam_skip)

    p_exam_status = sub.add_parser("exam-status", help="기출 풀이 진행 현황")
    p_exam_status.set_defaults(func=cmd_exam_status)

    p_tasks = sub.add_parser("tasks-diff", help="스케줄 작업 사본과 실제 작업 대조")
    p_tasks.set_defaults(func=cmd_tasks_diff)

    p_status = sub.add_parser("status", help="백로그/발행 현황")
    p_status.set_defaults(func=cmd_status)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
