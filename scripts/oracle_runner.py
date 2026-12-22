#!/usr/bin/env python3
"""원격 Oracle 인스턴스에서 제품 글의 예제를 돌린다.

이 PC 에는 `sqlplus` 가 없다. 그래서 Oracle 제품 글은 전부 `manual-only` 로
남을 수밖에 없었는데, 매뉴얼 근거만으로 쓴 글에는 출력도 측정값도 실을 수 없다
(CLAUDE.md §6). 원격 인스턴스가 하나 있으므로 거기까지 명령을 보내 실제로 돌리고
그 출력을 `code/output.txt` 에 남긴다.

**접속 지점은 저장소에 두지 않는다.** 호스트명·IP·컨테이너 이름은 이 PC 에 묶인
정보이고 저장소는 공개다. `.local/oracle.json` 에서 읽으며, 이 경로는 gitignore 된다.

**비밀번호는 어디에도 두지 않는다.** 설정 파일에도 없다. 돌릴 때마다 OS 인증으로
붙어 난수를 정하고, 끝나면 계정을 잠가 그 값을 무효로 만든다. 그래서 디스크에
남는 비밀번호가 없고, 무인 회차가 사람에게 물을 일도 없다.
"""

from __future__ import annotations

import json
import re
import secrets
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / ".local" / "oracle.json"

# 컨테이너 안에서 예제를 두는 자리. 고정 이름이라 돌릴 때마다 덮어쓰며,
# 그래서 지우지 않아도 파일이 쌓이지 않는다.
REMOTE_STAGE = "/tmp/blogpy_oracle"
SSH_OPTS = ["-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=accept-new"]

# sqlplus 호출에서 돌릴 스크립트 이름을 뽑는다: `sqlplus user/pw@svc @index_probe.sql`
SCRIPT_IN_COMMAND = re.compile(r"@(\S+\.sql)\s*$")

# SSH 가 접속할 때마다 찍는 안내. 출력에 섞이면 기록이 지저분해지고,
# 글에 실을 때 사람이 손으로 지우게 된다.
SSH_NOISE = (
    "** WARNING:",
    "** This session may be vulnerable",
    "** The server may need to be upgraded",
    "Warning: Permanently added",
)


class OracleRunError(RuntimeError):
    """원격 실행이 끝까지 가지 못했다. 메시지에 어느 단계인지 적는다."""


@dataclass(frozen=True)
class OracleTarget:
    ssh: str            # 예: user@host — 설정 파일에만 있고 출력에는 넣지 않는다
    container: str
    pdb: str
    service: str
    schema: str
    nls_lang: str = "AMERICAN_AMERICA.AL32UTF8"
    startup_wait: int = 180

    @property
    def schema_upper(self) -> str:
        return self.schema.upper()


def load_target() -> OracleTarget | None:
    """설정이 없으면 None. 부르는 쪽이 '이 환경에서는 못 돌린다'로 처리한다."""
    if not CONFIG_PATH.exists():
        return None
    raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    missing = [k for k in ("ssh", "container", "pdb", "service", "schema") if not raw.get(k)]
    if missing:
        raise OracleRunError(f"{CONFIG_PATH} 에 빠진 항목이 있다: {', '.join(missing)}")
    return OracleTarget(
        ssh=raw["ssh"], container=raw["container"], pdb=raw["pdb"],
        service=raw["service"], schema=raw["schema"],
        nls_lang=raw.get("nls_lang", "AMERICAN_AMERICA.AL32UTF8"),
        startup_wait=int(raw.get("startup_wait", 180)),
    )


def script_name(command: str) -> str | None:
    found = SCRIPT_IN_COMMAND.search(command.strip())
    return Path(found.group(1)).name if found else None


def _ssh(target: OracleTarget, remote_command: str, *,
         stdin: str | None = None, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["ssh", *SSH_OPTS, target.ssh, remote_command],
        input=stdin, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )


