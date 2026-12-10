window.MAISON_PRODUCTS = [
  { id: 'leather-tote', category: 'women', name: 'Classic Leather Tote', price: 1890, offerPrice: 1590, image: 'images/p1.svg', isFeatured: true },
  { id: 'canvas-tote', category: 'women', name: 'Everyday Canvas Tote', price: 1550, image: 'images/p1.svg' },
  { id: 'shoulder-bag', category: 'women', name: 'Structured Shoulder Bag', price: 2250, image: 'images/p1.svg' },
  { id: 'weekend-carryall', category: 'women', name: 'Weekend Carryall', price: 2790, image: 'images/p1.svg' },
  { id: 'mini-city-tote', category: 'women', name: 'Mini City Tote', price: 1390, image: 'images/p1.svg' },
  { id: 'leather-shopper', category: 'women', name: 'Soft Leather Shopper', price: 3150, image: 'images/p1.svg' },
  { id: 'linen-shirt', category: 'men', name: 'Linen Blend Shirt', price: 2450, offerPrice: 1990, image: 'images/p2.svg', isFeatured: true },
  { id: 'oxford-shirt', category: 'men', name: 'Classic Oxford Shirt', price: 2890, image: 'images/p2.svg' },
  { id: 'cotton-shirt', category: 'men', name: 'Relaxed Cotton Shirt', price: 2150, image: 'images/p2.svg' },
  { id: 'tailored-shirt', category: 'men', name: 'Modern Tailored Shirt', price: 3290, image: 'images/p2.svg' },
  { id: 'poplin-shirt', category: 'men', name: 'Everyday Poplin Shirt', price: 1950, image: 'images/p2.svg' },
  { id: 'textured-overshirt', category: 'men', name: 'Textured Overshirt', price: 3450, image: 'images/p2.svg' },
  { id: 'heritage-watch', category: 'accessories', name: 'Heritage Dial Watch', price: 3200, offerPrice: 2690, image: 'images/p3.svg', isFeatured: true },
  { id: 'leather-watch', category: 'accessories', name: 'Minimalist Leather Watch', price: 3890, image: 'images/p3.svg' },
  { id: 'steel-watch', category: 'accessories', name: 'Classic Steel Watch', price: 4250, image: 'images/p3.svg' },
  { id: 'dress-watch', category: 'accessories', name: 'Everyday Dress Watch', price: 2750, image: 'images/p3.svg' },
  { id: 'slim-watch', category: 'accessories', name: 'Slim Profile Watch', price: 3500, image: 'images/p3.svg' },
  { id: 'gold-watch', category: 'accessories', name: 'Gold Accent Watch', price: 4600, image: 'images/p3.svg' },
  { id: 'ceramic-vase', category: 'gifts', name: 'Sculpted Ceramic Gift Vase', price: 1650, image: 'images/p4.svg', isFeatured: true },
  { id: 'stoneware-vase', category: 'gifts', name: 'Stoneware Gift Vase', price: 2100, image: 'images/p4.svg' },
  { id: 'organic-vase', category: 'gifts', name: 'Organic Form Gift Vase', price: 1850, image: 'images/p4.svg' },
  { id: 'minimal-vessel', category: 'gifts', name: 'Minimal Ceramic Gift', price: 1450, image: 'images/p4.svg' },
  { id: 'tall-vase', category: 'gifts', name: 'Tall Accent Gift Vase', price: 2490, image: 'images/p4.svg' },
  { id: 'artisan-vase', category: 'gifts', name: 'Handcrafted Gift Vase', price: 2250, image: 'images/p4.svg' }
];

window.MAISON_COLORS = [
  { id: 'black', name: 'Black' },
  { id: 'white', name: 'White' },
  { id: 'green', name: 'Green' }
];

window.MAISON_COLOR_IMAGES = {
  'images/p1.svg': {
    black: 'images/p1-black.svg',
    white: 'images/p1-white.svg',
    green: 'images/p1-green.svg'
  },
  'images/p2.svg': {
    black: 'images/p2-black.svg',
    white: 'images/p2-white.svg',
    green: 'images/p2-green.svg'
  },
  'images/p3.svg': {
    black: 'images/p3-black.svg',
    white: 'images/p3-white.svg',
    green: 'images/p3-green.svg'
  },
  'images/p4.svg': {
    black: 'images/p4-black.svg',
    white: 'images/p4-white.svg',
    green: 'images/p4-green.svg'
  }
};

window.MAISON_VARIANTS_FOR = function (product) {
  if (Array.isArray(product.variants)) return product.variants;
  var sizes = product.category === 'men' ? ['XS', 'S', 'M', 'L', 'XL'] : ['One size'];
  return ['original', 'black', 'white', 'green'].reduce(function (variants, color) {
    sizes.forEach(function (size) {
      variants.push({ color: color, size: size, stock: 20, image: null });
    });
    return variants;
  }, []);
};

window.MAISON_STOCK_FOR = function (product, color, size) {
  var variant = window.MAISON_VARIANTS_FOR(product).find(function (entry) {
    return entry.color === color && entry.size === size;
  });
  return variant ? variant.stock : 0;
};

window.MAISON_IMAGE_FOR = function (product, color, size) {
  var variant = window.MAISON_VARIANTS_FOR(product).find(function (entry) {
    return entry.color === color && entry.size === size;
  });
  if (variant && variant.image) return variant.image;
  var colorImages = window.MAISON_COLOR_IMAGES[product.image];
  return color !== 'original' && colorImages && colorImages[color]
    ? colorImages[color]
    : product.image;
};

var maisonFallbackProducts = window.MAISON_PRODUCTS;
window.MAISON_PRODUCTS_READY = fetch('/api/products')
  .then(function (response) {
    if (!response.ok) throw new Error('The store catalog could not be loaded.');
    return response.json();
  })
  .then(function (products) {
    if (!Array.isArray(products)) throw new Error('The store catalog response is invalid.');
    window.MAISON_PRODUCTS = products;
    return products;
  })
  .catch(function (error) {
    console.error('Using the bundled catalog because the store API is unavailable:', error);
    return maisonFallbackProducts;
  });
