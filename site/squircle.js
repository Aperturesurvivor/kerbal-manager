// Curvature-continuous (G2) rounded rectangles.
// Each corner is two cubic Béziers. The control points next to each straight
// edge lie on that edge, so curvature is zero where curve meets line; the two
// halves mirror across the diagonal, so tangent and curvature match there.
// Without JavaScript the CSS border-radius fallback stays in place.
(function () {
  var M = 0.2, E = 0.62;
  function f(n) { return Math.round(n * 100) / 100; }
  function path(w, h, r) {
    r = Math.min(r, w / 2, h / 2);
    var m = M * r, e = E * r, d = '';
    var corners = [[w, 0, -1, 0, 0, 1], [w, h, 0, -1, -1, 0], [0, h, 1, 0, 0, -1], [0, 0, 0, 1, 1, 0]];
    corners.forEach(function (c, i) {
      function p(a, b) { return f(c[0] + c[2] * a + c[4] * b) + ' ' + f(c[1] + c[3] * a + c[5] * b); }
      d += (i ? 'L' : 'M') + p(r, 0) +
        'C' + p(e, 0) + ' ' + p(2 * m, 0) + ' ' + p(m, m) +
        'C' + p(0, 2 * m) + ' ' + p(0, e) + ' ' + p(0, r);
    });
    return d + 'Z';
  }
  function apply(el) {
    var w = el.offsetWidth, h = el.offsetHeight;
    if (!w || !h) return;
    var r = parseFloat(el.getAttribute('data-r')) || 16;
    el.style.clipPath = "path('" + path(w, h, r) + "')";
    el.style.borderRadius = '0';
  }
  var els = Array.prototype.slice.call(document.querySelectorAll('.sq'));
  if ('ResizeObserver' in window) {
    var ro = new ResizeObserver(function (entries) { entries.forEach(function (en) { apply(en.target); }); });
    els.forEach(function (el) { ro.observe(el); });
  }
  els.forEach(apply);
  document.documentElement.classList.add('g2');

  document.querySelectorAll('[data-copy]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var text = document.getElementById(btn.getAttribute('data-copy')).textContent.trim();
      var done = function () { btn.textContent = 'Copied'; setTimeout(function () { btn.textContent = 'Copy'; }, 1600); };
      if (navigator.clipboard) navigator.clipboard.writeText(text).then(done, function () {});
    });
  });
})();
