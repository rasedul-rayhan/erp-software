document.addEventListener('DOMContentLoaded', async function () {
  var products = await (window.MAISON_PRODUCTS_READY || Promise.resolve(window.MAISON_PRODUCTS));
  var productId = new URLSearchParams(window.location.search).get('id');
  var product = products.find(function (item) { return item.id === productId; });
  var detail = document.getElementById('product-detail');
  var notFound = document.getElementById('product-not-found');
  var status = document.getElementById('detail-status');

  if (!product) {
    notFound.hidden = false;
    return;
  }

  var categoryNames = {
    women: 'Women',
    men: 'Men',
    accessories: 'Accessories',
    gifts: 'Gifts'
  };
  var descriptions = {
    women: 'A considered everyday accessory from the Maison sample collection.',
    men: 'A classic wardrobe piece from the Maison sample collection.',
    accessories: 'A timeless finishing touch from the Maison sample collection.',
    gifts: 'A thoughtful gift idea from the Maison sample collection.'
  };
  var money = new Intl.NumberFormat('en-BD', { maximumFractionDigits: 0 });

  var detailPrice = document.getElementById('detail-price');
  document.title = product.name + ' – MAISON';
  document.getElementById('product-breadcrumb-name').textContent = product.name;
  document.getElementById('detail-category').textContent = categoryNames[product.category];
  document.getElementById('detail-name').textContent = product.name;
  if (product.offerPrice && product.offerPrice < product.price) {
    var offerPrice = document.createElement('span');
    offerPrice.className = 'offer-price';
    offerPrice.textContent = '৳' + money.format(product.offerPrice);
    var originalPrice = document.createElement('span');
    originalPrice.className = 'original-price';
    originalPrice.textContent = '৳' + money.format(product.price);
    detailPrice.replaceChildren(offerPrice, originalPrice);
  } else {
    detailPrice.textContent = '৳' + money.format(product.price);
  }
  document.getElementById('detail-description').textContent =
    product.description || descriptions[product.category];
  var image = document.getElementById('detail-image');
  var addButton = document.getElementById('detail-add-to-cart');
  image.src = product.image;
  image.alt = product.name;
  var colors = window.MAISON_COLORS;
  var colorOptions = document.getElementById('detail-colors');
  var sizeOptions = document.getElementById('detail-sizes');
  var variants = window.MAISON_VARIANTS_FOR(product);
  var initialVariant = variants.find(function (variant) { return variant.stock > 0; }) || variants[0];
  if (!initialVariant) {
    detail.hidden = false;
    addButton.disabled = true;
    status.textContent = 'This product is currently unavailable.';
    return;
  }
  var selectedColor = initialVariant.color;
  var selectedSize = initialVariant.size;
  image.src = window.MAISON_IMAGE_FOR(product, selectedColor, selectedSize);

  function renderSizes() {
    sizeOptions.replaceChildren();
    variants.filter(function (variant) {
      return variant.color === selectedColor;
    }).forEach(function (variant) {
      var sizeButton = document.createElement('button');
      sizeButton.className = 'size-option';
      sizeButton.type = 'button';
      sizeButton.textContent = variant.size;
      sizeButton.disabled = variant.stock <= 0;
      sizeButton.setAttribute('aria-pressed', selectedSize === variant.size ? 'true' : 'false');
      sizeButton.addEventListener('click', function () {
        selectedSize = variant.size;
        sizeOptions.querySelectorAll('.size-option').forEach(function (button) {
          button.setAttribute('aria-pressed', button === sizeButton ? 'true' : 'false');
        });
        image.src = window.MAISON_IMAGE_FOR(product, selectedColor, selectedSize);
        addButton.disabled = variant.stock <= 0;
      });
      sizeOptions.appendChild(sizeButton);
    });
  }

  colors.filter(function (color) {
    return variants.some(function (variant) { return variant.color === color.id; });
  }).forEach(function (color) {
    var swatch = document.createElement('button');
    swatch.className = 'color-swatch color-swatch-' + color.id;
    swatch.type = 'button';
    swatch.setAttribute('aria-label', 'Choose ' + color.name);
    swatch.setAttribute('aria-pressed', selectedColor === color.id ? 'true' : 'false');
    swatch.title = color.name;
    swatch.disabled = !variants.some(function (variant) {
      return variant.color === color.id && variant.stock > 0;
    });
    swatch.addEventListener('click', function () {
      selectedColor = color.id;
      var selectedVariant = variants.find(function (variant) {
        return variant.color === selectedColor && variant.stock > 0;
      }) || variants.find(function (variant) { return variant.color === selectedColor; });
      if (!selectedVariant) return;
      selectedSize = selectedVariant.size;
      colors.forEach(function (entry) {
        var button = colorOptions.querySelector('.color-swatch-' + entry.id);
        if (button) button.setAttribute('aria-pressed', entry.id === selectedColor ? 'true' : 'false');
      });
      image.src = window.MAISON_IMAGE_FOR(product, selectedColor, selectedSize);
      image.alt = product.name + ' in ' + color.name;
      renderSizes();
      addButton.disabled = selectedVariant.stock <= 0;
    });
    colorOptions.appendChild(swatch);
  });

  renderSizes();
  detail.hidden = false;
  addButton.disabled = initialVariant.stock <= 0;
  addButton.addEventListener('click', function () {
    if (!selectedSize) {
      status.textContent = 'Choose a size before adding this product to your cart.';
      return;
    }
    var quantity = Number(document.getElementById('detail-quantity').value);
    if (!Number.isInteger(quantity) || quantity < 1 || quantity > 99) {
      status.textContent = 'Choose a quantity between 1 and 99.';
      return;
    }
    try {
      var saved = JSON.parse(window.localStorage.getItem('maison-cart') || '[]');
      if (!Array.isArray(saved)) throw new Error('Invalid cart data');

      var cart = saved.reduce(function (items, savedItem) {
        var knownProduct = products.find(function (item) { return item.id === savedItem.id; });
        var savedQuantity = Number(savedItem.quantity);
        if (knownProduct && Number.isInteger(savedQuantity) && savedQuantity > 0 && savedQuantity < 100) {
          var oldVariants = window.MAISON_VARIANTS_FOR(knownProduct);
          var matchingVariant = oldVariants.find(function (variant) {
            return variant.color === savedItem.color && variant.size === savedItem.size;
          }) || oldVariants.find(function (variant) { return variant.stock > 0; });
          if (matchingVariant) {
            items.push({
              id: knownProduct.id,
              color: matchingVariant.color,
              size: matchingVariant.size,
              quantity: savedQuantity
            });
          }
        }
        return items;
      }, []);
      var cartItem = cart.find(function (item) {
        return item.id === product.id && item.color === selectedColor && item.size === selectedSize;
      });
      var alreadyInCart = cartItem ? cartItem.quantity : 0;
      if (quantity > window.MAISON_STOCK_FOR(product, selectedColor, selectedSize) - alreadyInCart) {
        status.textContent = 'There is not enough stock for the selected quantity.';
        return;
      }
      if (cartItem && cartItem.quantity + quantity > 99) {
        status.textContent = 'You can add up to 99 of each item.';
        return;
      }
      if (cartItem) cartItem.quantity += quantity;
      else cart.push({ id: product.id, color: selectedColor, size: selectedSize, quantity: quantity });

      window.localStorage.setItem('maison-cart', JSON.stringify(cart));
      var itemCount = cart.reduce(function (total, item) { return total + item.quantity; }, 0);
      var badge = document.querySelector('.page-cart-count');
      var cartLink = document.querySelector('.page-cart-link');
      badge.textContent = itemCount;
      badge.hidden = itemCount === 0;
      cartLink.setAttribute('aria-label', 'Go to checkout with ' + itemCount + ' ' + (itemCount === 1 ? 'item' : 'items'));
      status.textContent = product.name + ' added to your cart.';
    } catch (error) {
      status.textContent = 'Your cart could not be saved in this browser.';
    }
  });
});
