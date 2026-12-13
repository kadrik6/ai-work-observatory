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

// Ameti otsing lehel „Kas töö kaob?“ (Kadri „jah kõik“ 13.12.2026; päris saidil sait.js minuAmet). Lugeja kirjutab ameti
// nime ja näeb ILO astet, töötajate arvu, ametirühma hõive muutust ja koondajaid. Valik jääb aadressi (#amet-2411).
(function minuAmet() {
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', minuAmet); return; }
  var a = document.getElementById('ma-andmed');
  if (!a) return;
  var D = JSON.parse(a.textContent);
  var otsi = document.querySelector('.ma-otsi'), sis = document.getElementById('ma-sisend'),
      tul = document.getElementById('ma-tulemused'), kaart = document.getElementById('ma-kaart');
  otsi.hidden = false;
  var nf = function (x, k) {
    var o = x.toFixed(k || 0).split('.');
    return o[0].replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + (o[1] ? ',' + o[1] : '');
  };
  var el = function (id, html) { document.getElementById(id).innerHTML = html; };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  function vasted(q) {
    var leitud = [];
    for (var k = q.length; k >= Math.max(4, q.length - 3) && !leitud.length; k--) {
      var t = q.slice(0, k);
      leitud = D.ametid.filter(function (x) { return x[1].toLowerCase().indexOf(t) >= 0; });
    }
    return leitud;
  }
  function naita(kood, keri) {
    var r = D.ametid.filter(function (x) { return x[0] === kood; })[0];
    if (!r) return;
    var g = D.ryhmad[kood[0]], s = D.astmed[r[3]], avatud = ['1', '2', '3', '4'].indexOf(r[3]) >= 0;
    el('ma-nimi', esc(r[1]));
    kaart.querySelectorAll('.ma-sk li').forEach(function (li) { li.classList.toggle('on', li.getAttribute('data-a') === r[3]); });
    el('ma-aste', '<b>ILO hinnang: ' + esc(s.nimi) + '.</b> ' + (avatud
      ? 'Osa selle ameti ülesannetest on sellised, mida generatiivne tehisaru suudab teha või toetada. See ei ütle, kas töö kaob.'
      : 'Generatiivne tehisaru puudutab selle ameti ülesandeid vähe.') +
      ' Samas astmes töötab ' + nf(s.osa, 1) + '% Eesti töötajatest.');
    el('ma-tootajad', 'Eestis töötas selles ametis 2022. aasta oktoobris umbes <b>' + nf(r[2]) + ' inimest</b> (täistööajale taandatult).');
    el('ma-ryhm', 'Ametirühm <b>' + esc(g.nimi.toLowerCase()) + '</b>: hõive ' + esc(g.muutus) + ' (' + D.alus + '. aastal keskmiselt ' +
      nf(g.k0, 1) + ' tuhat, ' + esc(g.periood) + ' ' + nf(g.k1, 1) + ' tuhat).');
    var kk = D.koondajad.filter(function (k) { return k.isco.some(function (p) { return kood.indexOf(p) === 0; }); });
    var ff = [];
    kk.forEach(function (k) { k.firmad.forEach(function (f) { if (ff.indexOf(f) < 0) ff.push(f); }); });
    el('ma-koond', ff.length
      ? 'Seda liiki töökohti (' + esc(kk.map(function (k) { return k.liik; }).join(', ')) + ') on uudiste järgi koondanud: ' + esc(ff.join(', ')) + '. <a href="#koondamised">Koondamised</a>'
      : 'Kogutud koondamisuudistes pole seda liiki töökohti nimetatud. <a href="#koondamised">Koondamised</a>');
    var it = document.getElementById('ma-it');
    if (it) it.hidden = kood.indexOf('25') !== 0;
    document.getElementById('ma-link').href = '#amet-' + kood;
    kaart.hidden = false;
    if (location.hash !== '#amet-' + kood) history.replaceState(null, '', '#amet-' + kood);
    if (keri) kaart.scrollIntoView({ block: 'nearest' });
  }
  sis.addEventListener('input', function () {
    var q = sis.value.trim().toLowerCase();
    tul.innerHTML = '';
    if (q.length < 3) return;
    var leitud = vasted(q);
    if (!leitud.length) { tul.innerHTML = '<li class="allikas">Sellist ametit ei leidnud. Proovi lühemat sõna, näiteks „õpeta“ või „juh“.</li>'; return; }
    leitud.slice(0, 8).forEach(function (x) {
      var li = document.createElement('li'), b = document.createElement('button');
      b.type = 'button'; b.textContent = x[1];
      b.addEventListener('click', function () { naita(x[0], true); tul.innerHTML = ''; sis.value = x[1]; });
      li.appendChild(b); tul.appendChild(li);
    });
    if (leitud.length > 8) { var li = document.createElement('li'); li.className = 'allikas'; li.textContent = '… veel ' + (leitud.length - 8) + ' ametit, kirjuta täpsemalt'; tul.appendChild(li); }
  });
  sis.addEventListener('keydown', function (ev) {
    if (ev.key === 'Enter') { var b = tul.querySelector('button'); if (b) { ev.preventDefault(); b.click(); } }
  });
  var m = location.hash.match(/^#amet-(\d{4})$/);
  if (m) { naita(m[1], false); document.getElementById('minu-amet').scrollIntoView(); }
})();
