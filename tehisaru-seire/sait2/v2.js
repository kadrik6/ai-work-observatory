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
  // Valik ei keri lehte ega muuda aadressi (15.12.2026: leht hüppas ja uuesti laadides algas keskelt). Valiku tulemus
  // on kohe näha pealkirjas ja redelil; ametite loend ja kaart on nende all.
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
  // ESCO põhioskused (otsus O2, 15.12.2026): oskused.json laaditakse alles kaardi avamisel. ESCO nime valikul on selle
  // ameti oskused, ametirühma valikul rühma ESCO ametite sagedasemad oskused. Viis kummastki liigist, ülejäänud nupu taga.
  var osk = null, OSK_NAHT = 5;
  function naitaOskusi(kood, occ, silt, koik_) {
    var plokk = document.getElementById('ma-oskused');
    if (!osk) { plokk.hidden = true; if (window.fetch && osk === null) { osk = false; fetch('oskused.json').then(function (r) { return r.ok ? r.json() : null; }).then(function (o) { osk = o; if (o && kaart.getAttribute('data-kood') === kood) naitaOskusi(kood, occ, silt); }).catch(function () {}); } return; }
    var ll, alam, g = osk.g[kood];
    if (occ >= 0 && osk.a[occ]) { ll = osk.a[occ]; alam = 'ESCO põhioskused ametile „' + esc(silt) + '“.'; }
    else if (g) { ll = [g[0], g[1]]; alam = g[2] > 1 ? 'Sagedasemad põhioskused selle rühma ' + g[2] + ' ESCO ametis.' : 'Selle rühma ESCO ameti põhioskused.'; }
    else { plokk.hidden = true; return; }
    el('ma-osk-alam', alam);
    var n = koik_ ? 999 : OSK_NAHT;
    [['ma-osk-e', ll[0]], ['ma-osk-u', ll[1]]].forEach(function (p) {
      el(p[0], p[1].slice(0, n).map(function (i) { return '<li>' + esc(osk.s[i][0]) + '</li>'; }).join(''));
      document.getElementById(p[0]).parentNode.hidden = !p[1].length;  // tühja veergu ei näidata (15.12.2026)
    });
    var kokku = ll[0].length + ll[1].length, veel = document.getElementById('ma-osk-veel');
    veel.hidden = koik_ || (ll[0].length <= OSK_NAHT && ll[1].length <= OSK_NAHT);
    veel.textContent = 'Näita kõiki (' + kokku + ')';
    veel.onclick = function () { naitaOskusi(kood, occ, silt, true); };
    plokk.hidden = false;
  }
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
  function naita(kood, keri, silt, occ) {
    var r = D.ametid.filter(function (x) { return x[0] === kood; })[0];
    if (!r) return;
    var s = D.astmed[r[3]], avatud = ['1', '2', '3', '4'].indexOf(r[3]) >= 0;
    var eri = silt && !samaNimi(silt, r[1]), pealk = eri ? silt.charAt(0).toUpperCase() + silt.slice(1) : r[1];
    el('ma-nimi', eri ? esc(pealk) + '<small>Statistikas kuulub rühma „' + esc(r[1]) + '“</small>' : esc(r[1]));
    // Statistika loendab ametirühmi, mitte ametinimetusi (15.12.2026: „Professor 1 984“ oli kogu õppejõudude rühm)
    el('ma-tootajad', eri
      ? 'Seda ametinimetust statistika eraldi ei loenda. Kogu rühmas töötab <b>umbes ' + nf(r[2]) + ' inimest</b> (oktoober 2022, täistööajale taandatult).'
      : '<b>Umbes ' + nf(r[2]) + ' inimest</b> (oktoober 2022, täistööajale taandatult).');
    var yle = 0; JRK_A.slice(0, JRK_A.indexOf(r[3])).forEach(function (a) { yle += D.astmed[a].osa; });
    // Ametinimetus, mida statistika eraldi ei loenda (15.12.2026: „professor … pea 2000 inimest on eksitav, ta on
    // väga väike osa õppejõudude grupist“): pealkiri ja joonise märge räägivad rühmast, arv on rühma arv.
    pealkiri((eri ? esc(pealk) + ' kuulub rühma „' + esc(r[1]) + '“. Selles rühmas ' : esc(pealk) + ': ') + '<b>' + esc(LIHT[r[3]]) + '</b>. ' + (r[3] === '4'
      ? 'See on kõige avatum aste, kus töötab ' + nf(s.osa, 0) + '% Eesti töötajatest.'
      : 'Avatumas ametis töötab ' + nf(yle, 0) + '% Eesti töötajatest.'));
    var kk_ = {}; kk_[kood] = 1; esile(kk_, eri ? 'Kogu rühm: ' + nf(r[2]) + ' inimest' : pealk + ', ' + nf(r[2]) + ' inimest');
    document.querySelectorAll('.ma-ryhmad button[data-t]').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
    var it = document.getElementById('ma-it');
    if (it) it.hidden = kood.indexOf('25') !== 0;
    // Mida õppida: kõige avatumale ametile (aste 3–4) kiht „Sinu rollis“, teistele „Kõigile“ (analüüsi soovitus, otsus O1)
    document.getElementById('ma-oppida').href = 'suund.html#' + (kood.indexOf('25') === 0 ? 'kiht-tehniline' : r[3] === '3' || r[3] === '4' ? 'kiht-roll' : 'kiht-koik');
    kaart.setAttribute('data-kood', kood);
    naitaOskusi(kood, occ === undefined ? -1 : occ, silt);
    // Link jätab alles ka ESCO nime (otsus O1): jagatud link avab sama kaardi sama nimega
    var h = '#amet-' + kood + (silt && silt.toLowerCase() !== r[1].toLowerCase() ? '-' + encodeURIComponent(silt) : '');
    document.getElementById('ma-link').href = h;
    kaart.hidden = false;

  }
  function nupp(o, alam) {
    var li = document.createElement('li'), b = document.createElement('button');
    b.type = 'button';
    var nm = document.createElement('span'); nm.className = 'nm'; nm.textContent = o.esco ? o.nimi.charAt(0).toUpperCase() + o.nimi.slice(1) : o.nimi; b.appendChild(nm);
    if (alam) { var sm = document.createElement('small'); sm.textContent = alam; b.appendChild(sm); }
    b.addEventListener('click', function () { var silt = o.silt || (o.esco ? o.nimi : null); naita(o.kood, true, silt, o.occ); tul.innerHTML = ''; sis.value = silt ? silt.charAt(0).toUpperCase() + silt.slice(1) : b.firstChild.textContent; });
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
  var rida = {}; D.ametid.forEach(function (x) { rida[x[0]] = x; });
  function naitaVasted(koik_) {
    var q = sis.value.trim().toLowerCase();
    tul.innerHTML = '';
    if (q.length < 3) return;
    var leitud = vasted(q);
    if (!leitud.length) { tul.innerHTML = '<li class="allikas">Sellist ametit ei leidnud. Proovi lühemat sõna, näiteks „õpeta“ või „juht“, või vali ametirühm.</li>'; return; }
    var kood = {}, jarg = [];
    leitud.forEach(function (o) { if (!kood[o.kood]) { kood[o.kood] = o; jarg.push(o.kood); } });
    kaart.hidden = true; esile(kood, null);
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
  var val = document.getElementById('ma-valikud'), MAXV = 8, aktiivne = -1, valikud = [];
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
  function sulge() { val.hidden = true; val.innerHTML = ''; sis.setAttribute('aria-expanded', 'false'); sis.removeAttribute('aria-activedescendant'); aktiivne = -1; valikud = []; }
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
    naita(v.kood, true, v.silt.toLowerCase() === (nimi[v.kood] || '').toLowerCase() ? null : v.silt.toLowerCase(), v.occ);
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
    leitud.forEach(function (o) {
      koodid[o.kood] = 1;
      if (n >= max || nahtud[o.n] || (rkord[o.kood] >= 2 && o.n !== q)) return;
      if (valikud.some(function (v) { return v.kood === o.kood && samaNimi(v.silt, o.n); })) return;
      nahtud[o.n] = 1; n++; rkord[o.kood] = (rkord[o.kood] || 0) + 1;
      lisa({ silt: o.nimi, kood: o.kood, occ: o.occ }, o.esco ? 'ametirühm: ' + nimi[o.kood] : astmeSilt(o.kood));
    });
    var kk = Object.keys(koodid).length;
    if (ainultTase) {  // ainult tase või „ministri nõunik“: vali valdkond
      lisa({ pea: 'Avalikus sektoris on „' + ts.t + '“ ametikoha tase. Vali oma valdkond:' });
      D.valdkonnad.forEach(function (v) { lisa({ silt: q + ' (' + v[0] + ')', kood: v[2], occ: -1 }, 'ametirühm: ' + nimi[v[2]]); });
    }
    if (kk >= 3) lisa({ koik: 'Kõik vasted: ' + kk + ' ametirühma', kood: null }, 'kokkuvõte töötajate arvu ja avatuse järgi');
    if (!valikud.length) {
      lisa({ pea: 'Sellist ametinimetust ei leidnud. Proovi lühemat sõna, näiteks „õpeta“ või „juht“, või vali ametirühm.' });
    }
    val.hidden = false; sis.setAttribute('aria-expanded', 'true');
  }
  sis.addEventListener('focus', function () { laeNimed(); if (sis.value.trim().length >= 3 && val.hidden && kaart.hidden) naitaValikud(); });
  // Uus otsing peidab eelmise ameti kaardi, pealkirja ja esiletõstu (15.12.2026 kontroll: vana kaart jäi ekraanile)
  sis.addEventListener('input', function () {
    laeNimed();
    if (!kaart.hidden || kaart.getAttribute('data-kood')) { kaart.hidden = true; kaart.removeAttribute('data-kood'); if (h2) h2.innerHTML = h2algne; esile({}, null); }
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
      sis.value = ''; sulge(); kaart.hidden = true; naitaRyhm(t, false); esile(kk, null);
      document.querySelectorAll('.ma-ryhmad button[data-t]').forEach(function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      pealkiri('Tööliigis „' + esc(T.nimi) + '“ on <b>' + nf(T.avatud, 0) + '% töötajatest</b> ametis, kus tehisaru saab teha osa tööst.');
    });
  });
  document.querySelectorAll('.rd i[data-k]').forEach(function (i) {
    i.addEventListener('click', function () { var k = i.getAttribute('data-k'); tul.innerHTML = ''; sulge(); sis.value = nimi[k] || ''; naita(k, false); });
  });
  window.addEventListener('resize', function () { var k = kaart.hidden ? null : kaart.getAttribute('data-kood'); if (k) { var o = {}; o[k] = 1; esile(o, viimaneNoot); } });
  sis.addEventListener('keydown', function (ev) {
    if (ev.key === 'ArrowDown' || ev.key === 'ArrowUp') {
      if (val.hidden) naitaValikud();
      ev.preventDefault(); tosta(aktiivne + (ev.key === 'ArrowDown' ? 1 : -1));
    } else if (ev.key === 'Enter') {
      if (!val.hidden && valikud.length) { ev.preventDefault(); vali(aktiivne >= 0 ? aktiivne : 0); }
    } else if (ev.key === 'Escape') { sulge(); }
  });
  var m = location.hash.match(/^#amet-(\d{4})(?:-(.+))?$/);
  if (m) {
    var hs = null;
    try { hs = m[2] ? decodeURIComponent(m[2]).toLowerCase() : null; } catch (err) { hs = null; }
    naita(m[1], false, hs);
    // jagatud link: plokk jääb kleepuva päise alt nähtavale; kerib pärast seda, kui avalehe uks on avatud
    var keri = function () {
      var sihtk = document.getElementById('minu-amet'), pais = document.querySelector('.top');
      window.scrollTo(0, sihtk.getBoundingClientRect().top + window.scrollY - (pais ? pais.offsetHeight + 8 : 0));
    };
    setTimeout(keri, 0); window.addEventListener('load', keri);
    if (hs) laeNimed(function () { var o = esco.filter(function (x) { return x.n === hs && x.kood === m[1]; })[0]; if (o) naita(m[1], false, hs, o.occ); });
  }
})();

