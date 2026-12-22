/* ===== Daily Devnote 글 화면 보조 기능 ==============================
   티스토리 Book Club 스킨의 HTML 에서 머리(head)를 닫는 태그 바로 앞에
   스크립트 태그로 감싸 넣어 쓴다. 원본은 저장소의 references/tistory-custom.js 이고,
   모양은 tistory-custom.css 의 'dd-' 로 시작하는 규칙이 맡는다.

   이 파일에 HTML 태그를 꺾쇠째 적지 않는다. 주석 안이라도 마찬가지다.
   티스토리는 스킨에서 처음 나오는 머리 닫는 태그를 머리의 끝으로 보고 그 자리에
   자기 코드를 끼워 넣는다. 주석에 그 태그를 적었다가 스크립트가 중간에서 잘렸다.

   티스토리는 본문을 HTML 로 바꿔 넣어 줄 뿐이라 목차·복사 버튼 같은 것은
   본문이 그려진 뒤 스크립트가 붙여야 한다. 하는 일은 네 가지다.
     1. 소제목(h2·h3)이 3개 이상이면 본문 맨 위에 목차를 만든다
     2. 코드블록 오른쪽 위에 복사 버튼을 달고, 실행 결과 블록은 터미널 모양으로 바꾼다
     3. 표를 감싸 좁은 화면에서 표 안에서만 가로로 밀리게 한다
     4. 사이드바의 분류 목록을 접고 펴는 트리로 만든다 (모든 화면)
     5. 글 목록의 요약 앞에 붙어 나오는 첫 소제목을 뗀다 (홈·분류 화면)
     6. 글 화면 맨 위에 읽기 진행 막대를 단다
   ================================================================= */
