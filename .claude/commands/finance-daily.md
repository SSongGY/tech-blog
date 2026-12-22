---
description: 주식 용어와 재무제표 읽는 법을 1편 정리하고 커밋한다
---

주식·재무 공부 글 1편을 쓴다. 기술 트랙과 **별도 트랙**이고 자리를 나눠 쓰지 않는다.
규칙은 [CLAUDE.md](../../CLAUDE.md) **§13 주식·재무 글**이 본체다.

**타협 불가**: 숫자는 가상 회사로 만든다 · 특정 종목을 사라·팔라로 읽힐 문장을
쓰지 않는다 · 계산이 들어가면 직접 계산해 출력을 남긴다.

## 명령을 실행하는 방법 — 이 절을 먼저 읽는다

무인 회차가 권한 프롬프트 앞에서 멈추지 않으려면 아래를 지킨다. 허용 규칙이
`Bash(...)` 형태로 붙어 있고, 명령의 **맨 앞부분**으로만 맞춰 보기 때문이다.

- **Bash 도구로 실행한다.** PowerShell 도구로 같은 일을 하면 규칙이 달라 전부 물어본다
- **`cd`로 작업 폴더를 옮기지 않는다.** 이미 저장소 루트에서 시작한다
- **명령 앞에 아무것도 붙이지 않는다.** 환경변수도, 변수 할당도
- **`python -c`로 즉석 코드를 짜지 않는다.** 자주 하는 일은 `blog.py`에 명령이 있다
- **파일 내용은 Edit 도구로 고친다.** `sed -i`·`[IO.File]::WriteAllText`·
  `Set-Content`·`>` 리다이렉션은 Write·Edit 의 경로 제한을 우회하므로 쓰지 않는다
- **heredoc 뒤에 `&&`·`;` 를 붙이지 않는다.** `git commit -F - <<'MSG' && git push`
  처럼 쓰면 heredoc 본문이 두 번째 토막에 섞여 들어가 규칙과 안 맞는다.
  커밋과 푸시는 따로 부른다
- **공유 파일은 골라 담지 않는다.** `POSTS.md`·`topics/backlog.yaml`·
  `topics/published.md` 에 다른 회차의 수정이 섞여 올라가도 괜찮다 — 전부
  사실인 기록이다. 패치 파일을 만들어 `git apply` 하거나 줄 단위로 고르지
  않는다. 위험한 것은 **추적되지 않은 새 폴더**뿐이고 그건 `git add -u` 가 막는다
- **백로그와 발행 이력은 손으로 고치지 않는다.** `blog.py done`·`exam-done` 이
  두 파일을 같이 고친다
- **복합 명령을 피한다.** `for`·`while` 루프, `sleep` 대기, `find -exec`,
  서브셸, `xargs`, 명령 치환 `$(...)`