// Uudiste leht: kokkuvõte on kahel real ja klõps (või Enter) näitab kogu teksti; filter teema järgi; „Näita veel“.
// Aadressi #too, #suudab jne valib sama teema (vanad lingid uudised.html#teema töötavad edasi).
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
  var NAHA = parseInt(ul.getAttribute('data-naha'), 10) || 25, piir = NAHA, teema = '';
  var nupud = document.querySelectorAll('.u-filter .u-f'), veel = document.getElementById('u-veel');
  function naita() {
    var n = 0, kokku = 0;
    ul.querySelectorAll('li').forEach(function (li) {
      var sobib = !teema || li.getAttribute('data-k') === teema;
      if (sobib) kokku++;
      li.hidden = !(sobib && n++ < piir);
    });
    nupud.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-k') === teema ? 'true' : 'false'); });
    var jaak = Math.max(0, kokku - piir);
    veel.parentNode.hidden = !jaak;
    veel.textContent = 'Näita veel (' + jaak + ')';
    nahtavad();
  }
  nupud.forEach(function (b) {
    b.addEventListener('click', function () {
      teema = b.getAttribute('data-k'); piir = NAHA; naita();
      try { history.replaceState(null, '', teema ? '#' + teema : location.pathname); } catch (err) { /* sandbox */ }
    });
  });
  veel.addEventListener('click', function () { piir += NAHA; naita(); });
  var h = location.hash.slice(1);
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
  ava(location.hash === '#ettevotja' ? 'ettevotja' : 'tootaja', false);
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
