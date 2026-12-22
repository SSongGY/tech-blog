"""실행 기록의 결과 앞에 그 결과를 낸 SQL 을 끼워 넣는다.

결과와 측정값은 추적하지 않은 실행의 것을 그대로 쓴다. 추적하면 문장마다 콜백이
불려 시간이 늘어나고, 다시 잰 시간으로 덮으면 이미 발행한 본문의 숫자와 어긋난다.
그래서 추적한 실행에서는 **쿼리와 그 위치만** 가져온다.
"""

from __future__ import annotations

import os
import re
import subprocess
import textwrap
from dataclasses import dataclass
from pathlib import Path

TRACE_DIR = Path(__file__).resolve().parent / "sqltrace"
MARK = ">> "
NOTE = ("# 수행 쿼리 : '>> ' 로 시작하는 줄. 같은 예제를 한 번 더 돌려 얻었고, "
        "결과와 측정값은 위 수행 시각의 것이다")
TOKEN = re.compile("\x1e(.*?)\x1f|(\x1d+)", re.DOTALL)
NUMBER = re.compile(r"\s*[-+]?\d[\d,.]*")
# SQL*Plus 의 echo: 첫 줄은 "SQL> ", 이어지는 줄은 "  2  " 처럼 줄 번호가 붙는다
ECHO_FIRST = re.compile(r"^SQL> ?(.*)$")
ECHO_NEXT = re.compile(r"^\s{0,2}\d{1,3}  ?(.*)$")
SQLPLUS_ONLY = re.compile(
    r"^(prompt|set|col|column|rem|remark|whenever|exit|quit|spool|define|undefine|"
    r"variable|break|clear|ttitle|@)\b|^(--|@|/\s*$)", re.IGNORECASE)


@dataclass
class Merged:
    body: str
    how: str        # same: 결과가 똑같다 / numbers: 숫자만 다르다 / appended: 끝에 모았다 / none
    differs: list   # 숫자가 달랐던 줄 (기록, 추적한 실행)


def uses_sqlite(code_dir: Path) -> bool:
    return any("sqlite3" in p.read_text(encoding="utf-8", errors="replace")
               for p in code_dir.glob("*.py")
               if p.name != "dbshow.py" and not p.name.startswith("probe"))


