// Avaleht „Paku ja vaata“ (26.12.2026). Kogu tekst on HTML-is; skript peidab vastuse, kuni lugeja on pakkunud, ja joonistab
// pildi. Klass „js“ pannakse html-elemendile kohe, et vastused enne pakkumist korraks ei vilguks.
document.documentElement.classList.add('js');
(function () {
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', algus); else algus();
  function $(i) { return document.getElementById(i); }
  function algus() { paku(); ylesanded(); mudelid(); }
  function rahulik() { return window.matchMedia('(prefers-reduced-motion: reduce)').matches; }

  // Küsimused: pakkumine liuguriga või pildil, siis päris arv samal pildil
  function paku() {
    var ala = $('paku'), read = Array.from(ala.querySelectorAll('.pk')), s = $('pk-s'), pilt = $('pk-pilt'), nupp = $('pk-n'), jata = $('pk-j');
    var INI = '<svg viewBox="0 0 20 30"><circle cx="10" cy="6" r="5"/><path d="M2 29V19a7 7 0 0 1 7-6h2a7 7 0 0 1 7 6v10z"/></svg>';
    var ASI = '<svg viewBox="0 0 20 30"><rect x="1" y="5" width="18" height="20" rx="3"/></svg>';
    var q = 0, vead = [], lahti = false;
    var viimane = function () { return q === read.length - 1; };
    var kiirus = function (v) { return v === 0 ? 'sama kiiresti' : Math.abs(v) + '% ' + (v < 0 ? 'aeglasemalt' : 'kiiremini'); };
    var onKiirus = function () { return read[q].hasAttribute('data-kiirus'); };
    var oige = function () { return Math.round(parseFloat(read[q].getAttribute('data-o'))); };

    function joonista(v) {
      if (onKiirus()) {
        var r = function (nimi, min, kl) { return '<div><p>' + nimi + '</p><div class="voist-r"><b class="' + kl + '" style="width:' + min / 1.5 + '%">' + min + ' min</b></div></div>'; };
        pilt.innerHTML = '<div class="voist">' + r('Näide: ilma tehisaruta kulub ülesandele', 100, '') + r('Sinu pakkumine tehisaruga', 100 - v, '')
          + (lahti ? r('Mõõdetud tehisaruga', 100 - oige(), 'o') : '') + '</div>';
        $('pk-selg').textContent = '100 minutit on näide, mitte katse tulemus.';
        return;
      }
      if (pilt.getAttribute('data-q') !== String(q) || !pilt.querySelector('.rahvas')) {
        pilt.innerHTML = '<div class="rahvas" aria-hidden="true">' + (read[q].hasAttribute('data-asi') ? ASI : INI).repeat(100) + '</div>';
        pilt.setAttribute('data-q', q);
      }
      var n = lahti ? oige() : v;
      Array.from(pilt.firstChild.children).forEach(function (x, i) {
        x.setAttribute('class', (i < n ? (lahti ? 'o' : 'p') : '') + (lahti && v > 0 && i === v - 1 ? ' piir' : ''));
      });
      $('pk-selg').innerHTML = lahti ? '<span><i></i>päris arv</span>' + (vead[q] === undefined ? '' : '<span><i class="piir"></i>sinu pakkumine</span>') : 'Võid pakkuda ka pildil.';
    }
    function muuda() {
      var v = +s.value, u = read[q].getAttribute('data-u');
      $('pk-v').textContent = onKiirus() ? kiirus(v) : v;
      $('pk-u').textContent = onKiirus() ? '' : u;
      $('pk-v').parentNode.classList.toggle('sona', onKiirus());
      s.setAttribute('aria-valuetext', onKiirus() ? kiirus(v) : v + ' ' + u);
      joonista(v);
    }
    function naita(i) {
      q = i; lahti = false; ala.classList.remove('vastatud');
      read.forEach(function (li, n) { li.classList.toggle('on', n === q); li.classList.remove('lahti'); });
      $('pk-nr').textContent = 'Paku ja vaata · ' + (q + 1) + '/' + read.length;
      s.min = onKiirus() ? -50 : 0; s.max = onKiirus() ? 50 : 100; s.value = onKiirus() ? 0 : 25;
      s.setAttribute('aria-label', 'Sinu pakkumine: ' + read[q].querySelector('h2').textContent);
      $('pk-vahe').textContent = ''; nupp.textContent = 'Näita päris arvu';
      jata.hidden = false; jata.textContent = viimane() ? 'Alusta uuesti' : 'Jäta vahele';
      muuda();
    }
    function ava() {
      var v = +s.value, o = oige(), d = Math.abs(v - o), t;
      lahti = true; vead[q] = d; ala.classList.add('vastatud'); read[q].classList.add('lahti');
      if (d === 0) t = 'Täpselt pihta.';
      else t = onKiirus() ? 'Pakkusid: ' + kiirus(v) + '.' : 'Pakkusid ' + v + ', päris arv on ' + (v < o ? 'suurem' : 'väiksem') + '.';
      var tehtud = vead.filter(function (x) { return x !== undefined; });
      if (viimane() && tehtud.length > 1) t += ' Kokku pakkusid ' + tehtud.length + ' korda ja eksisid keskmiselt ' + Math.round(tehtud.reduce(function (a, b) { return a + b; }, 0) / tehtud.length) + ' võrra.';
      $('pk-vahe').textContent = t;
      nupp.textContent = viimane() ? 'Vaata oma ametit' : 'Järgmine küsimus';
      jata.hidden = !viimane(); jata.textContent = 'Alusta uuesti';
      joonista(v);
    }
    function edasi() { if (viimane()) { vead = []; naita(0); } else naita(q + 1); }
    s.addEventListener('input', muuda);
    nupp.addEventListener('click', function () {
      if (!lahti) { ava(); return; }
      if (viimane()) $('ulesanded').scrollIntoView({ behavior: rahulik() ? 'auto' : 'smooth' }); else { edasi(); s.focus({ preventScroll: true }); }
    });
    jata.addEventListener('click', edasi);
    function osuta(ev) {
      var r = pilt.querySelector('.rahvas');
      if (lahti || !r || !r.contains(ev.target)) return;
      var b = r.getBoundingClientRect(), rida = Math.min(9, Math.max(0, Math.floor((ev.clientY - b.top) / b.height * 10)));
      s.value = rida * 10 + Math.min(10, Math.max(1, Math.ceil((ev.clientX - b.left) / b.width * 10)));
      muuda();
    }
    pilt.addEventListener('pointerdown', osuta);
    pilt.addEventListener('pointermove', function (ev) { if (ev.buttons) osuta(ev); });
    ala.querySelector('.pk-juht').hidden = false; ala.querySelector('.ava-parem').hidden = false;
    naita(0);
  }

  // Oma ameti ülesanded: kolm valikut, siis järjestus ILO hinnangu järgi
  function ylesanded() {
    var ala = $('ulesanded'), nupud = ala.querySelectorAll('[data-amet][aria-pressed]'), nupp = $('yl-nupp'), seis = $('yl-seis'), tul = $('yl-tulemus');
    var amet, read, vorreldud;
    var hinnang = function (li) { return parseFloat(li.getAttribute('data-h')); };
    var valitud = function () { return read.filter(function (li) { return li.getAttribute('aria-checked') === 'true'; }); };
    ala.querySelectorAll('.yl').forEach(function (ul) { ul.algne = Array.from(ul.children); });
    function vali(kood) {
      nupud.forEach(function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-amet') === kood); });
      ala.querySelectorAll('.yl-amet').forEach(function (d) { d.classList.toggle('on', d.getAttribute('data-amet') === kood); });
      amet = ala.querySelector('.yl-amet.on'); alusta();
    }
    function alusta() {
      var ul = amet.querySelector('.yl');
      vorreldud = false; tul.innerHTML = ''; amet.classList.remove('vorreldud'); read = ul.algne;
      ul.setAttribute('role', 'group'); ul.setAttribute('aria-label', amet.querySelector('h3').textContent + ': ülesanded');
      read.forEach(function (li) {
        ul.append(li); li.className = ''; li.setAttribute('role', 'checkbox'); li.setAttribute('tabindex', '0'); li.setAttribute('aria-checked', 'false');
        li.querySelector('.yl-t i').style.width = 0;
      });
      kiri();
    }
    function kiri() {
      var n = valitud().length;
      nupp.textContent = vorreldud ? 'Proovi uuesti' : 'Võrdle'; nupp.disabled = !vorreldud && n < 3;
      if (!vorreldud) seis.textContent = n < 3 ? 'Märgi veel ' + ['kolm ülesannet', 'kaks ülesannet', 'üks ülesanne'][n] + '.' : 'Kolm ülesannet on märgitud.';
    }
    function lylita(li) {
      if (vorreldud || !li) return;
      var on = li.getAttribute('aria-checked') === 'true';
      if (!on && valitud().length >= 3) { seis.textContent = 'Kolm on juba märgitud. Teise valimiseks võta üks märge ära.'; return; }
      li.setAttribute('aria-checked', !on); kiri();
    }
    function vordle() {
      var ul = amet.querySelector('.yl'), jrk = read.slice().sort(function (a, b) { return hinnang(b) - hinnang(a); }), piir = hinnang(jrk[2]);
      var enne = read.map(function (li) { return li.offsetTop; }), pihta = valitud().filter(function (li) { return hinnang(li) >= piir; }).length;
      vorreldud = true; amet.classList.add('vorreldud');
      jrk.forEach(function (li) { ul.append(li); });
      read.forEach(function (li, i) {
        li.classList.toggle('top', hinnang(li) >= piir); li.removeAttribute('tabindex'); li.setAttribute('aria-disabled', 'true');
        if (!rahulik() && li.animate) li.animate([{ transform: 'translateY(' + (enne[i] - li.offsetTop) + 'px)' }, { transform: 'none' }], { duration: 600, easing: 'ease-out' });
        li.querySelector('.yl-t i').style.width = hinnang(li) * 100 + '%';
      });
      seis.textContent = ['Ükski sinu valik ei ole ILO hinnangul kolme esimese seas.', 'Üks sinu valik on ILO hinnangul kolme esimese seas.',
        'Kaks sinu valikut on ILO hinnangul kolme esimese seas.', 'Kõik kolm valikut on ILO hinnangul kolme esimese seas.'][pihta];
      var nimi = function (li) { return li.querySelector('.yl-n').textContent; };
      tul.innerHTML = '<div class="yl-jar"><p><b>Siit tasub katsetamist alustada</b><span></span></p><p><b>Siin jääb inimese osa kõige suuremaks</b><span></span></p></div>';
      var v = tul.querySelectorAll('span');
      v[0].textContent = nimi(jrk[0]) + '. Hinnang on selles ametis kõige kõrgem.';
      v[1].textContent = nimi(jrk[jrk.length - 1]) + '. Hinnang on selles ametis kõige madalam.';
      kiri();
    }
    ala.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-amet][aria-pressed]');
      if (b) vali(b.getAttribute('data-amet')); else lylita(ev.target.closest('.yl-amet.on .yl li'));
    });
    ala.addEventListener('keydown', function (ev) {
      if ((ev.key === ' ' || ev.key === 'Enter') && ev.target.matches('.yl li')) { ev.preventDefault(); lylita(ev.target); }
    });
    nupp.addEventListener('click', function () { if (vorreldud) alusta(); else vordle(); });
    ala.querySelector('.yl-ametid').hidden = false; ala.querySelector('.yl-juht').hidden = false;
    vali(nupud[0].getAttribute('data-amet'));
  }

  // Mudelid ilmumise järjekorras: liugur või „Mängi“
  function mudelid() {
    var M = JSON.parse($('mp-andmed').textContent), s = $('mp-s'), nupp = $('mp-n'), kell = 0;
    var ruudud = $('mp-pilt').querySelectorAll('i b');
    function naita(i) {
      var m = M[i];
      s.value = i; s.setAttribute('aria-valuetext', m[0] + ', ' + m[1] + ': ' + m[3]);
      $('mp-v').textContent = m[3]; $('mp-k').textContent = m[0]; $('mp-a').textContent = m[1]; $('mp-l').textContent = m[4];
      ruudud.forEach(function (b, n) { b.style.width = Math.max(0, Math.min(1, m[2] - n)) * 100 + '%'; });
    }
    function seisa() { clearInterval(kell); kell = 0; nupp.textContent = nupp.getAttribute('data-algne'); }
    s.addEventListener('input', function () { seisa(); naita(+s.value); });
    nupp.addEventListener('click', function () {
      if (kell) { seisa(); return; }
      var i = 0; naita(0); nupp.textContent = 'Peata';
      kell = setInterval(function () { if (++i >= M.length) { seisa(); return; } naita(i); }, 750);
    });
    document.querySelector('.mp-juht').hidden = false;
  }
})();
