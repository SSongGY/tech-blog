---
name: tech-blog-exam
description: 정보관리기술사 기출문제를 답안 형태로 풀어 쓰고 커밋한다 (회차당 1문제, 하루 2편)
---

정보관리기술사 기출문제 풀이를 쓰고 커밋한다.

## 작업 위치

`D:\workspace\claude\tech_blog` (git 저장소, origin은 https://github.com/SSongGY/tech-blog, 공개)

## 먼저 읽을 것 — 반드시 이 순서로

1. `CLAUDE.md` — 특히 **§10 1차 자료가 없는 최신 주제**, **§11 기출문제 풀이**, **§4 도식 규칙**
2. `.claude/commands/exam-daily.md` — 오늘 수행할 절차서. **이 문서의 단계를 그대로 따른다**

읽은 뒤 `exam-daily.md`의 단계를 순서대로 수행한다.

## 시작 전 — 작성 루틴과 겹치지 않는지 확인

`tech-blog-daily`(오전 7시·오후 7시)가 아직 돌고 있으면 **저장소를 건드리지 않는다.**
`mcp__scheduled-tasks__list_task_runs`를 `taskId: "tech-blog-daily"`로 호출해
`status: running`인 실행이 있으면 끝날 때까지 기다리거나, 오래 걸릴 것 같으면
오늘은 건너뛰고 그 사실을 보고한다. 같은 저장소에 두 세션이 동시에 쓰면 커밋이 엉킨다.

## 한 회차 분량

`python scripts/blog.py exam-pick`이 정해준다.
단답형이든 논술형이든 1문제다. **문제 1개당 글 1편**이고, 하루 두 회차라 하루 2편이다.
손으로 고르지 않고, 편수를 늘리지도 않는다.

## 절대 지킬 것

- **회차·문제 번호를 어디에도 쓰지 않는다** — 제목, 본문, slug, 프론트매터, 커밋 메시지.
  `기출문제`라고만 쓴다. lint가 이것을 검사한다
- **문제 원문을 그대로 옮기지 않는다.** 무엇을 묻는지 다시 쓴다
- **문제지 PDF와 `exam-questions.yaml`은 저장소에 넣지 않는다.** 저장소 밖
  (`D:\workspace\claude\tech_blog_exam_src`)에 있고, 그대로 둔다
- 1차 자료가 없는 최신 주제는 건너뛰지 말고 **2차 자료 3건을 교차 확인**해 쓰되
  그 사실을 본문에 밝힌다. 3건을 못 채우면 `exam-skip`으로 이유를 남기고 다음 문제로 넘어간다
- **근거 없는 수치를 쓰지 않는다.** 시장 규모·성능 값은 원 출처가 1차일 때만
- 회사 내부 정보 금지 (CLAUDE.md §6)

## 마무리

`lint`가 전부 `[OK]`가 된 뒤에 `exam-done` → `index` → 커밋 → 푸시한다.
끝나면 무엇을 썼는지 한두 줄로 보고한다. 문제가 있었으면 그것도 적는다.

## 커밋 서명

커밋 메시지 마지막 줄은 **이 형태 그대로** 쓴다. 자기 모델 이름을 적지 않는다.

```
Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>
```

## 명령 실행 규칙

- **Bash 도구로 실행한다.** PowerShell 도구는 허용 규칙이 없어 전부 물어본다
- **`cd`로 작업 폴더를 옮기지 않는다.** 이미 저장소 루트에서 시작한다
- **명령 앞에 환경변수나 변수 할당을 붙이지 않는다.** 규칙이 맨 앞부분으로 맞춰 본다
- **`python -c`로 즉석 코드를 짜지 않는다.** 필요한 일은 `blog.py`에 명령이 있다.
  PDF 본문은 `python scripts/blog.py pdf-text <경로> --find <검색어>`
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
- `for`·`while` 루프, `sleep` 대기, `find -exec`, 서브셸, `xargs`,
  명령 치환 `$(...)` 을 쓰지 않는다. 다른 회차를 기다려야 하면
  `mcp__scheduled-tasks__list_task_runs` 를 다시 부른다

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

## 멈춘 회차를 만나면

`list_task_runs` 에서 다른 작업이 `running` 인데 `started_at` 이 **3시간**을
넘었으면 돌고 있는 것이 아니라 **멈춘 것이다.** 기다리지 않는다.

`PushNotification` 으로 알리되 터미널이 켜져 있으면 전송되지 않으므로
**보고 맨 앞에도 같은 내용을 적는다.** 그리고 **오늘 회차는 그대로 쓴다** —
`git add -A` 를 쓰지 않으므로 그 세션이 쓰다 만 폴더가 내 커밋에 섞이지 않는다.