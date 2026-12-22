"""예제가 돌린 SQL 을 표준 출력에 표시 문자와 함께 끼워 넣는다.

`query_trace.py` 가 이 폴더를 PYTHONPATH 에 얹어 예제를 돌릴 때만 읽힌다.
파이썬은 시작할 때 `sitecustomize` 를 스스로 import 하므로 예제 코드를 고치지 않아도 된다.

    \\x1e ... \\x1f   수행한 문장 하나
    \\x1d            앞에서 이미 보인 문장을 값만 바꿔 다시 돌렸다
"""

import re
import sqlite3
import sys

START, END, REPEAT = "\x1e", "\x1f", "\x1d"
MAX_WRITES = 3       # 같은 자리의 INSERT 가 수만 번 돌면 기록을 읽을 수 없다
MAX_OTHERS = 20      # 조회는 값만 바꿔 비교하는 예제가 많아 넉넉히 보인다
MAX_CHARS = 2000

LITERAL = re.compile(r"'(?:[^']|'')*'|-?\b\d+(?:\.\d+)?(?:e[+-]?\d+)?\b|\bNULL\b")
WRITE = re.compile(r"\s*(insert|update|delete|replace)\b", re.IGNORECASE)
EXPLAIN = re.compile(r"\s*explain\b", re.IGNORECASE)
_seen: dict = {}
_emitted = 0
_real_connect = sqlite3.connect


def _caller():
    frame = sys._getframe(1)
    while frame is not None and frame.f_code.co_filename == __file__:
        frame = frame.f_back
    return frame


def _emit(sql) -> None:
    global _emitted
    _emitted += 1
    text = str(sql)
    lines = [line for line in text.splitlines() if line.strip()]
    # 트리거와 가상 테이블이 안에서 돌린 문장은 SQLite 가 줄마다 -- 를 붙여 넘긴다
    if not lines or all(line.lstrip().startswith("--") for line in lines):
        return
    frame = _caller()
    if frame is None or frame.f_code.co_filename.endswith("dbshow.py"):
        return  # 표 정의와 데이터를 보여주려고 도우미가 돌린 조회
    key = (frame.f_code.co_filename, frame.f_lineno, LITERAL.sub("?", text))
    _seen[key] = _seen.get(key, 0) + 1
    out = sys.__stdout__
    if _seen[key] > (MAX_WRITES if WRITE.match(text) else MAX_OTHERS):
        out.write(REPEAT)
        return
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + f"\n… (전체 {len(text)}자 중 앞부분)"
    out.write(START + text + END)


class _Cursor(sqlite3.Cursor):
    """추적 콜백이 불리지 않는 두 가지를 여기서 남긴다.

    준비 단계에서 실패한 문장과, 가상 머신을 실제로 돌리지 않는 EXPLAIN 이다.
    """

    def execute(self, sql, *args):
        before = _emitted
        done = False
        try:
            result = super().execute(sql, *args)
            done = True
            return result
        finally:
            if _emitted == before and (not done or EXPLAIN.match(str(sql))):
                bound = f"\n-- 바인딩: {args[0]!r}" if args and args[0] else ""
                _emit(str(sql).rstrip() + bound)


class _Connection(sqlite3.Connection):
    def cursor(self, factory=_Cursor):
        return super().cursor(factory)

    def execute(self, sql, *args):
        # 연결의 execute 는 C 안에서 커서를 바로 만들어 위의 _Cursor 를 거치지 않는다
        return self.cursor().execute(sql, *args)


def _connect(*args, **kwargs):
    if len(args) < 6:
        kwargs.setdefault("factory", _Connection)
    conn = _real_connect(*args, **kwargs)
    conn.set_trace_callback(_emit)
    return conn


sqlite3.connect = _connect
sqlite3.dbapi2.connect = _connect
