/* D2 behaviour: lazy video play, hero reel + "now playing", category filter, date strip, hash landing. */
(function () {
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $$ = function (s, r) { return [].slice.call((r || document).querySelectorAll(s)); };
  var play = function (v) { var p = v.play && v.play(); if (p && p.catch) p.catch(function () {}); };

  /* 1. videos outside the hero reel play only while visible */
  var vids = $$('video[autoplay]').filter(function (v) { return !v.closest('[data-reel]'); });
  if (reduce) {
    vids.forEach(function (v) { v.removeAttribute('autoplay'); v.pause(); v.setAttribute('controls', ''); });
  } else if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting) play(e.target); else e.target.pause(); });
    }, { rootMargin: '200px 0px' });
    vids.forEach(function (v) { io.observe(v); });
  }

  /* 2. hero reel: one clip on screen at a time; the caption always links to that clip */
  var reel = document.querySelector('[data-reel]');
  if (reel) {
    var hv = $$('.hero-v', reel), caps = $$('.now', reel), ticks = $$('.now-ticks button', reel);
    var box = reel.querySelector('[data-now]');
    var STEP = 6000, i = 0, timer = 0, started = 0, left = STEP, held = false, inView = true;
    hv.forEach(function (v) { v.removeAttribute('autoplay'); if (v.pause) v.pause(); });
    var arm = function () {
      clearTimeout(timer);
      if (reduce || held || !inView) return;
      started = Date.now();
      timer = setTimeout(function () { show(i + 1); }, left);
    };
    var show = function (n) {
      i = (n + hv.length) % hv.length;
      hv.forEach(function (v, k) {
        v.classList.toggle('on', k === i);
        if (!v.pause) return;
        if (k === i) { v.currentTime = 0; if (!reduce && inView) play(v); } else v.pause();
      });
      caps.forEach(function (c, k) { c.classList.toggle('on', k === i); });
      ticks.forEach(function (t, k) {
        t.setAttribute('aria-pressed', k === i ? 'true' : 'false');
        t.classList.remove('run');
      });
      void ticks[i].offsetWidth; // restart the progress bar
      ticks[i].classList.add('run');
      left = STEP;
      arm();
    };
    ticks.forEach(function (t, k) { t.addEventListener('click', function () { show(k); }); });
    var hold = function () {
      if (held) return;
      held = true; box.classList.add('held');
      clearTimeout(timer); left = Math.max(300, left - (Date.now() - started));
    };
    var release = function () { if (!held) return; held = false; box.classList.remove('held'); arm(); };
    box.addEventListener('mouseenter', hold);
    box.addEventListener('mouseleave', release);
    box.addEventListener('focusin', hold);
    box.addEventListener('focusout', function (e) { if (!box.contains(e.relatedTarget)) release(); });
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (es) {
        inView = es[0].isIntersecting;
        var v = hv[i];
        if (inView) { if (v.pause && !reduce) play(v); arm(); }
        else { if (v.pause) v.pause(); clearTimeout(timer); left = STEP; }
      }).observe(reel);
    }
    show(0);
  }

  /* 3. category filter (daily) */
  var showAll = function () {};
  $$('[data-filter]').forEach(function (g) {
    var btns = $$('button', g);
    var apply = function (b) {
      var f = b.getAttribute('data-f');
      btns.forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      $$('[data-cat]').forEach(function (el) { el.hidden = !(f === 'all' || el.getAttribute('data-cat') === f); });
      $$('[data-group]').forEach(function (el) { el.hidden = !(f === 'all' || el.getAttribute('data-group') === f); });
    };
    btns.forEach(function (b) { b.addEventListener('click', function () { apply(b); }); });
    showAll = function () { apply(btns[0]); };
  });

  /* 4. date strip: hovering a day previews its digest; the selected day is scrolled into view on narrow screens */
  $$('[data-cal]').forEach(function (cal) {
    var cap = cal.querySelector('[data-cap]'), base = cap.textContent, ol = cal.querySelector('ol');
    $$('a[data-sum]', cal).forEach(function (a) {
      var on = function () { cap.textContent = a.getAttribute('data-sum'); };
      var off = function () { cap.textContent = base; };
      a.addEventListener('mouseenter', on); a.addEventListener('focus', on);
      a.addEventListener('mouseleave', off); a.addEventListener('blur', off);
    });
    var cur = cal.querySelector('[aria-current]');
    if (cur && ol.scrollWidth > ol.clientWidth) ol.scrollLeft = cur.parentNode.offsetLeft - ol.clientWidth / 2 + cur.offsetWidth / 2;
  });

  /* 5. landing on #item: make sure it is visible, then re-align after fonts settle */
  var land = function () {
    var t = location.hash && document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!t) return;
    if (t.hidden || (t.closest && t.closest('[hidden]'))) showAll();
    t.scrollIntoView({ block: 'start' });
  };
  window.addEventListener('hashchange', land);
  if (location.hash) {
    (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(function () {
      requestAnimationFrame(land);
    });
  }
})();