- **폴더 이름을 모르면 두 번 부른다.** `$(...)` 가 여기서 가장 자주 샌다.
  괄호 안에 무엇이 올지는 실행할 때 정해지므로 규칙이 맞춰볼 수가 없고,
  하네스는 **무조건 물어본다.** 회차는 거기서 선다.

  ```bash
  # 선다 — 이름을 명령 안에서 만들어 쓴다
  head -20 posts/PE/emerging-tech/$(ls posts/PE/emerging-tech/ | tail -1)/index.md

  # 통과한다 — 먼저 이름을 보고
  ls posts/PE/emerging-tech/ | tail -5
  # 나온 이름을 그대로 적는다
  head -20 posts/PE/emerging-tech/2026-10-14-rag-components-retrieval-metrics/index.md
  ```

  한 번 더 부르는 비용이 회차가 서는 것보다 싸다. `` ` `` 백틱 치환도 같다.

- **기다리지 않는다.** 다른 회차가 **방금 같이 시작했어도** 기다리지 말고 그대로
  쓴다. `git add -A` 를 쓰지 않으므로 남의 폴더가 내 커밋에 섞이지 않는다.

  기다리는 수단은 **전부** 막혀 있다. 셸 `until`·`while` + `sleep` 루프,
  `Monitor` 도구, 백그라운드 작업을 띄워 두고 결과 파일을 `grep` 으로
  돌려보는 것 — 셋 다 허용 규칙에 없어서 **회차가 거기서 선다.**

  2026-10-15 에 PC 가 밤새 자는 바람에 밀린 회차 셋이 08:21 에 한꺼번에 떴고,
  셋이 서로를 기다리려다 **셋 다** 권한 프롬프트 앞에 섰다. 그냥 썼으면
  셋 다 끝났을 일이다.

- **`git -C` 를 쓰지 않는다.** 회차는 저장소 루트에서 시작하므로 `git status`
  를 그대로 쓴다. `git -C <경로> status` 는 명령 맨 앞이 `git -C` 라
  `Bash(git status*)` 에 맞지 않는다. `cd` 금지 규칙 때문에 `git -C` 로
  돌아가는 경우가 있는데, 그쪽도 똑같이 선다.
- **`rm`·`mv`를 쓰지 않는다.** 버릴 파일은 이름을 `probe`로 시작하면 gitignore된다

## 시작 전 — 다른 회차와 겹치지 않는지 확인

`mcp__scheduled-tasks__list_task_runs`로 `tech-blog-daily`·`tech-blog-exam`·
`tech-blog-concept`에 `status: running`인 실행이 있는지 본다.

**먼저 그 회차가 살아 있는지 본다.** `started_at`이 **3시간**을 넘었으면 돌고 있는
것이 아니라 **멈춘 것이다.** 정상 회차는 길어야 한 시간 남짓이다. 멈춘 것으로
판단되면 기다리지 말고 `PushNotification`으로 알리고 오늘 회차는 건너뛴다.
저장소는 건드리지 않는다.

3시간이 안 됐으면 `list_task_runs`를 다시 불러 확인한다. 세 번 봐도 안 끝나면
오늘은 건너뛰고 보고한다.

## 1. 주제 고르기

```bash
python scripts/blog.py pick-finance
```

**백로그 순서가 곧 학습 순서다.** 재무제표 세 장 → 비율 → 밸류에이션 순으로
쌓이게 짜 두었다. 앞질러 고르지 않는다.

## 2. 조사

- **회계 기준은 1차 자료를 쓴다.** K-IFRS 기준서, 금융감독원 회계포털,
  한국거래소 규정. 용어 정의가 기준서에 있으면 그것을 쓴다
- 제도·규정에는 **발효일**을 적는다. 공시 시한과 거래 제도는 바뀐다
- 비율의 "적정 수준"을 쓸 때는 **그 기준의 출처를 밝힌다.** 근거 없이
  "부채비율 200% 이하가 건전하다"고 쓰지 않는다

## 3. 폴더 만들기

```bash
python scripts/blog.py new fin-001 balance-sheet-basics
```

`posts/Finance/<분야>/<날짜>-<slug>/`에 만들어진다.

## 4. 예제 — 가상 회사로 계산한다

**실제 기업의 재무제표를 쓰지 않는다.** 숫자가 분기마다 바뀌어 글이 조용히 낡고,
특정 종목을 들면 계산 설명이 투자 권유로 읽힌다. 회사 이름은 `가나전자`처럼
실재하지 않는 것을 쓴다.

계산이 들어가면 `code/`에 파이썬으로 두고 돌린다.

```bash
python scripts/blog.py run-example posts/Finance/<분야>/<날짜>-<slug>/
```

**계산표는 `dbshow.py`의 `print_rows`로 찍는다.** f-string 폭 지정(`{값:>10}`)은
한글을 한 칸으로 세어 열이 어긋난다. `sync-dbshow`로 글 폴더에 복사해 쓴다
(CLAUDE.md §3).

```bash
python scripts/blog.py sync-dbshow posts/Finance/<분야>/<날짜>-<slug>/
```

**보이고 싶은 대비를 숫자로 설계한다.** 부채만 다른 두 회사, 이익은 같은데
현금흐름이 갈리는 두 회사처럼. 이게 가상 회사를 쓰는 진짜 이유다.

용어 정의만 다루는 글은 계산이 없으므로 `manual-only`로 쓰고 본문에 밝힌다.

## 5. 도식

§4를 그대로 따른다. 재무제표 세 장이 이어지는 경로, 현금흐름 세 갈래의 부호 조합
같은 것은 그림 없이 설명되지 않는다. 출처 줄(`> **출처**:`)을 빠뜨리지 않는다.

## 6. 마무리

```bash
python scripts/blog.py lint
python scripts/blog.py index
python scripts/blog.py done fin-001
```

`lint`가 `[OK]`가 아니면 고치고 다시 돌린다.

## 7. 커밋

글 하나를 한 커밋으로 나눈다.

```bash
# 이번 회차가 만든 폴더만 이름을 대고, 나머지는 추적 중인 파일의 수정만 집는다.
# git add -A 를 쓰면 다른 회차가 쓰다 만 폴더까지 올라간다.
git add posts/<카테고리>/<...>/
git add -u
git commit -F - <<'MSG'
post: <제목>

{본문 — 무엇을 왜 썼는지}

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>
MSG
git push
```

## 8. 보고

쓴 글 제목과, 못 쓴 것이 있으면 이유를 한 줄로.