def run_traced(command: str, code_dir: Path, timeout: int) -> str:
    path = os.pathsep.join(filter(None, [str(TRACE_DIR), os.environ.get("PYTHONPATH")]))
    done = subprocess.run(
        command, cwd=code_dir, shell=True, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
        env={**os.environ, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8",
             "PYTHONPATH": path, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    return done.stdout + (f"\n--- stderr ---\n{done.stderr}" if done.stderr.strip() else "")


def _squash(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().rstrip(";").strip()


def _render(sql: str) -> list[str]:
    # ATTACH 처럼 경로가 들어간 문장에 PC 계정 이름이 찍히지 않게 한다. 공개 저장소다
    home = str(Path.home())
    for form in (home, home.replace("\\", "/"), home.replace("\\", "\\\\")):
        sql = sql.replace(form, "~")
    lines = sql.strip("\n").splitlines()
    # 첫 줄이 따옴표 바로 뒤에서 시작하면 나머지 줄만 들여쓰기를 벗긴다
    if len(lines) > 1 and lines[0][:1].strip():
        lines = [lines[0]] + textwrap.dedent("\n".join(lines[1:])).splitlines()
    else:
        lines = textwrap.dedent("\n".join(lines)).splitlines()
    return [(MARK + line).rstrip() for line in lines if line.strip()]


def split_trace(traced: str, already: str) -> tuple[list[str], dict[int, list[str]]]:
    """추적한 출력을 (쿼리를 뺀 줄들, 줄 번호별 앞에 놓을 쿼리)로 나눈다.

    예제가 스스로 찍은 문장은 다시 넣지 않는다. 같은 문장이 두 번 보이기 때문이다.
    """
    shown = _squash(already)
    clean: list[str] = []
    queries: dict[int, list[str]] = {}
    pos = line = 0
    last, times = None, 0

    def close_run() -> None:
        # 시간을 재려고 같은 문장을 잇달아 돌린 것은 한 번만 적고 횟수를 붙인다
        if times > 1 and queries.get(last[0]):
            queries[last[0]].append(f"{MARK}-- 위 문장을 {times}번 수행")

    for found in TOKEN.finditer(traced):
        clean.append(traced[pos:found.start()])
        line += clean[-1].count("\n")
        pos = found.end()
        if found.group(1) and (line, found.group(1)) == last:
            times += 1
            continue
        close_run()
        last, times = (line, found.group(1)), 1
        slot = queries.setdefault(line, [])
        if found.group(2):
            slot.append(f"{MARK}-- 위와 같은 문장을 값만 바꿔 {len(found.group(2)):,}번 더")
            continue
        sql = _squash(found.group(1))
        # COMMIT 처럼 짧은 문장은 설명 글에도 나오므로 '이미 찍었다'로 보지 않는다
        if len(sql) < 20 or sql not in shown:
            slot.extend(_render(found.group(1)))
        else:
            last, times = None, 0
    close_run()
    clean.append(traced[pos:])
    return "".join(clean).split("\n"), {k: v for k, v in queries.items() if v}


def split_echo(output: str) -> tuple[list[str], dict[int, list[str]]]:
    """SQL*Plus 가 SET ECHO ON 으로 찍은 화면을 같은 모양으로 나눈다."""
    clean: list[str] = []
    queries: dict[int, list[str]] = {}
    inside = keep = False
    for line in output.split("\n"):
        first = ECHO_FIRST.match(line)
        if first:
            text = first.group(1)
            inside = bool(text.strip())
            if text.startswith("Connected"):  # CONNECT 의 응답이지 문장이 아니다
                clean.append(line)
                inside = False
                continue
            keep = inside and not SQLPLUS_ONLY.match(text.strip())
            if keep:
                queries.setdefault(len(clean), []).append((MARK + text).rstrip())
            continue
        more = ECHO_NEXT.match(line) if inside else None
        if more:
            if keep and more.group(1).strip():
                queries.setdefault(len(clean), []).append((MARK + more.group(1)).rstrip())
            continue
        inside = False
        clean.append(line)
    return clean, queries


def weave(lines: list[str], queries: dict[int, list[str]]) -> str:
    out: list[str] = []
    for index, line in enumerate(lines):
        out += queries.get(index, [])
        out.append(line)
    for index in sorted(k for k in queries if k >= len(lines)):
        out += queries[index]
    return "\n".join(out)


def merge(plain: str, clean: list[str], queries: dict[int, list[str]]) -> Merged:
    if not queries:
        return Merged(plain, "none", [])
    lines = plain.rstrip("\n").split("\n")
    while clean and not clean[-1].strip():
        clean.pop()
    # 기록 앞뒤의 빈 줄 수는 만든 때마다 달라 위치를 맞춘 뒤 비교한다
    lead = next((i for i, l in enumerate(lines)
                 if l.strip() and not l.startswith("$ ")), 0)
    clean_lead = next((i for i, l in enumerate(clean) if l.strip()), 0)
    head, rest = lines[:lead], lines[lead:]
    moved: dict[int, list[str]] = {}
    for index, sqls in sorted(queries.items()):
        moved.setdefault(max(0, index - clean_lead), []).extend(sqls)
    other = clean[clean_lead:]

    def shape(text: str) -> str:
        return re.sub(r"\s+", " ", NUMBER.sub(" #", text)).strip()

    def put(how: str, differs: list) -> Merged:
        body = "\n".join(head + [weave(rest, moved)]) if head else weave(rest, moved)
        return Merged(body + "\n", how, differs)

    if [l.rstrip() for l in rest] == [l.rstrip() for l in other]:
        return put("same", [])
    # 줄 수가 같고 글자가 거의 다 맞으면 같은 자리다. 남는 차이는 난수로 뽑은 행이나
    # 임시 폴더 이름처럼 돌릴 때마다 바뀌는 값이다
    if len(rest) == len(other):
        matched = sum(shape(a) == shape(b) for a, b in zip(rest, other))
        if matched >= len(rest) * 0.8:
            return put("numbers", [(a, b) for a, b in zip(rest, other)
                                   if a.rstrip() != b.rstrip()])
    tail = [line for _, sqls in sorted(queries.items()) for line in sqls]
    body = (plain.rstrip("\n") + "\n\n" + "=" * 64 + "\n수행한 쿼리 — 돌린 순서대로\n"
            + "=" * 64 + "\n" + "\n".join(tail) + "\n")
    return Merged(body, "appended", [(a, b) for a, b in zip(rest, other)
                                     if shape(a) != shape(b)][:3])


def split_record(text: str) -> tuple[str, str]:
    """output.txt 를 머리말과 출력으로 나눈다."""
    lines = text.split("\n")
    end = 0
    while end < len(lines) and lines[end].startswith("#"):
        end += 1
    return "\n".join(lines[:end]), "\n".join(lines[end:])
