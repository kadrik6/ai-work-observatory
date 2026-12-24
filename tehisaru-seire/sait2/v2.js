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

// Jaotised, mis 23.12.2026 teisele lehele kolisid: vana link (suund.html#ametid) viib uude kohta. Sama loend on failis
// aadressid.py (KOLIS); server ankrut ei näe, seepärast teeb suunamise skript.
var KOLIS = {
  'too.html#tooandjad': 'liikuda.html#tooandjad',
  'too.html#it': 'liikuda.html#it',
  'suund.html#it': 'liikuda.html#it',
  'suund.html#ametid': 'liikuda.html#ametid',
  'suund.html#oskus': 'kasutus.html#pohjused',
  'index.html#suurus': 'ettevote.html#suurus',
  'kasutus.html#usaldus': 'kasutus.html#pohjused',
  'kasutus.html#ennustused': 'too.html#ennustused'
};
(function kolis() {
  if (!location.hash) return;
  var leht = location.pathname.split('/').pop().replace(/\.html$/, '') || 'index', uus = KOLIS[leht + '.html' + location.hash];
  if (uus) location.replace(uus);
})();

// Ameti otsing avalehel (13.12.2026; kuni 23.12.2026 ka lehel „Kas töö kaob?“). Lugeja kirjutab ameti
// nime ja näeb ILO astet ja töötajate arvu; kaardil on kolm plokki („Mida õppida?“, „Mis praegu toimub?“, „Kuhu liikuda?“),
// korraga on lahti üks. Valik jääb aadressi (#amet-2411/praegu), nii et tagasi-nupp ja jagatud link töötavad.
(function minuAmet() {
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', minuAmet); return; }
  var a = document.getElementById('ma-andmed');
  if (!a) {
    // Vana jagatud link too.html#amet-2411 (kuni 23.12.2026) avab sama kaardi avalehel
    if (/^#amet-\d{4}/.test(location.hash) && document.querySelector('.oma-amet')) location.replace('index.html' + location.hash);
    return;
  }
  var D = JSON.parse(a.textContent);
  var otsi = document.querySelector('.ma-otsi'), sis = document.getElementById('ma-sisend'),
      tul = document.getElementById('ma-tulemused'), kaart = document.getElementById('ma-kaart');
  var ylal = document.getElementById('ma-koht'), all_ = kaart.parentNode;
  otsi.hidden = false;
  // Valik ei keri lehte (15.12.2026: leht hüppas ja uuesti laadides algas keskelt). Otsingust valitud ameti kaart on kohe
  // otsingu all; redelilt või loendist valitud ameti kaart on jooniste all, kus lugeja parasjagu on (23.12.2026). Aadress muutub (ring „Ameti kaart töövooks“, 21.12.2026),
  // aga uuesti laadides lehte ei kerita: brauser taastab koha ise.
  var h2 = document.querySelector('#minu-amet > h2'), h2algne = h2 ? h2.innerHTML : '', h2q = h2 ? h2.querySelector('.q') : null;
  function pealkiri(html) { if (h2) h2.innerHTML = (h2q ? h2q.outerHTML : '') + html; }
  var JRK_A = ['4', '3', '2', '1', 'minimaalne', 'ei'];
  // „Kokk“ ja „Kokad“, „Tarkvaraarendaja“ ja „Tarkvaraarendajad“ on sama nimi ainsuses ja mitmuses (15.12.2026 kontroll:
  // kaart ütles nende kohta „statistika eraldi ei loenda“). Sama nimi = üks sõna, sama algus, vahe kuni kolm tähte.
  function samaNimi(a, b) {
    a = a.toLowerCase(); b = b.toLowerCase();
    if (a === b) return true;
    if (/\s/.test(a) || /\s/.test(b) || Math.abs(a.length - b.length) > 3) return false;
    var n = Math.min(a.length, b.length) - 2, i = 0;
    while (i < a.length && a.charAt(i) === b.charAt(i)) i++;
    return i >= Math.max(3, n);
  }
  var viimaneNoot = null;
  function esile(koodid, noot) {
    viimaneNoot = noot;
    document.querySelectorAll('.rd i[data-k]').forEach(function (i) { i.classList.toggle('on', !!koodid[i.getAttribute('data-k')]); });
    document.querySelectorAll('.rd-r').forEach(function (r) {
      var n = r.querySelector('.rd-noot'), on = r.querySelector('i.on');
      r.classList.toggle('on', !!on);
      if (!n) return;
      if (!noot || !on) { n.textContent = ''; n.style.paddingLeft = ''; n.classList.remove('par'); return; }
      var t = r.querySelector('.rd-t'), rr = r.querySelector('.rd-rada').getBoundingClientRect(), ir = on.getBoundingClientRect();
      var x = rr.width ? (ir.left + ir.width / 2 - rr.left) / rr.width * 100 : 0;
      n.textContent = '▲ ' + noot; n.classList.toggle('par', x > 55);
      n.style.paddingLeft = x > 55 ? '' : Math.max(0, x - 1) + '%'; n.style.paddingRight = x > 55 ? Math.max(0, 99 - x) + '%' : '';
    });
  }
  var nf = function (x, k) {
    var o = x.toFixed(k || 0).split('.');
    // neljakohaline arv jääb rühmitamata (1473), alates viiest numbrist tühikuga (15 166)
    var t = o[0].replace('-', '').length > 4 ? o[0].replace(/\B(?=(\d{3})+(?!\d))/g, ' ') : o[0];
    return t + (o[1] ? ',' + o[1] : '');
  };
  var el = function (id, html) { document.getElementById(id).innerHTML = html; };
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  // Otsing (14.12.2026: „projektijuht“ ei leidnud ja kolm tähte ei andnud midagi). Otsitakse ametiloendi nimedest
  // ja ESCO ametinimetustest (ametinimed.json, laaditakse esimesel kasutusel). Iga sõna peab leiduma; sõna algus on
  // eespool kui sõna keskel. Kui midagi ei leia, lühendatakse viimast sõna kuni kolme täheni (tüvi: „õpetaja“ → „õpeta“).
  var koik = D.ametid.map(function (x) { return { n: x[1].toLowerCase(), nimi: x[1], kood: x[0], fte: x[2] }; });
  var fte = {}; D.ametid.forEach(function (x) { fte[x[0]] = x[2]; });
  var nimi = {}; D.ametid.forEach(function (x) { nimi[x[0]] = x[1]; });
  var rida = {}; D.ametid.forEach(function (x) { rida[x[0]] = x; });
  var esco = null, ootel = [];
  function laeNimed(cb) {
    if (cb) { if (esco && esco.length) { cb(); return; } ootel.push(cb); }
    if (esco !== null || !window.fetch) return;
    esco = [];
    fetch('ametinimed.json').then(function (r) { return r.ok ? r.json() : []; }).then(function (nn) {
      esco = nn.map(function (x) { return { n: x[0], nimi: x[0], kood: x[1], fte: fte[x[1]] || 0, esco: true, occ: x[2] }; });
      if (sis.value.trim().length >= 3 && document.activeElement === sis) naitaValikud();
      ootel.splice(0).forEach(function (f) { f(); });
    }).catch(function () {});
  }
  // Kaardi andmed (oskused.json) laaditakse alles kaardi avamisel: ESCO põhioskused (otsus O2, 15.12.2026) ning plokkide
  // „Mis praegu toimub?“ ja „Kuhu liikuda?“ laused ja arvud (ring „Ameti kaart töövooks“, 21.12.2026).
  var osk = null, oskViga = !window.fetch, OSK_NAHT = 5, valitud = null, plokk = '';
  var VIGA = 'Andmeid ei õnnestunud laadida. Proovi lehte uuesti laadida.';
  function laeOsk() {
    if (osk !== null || oskViga) return;
    osk = false;
    fetch('oskused.json').then(function (r) { return r.ok ? r.json() : null; }).then(function (o) {
      if (o) osk = o; else oskViga = true;
      taida();
    }).catch(function () { oskViga = true; taida(); });
  }
  // 1. „Mida õppida?“: ESCO nime valikul selle ameti oskused, ametirühma valikul rühma ESCO ametite sagedasemad oskused.
  // Viis kummastki liigist, ülejäänud nupu taga. Tehisaru ja andmetega seotud oskused on failis ette järjestatud.
  function naitaOskusi(koik_) {
    var kood = valitud.kood, occ = valitud.occ, loend = document.getElementById('ma-oskused');
    var ll, alam, g = osk.g[kood];
    if (occ >= 0 && osk.a[occ]) { ll = osk.a[occ]; alam = 'ESCO põhioskused ametile „' + esc(valitud.silt) + '“.'; }
    else if (g) { ll = [g[0], g[1]]; alam = g[2] > 1 ? 'Sagedasemad põhioskused selle rühma ' + g[2] + ' ESCO ametis.' : 'Selle rühma ESCO ameti põhioskused.'; }
    else { loend.hidden = true; el('ma-osk-alam', 'ESCO-s ei ole selle ametirühma kohta ametikirjeldust, seega oskuste loendit siin ei ole.'); return; }
    var n = koik_ ? 999 : OSK_NAHT, ta = false;
    [['ma-osk-e', ll[0]], ['ma-osk-u', ll[1]]].forEach(function (p) {
      el(p[0], p[1].slice(0, n).map(function (i) { if (osk.s[i][2]) ta = true; return '<li>' + esc(osk.s[i][0]) + '</li>'; }).join(''));
      document.getElementById(p[0]).parentNode.hidden = !p[1].length;  // tühja veergu ei näidata (15.12.2026)
    });
    el('ma-osk-alam', alam + (ta ? ' Tehisaru ja andmetega seotud oskused on loendis ees.' : ''));
    var kokku = ll[0].length + ll[1].length, veel = document.getElementById('ma-osk-veel');
    veel.hidden = koik_ || (ll[0].length <= OSK_NAHT && ll[1].length <= OSK_NAHT);
    veel.textContent = 'Näita kõiki (' + kokku + ')';
    veel.onclick = function () { naitaOskusi(true); };
    loend.hidden = false;
  }
  // 2. „Mis praegu toimub?“: kuulutuste laused on ehituses valmis kirjutatud (kaart.kuulutused_valdkonniti), siin
  // valitakse ameti valdkond. Uudistest on kaardil ainult arv ja link uudiste lehe filtrile (otsus O3).
  function naitaPraegu() {
    var P = osk.p, kood = valitud.kood, vi = P.a[kood], v = vi >= 0 ? P.v[vi] : null;
    el('ma-pr-k', v ? v[1] : P.v.length ? 'Sellele ametile lähimas CV.ee valdkonnas viimasel mõõtmispäeval kuulutusi ei olnud.'
      : 'Töökuulutuste loendus ei ole praegu saadaval.');
    var tp = document.getElementById('ma-pr-t');
    tp.parentNode.hidden = !(v && v[2]); tp.innerHTML = v && v[2] ? v[2] : '';
    var t = P.ua[kood], u = t ? P.u[t] : null, koik_ = ' <a href="uudised.html">Vaata kõiki uudiseid</a>.';
    el('ma-pr-u', !u || u[1] === null
      ? 'Uudise juures on kirjas tegevusala, mitte amet, ja selle tööliigiga ei saa uudiseid siduda.' + koik_
      : !u[1] ? 'Viimase ' + P.paevi + ' päeva uudistest ei käi ükski valdkonna „' + esc(u[0]) + '“ kohta (seis ' + P.tana + ').' + koik_
        : 'Viimase ' + P.paevi + ' päeva uudistest käib <b>' + u[1] + '</b> valdkonna „' + esc(u[0]) + '“ kohta (seis ' + P.tana +
          '). <a href="uudised.html#ala-' + t + '">Vaata neid lehel „Uudised“</a>.');
  }
  // 3. „Kuhu liikuda?“: ametirühmad, mille ESCO põhioskused kattuvad valitud rühma omadega kõige rohkem (seire arvutus,
  // kaart.sarnased_ametid). Rea nimi on nupp, mis avab selle ameti kaardi sama plokiga.
  function naitaLiikuda() {
    var kood = valitud.kood, ll = osk.l[kood] || [], ul = document.getElementById('ma-li-read');
    ul.innerHTML = '';
    document.getElementById('ma-li-allikas').hidden = !ll.length;
    if (!ll.length) {
      el('ma-li-alam', osk.g[kood] ? 'Ühegi teise ametirühma ESCO põhioskused ei kattu selle rühma omadega nii palju, et seda siin näidata.'
        : 'ESCO-s ei ole selle ametirühma kohta ametikirjeldust, seega lähedasi ametirühmi ei saa arvutada.');
      return;
    }
    el('ma-li-alam', 'Ametirühmad, mille ESCO põhioskused kattuvad rühma „' + esc(nimi[kood]) + '“ omadega kõige rohkem. Arvutus on seire oma.');
    var pea = document.createElement('li'); pea.className = 'ma-li-pea'; pea.setAttribute('aria-hidden', 'true');
    ['Ametirühm', 'Oskuste kattuvus', 'Tehisaru', 'Laiema rühma hõive ' + osk.hp].forEach(function (t) { var sp = document.createElement('span'); sp.textContent = t; pea.appendChild(sp); });
    ul.appendChild(pea);
    ll.forEach(function (x) {
      var r = rida[x[0]];
      if (!r) return;
      var li = document.createElement('li'), b = document.createElement('button'), h = osk.h[x[0].slice(0, 2)];
      b.type = 'button'; b.textContent = r[1];
      // lahtri silt on sülearvutis veeru päises (ekraanilugejale jääb alles), telefonis lahtri ees
      var lahtrid = [['Oskuste kattuvus', x[1] + '%'], ['Tehisaru', LIHT[r[3]].replace(/^tehisaru /, '')],
        ['Laiema rühma hõive ' + osk.hp, h ? h[0] + ': ' + h[1] : 'andmeid ei ole']];
      b.addEventListener('click', function () {
        tul.innerHTML = ''; sulge(); sis.value = r[1]; naita(x[0], true);
        var pk = document.getElementById('ma-nimi'); if (pk.focus) pk.focus({ preventScroll: true });
      });
      li.appendChild(b);
      lahtrid.forEach(function (t) {
        var sp = document.createElement('span'), l = document.createElement('span');
        l.className = 'l'; l.textContent = t[0] + ' '; sp.appendChild(l); sp.appendChild(document.createTextNode(t[1])); li.appendChild(sp);
      });
      ul.appendChild(li);
    });
  }
  function taida() {
    if (!valitud) return;
    if (!osk) {
      var t = oskViga ? VIGA : 'Laadin andmeid …';
      el('ma-osk-alam', t); document.getElementById('ma-oskused').hidden = true;
      el('ma-pr-k', t); el('ma-pr-u', ''); document.getElementById('ma-pr-t').parentNode.hidden = true;
      el('ma-li-alam', t); el('ma-li-read', ''); document.getElementById('ma-li-allikas').hidden = true;
      return;
    }
    naitaOskusi(false); naitaPraegu(); naitaLiikuda();
  }
  // Kolm nuppu, üks plokk korraga (A1). Aadress: #amet-KOOD, ESCO nime korral #amet-KOOD-nimi, lahtise plokiga lõpus
  // /oppida, /praegu või /liikuda. Iga valik on brauseri ajaloos omaette samm.
  var PLOKID = ['oppida', 'praegu', 'liikuda'], pnupud = kaart.querySelectorAll('.ma-n[data-p]');
  var alla = document.getElementById('ma-alla');
  alla.addEventListener('click', function () {
    var rahulik = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    kaart.scrollIntoView({ behavior: rahulik ? 'auto' : 'smooth', block: 'start' });
  });
  // Kaardi koht: true = otsingu all, false = jooniste all. Otsingust valides on esimene plokk kohe lahti (klõps vähem).
  function koht(otsingust) {
    var p = otsingust ? ylal : all_;
    if (kaart.parentNode !== p) p.appendChild(kaart);
    alla.hidden = !!otsingust;
  }
  var AADRESS = /^#amet-(\d{4})(?:-([^\/]+))?(?:\/(oppida|praegu|liikuda))?$/;
  function aadress() {
    if (!valitud) return '';
    var r = rida[valitud.kood], silt = valitud.silt;
    return '#amet-' + valitud.kood + (silt && silt.toLowerCase() !== r[1].toLowerCase() ? '-' + encodeURIComponent(silt) : '') + (plokk ? '/' + plokk : '');
  }
  function kirjuta() {
    var h = aadress();
    if (!h || location.hash === h) return;
    try { history.pushState(null, '', h); } catch (err) { /* liivakast */ }
  }
  function avaPlokk(p, kirj) {
    plokk = PLOKID.indexOf(p) >= 0 ? p : '';
    pnupud.forEach(function (b) {
      var see = b.getAttribute('data-p') === plokk;
      b.setAttribute('aria-expanded', see ? 'true' : 'false');
      document.getElementById(b.getAttribute('aria-controls')).hidden = !see;
    });
    document.getElementById('ma-link').href = aadress() || '#minu-amet';
    if (kirj) kirjuta();
  }
  pnupud.forEach(function (b) {
    b.addEventListener('click', function () { var p = b.getAttribute('data-p'); avaPlokk(p === plokk ? '' : p, true); });
  });
  function skoor(n, sonad) {
    var s = 0;
    for (var i = 0; i < sonad.length; i++) {
      var k = n.indexOf(sonad[i]);
      if (k < 0) return 0;
      // sõna keskel ainult vähemalt neljatäheline osa: „raa“ ei leia „tarkvaraarendajat“, „juht“ leiab „projektijuhi“
      if (k > 0 && !/[\s,(\-\/]/.test(n.charAt(k - 1))) { k = sonad[i].length >= 4 ? k : n.indexOf(' ' + sonad[i]) + 1 || n.indexOf('-' + sonad[i]) + 1; if (k <= 0) return 0; }
      s += k === 0 ? 3 : /[\s,(\-\/]/.test(n.charAt(k - 1)) ? 2 : 1;
    }
    return s;
  }
  function vasted(q) {
    var sonad = q.split(/\s+/).filter(Boolean), viimane = sonad.pop(), hulk = koik.concat(esco || []), leitud = [];
    for (var k = viimane.length; k >= Math.min(3, viimane.length) && !leitud.length; k--) {
      var ss = sonad.concat([viimane.slice(0, k)]);
      leitud = hulk.map(function (o) { return [skoor(o.n, ss), o]; }).filter(function (a) { return a[0] > 0; });
    }
    leitud.sort(function (a, b) { return b[0] - a[0] || (a[1].esco ? 1 : 0) - (b[1].esco ? 1 : 0) || b[1].fte - a[1].fte || a[1].n.length - b[1].n.length; });
    var nahtud = {};
    return leitud.map(function (a) { return a[1]; }).filter(function (o) { var v = o.n + '|' + o.kood; if (nahtud[v]) return false; nahtud[v] = 1; return true; });
  }
  function naita(kood, kirj, silt, occ) {
    var r = D.ametid.filter(function (x) { return x[0] === kood; })[0];
    if (!r) return;
    var s = D.astmed[r[3]], avatud = ['1', '2', '3', '4'].indexOf(r[3]) >= 0;
    var eri = silt && !samaNimi(silt, r[1]), pealk = eri ? silt.charAt(0).toUpperCase() + silt.slice(1) : r[1];
    el('ma-nimi', '<span class="nm">' + esc(pealk) + '</span>' + (eri ? '<small>Statistikas kuulub rühma „' + esc(r[1]) + '“</small>' : ''));
    var yle = 0; JRK_A.slice(0, JRK_A.indexOf(r[3])).forEach(function (a) { yle += D.astmed[a].osa; });
    // Statistika loendab ametirühmi, mitte ametinimetusi (15.12.2026: „Professor 1 984“ oli kogu õppejõudude rühm)
    el('ma-tootajad', (eri
      ? 'Seda ametinimetust statistika eraldi ei loenda. Kogu rühmas töötab <b>umbes ' + nf(r[2]) + ' inimest</b> (oktoober 2022, täistööajale taandatult). '
      : '<b>Umbes ' + nf(r[2]) + ' inimest</b> (oktoober 2022, täistööajale taandatult). ') + (r[3] === '4'
      ? 'See on kõige avatum aste, kus töötab ' + nf(s.osa, 0) + '% Eesti palgatöötajatest.'
      : 'Sinu ametist avatumates ametites töötab ' + nf(yle, 0) + '% Eesti palgatöötajatest.'));
    // Pealkiri on üks lühike vastus; arvud ja rühma nimi on kaardil kohe selle all (23.12.2026: sama rühm oli kaks korda
    // ja kaart jäi sülearvutis esimesest ekraanist välja). Ametinimetuse puhul ütleb pealkiri, et hinnang on rühma kohta.
    pealkiri(esc(pealk) + ': <b>' + esc(LIHT[r[3]]) + '</b>' + (eri ? ' (hinnang ametirühmale)' : '') + '.');
    var kk_ = {}; kk_[kood] = 1; esile(kk_, eri ? 'Kogu rühm: ' + nf(r[2]) + ' inimest' : pealk + ', ' + nf(r[2]) + ' inimest');
    document.querySelectorAll('.ma-ryhmad button[data-t]').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
    var it = document.getElementById('ma-it');
    if (it) it.hidden = kood.indexOf('25') !== 0;
    // Mida õppida: kõige avatumale ametile (aste 3–4) kiht „Sinu rollis“, teistele „Kõigile“ (analüüsi soovitus, otsus O1)
    document.getElementById('ma-oppida').href = 'suund.html#' + (kood.indexOf('25') === 0 ? 'kiht-tehniline' : r[3] === '3' || r[3] === '4' ? 'kiht-roll' : 'kiht-koik');
    kaart.setAttribute('data-kood', kood);
    valitud = { kood: kood, silt: silt || null, occ: occ === undefined ? -1 : occ };
    laeOsk(); taida();
    // Link jätab alles ESCO nime (otsus O1) ja lahtise ploki: jagatud link avab sama kaardi sama vaatega
    document.getElementById('ma-link').href = aadress();
    kaart.hidden = false;
    if (kirj) kirjuta();
  }
  function nupp(o, alam) {
    var li = document.createElement('li'), b = document.createElement('button');
    b.type = 'button';
    var nm = document.createElement('span'); nm.className = 'nm'; nm.textContent = o.esco ? o.nimi.charAt(0).toUpperCase() + o.nimi.slice(1) : o.nimi; b.appendChild(nm);
    if (alam) { var sm = document.createElement('small'); sm.textContent = alam; b.appendChild(sm); }
    b.addEventListener('click', function () { var silt = o.silt || (o.esco ? o.nimi : null); koht(false); naita(o.kood, true, silt, o.occ); tul.innerHTML = ''; sis.value = silt ? silt.charAt(0).toUpperCase() + silt.slice(1) : b.firstChild.textContent; });
    li.appendChild(b); return li;
  }
  // Lihtsas keeles (15.12.2026: liiga palju teksti oli raske lugeda); ILO aste on kaardil
  var LIHT = { '4': 'tehisaru saab teha kõige rohkem ülesandeid', '3': 'tehisaru saab teha palju ülesandeid', '2': 'tehisaru saab teha osa ülesandeid',
    '1': 'tehisaru saab teha vähe ülesandeid', minimaalne: 'tehisaru puudutab üksikuid ülesandeid', ei: 'tehisaru ülesandeid ei puuduta' };
  function astmeSilt(kood) {
    var r = D.ametid.filter(function (x) { return x[0] === kood; })[0];
    return r ? LIHT[r[3]] + ' · ' + nf(r[2]) + ' töötajat' : '';
  }
  // 14.12.2026: „õpetaja“ andis pika segase loendi. Kui otsing leiab mitu ametit, näidatakse need ühe kimbuna:
  // kokku töötajaid, kui suur osa neist on avatud ametis, ja ametid kõige avatumast alates. Sama ameti ESCO nimed on üks rida.
  var JRK = { '4': 0, '3': 1, '2': 2, '1': 3, minimaalne: 4, ei: 5 };
  var AVATUD = { '1': 1, '2': 1, '3': 1, '4': 1 };
  function naitaVasted(koik_) {
    var q = sis.value.trim().toLowerCase();
    tul.innerHTML = '';
    if (q.length < 3) return;
    var leitud = vasted(q);
    if (!leitud.length) { tul.innerHTML = '<li class="allikas">Sellist ametit ei leidnud. Proovi lühemat sõna, näiteks „õpeta“ või „juht“, või vali ametirühm.</li>'; return; }
    var kood = {}, jarg = [];
    leitud.forEach(function (o) { if (!kood[o.kood]) { kood[o.kood] = o; jarg.push(o.kood); } });
    kaart.hidden = true; alla.hidden = true; esile(kood, null);
    if (jarg.length < 3) {
      jarg.forEach(function (k) { var o = kood[k]; tul.appendChild(nupp(o, o.esco ? 'ametirühm: ' + nimi[k] : astmeSilt(k))); });
      return;
    }
    // Avatud ametid (aste 4 → 1) on eespool, teised suuruse järgi; täpne nimevaste („projektijuht“) on alati esimene.
    var tapne = leitud.filter(function (o) { return o.n === q; }).map(function (o) { return o.kood; })[0];
    var aste = function (k) { return AVATUD[rida[k][3]] ? JRK[rida[k][3]] : 9; };
    jarg.sort(function (a, b) { return (b === tapne) - (a === tapne) || aste(a) - aste(b) || rida[b][2] - rida[a][2]; });
    var kokku = 0, av = 0, korge = 0;
    jarg.forEach(function (k) { var r = rida[k]; kokku += r[2]; if (AVATUD[r[3]]) av += r[2]; if (r[3] === '3' || r[3] === '4') korge += r[2]; });
    var pea = document.createElement('li'); pea.className = 'ma-kimp';
    pea.innerHTML = '<b>„' + esc(q) + '“: ' + jarg.length + ' ametit, umbes ' + nf(kokku) + ' töötajat.</b> ' +
      (!kokku ? '' : av ? nf(av / kokku * 100) + '% neist on ametis, kus tehisaru saab teha osa tööst. ' : 'Ükski neist ei ole tehisarule avatud amet. ') + 'Vali oma.';
    var riba = document.createElement('span'); riba.className = 'ma-kimp-riba'; riba.setAttribute('aria-hidden', 'true');
    ['4', '3', '2', '1', 'minimaalne', 'ei'].forEach(function (a) {
      var t = jarg.reduce(function (x, k) { return x + (rida[k][3] === a ? rida[k][2] : 0); }, 0);
      if (t && kokku) { var i = document.createElement('i'); i.setAttribute('data-a', a); i.style.width = (t / kokku * 100).toFixed(1) + '%'; i.title = D.astmed[a].nimi; riba.appendChild(i); }
    });
    pea.appendChild(riba); tul.appendChild(pea);
    var n = koik_ ? jarg.length : 8;
    jarg.slice(0, n).forEach(function (k) {
      var o = kood[k], li = nupp({ nimi: rida[k][1], kood: k, silt: o.esco ? o.nimi : null, occ: o.occ }, astmeSilt(k) + (o.esco ? ' · leitud nimega „' + o.nimi + '“' : ''));
      li.firstChild.setAttribute('data-a', rida[k][3]); tul.appendChild(li);
    });
    if (jarg.length > n) {
      var li = document.createElement('li'), b = document.createElement('button');
      b.type = 'button'; b.className = 'ma-veel'; b.textContent = 'Näita kõiki (' + jarg.length + ')';
      b.addEventListener('click', function () { naitaVasted(true); });
      li.appendChild(b); tul.appendChild(li);
    }
  }
  // Valikute loend (15.12.2026: „it should offer me the most relevant options starting from third letter … options
  // what to pick, not the results“). Kolmandast tähest pakub otsing kuni 8 ametinimetust: täpne nimi, siis nimed, mis
  // algavad kirjutatuga, siis sõna algus nime sees, siis liitsõna osa (vähemalt 4 tähte, „nõunik“ → „õigusnõunik“).
  // Kaart avaneb alles valikul. Kui nimed jagunevad mitme
  // ametirühma vahel, on loendi lõpus „Kõik vasted“, mis näitab rühmade kimbu. Avaliku sektori taseme („nõunik“,
  // „peaspetsialist“) puhul pakub loend valdkondi, sest ametirühm sõltub valdkonnast (lehed2.VALDKONNAD).
  var val = document.getElementById('ma-valikud'), MAXV = 8, aktiivne = -1, valikud = [], valdkonnadEes = false;
  var TASE = {}; (D.tasemed || []).forEach(function (t) { TASE[t] = 1; });
  function suurAlgus(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  // Järjestus (15.12.2026 kontroll: „õpetaja“ → „Õpetajaabid“, „müüja“ → „Müüja-vahetuseülem“, „autojuht“ →
  // „Autojuht-parameedik“). Klassid: täpne nimi; nimi algab kirjutatud sõnaga („Õpetaja (põhiharidus)“); sõna on
  // nimes eraldi („Isiklik autojuht“); nime algus; muu. Klassi sees on ees ametirühm, mille nimes on sama sõna, siis
  // suurem ametirühm (rohkem töötajaid), siis lühem nimi. Sidekriipsuga liitnimi („Arst-juht“) ei ole eraldi sõna.
  function eraldi(n, q, algus) {
    var k = n.indexOf(q);
    while (k >= 0) {
      var ees = k === 0 || (!algus && /[\s(,\/]/.test(n.charAt(k - 1))), j = n.charAt(k + q.length);
      if (ees && (!j || /[\s),\/]/.test(j))) return true;
      k = n.indexOf(q, k + 1);
    }
    return false;
  }
  // ametirühma nimes on sama sõna („müüja“ → „Poemüüjad“, „klienditeenindaja“ → „Infopunkti klienditeenindajad“)
  function ryhmas(kood, q) { var t = q.slice(0, -1); return t.length >= 4 && (nimi[kood] || '').toLowerCase().indexOf(t) >= 0 ? 1 : 0; }
  function jarjesta(q, leitud) {
    var ss = q.split(/\s+/).filter(Boolean);
    function klass(o) {
      if (o.n === q) return 0;
      if (eraldi(o.n, q, true)) return 1;
      if (eraldi(o.n, q)) return 2;
      if (o.n.indexOf(q) === 0) return 3;
      return 7 - Math.min(3, Math.round(skoor(o.n, ss) / ss.length));
    }
    return leitud.map(function (o) { return [klass(o), ryhmas(o.kood, q), o]; })
      .sort(function (a, b) { return a[0] - b[0] || b[1] - a[1] || b[2].fte - a[2].fte || a[2].n.length - b[2].n.length; })
      .map(function (a) { return a[2]; });
  }
  // taseme sõna nime lõpus või eraldi sõnana: „õigusnõunik“, „ministri nõunik“, „it-peaspetsialist“
  function taseOsa(q) {
    var sonad = q.split(/[\s\-]+/), viimane = sonad[sonad.length - 1];
    for (var t in TASE) { if (viimane === t || (viimane.length > t.length && viimane.slice(-t.length) === t)) return { t: t, ees: q.slice(0, q.length - t.length) }; }
    return null;
  }
  function valdkond(ees) {
    for (var i = 0; i < (D.valdkonnad || []).length; i++) {
      var v = D.valdkonnad[i];
      if (v[1].some(function (ty) { return ees.indexOf(ty) >= 0; })) return v;
    }
    return null;
  }
  function sulge() { val.hidden = true; val.innerHTML = ''; sis.setAttribute('aria-expanded', 'false'); sis.removeAttribute('aria-activedescendant'); aktiivne = -1; valikud = []; valdkonnadEes = false; }
  function tosta(i) {
    var oo = val.querySelectorAll('[role="option"]');
    if (!oo.length) return;
    aktiivne = (i + oo.length) % oo.length;
    oo.forEach(function (o, j) { o.setAttribute('aria-selected', j === aktiivne ? 'true' : 'false'); });
    sis.setAttribute('aria-activedescendant', oo[aktiivne].id);
    oo[aktiivne].scrollIntoView({ block: 'nearest' });
  }
  function vali(i) {
    var v = valikud[i];
    if (!v) return;
    sulge();
    if (v.koik) { naitaVasted(true); return; }
    if (v.tase) { sis.value = suurAlgus(v.tase); naitaValikud(); sis.focus(); return; }
    tul.innerHTML = '';
    sis.value = suurAlgus(v.silt);
    koht(true);
    naita(v.kood, false, v.silt.toLowerCase() === (nimi[v.kood] || '').toLowerCase() ? null : v.silt.toLowerCase(), v.occ);
    avaPlokk(plokk || 'oppida', true);
  }
  function lisa(v, alam) {
    var i = valikud.length, li = document.createElement('li');
    li.id = 'ma-v-' + i; li.setAttribute('role', 'option'); li.setAttribute('aria-selected', 'false');
    if (v.pea) { li.className = 'ma-v-pea'; li.removeAttribute('role'); li.removeAttribute('aria-selected'); li.removeAttribute('id'); li.textContent = v.pea; val.appendChild(li); return; }
    if (v.koik) li.className = 'ma-v-koik';
    var b = document.createElement('span'); b.className = 'ma-v-nimi'; b.textContent = v.koik ? v.koik : suurAlgus(v.silt); li.appendChild(b);
    if (alam) { var sm = document.createElement('small'); sm.textContent = alam; li.appendChild(sm); }
    li.addEventListener('mousedown', function (ev) { ev.preventDefault(); });
    li.addEventListener('click', function () { vali(i); });
    valikud.push(v); val.appendChild(li);
  }
  function naitaValikud() {
    var q = sis.value.trim().toLowerCase().replace(/\s+/g, ' ');
    sulge();
    if (q.length < 3) return;
    tul.innerHTML = '';
    var leitud = jarjesta(q, vasted(q)), nahtud = {}, koodid = {}, rkord = {}, n = 0;
    var ts = taseOsa(q), ees = ts ? ts.ees.replace(/[\s\-]+$/, '') : '', vk = ees ? valdkond(ees + '-') : null;
    var tapne = leitud.length && leitud[0].n === q, ainultTase = ts && !vk && TASE[q.split(' ').pop()] !== undefined;
    var max = ainultTase ? 5 : MAXV;
    // „nõu“, „peas“: kui kirjutatu on avaliku sektori taseme algus, pakub loend kõigepealt taset (valikul tulevad valdkonnad)
    var tugev = leitud.some(function (o) { return o.n === q || eraldi(o.n, q); });
    if (!ts && !tugev) Object.keys(TASE).filter(function (t) { return t !== q && t.indexOf(q) === 0; }).slice(0, 2).forEach(function (t) {
      lisa({ tase: t, silt: t }, 'avaliku sektori ametikoha tase · vali valdkond'); n++; nahtud[t] = 1;
    });
    if (vk && !tapne) {  // „õigusnõunik“, „IT-peaspetsialist“: lugeja enda nimi, valdkonna ametirühm
      lisa({ silt: q, kood: vk[2], occ: -1 }, 'valdkond ' + vk[0] + ' · ametirühm: ' + nimi[vk[2]]); n++; nahtud[q] = 1;
    }
    var nn = [];
    leitud.forEach(function (o) {
      koodid[o.kood] = 1;
      if (n >= max || nahtud[o.n] || (rkord[o.kood] >= 2 && o.n !== q)) return;
      if (valikud.concat(nn.map(function (x) { return x[0]; })).some(function (v) { return v.kood === o.kood && samaNimi(v.silt, o.n); })) return;
      nahtud[o.n] = 1; n++; rkord[o.kood] = (rkord[o.kood] || 0) + 1;
      nn.push([{ silt: o.nimi, kood: o.kood, occ: o.occ }, o.esco ? 'ametirühm: ' + nimi[o.kood] : astmeSilt(o.kood)]);
    });
    var kk = Object.keys(koodid).length;
    // Ainult tase („nõunik“, „ministri nõunik“): esimesena valdkonnavalik, sest ametirühm sõltub valdkonnast; ametinimed
    // tulevad selle järel (A5, 21.12.2026: enne olid ees viis juhuslikku ametinimetust ja valdkonnad jäid kerimise taha).
    if (ainultTase) {
      valdkonnadEes = true;
      lisa({ pea: 'Avalikus sektoris on „' + ts.t + '“ ametikoha tase. Vali oma valdkond:' });
      D.valdkonnad.forEach(function (v) { lisa({ silt: q + ' (' + v[0] + ')', kood: v[2], occ: -1 }, 'ametirühm: ' + nimi[v[2]]); });
      if (nn.length) lisa({ pea: 'Või vali ametinimetus:' });
    }
    nn.forEach(function (x) { lisa(x[0], x[1]); });
    if (kk >= 3) lisa({ koik: 'Kõik vasted: ' + kk + ' ametirühma', kood: null }, 'kokkuvõte töötajate arvu ja avatuse järgi');
    if (!valikud.length) {
      lisa({ pea: 'Sellist ametinimetust ei leidnud. Proovi lühemat sõna, näiteks „õpeta“ või „juht“, või vali ametirühm.' });
    }
    val.hidden = false; sis.setAttribute('aria-expanded', 'true');
  }
  function sulgeKaart() { kaart.hidden = true; alla.hidden = true; kaart.removeAttribute('data-kood'); valitud = null; if (h2) h2.innerHTML = h2algne; esile({}, null); }
  sis.addEventListener('focus', function () { laeNimed(); if (sis.value.trim().length >= 3 && val.hidden && kaart.hidden) naitaValikud(); });
  // Uus otsing peidab eelmise ameti kaardi, pealkirja ja esiletõstu (15.12.2026 kontroll: vana kaart jäi ekraanile)
  sis.addEventListener('input', function () {
    laeNimed();
    if (!kaart.hidden || kaart.getAttribute('data-kood')) sulgeKaart();
    naitaValikud();
  });
  sis.addEventListener('blur', function () { setTimeout(sulge, 150); });
  // Tööliigi valik (otsus O2, 15.12.2026): tööliigi ametid töötajate arvu järgi, 12 nähtaval, ülejäänud nupu taga
  var NAHT = 12;
  function naitaRyhm(t, koik_) {
    var T = D.tooliigid[t], kk = {};
    T.koodid.forEach(function (k) { kk[k] = 1; });
    var rr = D.ametid.filter(function (x) { return kk[x[0]]; });
    tul.innerHTML = '';
    var pea = document.createElement('li'); pea.className = 'ma-ryhm-pea';
    pea.innerHTML = '<b>' + esc(T.nimi) + '</b>: ' + rr.length + ' ametit, suurimad ees. Vali oma.';
    tul.appendChild(pea);
    rr.slice(0, koik_ ? rr.length : NAHT).forEach(function (x) { var li = nupp({ nimi: x[1], kood: x[0] }, astmeSilt(x[0])); li.firstChild.setAttribute('data-a', x[3]); tul.appendChild(li); });
    if (!koik_ && rr.length > NAHT) {
      var li = document.createElement('li'), b = document.createElement('button');
      b.type = 'button'; b.className = 'ma-veel'; b.textContent = 'Näita kõiki (' + rr.length + ')';
      b.addEventListener('click', function () { naitaRyhm(t, true); });
      li.appendChild(b); tul.appendChild(li);
    }
  }
  document.querySelectorAll('.ma-ryhmad button[data-t]').forEach(function (b) {
    b.setAttribute('aria-pressed', 'false');
    b.addEventListener('click', function () {
      var t = b.getAttribute('data-t'), T = D.tooliigid[t], kk = {};
      T.koodid.forEach(function (k) { kk[k] = 1; });
      sis.value = ''; sulge(); kaart.hidden = true; alla.hidden = true; naitaRyhm(t, false); esile(kk, null);
      document.querySelectorAll('.ma-ryhmad button[data-t]').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      pealkiri('Tööliigis „' + esc(T.nimi) + '“ on <b>' + nf(T.avatud, 0) + '% töötajatest</b> ametis, kus tehisaru saab teha osa tööst.');
    });
  });
  document.querySelectorAll('.rd i[data-k]').forEach(function (i) {
    i.addEventListener('click', function () { var k = i.getAttribute('data-k'); tul.innerHTML = ''; sulge(); sis.value = nimi[k] || ''; koht(false); naita(k, true); });
  });
  window.addEventListener('resize', function () { var k = kaart.hidden ? null : kaart.getAttribute('data-kood'); if (k) { var o = {}; o[k] = 1; esile(o, viimaneNoot); } });
  sis.addEventListener('keydown', function (ev) {
    if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
      if (val.hidden) naitaValikud();
      ev.preventDefault(); tosta(aktiivne + (ev.key === 'ArrowDown' ? 1 : -1));
    } else if (ev.key === 'Enter') {
      // valdkonnavaliku korral ei vali Enter esimest valdkonda pimesi, vaid tõstab selle esile
      if (!val.hidden && valikud.length) { ev.preventDefault(); if (aktiivne < 0 && valdkonnadEes) tosta(0); else vali(aktiivne >= 0 ? aktiivne : 0); }
    } else if (ev.key === 'Escape') { sulge(); }
  });
  // Aadressist avamine: esimesel laadimisel, tagasi- ja edasi-nupuga. Tagastab, kas aadressis oli amet.
  function aadressist() {
    var m = location.hash.match(AADRESS);
    if (!m || !rida[m[1]]) return null;
    var hs = null;
    try { hs = m[2] ? decodeURIComponent(m[2]).toLowerCase() : null; } catch (err) { hs = null; }
    sulge(); tul.innerHTML = '';
    if (kaart.hidden) koht(true);
    naita(m[1], false, hs); avaPlokk(m[3] || '', false);
    sis.value = hs ? suurAlgus(hs) : rida[m[1]][1];
    // ESCO nime oskused: nimede fail tuleb hiljem, kaart täieneb siis (kui lugeja pole vahepeal muud valinud)
    if (hs) laeNimed(function () {
      var o = esco.filter(function (x) { return x.n === hs && x.kood === m[1]; })[0];
      if (o && valitud && valitud.kood === m[1] && valitud.silt === hs && valitud.occ < 0) naita(m[1], false, hs, o.occ);
    });
    return m;
  }
  window.addEventListener('popstate', function () {
    if (aadressist()) return;
    // tühi aadress = seis enne ameti valikut; muu ankur (näiteks #koondamised) jätab kaardi alles
    if (!location.hash && !kaart.hidden) { sulgeKaart(); sis.value = ''; }
  });
  var m0 = aadressist();
  if (m0) {
    // Jagatud link: plokk jääb kleepuva päise alt nähtavale; kerib pärast seda, kui avalehe uks on avatud. Uuesti
    // laadides ja tagasi tulles ei kerita (15.12.2026: „uuesti laadides algas keskelt“), brauser taastab koha ise.
    var nav = window.performance && performance.getEntriesByType ? performance.getEntriesByType('navigation')[0] : null;
    if (!nav || (nav.type !== 'reload' && nav.type !== 'back_forward')) {
      var keri = function () {
        var sihtk = m0[3] ? kaart : document.getElementById('minu-amet'), pais = document.querySelector('.top');
        window.scrollTo(0, sihtk.getBoundingClientRect().top + window.scrollY - (pais ? pais.offsetHeight + 8 : 0));
      };
      setTimeout(keri, 0); window.addEventListener('load', keri);
    }
  }
})();

// Uudiste leht: kokkuvõte on kahel real ja klõps (või Enter) näitab kogu teksti; filter teema järgi; „Näita veel“.
// Aadressi #too, #suudab jne valib sama teema (vanad lingid uudised.html#teema töötavad edasi); #ala-it valib valdkonna.
// Valikureegel (22.12.2026): arhiivi read (data-tase="arhiiv") on peidus, kuni valik „Koos arhiiviga“ on sees;
// aadressi lõpp +arhiiv (või ainult #arhiiv) hoiab valiku alles ka lehe uuesti laadimisel ja jagatud lingis.
(function () {
  function uudised() {
  var ul = document.getElementById('u-loend');
  if (!ul) return;
  // Mõõdame alles siis, kui stiilid on laetud ja rida on nähtav (peidetud real pole kõrgust).
  var laetud = document.readyState === 'complete';
  function seadista(p) {
    if (!laetud || p.getAttribute('data-m') || !p.offsetParent) return;
    p.setAttribute('data-m', '1');
    p.classList.add('kinni');
    if (p.scrollHeight <= p.clientHeight + 2) { p.classList.remove('kinni'); return; }
    p.classList.add('voib');
    p.setAttribute('tabindex', '0');
    p.setAttribute('role', 'button');
    p.setAttribute('aria-expanded', 'false');
    p.setAttribute('title', 'Näita kogu kokkuvõtet');
    function vaheta() { var k = p.classList.toggle('kinni'); p.setAttribute('aria-expanded', k ? 'false' : 'true'); }
    p.addEventListener('click', vaheta);
    p.addEventListener('keydown', function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); vaheta(); } });
  }
  function nahtavad() { ul.querySelectorAll('li:not([hidden]) p.u-k').forEach(seadista); }
  if (!laetud) window.addEventListener('load', function () { laetud = true; nahtavad(); });
  var NAHA = parseInt(ul.getAttribute('data-naha'), 10) || 25, piir = NAHA, teema = '', ala = '', arh = false;
  var arhNupp = document.getElementById('u-arh'), tyhi = document.getElementById('u-tyhi'), uusim = document.getElementById('u-uusim');
  // Valdkonna filter (ameti kaardi link uudised.html#ala-it): rida näitab valdkonda ja nupp võtab filtri maha
  var alad = document.querySelectorAll('.u-ala[data-ala]');
  var nupud = document.querySelectorAll('.u-filter .u-f'), veel = document.getElementById('u-veel');
  function arhiiviga(sees) {
    arh = sees; piir = NAHA;
    // Teema, millel on ridu ainult arhiivis, ei jää valituks, kui arhiiv läheb kinni
    if (!arh && teema) { var b = document.querySelector('.u-filter .u-f[data-k="' + teema + '"]'); if (b && b.getAttribute('data-arh')) teema = ''; }
    naita(); kirjuta();
  }
  function naita() {
    var n = 0, kokku = 0, arhiivis = 0;
    ul.querySelectorAll('li').forEach(function (li) {
      var sobib = (!teema || li.getAttribute('data-k') === teema) &&
        (!ala || (' ' + (li.getAttribute('data-ala') || '') + ' ').indexOf(' ' + ala + ' ') >= 0);
      if (sobib && !arh && li.getAttribute('data-tase') === 'arhiiv') { arhiivis++; sobib = false; }
      if (sobib) kokku++;
      li.hidden = !(sobib && n++ < piir);
    });
    nupud.forEach(function (b) {
      // Ainult arhiivis ridu omav teema hoiab oma koha (nähtamatuna), et rida valiku lülitamisel ei nihkuks.
      // Kui selline teema on valitud lingi kaudu (uudised.html#suund), on nupp näha, et valik oleks arusaadav.
      if (b.getAttribute('data-arh')) {
        var naha = arh || b.getAttribute('data-k') === teema;
        b.style.visibility = naha ? '' : 'hidden'; b.disabled = !naha;
      }
      b.setAttribute('aria-pressed', b.getAttribute('data-k') === teema ? 'true' : 'false');
    });
    alad.forEach(function (p) {
      p.hidden = p.getAttribute('data-ala') !== ala;
      var lisa = p.querySelector('.u-arh-lisa');
      if (lisa) lisa.hidden = !arh;
    });
    if (arhNupp) arhNupp.checked = arh;
    // Pealkirja „uusim“ kuupäev käib sama loendi kohta, mis parajasti näha on (valitud uudised või koos arhiiviga)
    if (uusim) uusim.textContent = uusim.getAttribute(arh ? 'data-arh' : 'data-valik');
    if (tyhi) {
      tyhi.hidden = kokku > 0;
      tyhi.textContent = kokku ? '' : arh ? 'Selle valikuga uudiseid ei ole.' : 'Selle valikuga uudiseid loendis ei ole.';
      if (!kokku && arhiivis && arhNupp) {
        tyhi.appendChild(document.createTextNode(' Arhiivis on neid ' + arhiivis + '. '));
        var nb = document.createElement('button');
        nb.type = 'button'; nb.textContent = 'Näita koos arhiiviga';
        nb.addEventListener('click', function () { arhiiviga(true); });
        tyhi.appendChild(nb);
      }
    }
    var jaak = Math.max(0, kokku - piir);
    veel.parentNode.hidden = !jaak;
    veel.textContent = 'Näita veel (' + jaak + ')';
    nahtavad();
  }
  nupud.forEach(function (b) {
    b.addEventListener('click', function () {
      teema = b.getAttribute('data-k'); piir = NAHA; naita(); kirjuta();
    });
  });
  function kirjuta() {
    var h = ala ? 'ala-' + ala + (teema ? '/' + teema : '') : teema;
    if (arh) h = h ? h + '+arhiiv' : 'arhiiv';
    try { history.replaceState(null, '', h ? '#' + h : location.pathname); } catch (err) { /* sandbox */ }
  }
  if (arhNupp) arhNupp.addEventListener('change', function () { arhiiviga(arhNupp.checked); });
  alad.forEach(function (p) {
    var x = p.querySelector('button');
    if (x) x.addEventListener('click', function () { ala = ''; piir = NAHA; naita(); kirjuta(); });
  });
  veel.addEventListener('click', function () { piir += NAHA; naita(); });
  var h = location.hash.slice(1), am = h.match(/^(?:(.*)\+)?arhiiv$/);
  if (am) { arh = !!arhNupp; h = am[1] || ''; }
  var hm = h.match(/^ala-([a-z]+)(?:\/([a-z]+))?$/);
  if (hm) { if (document.querySelector('.u-ala[data-ala="' + hm[1] + '"]')) ala = hm[1]; h = hm[2] || ''; }
  if (h && document.querySelector('.u-filter .u-f[data-k="' + h + '"]')) teema = h;
  naita();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', uudised); else uudised();
})();

// Avalehe kaks ust (eelvaade O1+O2, 15.12.2026): töötajana või ettevõtjana. Ilma skriptita on mõlemad paneelid lahti.
// Aadressi lõpp #ettevotja avab teise ukse; ameti link (#amet-…) jääb töötaja uksele.
(function uksed() {
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', uksed); return; }
  var nupud = document.querySelectorAll('.uksed button[data-uks]');
  if (!nupud.length) return;
  function ava(u, kirjuta) {
    nupud.forEach(function (b) {
      var see = b.getAttribute('data-uks') === u;
      b.setAttribute('aria-pressed', see ? 'true' : 'false');
      document.getElementById(b.getAttribute('aria-controls')).hidden = !see;
    });
    if (kirjuta && history.replaceState) history.replaceState(null, '', u === 'ettevotja' ? '#ettevotja' : location.pathname + location.search);
  }
  nupud.forEach(function (b) { b.addEventListener('click', function () { ava(b.getAttribute('data-uks'), true); }); });
  // Uksed on lehe allosas (24.12.2026): peidetud paneelini link ise ei keri, seepärast avab ja kerib skript
  function lingist() {
    ava('ettevotja', false);
    var pais = document.querySelector('.top'), rida = document.querySelector('.uksed');
    window.scrollTo(0, rida.getBoundingClientRect().top + window.scrollY - (pais ? pais.offsetHeight + 8 : 0));
  }
  ava(location.hash === '#ettevotja' ? 'ettevotja' : 'tootaja', false);
  if (location.hash === '#ettevotja') setTimeout(lingist, 0);
  document.querySelectorAll('.kohe a').forEach(function (a) {
    a.addEventListener('click', function (ev) {
      if (a.getAttribute('href') !== '#ettevotja') { ava('tootaja', false); return; }
      ev.preventDefault(); if (history.pushState) history.pushState(null, '', '#ettevotja'); lingist();
    });
  });
})();

// Ettevõtja uks: tegevusala ja suuruse valik, kaks lauset (sama loogika mis töölaua sait.js-is; töölaud v2.js-i ei laadi).
(function minuAla() {
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', minuAla); return; }
  var a = document.getElementById('ev-andmed');
  if (!a) return;
  // Joonise rida on valik (15.12.2026: „we should add some kind of visualization as well as we do under roles“):
  // klõps valib tegevusala või suuruse, teine klõps tühistab. Vastus on pealkirjas, esiletõst joonisel.
  var D = JSON.parse(a.textContent), ala = '', suur = '';
  var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
  // üks komakoht nagu Statistikaameti tabelis ja kasutuse lehel (keeletoimetus 16.12.2026: 34% ja 34,1% sama numbri kohta)
  var nf0 = function (x) { return x.toFixed(1).replace('.', ','); };
  var h2 = document.querySelector('#ettevotja > h2'), h2algne = h2 ? h2.innerHTML : '', h2q = h2 ? h2.querySelector('.q') : null;
  var nupud = document.querySelectorAll('#ettevotja .ev-r');
  function naita() {
    nupud.forEach(function (b) {
      var on = (b.hasAttribute('data-ala') && b.getAttribute('data-ala') === ala) || (b.hasAttribute('data-suurus') && b.getAttribute('data-suurus') === suur);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    if (!h2) return;
    var x = ala ? D.alad[ala] : null, y = suur ? D.suurus[suur] : null;
    if (!x && !y) { h2.innerHTML = h2algne; return; }
    // tegevusala ja suuruse koosmõju andmetes ei ole: kaks eraldi numbrit, suurus „kõigist“
    var t = x ? 'Alal „' + esc(x[0]) + '“ kasutas tehisaru <b>' + nf0(x[1]) + '% ettevõtetest</b>' : '';
    if (y) t += (x ? ', kõigist ' : 'Kõigist ') + 'ettevõtetest, kus on ' + esc(y[0]) + ', ' + (x ? nf0(y[1]) + '%' : '<b>' + nf0(y[1]) + '%</b>');
    h2.innerHTML = (h2q ? h2q.outerHTML : '') + t + '. Kõigis ettevõtetes ' + nf0(D.kokku) + '%.';
  }
  nupud.forEach(function (b) {
    b.addEventListener('click', function () {
      var g = b.getAttribute('data-ala'), s0 = b.getAttribute('data-suurus');
      if (g !== null) ala = ala === g ? '' : g;
      if (s0 !== null) suur = suur === s0 ? '' : s0;
      naita();
    });
  });
})();

// Ettevõtete suurus ja ühe inimese firmad (15.12.2026: „how many one-person companies … raising a lot of profit“):
// rida on valik, vastuse lause tuleb ehitusest (es-andmed), teine klõps taastab algse pealkirja.
(function suurus() {
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', suurus); return; }
  var a = document.getElementById('es-andmed');
  if (!a) return;
  var H = JSON.parse(a.textContent).h, valik = '';
  var h2 = document.querySelector('#suurus > h2'), h2algne = h2 ? h2.innerHTML : '', h2q = h2 ? h2.querySelector('.q') : null;
  var nupud = document.querySelectorAll('#suurus .es-r');
  nupud.forEach(function (b) {
    b.addEventListener('click', function () {
      var k = b.getAttribute('data-es');
      valik = valik === k ? '' : k;
      nupud.forEach(function (c) { c.setAttribute('aria-pressed', c.getAttribute('data-es') === valik ? 'true' : 'false'); });
      if (h2) h2.innerHTML = valik && H[valik] ? (h2q ? h2q.outerHTML : '') + H[valik] : h2algne;
    });
  });
})();
