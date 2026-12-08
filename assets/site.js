/* High Peaks Group: small shared behaviors. No dependencies. */
(function () {
  document.documentElement.classList.add('js');

  // Mobile menu
  var nav = document.querySelector('.nav');
  var toggle = document.querySelector('.nav-toggle');
  if (nav && toggle) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.textContent = open ? 'Close' : 'Menu';
    });
  }

  // Hero drawing: give each growth line its own length so it draws once
  document.querySelectorAll('.draw .s-new').forEach(function (p) {
    if (p.getTotalLength) p.style.setProperty('--len', Math.ceil(p.getTotalLength()));
  });

  // Record which page a form was sent from
  document.querySelectorAll('input[name="source"][data-auto]').forEach(function (i) {
    i.value = window.location.pathname;
  });

  // Insights topic filter. Each article carries one or more tags in data-tags.
  // Buttons appear only when there is more than one tag to choose from.
  var list = document.querySelector('[data-posts]');
  var bar = document.querySelector('[data-filters]');
  if (list && bar) {
    var items = Array.prototype.slice.call(list.querySelectorAll('li[data-tags]'));
    var tags = [];
    items.forEach(function (li) {
      (li.dataset.tags || '').split('|').forEach(function (t) { if (t && tags.indexOf(t) < 0) tags.push(t); });
    });
    if (tags.length > 1) {
      ['All'].concat(tags).forEach(function (t, i) {
        var b = document.createElement('button');
        b.type = 'button';
        b.textContent = t;
        b.setAttribute('aria-pressed', i === 0 ? 'true' : 'false');
        b.addEventListener('click', function () {
          bar.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
          b.setAttribute('aria-pressed', 'true');
          items.forEach(function (li) {
            li.hidden = !(t === 'All' || (li.dataset.tags || '').split('|').indexOf(t) >= 0);
          });
        });
        bar.appendChild(b);
      });
    }
  }

  // High Peaks Insights signup: record it with the site (it then reaches Attio),
  // then open Substack with the email filled in so one click confirms it.
  var sub = document.getElementById('subscribe-form');
  if (sub) {
    sub.addEventListener('submit', function (e) {
      e.preventDefault();
      var email = (sub.querySelector('input[name="email"]') || {}).value || '';
      var go = function () {
        window.location.href = sub.dataset.substack + '?email=' + encodeURIComponent(email);
      };
      var btn = sub.querySelector('button[type="submit"]');
      if (btn) { btn.disabled = true; btn.textContent = 'Opening Substack'; }
      fetch('/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams(new FormData(sub)).toString()
      }).then(go, go);
    });
  }

  // Booking form: show a short note when a firm is below the size range
  var size = document.querySelector('select[name="firm_size"]');
  var note = document.getElementById('size-note');
  if (size && note) {
    size.addEventListener('change', function () { note.hidden = size.value !== 'Under 50 people'; });
  }
})();
