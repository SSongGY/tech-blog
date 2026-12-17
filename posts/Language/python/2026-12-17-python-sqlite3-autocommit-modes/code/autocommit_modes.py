"""sqlite3 모듈의 autocommit 설정에 따라 COMMIT 시점과 다른 연결에서 보이는 시점이 갈리는지 본다."""

import os
import sqlite3
import sys
import tempfile


def open_pair(path, **kwargs):
    writer = sqlite3.connect(path, **kwargs)
    reader = sqlite3.connect(path)
    return writer, reader


def visible_rows(reader):
    return reader.execute("SELECT COUNT(*) FROM log").fetchone()[0]


def prepare(path):
    seed = sqlite3.connect(path)
    seed.execute("CREATE TABLE log (id INTEGER PRIMARY KEY, msg TEXT)")
    seed.commit()
    seed.close()


def run_case(label, **kwargs):
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "case.db")
        prepare(path)
        writer, reader = open_pair(path, **kwargs)
        print(f"\n[{label}]  연결 인자: {kwargs}")
        print("  연결 직후 in_transaction        :", writer.in_transaction)
        writer.execute("INSERT INTO log (msg) VALUES ('a')")
        print("  INSERT 뒤 in_transaction        :", writer.in_transaction)
        print("  INSERT 뒤 다른 연결에서 보이는 행:", visible_rows(reader))
        if kwargs.get("autocommit") is not True:
            writer.commit()
            print("  commit() 뒤 다른 연결에서 보이는 행:", visible_rows(reader))
        writer.close()
        reader.close()


def main():
    print("Python", sys.version.split()[0], "/ SQLite", sqlite3.sqlite_version)
    run_case("기본값 (legacy, isolation_level='')")
    run_case("isolation_level=None", isolation_level=None)
    run_case("autocommit=False", autocommit=False)
    run_case("autocommit=True", autocommit=True)


if __name__ == "__main__":
    main()