def _sqlplus(target: OracleTarget, script: str, *, as_sysdba: bool,
             silent: bool, timeout: int) -> subprocess.CompletedProcess:
    """SQL 을 stdin 으로 흘린다.

    파일로 올리지 않는 이유가 있다. CONNECT 문에는 비밀번호가 들어가는데,
    파일로 올리면 그 값이 서버와 컨테이너의 디스크에 남는다. stdin 으로 보내면
    디스크에 닿지 않는다.
    """
    conn = "-S / as sysdba" if as_sysdba else ("-S /nolog" if silent else "/nolog")
    inner = (
        f"podman exec -i -e NLS_LANG={target.nls_lang} "
        f"{target.container} sqlplus {conn}"
    )
    return _ssh(target, inner, stdin=script, timeout=timeout)


def _container_running(target: OracleTarget) -> bool:
    done = _ssh(
        target,
        f"podman inspect -f '{{{{.State.Running}}}}' {target.container}",
        timeout=60,
    )
    return done.stdout.strip() == "true"


def _pdb_is_open(target: OracleTarget) -> bool:
    script = (
        "SET HEADING OFF FEEDBACK OFF PAGESIZE 0\n"
        f"SELECT open_mode FROM v$pdbs WHERE name = '{target.pdb}';\n"
        "EXIT\n"
    )
    done = _sqlplus(target, script, as_sysdba=True, silent=True, timeout=90)
    return "READ WRITE" in done.stdout


def _wait_until_open(target: OracleTarget) -> None:
    deadline = time.monotonic() + target.startup_wait
    while time.monotonic() < deadline:
        if _pdb_is_open(target):
            return
        time.sleep(10)
    raise OracleRunError(
        f"{target.startup_wait}초 안에 PDB 가 READ WRITE 로 열리지 않았다"
    )


def _new_password() -> str:
    """Oracle 기본 프로파일이 받는 모양으로 만든다 — 글자로 시작하고 숫자를 섞는다."""
    return "Bq" + secrets.token_hex(12) + "7x"


def _set_password(target: OracleTarget, password: str) -> None:
    script = (
        f"ALTER SESSION SET CONTAINER={target.pdb};\n"
        f'ALTER USER {target.schema} IDENTIFIED BY "{password}" ACCOUNT UNLOCK;\n'
        "EXIT\n"
    )
    done = _sqlplus(target, script, as_sysdba=True, silent=True, timeout=120)
    if "ORA-" in done.stdout:
        raise OracleRunError(f"임시 비밀번호를 설정하지 못했다: {_first_ora(done.stdout)}")


def _lock_account(target: OracleTarget) -> None:
    """돌린 뒤 계정을 잠가 방금 쓴 비밀번호를 무효로 만든다."""
    script = (
        f"ALTER SESSION SET CONTAINER={target.pdb};\n"
        f"ALTER USER {target.schema} ACCOUNT LOCK;\n"
        "EXIT\n"
    )
    _sqlplus(target, script, as_sysdba=True, silent=True, timeout=120)


def _first_ora(text: str) -> str:
    found = re.search(r"ORA-\d+:.*", text)
    if found:
        return found.group(0)
    tail = text.strip().splitlines()
    return tail[-1] if tail else "원인 미상"


