
/* Корзина и избранное предпросмотра. Данные лежат в браузере (localStorage),
   на сервер ничего не уходит. Настоящая корзина появится в новой версии сайта. */
(function () {
  var KEY_CART = 'dp_cart', KEY_FAV = 'dp_fav';
  var read = function (k) { try { return JSON.parse(localStorage.getItem(k)) || []; }
                            catch (e) { return []; } };
  var save = function (k, v) { localStorage.setItem(k, JSON.stringify(v)); render(); };
  var money = function (n) {
    return String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ') + ' р.';
  };

  function dataOf(el) {
    var host = el.closest('.dp-card, .dp-product');
    if (!host) return null;
    var size = host.dataset.size || '';
    if (host.classList.contains('dp-product')) {
      var on = host.querySelector('.dp-opt.is-on');
      size = on ? on.dataset.size : size;
    }
    return {
      uid: host.dataset.uid, title: host.dataset.title,
      price: parseFloat(host.dataset.price) || 0, img: host.dataset.img,
      url: host.dataset.url, size: size, host: host
    };
  }

  function addCart(d) {
    var cart = read(KEY_CART);
    var same = cart.filter(function (i) { return i.uid === d.uid && i.size === d.size; })[0];
    if (same) { same.qty = (same.qty || 1) + 1; }
    else { cart.push({ uid: d.uid, title: d.title, price: d.price, img: d.img,
                       url: d.url, size: d.size, qty: 1 }); }
    save(KEY_CART, cart);
  }

  function toggleFav(d) {
    var fav = read(KEY_FAV);
    var idx = fav.map(function (i) { return i.uid; }).indexOf(d.uid);
    if (idx >= 0) { fav.splice(idx, 1); }
    else { fav.push({ uid: d.uid, title: d.title, price: d.price, img: d.img, url: d.url }); }
    save(KEY_FAV, fav);
  }

  document.addEventListener('click', function (e) {
    var opt = e.target.closest('.dp-opt[data-size]');
    if (opt) {
      var box = opt.closest('.dp-opts');
      box.querySelectorAll('.dp-opt').forEach(function (b) { b.classList.remove('is-on'); });
      opt.classList.add('is-on');
      var hint = document.querySelector('.dp-hint');
      if (hint) hint.textContent = '';
      return;
    }
    var pickBtn = e.target.closest('[data-pick]');
    if (pickBtn) {
      e.preventDefault();
      var host = pickBtn.closest('.dp-card');
      host.dataset.size = pickBtn.dataset.pick;
      host.querySelector('.dp-pick').hidden = true;
      var d0 = dataOf(pickBtn);
      addCart(d0);
      var b0 = host.querySelector('.dp-card__buy');
      if (b0) {
        b0.textContent = 'В корзине · ' + pickBtn.dataset.pick;
        setTimeout(function () { b0.textContent = 'В корзину'; }, 1800);
      }
      host.dataset.size = '';
      return;
    }
    var btn = e.target.closest('[data-act]');
    if (!btn) {
      if (!e.target.closest('.dp-panel, .dp-bar')) hidePanels();
      return;
    }
    e.preventDefault();
    var d = dataOf(btn);
    if (!d) return;
    if (btn.dataset.act === 'fav') { toggleFav(d); return; }
    if (d.host.dataset.needsize === '1' && !d.size) {
      var h = document.querySelector('.dp-hint');
      if (h) h.textContent = 'Выберите размер';
      return;
    }
    var sizes = (d.host.dataset.sizes || '').split('|').filter(Boolean);
    if (!d.size && sizes.length > 1 && d.host.classList.contains('dp-card')) {
      var pick = d.host.querySelector('.dp-pick');
      if (pick) {
        pick.innerHTML = '<div class="dp-pick__t">Размер</div>' +
          sizes.map(function (v) {
            return '<button type="button" data-pick="' + v + '">' + v + '</button>';
          }).join('');
        pick.hidden = false;
      }
      return;
    }
    addCart(d);
    btn.textContent = 'В корзине';
    setTimeout(function () { btn.textContent = 'В корзину'; }, 1500);
  });

  function hidePanels() {
    document.querySelectorAll('.dp-panel').forEach(function (p) { p.hidden = true; });
  }

  function line(item, kind) {
    return '<div class="dp-line"><img src="' + (item.img || '') + '" alt="">' +
      '<a class="dp-line__t" href="' + item.url + '">' + item.title +
      '<small>' + (item.size ? 'Размер ' + item.size + ' · ' : '') +
      money(item.price) + (item.qty > 1 ? ' × ' + item.qty : '') + '</small></a>' +
      '<button class="dp-line__x" data-del="' + kind + '" data-uid="' + item.uid +
      '" data-size="' + (item.size || '') + '">×</button></div>';
  }

  function render() {
    var cart = read(KEY_CART), fav = read(KEY_FAV);
    var bar = document.querySelector('.dp-bar');
    if (!bar) return;
    var sum = cart.reduce(function (a, i) { return a + i.price * (i.qty || 1); }, 0);
    var qty = cart.reduce(function (a, i) { return a + (i.qty || 1); }, 0);
    bar.querySelector('[data-open="cart"]').textContent = 'Корзина · ' + qty +
      (qty ? ' · ' + money(sum) : '');
    var favBtn = bar.querySelector('[data-open="fav"]');
    favBtn.textContent = 'Избранное · ' + fav.length;
    favBtn.hidden = fav.length === 0;

    document.querySelector('[data-panel="cart"] .dp-panel__body').innerHTML =
      (cart.length ? cart.map(function (i) { return line(i, 'cart'); }).join('') +
        '<div class="dp-total"><span>Итого</span><span>' + money(sum) + '</span></div>' +
        '<div class="dp-note">Оформление заказа и оплата появятся в новой версии сайта.</div>'
        : '<div class="dp-empty">Корзина пуста</div>');
    document.querySelector('[data-panel="fav"] .dp-panel__body').innerHTML =
      (fav.length ? fav.map(function (i) { return line(i, 'fav'); }).join('')
                  : '<div class="dp-empty">Пока пусто</div>');

    var favIds = fav.map(function (i) { return i.uid; });
    var cartIds = cart.map(function (i) { return i.uid; });
    document.querySelectorAll('.dp-card, .dp-product').forEach(function (c) {
      var f = c.querySelector('.dp-fav');
      if (f) f.classList.toggle('is-on', favIds.indexOf(c.dataset.uid) >= 0);
      c.classList.toggle('is-incart', cartIds.indexOf(c.dataset.uid) >= 0);
    });
  }

  function mount() {
    if (document.querySelector('.dp-bar')) return;
    var bar = document.createElement('div');
    bar.className = 'dp-bar';
    bar.innerHTML = '<button class="dp-bar__btn" data-open="fav" hidden></button>' +
      '<button class="dp-bar__btn" data-open="cart"></button>';
    document.body.appendChild(bar);
    ['cart', 'fav'].forEach(function (k) {
      var p = document.createElement('div');
      p.className = 'dp-panel'; p.hidden = true; p.setAttribute('data-panel', k);
      p.innerHTML = '<div class="dp-panel__head"><span>' +
        (k === 'cart' ? 'Корзина' : 'Избранное') +
        '</span><button class="dp-panel__close">×</button></div><div class="dp-panel__body"></div>';
      document.body.appendChild(p);
    });
    bar.addEventListener('click', function (e) {
      var b = e.target.closest('[data-open]'); if (!b) return;
      var panel = document.querySelector('[data-panel="' + b.dataset.open + '"]');
      var wasHidden = panel.hidden; hidePanels(); panel.hidden = !wasHidden;
    });
    document.addEventListener('click', function (e) {
      if (e.target.classList.contains('dp-panel__close')) hidePanels();
      var del = e.target.closest('[data-del]');
      if (!del) return;
      var kind = del.dataset.del, key = kind === 'cart' ? KEY_CART : KEY_FAV;
      save(key, read(key).filter(function (i) {
        return !(i.uid === del.dataset.uid && (i.size || '') === del.dataset.size);
      }));
    });
    render();
  }

  // галерея товара: миниатюры и стрелки
  function showPhoto(gal, i) {
    var imgs = gal.querySelectorAll('.dp-gal__img');
    var ths = gal.querySelectorAll('.dp-gal__t');
    if (!imgs.length) return;
    i = (i + imgs.length) % imgs.length;
    imgs.forEach(function (im, k) { im.classList.toggle('is-on', k === i); });
    ths.forEach(function (t, k) { t.classList.toggle('is-on', k === i); });
    gal.dataset.i = i;
  }

  document.addEventListener('click', function (e) {
    var t = e.target.closest('.dp-gal__t');
    if (t) { showPhoto(t.closest('.dp-gal'), parseInt(t.dataset.i, 10)); return; }
    var nav = e.target.closest('[data-gal]');
    if (nav) {
      var g = nav.closest('.dp-gal');
      showPhoto(g, (parseInt(g.dataset.i || 0, 10)) + parseInt(nav.dataset.gal, 10));
      return;
    }
    var head = e.target.closest('.dp-fold__head');
    if (head) { head.parentElement.classList.toggle('is-open'); }
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mount);
  } else { mount(); }
})();
