/* ===== Daily Devnote 글 화면 보조 기능 ==============================
   티스토리 Book Club 스킨의 HTML 에서 머리(head)를 닫는 태그 바로 앞에
   스크립트 태그로 감싸 넣어 쓴다. 원본은 저장소의 references/tistory-custom.js 이고,
   모양은 tistory-custom.css 의 'dd-' 로 시작하는 규칙이 맡는다.

   이 파일에 HTML 태그를 꺾쇠째 적지 않는다. 주석 안이라도 마찬가지다.
   티스토리는 스킨에서 처음 나오는 머리 닫는 태그를 머리의 끝으로 보고 그 자리에
   자기 코드를 끼워 넣는다. 주석에 그 태그를 적었다가 스크립트가 중간에서 잘렸다.

   티스토리는 본문을 HTML 로 바꿔 넣어 줄 뿐이라 목차·복사 버튼 같은 것은
   본문이 그려진 뒤 스크립트가 붙여야 한다. 하는 일은 세 가지다.
     1. 소제목(h2·h3)이 3개 이상이면 본문 맨 위에 목차를 만든다
     2. 코드블록 오른쪽 위에 복사 버튼을 단다
     3. 표를 감싸 좁은 화면에서 표 안에서만 가로로 밀리게 한다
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

  function addCopyButtons(root) {
    Array.prototype.forEach.call(root.querySelectorAll('pre'), function (pre) {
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

  function enhance() {
    var root = document.querySelector('#article-view .contents_style');
    if (!root) return;  // 글 화면이 아니면 아무것도 하지 않는다
    buildToc(root);
    addCopyButtons(root);
    wrapTables(root);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', enhance);
  } else {
    enhance();
  }
})();
