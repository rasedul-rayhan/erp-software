// MAISON – small interactions
document.addEventListener('DOMContentLoaded', async function () {
  var products = await (window.MAISON_PRODUCTS_READY || Promise.resolve(window.MAISON_PRODUCTS));
  var cmsContent = await (window.MAISON_CMS_CONTENT_READY || Promise.resolve({ banners: [], sections: [] }));

  // Mobile menu
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.getElementById('main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open);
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

  // Search input
  var searchToggle = document.querySelector('.search-toggle');
  var searchInput = document.getElementById('site-search');
  if (searchToggle && searchInput) {
    searchToggle.addEventListener('click', function () {
      var open = searchInput.hidden;
      searchInput.hidden = !open;
      searchToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      if (open) searchInput.focus();
    });

    searchInput.addEventListener('keydown', function (event) {
      if (event.key !== 'Escape') return;
      searchInput.hidden = true;
      searchToggle.setAttribute('aria-expanded', 'false');
      searchToggle.focus();
    });
  }

  // Hero image carousel
  var heroCarousel = document.querySelector('.hero-carousel');
  if (heroCarousel) {
    var heroBanners = Array.isArray(cmsContent.banners) ? cmsContent.banners : [];
    var heroEyebrow = document.querySelector('.hero > div:first-child .eyebrow');
    var heroTitle = document.querySelector('.hero > div:first-child h1');
    var heroDescription = document.querySelector('.hero > div:first-child > p');
    var heroLink = document.querySelector('.hero-actions .btn-primary');
    var existingSlides = Array.prototype.slice.call(heroCarousel.querySelectorAll('.hero-img'));
    var existingDots = heroCarousel.querySelector('.hero-dots');
    var heroDotsGroup = existingDots;

    function safeCmsUrl(value) {
      if (!value) return null;
      try {
        var url = new URL(value, window.location.href);
        return url.protocol === 'https:' || url.origin === window.location.origin ? url.href : null;
      } catch (error) {
        return null;
      }
    }

    if (heroBanners.length > 0) {
      existingSlides.forEach(function (slide) { slide.remove(); });
      if (heroDotsGroup) heroDotsGroup.replaceChildren();
      heroBanners.forEach(function (banner, index) {
        var slide = document.createElement('img');
        slide.className = 'hero-img';
        slide.src = banner.image || existingSlides[0].src;
        slide.alt = banner.title;
        slide.hidden = index !== 0;
        heroCarousel.insertBefore(slide, heroCarousel.querySelector('.hero-prev'));

        var dot = document.createElement('button');
        dot.className = 'hero-dot' + (index === 0 ? ' active' : '');
        dot.type = 'button';
        dot.setAttribute('aria-label', 'Show image ' + (index + 1));
        dot.setAttribute('aria-pressed', index === 0 ? 'true' : 'false');
        heroDotsGroup.appendChild(dot);
      });
      heroCarousel.setAttribute('aria-label', 'Homepage highlights');
    }

    var heroSlides = Array.prototype.slice.call(heroCarousel.querySelectorAll('.hero-img'));
    var heroDots = Array.prototype.slice.call(heroCarousel.querySelectorAll('.hero-dot'));
    var currentHeroSlide = 0;
    var slideTimer;

    function showHeroSlide(index) {
      currentHeroSlide = (index + heroSlides.length) % heroSlides.length;
      heroSlides.forEach(function (slide, slideIndex) {
        slide.hidden = slideIndex !== currentHeroSlide;
      });
      if (heroBanners.length > 0) {
        var banner = heroBanners[currentHeroSlide];
        heroEyebrow.textContent = banner.eyebrow;
        heroTitle.textContent = banner.title;
        heroDescription.textContent = banner.description;
        heroLink.textContent = banner.linkText || 'Shop Collection';
        heroLink.href = safeCmsUrl(banner.linkUrl) || '#all-products';
      }
      heroDots.forEach(function (dot, dotIndex) {
        var active = dotIndex === currentHeroSlide;
        dot.classList.toggle('active', active);
        dot.setAttribute('aria-pressed', active ? 'true' : 'false');
      });
    }

    function restartSlideTimer() {
      window.clearInterval(slideTimer);
      if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      slideTimer = window.setInterval(function () {
        showHeroSlide(currentHeroSlide + 1);
      }, 10000);
    }

    heroCarousel.querySelector('.hero-prev').addEventListener('click', function () {
      showHeroSlide(currentHeroSlide - 1);
      restartSlideTimer();
    });
    heroCarousel.querySelector('.hero-next').addEventListener('click', function () {
      showHeroSlide(currentHeroSlide + 1);
      restartSlideTimer();
    });
    heroDots.forEach(function (dot, index) {
      dot.addEventListener('click', function () {
        showHeroSlide(index);
        restartSlideTimer();
      });
    });
    restartSlideTimer();
  }

  // Store catalog
  var money = new Intl.NumberFormat('en-BD', { maximumFractionDigits: 0 });

  function formatPrice(amount) {
    return '৳' + money.format(amount);
  }

  var productGrid = document.getElementById('product-grid');
  var offersGrid = document.getElementById('offers-grid');
  var featuredGrid = document.getElementById('featured-grid');
  var featuredSection = document.getElementById('featured-section');
  var offersSection = document.getElementById('offers');
  var offersCount = document.getElementById('offers-count');
  var offersNavLink = document.querySelector('[data-nav-offers]');
  var productEmpty = document.getElementById('product-empty');
  var productResultCount = document.getElementById('product-result-count');
  var productColors = window.MAISON_COLORS;

  function renderProductPrice(node, product) {
    node.replaceChildren();
    if (product.offerPrice && product.offerPrice < product.price) {
      var current = document.createElement('span');
      current.className = 'offer-price';
      current.textContent = formatPrice(product.offerPrice);
      var original = document.createElement('span');
      original.className = 'original-price';
      original.textContent = formatPrice(product.price);
      node.append(current, original);
    } else {
      node.textContent = formatPrice(product.price);
    }
  }

  function setupProductOptions(card, product) {
    var imageWrap = card.querySelector('.product-image-wrap');
    var image = imageWrap.querySelector('img');
    var addButton = card.querySelector('.add-to-cart');
    var price = card.querySelector('.product-details .price');
    renderProductPrice(price, product);
    card.dataset.price = product.offerPrice || product.price;
    var variants = window.MAISON_VARIANTS_FOR(product);
    var initialVariant = variants.find(function (variant) { return variant.stock > 0; }) || variants[0];
    if (!initialVariant) {
      addButton.disabled = true;
      addButton.textContent = 'Out of stock';
      return;
    }
    card.dataset.color = initialVariant.color;
    card.dataset.size = initialVariant.size;
    image.src = window.MAISON_IMAGE_FOR(product, initialVariant.color, initialVariant.size);

    var colorGroup = document.createElement('div');
    colorGroup.className = 'product-color-options';
    colorGroup.setAttribute('role', 'group');
    colorGroup.setAttribute('aria-label', 'Choose a color');
    var swatches = document.createElement('div');
    swatches.className = 'product-swatches';
    swatches.setAttribute('role', 'group');
    swatches.setAttribute('aria-label', 'Choose a color');

    productColors.filter(function (color) {
      return variants.some(function (variant) { return variant.color === color.id; });
    }).forEach(function (color) {
      var swatch = document.createElement('button');
      swatch.className = 'color-swatch color-swatch-' + color.id;
      swatch.type = 'button';
      swatch.setAttribute('aria-label', 'Choose ' + color.name);
      swatch.setAttribute('aria-pressed', initialVariant.color === color.id ? 'true' : 'false');
      swatch.title = color.name;
      swatch.disabled = !variants.some(function (variant) {
        return variant.color === color.id && variant.stock > 0;
      });
      swatch.addEventListener('click', function () {
        card.dataset.color = color.id;
        var firstAvailable = variants.find(function (variant) {
          return variant.color === color.id && variant.stock > 0;
        }) || variants.find(function (variant) { return variant.color === color.id; });
        if (!firstAvailable) return;
        card.dataset.size = firstAvailable.size;
        image.src = window.MAISON_IMAGE_FOR(product, color.id, firstAvailable.size);
        image.alt = product.name + ' in ' + color.name;
        swatches.querySelectorAll('.color-swatch').forEach(function (button) {
          button.setAttribute('aria-pressed', button === swatch ? 'true' : 'false');
        });
        renderSizes(color.id);
      });
      swatches.appendChild(swatch);
    });
    colorGroup.appendChild(swatches);
    imageWrap.after(colorGroup);

    var sizeGroup = document.createElement('div');
    sizeGroup.className = 'product-size-options';
    sizeGroup.setAttribute('role', 'group');
    sizeGroup.setAttribute('aria-label', 'Choose a size');
    var sizes = document.createElement('div');
    sizes.className = 'product-sizes';
    function renderSizes(colorId) {
      sizes.replaceChildren();
      var colorVariants = variants.filter(function (variant) { return variant.color === colorId; });
      colorVariants.forEach(function (variant) {
      var sizeButton = document.createElement('button');
      sizeButton.className = 'size-option';
      sizeButton.type = 'button';
      sizeButton.textContent = variant.size;
      sizeButton.disabled = variant.stock <= 0;
      sizeButton.setAttribute('aria-pressed', card.dataset.size === variant.size ? 'true' : 'false');
      sizeButton.addEventListener('click', function () {
        card.dataset.size = variant.size;
        image.src = window.MAISON_IMAGE_FOR(product, colorId, variant.size);
        sizes.querySelectorAll('.size-option').forEach(function (button) {
          button.setAttribute('aria-pressed', button === sizeButton ? 'true' : 'false');
        });
        addButton.disabled = variant.stock <= 0;
      });
      sizes.appendChild(sizeButton);
      });
    }
    renderSizes(initialVariant.color);
    sizeGroup.appendChild(sizes);
    colorGroup.after(sizeGroup);

    addButton.disabled = initialVariant.stock <= 0;
    addButton.textContent = 'Add to cart';
  }

  function createProductCard(product) {
    var card = document.createElement('article');
    card.className = 'product-card';
    card.dataset.category = product.category;
    card.dataset.productId = product.id;
    card.dataset.name = product.name;
    card.dataset.price = product.offerPrice || product.price;

    var imageWrap = document.createElement('div');
    imageWrap.className = 'product-image-wrap';
    var link = document.createElement('a');
    link.className = 'product-link';
    link.href = 'product.html?id=' + encodeURIComponent(product.id);

    var image = document.createElement('img');
    image.src = product.image;
    image.alt = product.name;
    image.loading = 'lazy';
    image.decoding = 'async';
    link.appendChild(image);
    imageWrap.appendChild(link);

    var details = document.createElement('div');
    details.className = 'product-details';
    var name = document.createElement('div');
    name.className = 'name';
    name.textContent = product.name;
    var price = document.createElement('div');
    price.className = 'price';
    renderProductPrice(price, product);
    details.append(name, price);

    var detailsLink = document.createElement('a');
    detailsLink.className = 'product-details-link';
    detailsLink.href = link.href;
    detailsLink.appendChild(details);

    var addButton = document.createElement('button');
    addButton.className = 'add-to-cart';
    addButton.type = 'button';
    card.append(imageWrap, detailsLink, addButton);
    return card;
  }

  var offerProducts = products.filter(function (product) {
    return Number.isFinite(product.offerPrice) && product.offerPrice > 0 && product.offerPrice < product.price;
  });
  function isCmsSectionActive(key) {
    var section = cmsContent.sections.find(function (entry) { return entry.key === key; });
    return !section || section.is_active;
  }
  var offerProductIds = new Set(offerProducts.map(function (product) { return product.id; }));
  products.forEach(function (product) {
    if (productGrid) productGrid.appendChild(createProductCard(product));
    if (offerProductIds.has(product.id)) offersGrid.appendChild(createProductCard(product));
  });
  var featuredProducts = products.filter(function (product) { return product.isFeatured; });
  if (featuredGrid) {
    featuredProducts.forEach(function (product) {
      featuredGrid.appendChild(createProductCard(product));
    });
  }
  if (featuredSection) {
    featuredSection.hidden = featuredProducts.length === 0 || !isCmsSectionActive('featured');
  }
  offersCount.textContent = offerProducts.length;
  offersCount.setAttribute('aria-label', offerProducts.length + ' offer products');
  offersSection.hidden = offerProducts.length === 0 || !isCmsSectionActive('offers');
  offersNavLink.hidden = offerProducts.length === 0 || !isCmsSectionActive('offers');
  document.querySelectorAll('.product-card').forEach(function (card) {
    var product = products.find(function (entry) { return entry.id === card.dataset.productId; });
    if (product) setupProductOptions(card, product);
  });

  // Product filtering and search
  var category = 'all';
  var searchQuery = '';
  var cards = Array.prototype.slice.call(productGrid.querySelectorAll('.product-card'));
  var filterButtons = Array.prototype.slice.call(document.querySelectorAll('.filter'));
  var navLinks = Array.prototype.slice.call(document.querySelectorAll('.main-nav a'));

  function render() {
    var visibleCount = 0;
    cards.forEach(function (card) {
      var matchesCategory = category === 'all' || card.dataset.category === category;
      var matchesSearch = card.dataset.name.toLowerCase().includes(searchQuery);
      var visible = matchesCategory && matchesSearch;
      card.hidden = !visible;
      if (visible) visibleCount += 1;
    });
    productEmpty.hidden = visibleCount > 0;
    productResultCount.textContent = 'Showing ' + visibleCount + ' of ' + products.length + ' products';
  }

  function setFilter(nextCategory) {
    category = nextCategory;
    filterButtons.forEach(function (button) {
      var active = button.dataset.filter === category;
      button.classList.toggle('active', active);
      button.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
    navLinks.forEach(function (link) {
      link.classList.toggle('active', link.dataset.navFilter === category);
    });
    render();
  }

  filterButtons.forEach(function (button) {
    button.addEventListener('click', function () { setFilter(button.dataset.filter); });
  });
  offersNavLink.addEventListener('click', function () {
    navLinks.forEach(function (link) { link.classList.remove('active'); });
    offersNavLink.classList.add('active');
  });
  document.querySelectorAll('[data-category-link]').forEach(function (link) {
    link.addEventListener('click', function () { setFilter(link.dataset.categoryLink); });
  });
  document.querySelectorAll('[data-nav-filter]').forEach(function (link) {
    link.addEventListener('click', function () { setFilter(link.dataset.navFilter); });
  });
  if (searchInput) {
    searchInput.addEventListener('input', function () {
      searchQuery = searchInput.value.trim().toLowerCase();
      render();
    });
    searchInput.addEventListener('keydown', function (event) {
      if (event.key === 'Enter') document.getElementById('all-products').scrollIntoView();
    });
  }
  var requestedCategory = new URLSearchParams(window.location.search).get('category');
  if (filterButtons.some(function (button) { return button.dataset.filter === requestedCategory; })) {
    setFilter(requestedCategory);
  } else {
    render();
  }

  // Demo cart shared with checkout.html through local storage
  var cartStatus = document.getElementById('cart-status');
  var cartCount = document.getElementById('cart-count');
  var cartLink = document.querySelector('.cart-toggle');
  var cartStorageKey = 'maison-cart';

  function loadCart() {
    try {
      var savedItems = JSON.parse(window.localStorage.getItem(cartStorageKey) || '[]');
      if (!Array.isArray(savedItems)) throw new Error('Invalid cart data');
      return savedItems.reduce(function (items, savedItem) {
        var product = products.find(function (entry) { return entry.id === savedItem.id; });
        var quantity = Number(savedItem.quantity);
        if (product && Number.isInteger(quantity) && quantity > 0 && quantity < 100) {
          var variants = window.MAISON_VARIANTS_FOR(product);
          var variant = variants.find(function (entry) {
            return entry.color === savedItem.color && entry.size === savedItem.size;
          }) || variants.find(function (entry) { return entry.stock > 0; });
          if (variant) {
            items.push({
              id: product.id,
              color: variant.color,
              size: variant.size,
              quantity: quantity
            });
          }
        }
        return items;
      }, []);
    } catch (error) {
      cartStatus.textContent = 'Saved cart data could not be read. Add your items again.';
      return [];
    }
  }

  var cart = cartStatus ? loadCart() : [];

  function updateCartCount() {
    var count = cart.reduce(function (total, item) { return total + item.quantity; }, 0);
    cartCount.textContent = count;
    cartCount.hidden = count === 0;
    cartLink.setAttribute('aria-label', 'Go to checkout with ' + count + ' ' + (count === 1 ? 'item' : 'items'));
  }

  function saveCart() {
    try {
      window.localStorage.setItem(cartStorageKey, JSON.stringify(cart));
      updateCartCount();
      return true;
    } catch (error) {
      cartStatus.textContent = 'Your cart was updated for this visit but could not be saved in this browser.';
      updateCartCount();
      return false;
    }
  }

  if (cartStatus && cartCount && cartLink) {
    updateCartCount();
    document.querySelectorAll('.add-to-cart').forEach(function (button) {
      button.addEventListener('click', function () {
        var card = button.closest('.product-card');
        var product = products.find(function (entry) { return entry.id === card.dataset.productId; });
        if (!product) {
          cartStatus.textContent = 'This product could not be added to your cart.';
          return;
        }

        var color = card.dataset.color || 'original';
        var size = card.dataset.size;
        var stock = window.MAISON_STOCK_FOR(product, color, size);
        var item = cart.find(function (entry) {
          return entry.id === product.id && entry.color === color && entry.size === size;
        });
        if ((item ? item.quantity : 0) >= Math.min(99, stock)) {
          cartStatus.textContent = stock <= (item ? item.quantity : 0)
            ? 'There is no more stock for this selected variant.'
            : 'You can add up to 99 of each item.';
          return;
        }
        if (item) {
          if (item.quantity >= 99) {
            cartStatus.textContent = 'You can add up to 99 of each item.';
            return;
          }
          item.quantity += 1;
        } else {
          cart.push({ id: product.id, color: color, size: size, quantity: 1 });
        }
        var saved = saveCart();
        if (saved) cartStatus.textContent = product.name + ' added to your cart.';
        button.textContent = saved ? 'Added to cart' : 'Added for this visit';
        window.setTimeout(function () { button.textContent = 'Add to cart'; }, 1600);
        window.setTimeout(function () {
          if (cartStatus.textContent.indexOf(product.name) === 0 || !saved) cartStatus.textContent = '';
        }, 3200);
      });
    });
  }

  // Newsletter
  var form = document.getElementById('newsletter-form');
  var msg = document.getElementById('form-msg');
  var email = document.getElementById('email');
  if (form && msg && email) {
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      email.classList.toggle('invalid', !email.checkValidity());
      msg.classList.toggle('error', !email.checkValidity());
      if (!email.checkValidity()) {
        msg.textContent = 'Please enter a valid email address.';
        email.focus();
        return;
      }
      msg.textContent = 'Thanks! Newsletter signup is demo-only and was not saved.';
      form.reset();
      email.classList.remove('invalid');
    });

    email.addEventListener('input', function () {
      if (email.checkValidity()) {
        email.classList.remove('invalid');
        msg.classList.remove('error');
        msg.textContent = '';
      }
    });
  }

  // Active navigation
  var sections = Array.prototype.slice.call(document.querySelectorAll('#top, #all-products, #sale, #newsletter'));
  if ('IntersectionObserver' in window) {
    var sectionObserver = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        var productSectionActive = entry.target.id === 'all-products';
        navLinks.forEach(function (link) {
          link.classList.toggle('active', productSectionActive && link.dataset.navFilter === category);
        });
      });
    }, { rootMargin: '-35% 0px -55%', threshold: 0 });
    sections.forEach(function (section) { sectionObserver.observe(section); });
  }

  // Scroll reveal
  var revealItems = Array.prototype.slice.call(document.querySelectorAll(
    '.hero > *, .category-card, .product-card, .features > div, .stat'
  ));
  if ('IntersectionObserver' in window) {
    revealItems.forEach(function (item) { item.classList.add('reveal-ready'); });
    var revealObserver = new IntersectionObserver(function (entries, observer) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.12 });
    revealItems.forEach(function (item) { revealObserver.observe(item); });
  }

  // Animated counters
  var counters = Array.prototype.slice.call(document.querySelectorAll('[data-counter]'));
  function animateCounter(counter) {
    if (counter.dataset.animated === 'true') return;
    counter.dataset.animated = 'true';
    var target = Number(counter.dataset.counter);
    var suffix = counter.dataset.suffix || '';
    var duration = 900;
    var start = performance.now();

    function tick(now) {
      var progress = Math.min((now - start) / duration, 1);
      var value = Math.round(target * (1 - Math.pow(1 - progress, 3)));
      counter.textContent = value.toLocaleString() + suffix;
      if (progress < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
  }

  if ('IntersectionObserver' in window) {
    var counterObserver = new IntersectionObserver(function (entries, observer) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        animateCounter(entry.target);
        observer.unobserve(entry.target);
      });
    }, { threshold: 0.5 });
    counters.forEach(function (counter) { counterObserver.observe(counter); });
  } else {
    counters.forEach(animateCounter);
  }

  // Footer year
  var year = document.getElementById('year');
  if (year) year.textContent = new Date().getFullYear();
});
