"""실행 기록의 결과 앞에 그 결과를 낸 SQL 을 끼워 넣는다.

결과와 측정값은 추적하지 않은 실행의 것을 그대로 쓴다. 추적하면 문장마다 콜백이
불려 시간이 늘어나고, 다시 잰 시간으로 덮으면 이미 발행한 본문의 숫자와 어긋난다.
그래서 추적한 실행에서는 **쿼리와 그 위치만** 가져온다.
"""

from __future__ import annotations

import os
import re
import sqlite3
import subprocess
import textwrap
from contextlib import closing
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


def strip_queries(header: str, plain: str) -> tuple[str, str]:
    """채워 둔 쿼리를 걷어 낸 머리말과 출력. 결과 줄은 하나도 건드리지 않는다."""
    header = "\n".join(l for l in header.split("\n") if not l.startswith("# 수행 쿼리"))
    tail = "\n\n" + "=" * 64 + "\n수행한 쿼리 — 돌린 순서대로\n" + "=" * 64 + "\n"
    plain = plain.split(tail)[0]
    return header, "\n".join(l for l in plain.split("\n") if not l.startswith(MARK.rstrip()))


# ── 본문의 결과 블록에 쿼리 채우기 ────────────────────────────────────

BODY_BLOCK = re.compile(r"^```(\w*)\n(.*?)^```[ \t]*$", re.MULTILINE | re.DOTALL)
SQL_HEAD = re.compile(r"(SELECT|INSERT|CREATE|WITH|UPDATE|DELETE|MERGE|EXPLAIN|PRAGMA|ALTER|DROP)\b",
                      re.IGNORECASE)
# `[A] UPDATE account SET …  → 성공` 처럼 누가 돌렸는지 뒤에 문장을 그대로 적은 줄
LABELLED = re.compile(r"\s*\[[^\]]*\]\s*(SELECT\s.*\sFROM\s|INSERT\s+(OR\s+\w+\s+)?INTO\s+\w|UPDATE\s+\w+\s+SET\s|"
                      r"DELETE\s+FROM\s+\w|(ALTER|CREATE|DROP)\s+TABLE\s+\w)", re.IGNORECASE | re.ASCII)
ECHO_HEAD = re.compile(r"(sql> *|> )?" + SQL_HEAD.pattern, re.IGNORECASE)
SECTION = re.compile(r"^(={2,}|-{3,}$|\[(?!\()|■|#|\d+[.)] |--? )")
BLOCK_LIMIT = 40


# 표를 만들고 자료를 넣는 준비 문장. 본문에는 싣지 않는다 — 기록에 다 있다
SETUP = re.compile(r"(CREATE\s+(TEMP\w*\s+|VIRTUAL\s+)?TABLE|DROP|BEGIN|COMMIT|ROLLBACK$|ANALYZE|"
                   r"VACUUM|ATTACH|DETACH|PRAGMA\s+(\w+\.)?(page_count|page_size|freelist_count|"
                   r"journal_mode|synchronous|compile_options|wal_checkpoint|table_\w+|index_\w+))",
                   re.IGNORECASE)


def _key(sql: str, values: bool = True) -> str:
    """띄어쓰기가 달라도 같은 문장인지 보려고 줄인 모양. values=False 면 값도 무시한다."""
    sql = re.sub(r"--[^\n]*", "", sql)
    if not values:
        sql = re.sub(r"'(?:[^']|'')*'|\b\d+(?:\.\d+)?\b|:\w+|\?|\{[^}]*\}", "?", sql)
    return re.sub(r"[\s;]+", "", sql).lower()


def _relevant(group: list[str]) -> list[list[str]]:
    """묶음에서 결과를 낸 문장만 고른다. 준비 문장뿐이면 빈 목록이다."""
    keep = []
    for statement in _statements(group):
        first = statement[0][3:].strip()
        if first.startswith("--") or SETUP.match(first):
            continue
        if re.match(r"(INSERT|REPLACE)\b", first, re.IGNORECASE) \
                and any("값만 바꿔" in line for line in statement):
            continue
        keep.append(statement)
    return keep


def _statements(group: list[str]) -> list[list[str]]:
    """'>> ' 줄 묶음을 문장 단위로 나눈다. 횟수 표시는 앞 문장에 붙여 둔다."""
    out: list[list[str]] = []
    for line in group:
        text = line[3:]
        starts = SQL_HEAD.match(text) or re.match(r"(BEGIN|COMMIT|ROLLBACK|SAVEPOINT|RELEASE|"
                                                  r"ATTACH|DETACH|ANALYZE|VACUUM|REINDEX|SET)\b", text, re.I)
        # 앞 문장이 괄호를 닫지 않았으면 그 문장의 일부다 (WITH 안의 SELECT 등)
        closed = not out or _complete("\n".join(l[3:] for l in out[-1]))
        if not out or (starts and closed and not _continues(out[-1], text)):
            out.append([line])
        else:
            out[-1].append(line)
    return out


