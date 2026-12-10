window.MAISON_CMS_CONTENT_READY = fetch('/api/homepage-content')
  .then(function (response) {
    if (!response.ok) throw new Error('Homepage content could not be loaded.');
    return response.json();
  })
  .catch(function (error) {
    console.error('CMS homepage content is unavailable; using the page defaults:', error);
    return { banners: [], sections: [] };
  });

document.addEventListener('DOMContentLoaded', async function () {
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('main-nav');

  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      toggle.textContent = open ? 'Close' : 'Menu';
    });
    nav.querySelectorAll('a').forEach(function (link) {
      link.addEventListener('click', function () {
        nav.classList.remove('open');
        toggle.setAttribute('aria-expanded', 'false');
        toggle.textContent = 'Menu';
      });
    });
  }

  var year = document.getElementById('year');
  if (year) year.textContent = new Date().getFullYear();

  var products = await (window.MAISON_PRODUCTS_READY || Promise.resolve(window.MAISON_PRODUCTS));
  var content = await window.MAISON_CMS_CONTENT_READY;
  var offerCountBadges = document.querySelectorAll('[data-offer-count]');
  if (products) {
    var offerCount = products.filter(function (product) {
      return Number.isFinite(product.offerPrice) && product.offerPrice > 0 && product.offerPrice < product.price;
    }).length;
    offerCountBadges.forEach(function (badge) {
      badge.textContent = offerCount;
      badge.setAttribute('aria-label', offerCount + ' offer products');
      if (offerCount === 0) badge.parentElement.hidden = true;
    });
  }

  (content.sections || []).forEach(function (section) {
    var sectionContainer = document.querySelector(
      '[data-cms-section-container="' + section.key + '"]'
    );
    if (sectionContainer) sectionContainer.hidden = !section.is_active;
    document.querySelectorAll('[data-cms-section="' + section.key + '"]').forEach(function (element) {
      element.textContent = element.classList.contains('section-sub') ? section.subheading : section.heading;
    });
  });

  var contentPage = document.querySelector('main[data-content-page]');
  if (contentPage) {
    var pageSlug = contentPage.dataset.contentPage;
    try {
      var pageResponse = await fetch('/api/pages/' + encodeURIComponent(pageSlug));
      if (!pageResponse.ok) throw new Error('This page is not available in the CMS.');
      var page = await pageResponse.json();
      var eyebrow = contentPage.querySelector('.page-heading .eyebrow');
      var title = contentPage.querySelector('.page-heading h1');
      var lead = contentPage.querySelector('.page-heading > p');
      var body = contentPage.dataset.cmsBody
        ? contentPage.querySelector(contentPage.dataset.cmsBody)
        : contentPage.querySelector('.page-content');
      if (eyebrow) eyebrow.textContent = page.eyebrow;
      if (title) title.textContent = page.title;
      if (lead) lead.textContent = page.lead;
      if (body) {
        body.replaceChildren();
        page.body.split(/\n\s*\n/).filter(Boolean).forEach(function (paragraph) {
          var node = document.createElement('p');
          node.textContent = paragraph;
          body.appendChild(node);
        });
      }
    } catch (error) {
      console.error('CMS page content could not be loaded:', error);
      var pageStatus = document.getElementById('site-status');
      if (pageStatus) pageStatus.textContent = 'The page is showing its bundled content because CMS content could not be loaded.';
    }
  }

  var countBadge = document.querySelector('.page-cart-count');
  var cartLink = document.querySelector('.page-cart-link');
  if (countBadge && cartLink) {
    try {
      var cart = JSON.parse(window.localStorage.getItem('maison-cart') || '[]');
      if (!Array.isArray(cart)) throw new Error('Invalid cart data');
      var count = cart.reduce(function (total, item) {
        var quantity = Number(item.quantity);
        return total + (Number.isInteger(quantity) && quantity > 0 ? quantity : 0);
      }, 0);
      countBadge.textContent = count;
      countBadge.hidden = count === 0;
      cartLink.setAttribute('aria-label', 'Go to checkout with ' + count + ' ' + (count === 1 ? 'item' : 'items'));
    } catch (error) {
      var status = document.getElementById('site-status');
      if (status) status.textContent = 'The saved demo cart could not be read in this browser.';
    }
  }
});