(function () {
  'use strict';

  var TOC_MIN_HEADINGS = 3;

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(
        function () { return true; },
        function () { return legacyCopy(text); }
      );
    }
    return Promise.resolve(legacyCopy(text));
  }

  // 클립보드 권한이 막힌 브라우저에서는 보이지 않는 입력칸을 골라 복사한다
  function legacyCopy(text) {
    var area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.cssText = 'position:fixed;top:-1000px;opacity:0';
    document.body.appendChild(area);
    area.select();
    var copied = false;
    try { copied = document.execCommand('copy'); } catch (e) { copied = false; }
    document.body.removeChild(area);
    return copied;
  }

  function buildToc(root) {
    var headings = root.querySelectorAll('h2, h3');
    if (headings.length < TOC_MIN_HEADINGS) return;

    var box = document.createElement('details');
    box.className = 'dd-toc';
    box.open = window.innerWidth >= 768;  // 좁은 화면에서는 접어 둔다

    var summary = document.createElement('summary');
    summary.textContent = '목차';
    box.appendChild(summary);

    var list = document.createElement('ul');
    Array.prototype.forEach.call(headings, function (heading, index) {
      if (!heading.id) heading.id = 'sec-' + (index + 1);
      var item = document.createElement('li');
      item.className = 'dd-toc-' + heading.tagName.toLowerCase();
      var link = document.createElement('a');
      link.href = '#' + heading.id;
      link.textContent = heading.textContent.trim();
      item.appendChild(link);
      list.appendChild(item);
    });
    box.appendChild(list);
    root.insertBefore(box, root.firstChild);
  }

  // "실행 결과" 한 줄 바로 아래의 코드블록을 터미널 모양으로 바꾼다. 티스토리가 코드블록의
  // 언어 이름을 제 마음대로 추측해 붙이므로 언어로는 결과인지 알 수 없다
  function markResults(root) {
    Array.prototype.forEach.call(root.querySelectorAll('p'), function (title) {
      var pre = title.nextElementSibling;
      if (title.textContent.trim() !== '실행 결과' || !pre || pre.tagName !== 'PRE') return;
      title.classList.add('dd-term-title');
      pre.classList.add('dd-term');
    });
  }

  function addCopyButtons(root) {
    Array.prototype.forEach.call(root.querySelectorAll('pre:not(.dd-term)'), function (pre) {
      var wrap = document.createElement('div');
      wrap.className = 'dd-code';
      pre.parentNode.insertBefore(wrap, pre);
      wrap.appendChild(pre);

      var button = document.createElement('button');
      button.type = 'button';
      button.className = 'dd-copy';
      button.textContent = '복사';
      button.addEventListener('click', function () {
        var source = pre.querySelector('code') || pre;
        copyText(source.innerText.replace(/\n$/, '')).then(function (copied) {
          button.textContent = copied ? '복사됨' : '복사 실패';
          setTimeout(function () { button.textContent = '복사'; }, 1500);
        });
      });
      wrap.appendChild(button);
    });
  }

  function wrapTables(root) {
    Array.prototype.forEach.call(root.querySelectorAll('table'), function (table) {
      var wrap = document.createElement('div');
      wrap.className = 'dd-table';
      table.parentNode.insertBefore(wrap, table);
      wrap.appendChild(table);
    });
  }

  // ----- 사이드바 카테고리 트리 -------------------------------------
  // 티스토리가 그려 주는 분류 목록에 세 가지를 더한다: 하위 분류를 접고 펴는
  // 화살표, 접어 둔 상태 기억, 지금 보고 있는 분류 표시.
  // 목록 자체(ul.tt_category > li > ul.category_list > li > ul.sub_category_list)는
  // 티스토리가 만든 것을 그대로 쓴다.

  var TREE_STATE_KEY = 'dd-tree-closed';

  function readClosedBranches() {
    try { return JSON.parse(localStorage.getItem(TREE_STATE_KEY)) || []; } catch (e) { return []; }
  }

  function writeClosedBranches(keys) {
    try { localStorage.setItem(TREE_STATE_KEY, JSON.stringify(keys)); } catch (e) { /* 저장이 막힌 브라우저 */ }
  }

  // 글 수 표시(c_cnt)를 뺀 분류 이름
  function categoryLabel(link) {
    var clone = link.cloneNode(true);
    var count = clone.querySelector('.c_cnt');
    if (count) count.parentNode.removeChild(count);
    return clone.textContent.trim();
  }

  // 분류 화면이면 주소에서, 글 화면이면 제목 위 분류 이름("상위/하위")에서 읽는다
  function currentCategory() {
    var path = decodeURIComponent(location.pathname).replace(/\/$/, '');
    if (path.indexOf('/category') === 0) return { path: path };
    var badge = document.querySelector('.post-cover .category');
    return badge ? { label: badge.textContent.trim() } : {};
  }

  function buildCategoryTree() {
    var nav = document.querySelector('#aside nav.category');
    if (!nav) return;
    nav.classList.add('dd-tree');

    var here = currentCategory();
    var closed = readClosedBranches();

    function isHere(link, fullLabel) {
      if (here.path) return decodeURIComponent(link.pathname).replace(/\/$/, '') === here.path;
      return !!here.label && here.label === fullLabel;
    }

    function mark(link, on) {
      link.classList.toggle('dd-active', on);
      if (on) link.setAttribute('aria-current', 'page'); else link.removeAttribute('aria-current');
    }

    var allLink = nav.querySelector('a.link_tit');
    if (allLink) mark(allLink, here.path === '/category');

    Array.prototype.forEach.call(nav.querySelectorAll('.category_list > li'), function (item) {
      var link = item.querySelector('a.link_item');
      if (!link) return;
      var label = categoryLabel(link);
      var key = link.getAttribute('href');
      mark(link, isHere(link, label));

      var children = item.querySelector('ul');
      if (!children) return;

      var holdsHere = false;
      Array.prototype.forEach.call(children.querySelectorAll('a'), function (sub) {
        var on = isHere(sub, label + '/' + categoryLabel(sub));
        mark(sub, on);
        if (on) holdsHere = true;
      });

      item.classList.add('dd-branch');
      var row = link.parentNode;
      var toggle;
      if (row.classList.contains('dd-tree-row')) {
        toggle = row.querySelector('.dd-tree-toggle');
      } else {
        row = document.createElement('div');
        row.className = 'dd-tree-row';
        item.insertBefore(row, link);
        row.appendChild(link);
        toggle = document.createElement('button');
        toggle.type = 'button';
        toggle.className = 'dd-tree-toggle';
        toggle.addEventListener('click', function () {
          var nowOpen = item.classList.contains('dd-closed');
          setOpen(nowOpen);
          var keys = readClosedBranches().filter(function (k) { return k !== key; });
          if (!nowOpen) keys.push(key);
          writeClosedBranches(keys);
        });
        row.appendChild(toggle);
      }

      function setOpen(open) {
        item.classList.toggle('dd-closed', !open);
        toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
        toggle.setAttribute('aria-label', label + (open ? ' 접기' : ' 펼치기'));
      }

      // 지금 보고 있는 분류가 들어 있는 가지는 접어 뒀어도 편다
      setOpen(holdsHere || closed.indexOf(key) === -1);
    });
  }

  // 스킨을 손볼 때 콘솔에서 트리를 다시 그려 보는 용도
  window.ddRebuildCategoryTree = buildCategoryTree;

  // ----- 글 목록의 요약 ---------------------------------------------
  // 티스토리는 본문 앞부분을 잘라 요약으로 쓰는데, 소제목과 첫 문단을 띄어쓰기 없이
  // 붙인다. 글이 전부 "들어가며"로 시작해서 요약마다 "들어가며회원 표에서…"가 된다.
  var LEADING_HEADINGS = ['들어가며', '개요'];

  function tidyExcerpts() {
    Array.prototype.forEach.call(document.querySelectorAll('.post-item .excerpt'), function (el) {
      var text = el.textContent.trim();
      for (var i = 0; i < LEADING_HEADINGS.length; i++) {
        var head = LEADING_HEADINGS[i];
        if (text.indexOf(head) === 0 && text.length > head.length) {
          el.textContent = text.slice(head.length).trim();
          return;
        }
      }
    });
  }

  // ----- 읽기 진행 막대 ---------------------------------------------
  function addProgressBar(root) {
    var bar = document.createElement('div');
    bar.className = 'dd-progress';
    bar.setAttribute('aria-hidden', 'true');
    document.body.appendChild(bar);

    var waiting = false;
    function update() {
      waiting = false;
      var rect = root.getBoundingClientRect();
      var readable = rect.height - window.innerHeight;
      var ratio = readable > 0 ? -rect.top / readable : (rect.top < 0 ? 1 : 0);
      bar.style.transform = 'scaleX(' + Math.max(0, Math.min(1, ratio)) + ')';
    }
    function schedule() {
      if (waiting) return;
      waiting = true;
      window.requestAnimationFrame(update);
    }
    window.addEventListener('scroll', schedule, { passive: true });
    window.addEventListener('resize', schedule);
    update();
  }

  function enhance() {
    buildCategoryTree();  // 사이드바는 모든 화면에 있다
    tidyExcerpts();       // 홈·분류 화면의 글 목록

    var root = document.querySelector('#article-view .contents_style');
    if (!root) return;  // 아래는 글 화면에서만 한다
    buildToc(root);
    markResults(root);
    addCopyButtons(root);
    wrapTables(root);
    addProgressBar(root);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', enhance);
  } else {
    enhance();
  }
})();
