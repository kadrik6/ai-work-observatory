// Prototüübi teemalüliti: sama loogika ja salvestusvõti mis praegusel saidil (sait/sait.js). Hele või Tume.
// Ilma skriptita on leht hele ja töötab samuti.
(function () {
  var VOTI = 'seire-teema-2', juur = document.documentElement, NIMI = { soft: 'Hele', dark: 'Tume' };
  function loe() { try { return localStorage.getItem(VOTI); } catch (e) { return null; } }
  function kirjuta(v) { try { localStorage.setItem(VOTI, v); } catch (e) { /* privaatne aken */ } }
  juur.setAttribute('data-seire-teema', loe() === 'dark' ? 'dark' : 'soft');
  function nupp(n) {
    var t = juur.getAttribute('data-seire-teema'), j = t === 'dark' ? 'soft' : 'dark';
    var silt = 'Teema: ' + NIMI[t] + '. Vaheta: ' + NIMI[j];
    n.setAttribute('aria-label', silt); n.setAttribute('title', silt); n.setAttribute('data-t', t);
  }
  document.addEventListener('DOMContentLoaded', function () {
    var n = document.querySelector('.teema');
    if (!n) return;
    nupp(n);
    n.addEventListener('click', function () {
      var uus = juur.getAttribute('data-seire-teema') === 'dark' ? 'soft' : 'dark';
      juur.setAttribute('data-seire-teema', uus); kirjuta(uus); nupp(n);
    });
  });
})();
