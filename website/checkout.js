document.addEventListener('DOMContentLoaded', async function () {
  var form = document.getElementById('checkout-form');
  var itemsNode = document.getElementById('checkout-items');
  var summaryCount = document.getElementById('summary-count');
  var subtotalNode = document.getElementById('checkout-subtotal');
  var deliveryNode = document.getElementById('delivery-fee');
  var totalNode = document.getElementById('checkout-total');
  var feedback = document.getElementById('checkout-feedback');
  var placeOrder = document.getElementById('place-order');
  var emptyCartLink = document.getElementById('empty-cart-link');
  var confirmation = document.getElementById('order-confirmation');
  var referenceNode = document.getElementById('order-reference');
  var orderTotalNode = document.getElementById('order-total');
  var trackOrderLink = document.getElementById('track-demo-order');
  var summary = document.querySelector('.order-summary');
  var layout = document.querySelector('.checkout-layout');
  var deliveryTitle = document.getElementById('delivery-title');
  var cartKey = 'maison-cart';
  var deliveryFee = 80;
  var products = await (window.MAISON_PRODUCTS_READY || Promise.resolve(window.MAISON_PRODUCTS));
  var money = new Intl.NumberFormat('en-BD', { maximumFractionDigits: 0 });

  function formatPrice(amount) {
    return '৳' + money.format(amount);
  }

  function loadCart() {
    try {
      var saved = JSON.parse(window.localStorage.getItem(cartKey) || '[]');
      if (!Array.isArray(saved)) throw new Error('Invalid cart data');
      return saved.reduce(function (items, savedItem) {
        var product = products.find(function (entry) { return entry.id === savedItem.id; });
        var quantity = Number(savedItem.quantity);
        if (product && Number.isInteger(quantity) && quantity > 0 && quantity < 100) {
          var variants = window.MAISON_VARIANTS_FOR(product);
          var variant = variants.find(function (entry) {
            return entry.color === savedItem.color && entry.size === savedItem.size;
          }) || variants.find(function (entry) { return entry.stock > 0; });
          if (variant) {
            items.push({
              product: product,
              color: variant.color,
              size: variant.size,
              quantity: quantity
            });
          }
        }
        return items;
      }, []);
    } catch (error) {
      feedback.textContent = 'Your saved cart could not be loaded. Please return to the shop and add your items again.';
      return [];
    }
  }

  var cart = loadCart();

  function saveCart() {
    try {
      window.localStorage.setItem(cartKey, JSON.stringify(cart.map(function (item) {
        return {
          id: item.product.id,
          color: item.color,
          size: item.size,
          quantity: item.quantity
        };
      })));
      return true;
    } catch (error) {
      feedback.textContent = 'Cart updates could not be saved in this browser.';
      return false;
    }
  }

  function renderCart() {
    var count = cart.reduce(function (total, item) { return total + item.quantity; }, 0);
    var subtotal = cart.reduce(function (total, item) {
      return total + (item.product.offerPrice || item.product.price) * item.quantity;
    }, 0);

    itemsNode.replaceChildren();
    summaryCount.textContent = '(' + count + ')';
    subtotalNode.textContent = formatPrice(subtotal);
    deliveryNode.textContent = formatPrice(cart.length ? deliveryFee : 0);
    totalNode.textContent = formatPrice(subtotal + (cart.length ? deliveryFee : 0));
    emptyCartLink.hidden = cart.length > 0;
    var insufficientStock = cart.some(function (item) {
      return item.quantity > window.MAISON_STOCK_FOR(item.product, item.color, item.size);
    });
    placeOrder.disabled = cart.length === 0 || insufficientStock;
    if (insufficientStock) {
      feedback.textContent = 'One or more selected variants no longer have enough stock. Update your cart before placing the order.';
    }

    if (cart.length === 0) {
      var empty = document.createElement('p');
      empty.className = 'cart-empty';
      empty.textContent = 'Your cart is empty.';
      itemsNode.appendChild(empty);
    }

    cart.forEach(function (item) {
      var row = document.createElement('div');
      row.className = 'checkout-item';

      var imageWrap = document.createElement('div');
      imageWrap.className = 'checkout-item-image';
      var image = document.createElement('img');
      image.src = window.MAISON_IMAGE_FOR(item.product, item.color, item.size);
      image.alt = '';
      imageWrap.appendChild(image);

      var details = document.createElement('div');
      var name = document.createElement('p');
      name.className = 'checkout-item-name';
      name.textContent = item.product.name;
      var variant = document.createElement('p');
      variant.className = 'checkout-item-variant';
      var selectedColor = window.MAISON_COLORS.find(function (color) { return color.id === item.color; });
      var colorName = selectedColor ? selectedColor.name : 'As shown';
      variant.textContent = colorName + ' · Size ' + item.size;
      var price = document.createElement('p');
      price.className = 'checkout-item-price';
      price.textContent = formatPrice(item.product.offerPrice || item.product.price) + ' each';

      var quantityControl = document.createElement('div');
      quantityControl.className = 'quantity-control';
      var decrease = document.createElement('button');
      decrease.type = 'button';
      decrease.textContent = '−';
      decrease.setAttribute('aria-label', 'Decrease quantity of ' + item.product.name);
      var quantity = document.createElement('span');
      quantity.textContent = item.quantity;
      var increase = document.createElement('button');
      increase.type = 'button';
      increase.textContent = '+';
      increase.setAttribute('aria-label', 'Increase quantity of ' + item.product.name);
      increase.disabled = item.quantity >= window.MAISON_STOCK_FOR(item.product, item.color, item.size);
      quantityControl.append(decrease, quantity, increase);
      details.append(name, variant, price, quantityControl);

      var remove = document.createElement('button');
      remove.className = 'checkout-remove';
      remove.type = 'button';
      remove.textContent = 'Remove';
      remove.setAttribute('aria-label', 'Remove ' + item.product.name + ', ' + colorName + ', size ' + item.size + ' from cart');

      decrease.addEventListener('click', function () {
        item.quantity -= 1;
        if (item.quantity <= 0) {
          cart = cart.filter(function (entry) {
            return entry.product.id !== item.product.id || entry.color !== item.color || entry.size !== item.size;
          });
        }
        saveCart();
        renderCart();
      });
      increase.addEventListener('click', function () {
        var stock = window.MAISON_STOCK_FOR(item.product, item.color, item.size);
        if (item.quantity >= Math.min(99, stock)) {
          feedback.textContent = stock <= item.quantity
            ? 'There is no more stock for this selected variant.'
            : 'You can add up to 99 of each item.';
          return;
        }
        item.quantity += 1;
        saveCart();
        renderCart();
      });
      remove.addEventListener('click', function () {
        cart = cart.filter(function (entry) {
          return entry.product.id !== item.product.id || entry.color !== item.color || entry.size !== item.size;
        });
        saveCart();
        renderCart();
      });

      row.append(imageWrap, details, remove);
      itemsNode.appendChild(row);
    });
  }

  renderCart();

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (cart.length === 0) {
      feedback.textContent = 'Add at least one product before placing an order.';
      return;
    }
    if (!form.reportValidity()) return;

    placeOrder.disabled = true;
    placeOrder.textContent = 'Submitting…';
    feedback.textContent = '';
    var formData = new FormData(form);
    var payload = {
      customerName: formData.get('name'),
      phone: formData.get('phone'),
      email: formData.get('email'),
      address: formData.get('address'),
      city: formData.get('city'),
      district: formData.get('district'),
      paymentMethod: formData.get('payment'),
      items: cart.map(function (item) {
        return {
          productId: item.product.id,
          color: item.color,
          size: item.size,
          quantity: item.quantity
        };
      })
    };

    fetch('/api/orders', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    }).then(function (response) {
      if (!(response.headers.get('content-type') || '').includes('application/json')) {
        throw new Error('The order service could not be reached. Open the storefront using the forwarded port 8080, then try again.');
      }
      return response.json().then(function (data) {
        if (!response.ok) {
          throw new Error(data.message || 'The order could not be submitted.');
        }
        return data;
      });
    }).then(function (order) {
      referenceNode.textContent = order.reference;
      orderTotalNode.textContent = formatPrice(order.total);
      trackOrderLink.href = 'track-order.html?reference=' + encodeURIComponent(order.reference);
      form.hidden = true;
      deliveryTitle.hidden = true;
      confirmation.hidden = false;
      summary.hidden = true;
      layout.classList.add('checkout-complete');
      try {
        window.localStorage.removeItem(cartKey);
      } catch (error) {
        confirmation.querySelector('p').textContent += ' Your browser could not clear the saved cart; remove the items before placing another order.';
      }
    }).catch(function (error) {
      feedback.textContent = error.message || 'Could not connect to the store. Please try again.';
    }).finally(function () {
      placeOrder.disabled = false;
      placeOrder.textContent = 'Place order';
    });
  });
});
