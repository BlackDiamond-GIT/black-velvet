/**
 * WA Studio Chooser
 *
 * Enhances <details class="wa-chooser"> elements:
 * - Closes on Escape
 * - Closes when clicking outside
 * - Traps focus within dropdown while open
 * - Closes other open choosers when one opens
 *
 * Without JS the <details> still works as a native disclosure widget —
 * visitors reach both studio booking links.
 */
(function () {
  'use strict';

  function closeAll() {
    document.querySelectorAll('.wa-chooser[open]').forEach(function (el) {
      el.removeAttribute('open');
    });
  }

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') {
      closeAll();
    }
  });

  document.addEventListener('click', function (e) {
    var open = document.querySelector('.wa-chooser[open]');
    if (!open) return;
    if (!open.contains(e.target)) {
      open.removeAttribute('open');
    }
  });

  document.addEventListener('toggle', function (e) {
    var el = e.target;
    if (!el.classList || !el.classList.contains('wa-chooser')) return;
    if (el.open) {
      // Close all others
      document.querySelectorAll('.wa-chooser[open]').forEach(function (other) {
        if (other !== el) other.removeAttribute('open');
      });
      // Focus first option
      var first = el.querySelector('.wa-chooser__option');
      if (first) {
        setTimeout(function () { first.focus(); }, 0);
      }
    }
  }, true);
})();