def _complete(sql: str) -> bool:
    bare = re.sub(r"--[^\n]*|'(?:[^']|'')*'", "", sql)
    return bare.count("(") <= bare.count(")")


def _continues(previous: list[str], text: str) -> bool:
    """WITH … 뒤의 SELECT, UNION 뒤의 SELECT, INSERT … 뒤의 SELECT 는 새 문장이 아니다."""
    bare = [re.sub(r"--.*", "", l[3:]).strip() for l in previous]
    bare = [b for b in bare if b]
    if not bare or bare[-1].endswith(";"):
        return False
    first, last = bare[0].upper(), bare[-1].upper()
    if last.endswith(("UNION", "UNION ALL", "EXCEPT", "INTERSECT", ",", " AS", "BEGIN", "EXPLAIN QUERY PLAN")):
        return True
    body = " ".join(bare).upper()
    if first.startswith("WITH") and not re.search(r"\)\s*(SELECT|INSERT|UPDATE|DELETE)\b(?!.*\)\s*,)",
                                                  body[body.rfind(")") - 1:]):
        return True
    if re.match(r"(INSERT|REPLACE)\b", first) and "VALUES" not in body and "SELECT" not in body:
        return True
    if re.match(r"CREATE\s+(TEMP\w*\s+)?(TRIGGER)", first):
        return not last.startswith("END")
    if re.match(r"CREATE\s+(TEMP\w*\s+)?(VIEW|TABLE)", first) and "SELECT" not in body:
        return last.endswith("AS")
    return False


def fill_body(text: str, record: str) -> tuple[str, dict]:
    """본문 결과 블록마다, 기록에서 그 결과 바로 앞에 있는 쿼리를 끼운다.

    결과 줄은 건드리지 않는다. 기록과 맞춰지지 않는 블록은 그대로 두고 알려 준다.
    """
    lines, source, before, group = [], [], [], []
    for line in record.replace("\r", "").split("\n"):
        if line.startswith(">>"):
            group.append(line)
        else:
            source.append(line.rstrip())
            lines.append(line.strip())
            before.append(group)
            group = []
    where: dict[str, list[int]] = {}
    for i, line in enumerate(lines):
        if line:
            where.setdefault(line, []).append(i)

    stats: dict[str, list] = {"filled": [], "shown": [], "none": [], "mismatch": [], "has": [], "tied": []}
    out, last = [], 0
    blocks = list(BODY_BLOCK.finditer(text))
    for n, match in enumerate(blocks):
        if match[1] != "text":
            continue
        rows = match[2].rstrip("\n").split("\n")
        real = [r for r in rows if r.strip()]
        partial = any(SQL_HEAD.match(re.sub(r"(?i)^\s*sql> *|^\W+", "", r)) for r in real)
        # 쿼리가 한 구간에만 있는 블록도 있다. 예제가 스스로 찍은 쿼리로 나머지 구간을 채운다
        if not real or any(r.startswith(MARK) or LABELLED.match(r) for r in real) \
                or partial and not any(_is_title(r) for r in real):
            stats["has"].append(match[2])
            continue
        spot, tied = _align(rows, where)
        if sum(s is not None for s in spot) < len(real) * 0.8:
            stats["mismatch"].append(match[2])
            continue
        if tied:
            stats["tied"].append(match[2])
            continue

        # 앞 결과 블록과 이 블록 사이의 코드에 이미 보인 문장은 다시 적지 않는다
        start = next((b.end() for b in reversed(blocks[:n]) if b[1] == "text"), 0)
        nearby = "\n".join(b[2] for b in blocks[:n] if b.start() >= start and b[1] != "text")
        if partial:
            nearby += "\n" + match[2]
        shown, shape = _key(nearby), _key(nearby, values=False)
        binds = bool(re.search(r"[=(,<>]\s*(\?|:\w+)|\{\w+\}", nearby))
        new, added, skipped, prev, seen = [], 0, 0, -1, set()
        puts: list[list[str]] = []
        for row, at in zip(rows, spot):
            put = []
            if at is not None:
                # 제목 바로 앞에 찍힌 쿼리는 앞 실습의 것이다
                own = not _is_title(row) or re.search(r"→|->", row)
                if partial:
                    # 제목 바로 아래가 결과인 구간만 비어 있다. 나머지는 본문이 이미 적었다
                    above = next((r for r in reversed(rows[:len(puts)]) if r.strip()), "")
                    own = own and _is_title(above) and not SQL_HEAD.match(row.strip())
                echoed = _echoed(at, prev, lines, source) if own else []
                if echoed:
                    bare = [l for l in echoed if l.strip() != "QUERY PLAN"]
                    if bare[0].startswith("SQL> "):
                        bare = [bare[0][5:]] + [re.sub(r"^\s*\d{1,3}\s", "", l) for l in bare[1:]]
                    key, plain = _key("\n".join(echoed)), _key("\n".join(bare))
                    if plain in shown or (binds and _key("\n".join(bare), values=False) in shape):
                        skipped += 1
                    elif key not in seen:
                        seen.add(key)
                        put += echoed
                        added += 1
                for statement in [] if echoed or partial else _relevant(_query_for(at, prev, lines, before)):
                    sql = "\n".join(l[3:] for l in statement)
                    key = _key(sql)
                    if key in seen:
                        continue
                    seen.add(key)
                    if key in shown or (binds and _key(sql, values=False) in shape):
                        skipped += 1
                        continue
                    put += statement
                    added += 1
                prev = at
            puts.append(put)
        pending: list[str] = []
        for i, row in enumerate(rows):
            pending += puts[i]
            # 예제가 제목을 질의 뒤에 찍으면 쿼리가 제목 앞에 온다. 제목 아래로 내린다
            if pending and row.strip() and (not _is_title(row) or _is_result(i, rows, puts)):
                new += pending
                pending = []
            new.append(row)
        new += pending
        if not added:
            stats["shown" if skipped else "none"].append(match[2])
            continue
        stats["filled"].append("\n".join(new))
        out.append(text[last:match.start()])
        out.append("\n\n".join(f"```text\n{part}\n```" for part in _split_block(new)))
        last = match.end()
    out.append(text[last:])
    return "".join(out), stats