def _upload(target: OracleTarget, code_dir: Path) -> list[str]:
    """code/ 의 .sql 을 컨테이너로 옮긴다. probe* 는 버리는 파일이라 뺀다."""
    files = sorted(
        p for p in code_dir.glob("*.sql") if not p.name.startswith("probe")
    )
    if not files:
        raise OracleRunError(f"{code_dir} 에 올릴 .sql 이 없다")

    made = _ssh(target, f"mkdir -p {REMOTE_STAGE}", timeout=60)
    if made.returncode != 0:
        raise OracleRunError(f"서버에 작업 폴더를 못 만들었다: {made.stderr.strip()}")

    scp = subprocess.run(
        ["scp", *SSH_OPTS, "-q", *[str(p) for p in files],
         f"{target.ssh}:{REMOTE_STAGE}/"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
    )
    if scp.returncode != 0:
        raise OracleRunError(f"scp 가 실패했다: {scp.stderr.strip()}")

    moved = _ssh(
        target,
        f"podman exec {target.container} mkdir -p {REMOTE_STAGE} && "
        f"podman cp {REMOTE_STAGE}/. {target.container}:{REMOTE_STAGE}/",
        timeout=180,
    )
    if moved.returncode != 0:
        raise OracleRunError(f"podman cp 가 실패했다: {moved.stderr.strip()}")
    return [p.name for p in files]


def _clean_output(text: str, password: str) -> str:
    kept = [l for l in text.splitlines() if not l.lstrip().startswith(SSH_NOISE)]
    body = "\n".join(kept)
    # 비밀번호가 출력에 섞여 나올 일은 없지만, 섞였다면 그대로 저장소에 올라간다.
    # 확인 비용이 0 에 가까우므로 막아 둔다.
    return body.replace(password, "<임시 비밀번호>")


@dataclass
class OracleRunResult:
    output: str
    returncode: int
    banner: str          # 글의 environment 와 대조할 버전 문자열
    uploaded: list[str]
    container_was_down: bool


def run_example(code_dir: Path, command: str, *, timeout: int = 900) -> OracleRunResult:
    """code/ 의 예제를 원격에서 돌리고 출력을 돌려준다.

    컨테이너가 내려가 있었으면 켜고, 끝나면 **원래 상태로 되돌린다.**
    이 블로그 전용 장비가 아니라서 켜 둔 채로 두면 안 된다 (CLAUDE.md §6).
    """
    target = load_target()
    if target is None:
        raise OracleRunError(
            f"{CONFIG_PATH} 가 없다. 원격 Oracle 접속 지점을 적어 두면 "
            "제품 글을 executed 로 쓸 수 있다."
        )
    name = script_name(command)
    if not name:
        raise OracleRunError(
            f"실행 명령에서 돌릴 .sql 을 찾지 못했다: {command!r}"
        )

    was_down = not _container_running(target)
    password = _new_password()
    try:
        if was_down:
            started = _ssh(target, f"podman start {target.container}", timeout=180)
            if started.returncode != 0:
                raise OracleRunError(f"컨테이너를 못 켰다: {started.stderr.strip()}")
            _wait_until_open(target)
        elif not _pdb_is_open(target):
            _wait_until_open(target)

        uploaded = _upload(target, code_dir)
        if name not in uploaded:
            raise OracleRunError(f"{name} 이 code/ 에 없다 (올린 것: {', '.join(uploaded)})")

        _set_password(target, password)
        # -S 를 쓰지 않는다. silent 모드는 배너뿐 아니라 문장 echo 까지 막아서
        # SET ECHO ON 을 켜도 성공한 문장이 기록에 남지 않는다.
        # ECHO 는 여기서 켠다. 예제마다 적게 하면 빠뜨린 글만 기록에 쿼리가 없다.
        # CONNECT 뒤에 두어 접속 문장 자체는 찍히지 않게 한다.
        script = (
            f'CONNECT {target.schema}/"{password}"@{target.service}\n'
            "SET ECHO ON\n"
            f"@{REMOTE_STAGE}/{name}\n"
        )
        done = _sqlplus(target, script, as_sysdba=False, silent=False, timeout=timeout)
        body = _clean_output(done.stdout, password)
        if done.stderr.strip():
            noise_free = _clean_output(done.stderr, password).strip()
            if noise_free:
                body += f"\n--- stderr ---\n{noise_free}"
        banner = next(
            (l.strip() for l in body.splitlines() if l.startswith("Oracle Database")), ""
        )
        return OracleRunResult(
            output=body, returncode=done.returncode, banner=banner,
            uploaded=uploaded, container_was_down=was_down,
        )
    finally:
        # 실패해도 계정은 잠그고 컨테이너는 되돌린다. 중간에 멈춘 자리에
        # 살아 있는 비밀번호나 켜진 컨테이너를 남기지 않는다.
        try:
            _lock_account(target)
        except Exception:
            pass
        if was_down:
            try:
                _ssh(target, f"podman stop {target.container}", timeout=180)
            except Exception:
                pass
