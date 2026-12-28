// Run with Node. Exercise the same registry, variant selection and cart callback as the site.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const { OswalProductRegistry: registry } = require('./js/product-registry.js');
const { OswalSearchIndex: index } = require('./js/search-index.js');
const { OswalProductVariants: variants } = require('./js/product-variants.js');
const detailScript = fs.readFileSync('js/product-page.js', 'utf8');

assert.equal(index.products.length, registry.entries.length);
for (const item of registry.entries) {
  assert.equal(registry.findByStaticUrl(item.staticUrl), item);
  assert.equal(registry.buildStaticUrl(item.page, item.product.id), item.staticUrl);
  const result = index.products.find(p => p.staticUrl === item.staticUrl);
  assert.ok(result, item.key);
  assert.ok(index.search('COLORS ' + result.productName).some(p => p.staticUrl === item.staticUrl), item.key);
  for (const code of result.codes) {
    assert.ok(index.search(code).some(p => p.staticUrl === item.staticUrl && p.matchedCode === code), code);
  }
}
assert.equal(index.search('COLORS button bag').length,
  registry.entries.filter(e => e.page === 'button-files.html').length);
assert.equal(index.search('colors brand button bag cl805f')[0].staticUrl, 'product-CL805F.html');
assert.equal(index.search('colours ring binders', 1).length, 1);
assert.equal(index.search('wall hanger')[0].productName, 'WALL HANGER');

function testSelection(code) {
  const result = index.search(code)[0];
  assert.equal(result.matchedCode, code);
  const entry = registry.findByStaticUrl(result.staticUrl);
  const picker = {
    options: entry.product.specs.itemCode.map(value => ({ value })),
    get selectedIndex() { return this.options.findIndex(o => o.value === this.value); },
    addEventListener(name, fn) { this[name] = fn; }
  };
  const quote = { href: 'https://wa.me/919841137922?text=quote' };
  const listeners = {};
  const elements = {
    '.buyer-notes a[href^="https://wa.me/"]': quote,
    'h1': { textContent: result.productName },
    '.product-detail-options': {},
    '.product-detail-actions': {},
    '.item-code-select:not(.colour-select)': picker,
    '.add-to-cart-detail': { addEventListener: (name, fn) => { listeners[name] = fn; } }
  };
  const root = {
    querySelector: selector => elements[selector] || null,
    querySelectorAll: () => []
  };
  const document = {
    readyState: 'complete',
    getElementById: id => id === 'product-detail-root' ? root : null,
    addEventListener() {}
  };
  let cart;
  const window = {
    location: { pathname: '/' + entry.staticUrl, search: '?code=' + encodeURIComponent(code) },
    OswalProductRegistry: registry, OswalSearchIndex: index, OswalProductVariants: variants,
    OswalCategoryPage: { addItem(...args) { cart = args; } }
  };
  vm.runInNewContext(detailScript, { document, window, URL, URLSearchParams });
  assert.equal(picker.value, code);
  assert.ok(elements['.product-detail-actions'].innerHTML.includes('Add to Cart'));
  listeners.click();
  assert.equal(cart[0], entry.product);
  assert.equal(cart[3], code);
  assert.equal(cart[5], 'carton');
  if (code === 'CL820F') {
    const draft = () => new URL(quote.href).searchParams.get('text');
    assert.match(draft(), /CL820F \(FC\)/);
    assert.ok(!draft().includes('CL820A'));
    picker.value = 'CL820A';
    picker.change();
    assert.match(draft(), /CL820A \(A4\)/);
  }
  assert.equal(document.title, undefined, 'Leave the static title intact');
}
['CL805F', 'CL820F', 'SP200', 'SP-200'].forEach(testSelection);
console.log('Catalogue search, variant selection and cart callbacks passed.');