def _is_title(row: str) -> bool:
    row = row.strip()
    return bool(SECTION.match(row)) and not row.startswith("---") or row.startswith("-- ")


def _is_result(i: int, rows: list[str], puts: list[list[str]]) -> bool:
    """제목처럼 생겼지만 결과까지 한 줄에 찍은 줄인가 (`[OR IGNORE 로 투입]  남은 행 → [(1, 10)]`).

    아래에 딸린 결과가 있으면 진짜 제목으로 본다.
    """
    after = next((k for k in range(i + 1, len(rows)) if rows[k].strip()), None)
    if after is None:
        return True
    if not re.search(r"→|->|=[^=]", re.sub(r"^\s*\[[^\]]*\]", "", rows[i])):
        # `[통과]   50` 아래에 자기 쿼리를 가진 `[거부]   'abc'` 가 이어지는 모양
        return bool(puts[after]) and _is_title(rows[after])
    for k in range(i + 1, len(rows)):
        if puts[k]:
            return True
        if rows[k].strip() and not _is_title(rows[k]):
            return False
    return True


def _align(rows: list[str], where: dict[str, list[int]]) -> tuple[list[int | None], bool]:
    """본문 줄들을 기록의 줄 번호에 맞춘다. 가장 많이, 가장 촘촘하게 맞는 자리를 고른다.

    똑같이 맞는 자리가 여럿이면 어느 쿼리의 결과인지 알 수 없다. 둘째 값으로 알려
    사람이 정하게 한다.
    """
    anchor = next((r.strip() for r in rows if r.strip() in where), None)
    if anchor is None:
        return [None] * len(rows), False
    found = []
    for begin in where[anchor]:
        at, spot = begin - 1, []
        for row in rows:
            nxt = next((i for i in where.get(row.strip(), ()) if i > at), None)
            spot.append(nxt)
            at = nxt if nxt is not None else at
        found.append((sum(s is not None for s in spot), begin - at, begin, spot))
    top = max(f[:2] for f in found)
    best = [f for f in found if f[:2] == top]
    return best[0][3], len(best) > 1


def _query_for(at: int, prev: int, lines: list[str], before: list[list[str]]) -> list[str]:
    """기록의 at 줄을 낸 쿼리. 바로 앞에 없으면 표 머리처럼 본문이 뺀 줄을 거슬러 찾는다."""
    i, blanks = at, 0
    while i > prev:
        if before[i]:
            return before[i]
        blanks += not lines[i]
        if SECTION.match(lines[i]) and not re.match(r"^[-+| ]+$", lines[i]):
            # 질의를 다 돌린 뒤 빈 줄과 제목을 찍는 예제가 있다
            return before[i - 1] if i - 1 > prev and not lines[i - 1] else []
        if blanks > 1:
            return []
        i -= 1
    return []


def _echoed(at: int, prev: int, lines: list[str], source: list[str]) -> list[str]:
    """예제가 스스로 찍어 둔 쿼리. 본문이 결과만 옮기며 뺀 줄을 기록에서 그대로 가져온다."""
    top = at
    if top - 1 > prev and (not lines[top - 1] or re.match(r"^-{3,}$", lines[top - 1])):
        top -= 1
    floor = top
    while floor - 1 > prev and lines[floor - 1] and not SECTION.match(lines[floor - 1]):
        floor -= 1
    prompts = [i for i in range(floor, top) if lines[i].startswith("SQL> ")]
    if prompts:  # SQL*Plus·tbsql 은 이어지는 줄에 번호를 붙인다. SQLite 문법으로 읽어 볼 것 없다
        end = prompts[-1] + 1
        while end < top and not lines[end - 1].endswith(";") and re.match(r"\d{1,3}\s", lines[end]):
            end += 1
        return source[prompts[-1]:end] if ECHO_HEAD.match(lines[prompts[-1]]) else []
    heads = [i for i in range(floor, top) if ECHO_HEAD.match(lines[i])]
    # 빈 줄 없이 앞 실습의 쿼리와 결과가 이어질 수 있다. 문장 하나로 읽히는 구간만 쓰고,
    # 결과에 가장 가까운 것, 그중 가장 길게 읽히는 것을 고른다
    for end in range(top, floor, -1):
        for head in (h for h in heads if h < end):
            if _is_statement(lines[head:end]):
                plan = [l for l in source[end:at] if l.strip() == "QUERY PLAN"]
                return [l for l in source[head:end] if l.strip()] + plan
    # 뒤를 줄여 찍은 `sql> SELECT … ...` 한 줄은 문장으로 읽히지 않는다
    if heads and (heads[-1] == top - 1 or lines[heads[-1]].endswith("...")):
        return [source[heads[-1]]]
    return []


def _is_statement(rows: list[str]) -> bool:
    """SQLite 가 문장 하나로 읽는가. 표가 없다는 오류는 문장을 다 읽은 뒤에 난다."""
    # `ORDER BY id` 뒤에 결과 행 `(1, 300)` 이 오면 id(1, 300) 이라는 함수로 읽힌다
    if len(rows) > 1 and re.match(r"\((\d|'|None)", rows[-1]) \
            and not re.search(r"(,|\(|\bVALUES|\bIN)$", rows[-2], re.IGNORECASE):
        return False
    sql = re.sub(r"^(sql> *|> )", "", "\n".join(rows), flags=re.IGNORECASE)
    # 뒤 문장이 붙어 있어도 앞 문장의 오류가 먼저 나와 하나로 보인다
    if re.search(r";\s*\n", sql) and not re.search(r"\bBEGIN\b", sql, re.IGNORECASE):
        return False
    try:
        with closing(sqlite3.connect(":memory:")) as conn:
            conn.execute(sql if re.match(r"EXPLAIN\b", sql, re.IGNORECASE) else "EXPLAIN " + sql)
    except (sqlite3.Error, sqlite3.Warning) as error:
        return not re.search(r"syntax error|incomplete input|unrecognized token|one statement", str(error))
    return True


def _split_block(rows: list[str]) -> list[str]:
    """40줄을 넘으면 결과가 끝난 자리(빈 줄, 다음 제목, 다음 쿼리 앞)에서 나눈다."""
    parts, now = [], []
    units: list[list[str]] = [[]]
    for i, row in enumerate(rows):
        fresh = row.startswith(">>") and units[-1] and not units[-1][-1].startswith(">>") \
            and not SECTION.match(units[-1][-1].strip())
        title = SECTION.match(row.strip()) and not row.startswith(">>") and units[-1] \
            and not SECTION.match(units[-1][-1].strip()) and not re.match(r"^[-+| ]+$", row)
        if fresh or title:
            units.append([])
        units[-1].append(row)
    for unit in units:
        if now and len(now) + len(unit) > BLOCK_LIMIT:
            parts.append(now)
            now = []
        now = now + unit
    parts.append(now)
    return ["\n".join(p).strip("\n") for p in parts if any(r.strip() for r in p)]
