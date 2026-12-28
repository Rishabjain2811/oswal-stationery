(function (global) {
  function getParams() {
    var params = new URLSearchParams(global.location.search);
    return {
      page: params.get('page') || '',
      id: parseInt(params.get('id'), 10),
      code: params.get('code') || ''
    };
  }

  function getStaticUrlParams() {
    var pathname = global.location.pathname;
    var filename = pathname.split('/').pop();
    if (filename && filename.startsWith('product-') && filename.endsWith('.html')) {
      return filename;
    }
    return null;
  }

  function getStaticUrlParamsFromPath() {
    var pathname = global.location.pathname;
    // Handle both /product-CL10.html and /folder/product-CL10.html
    var match = pathname.match(/\/product-[^\/]+\.html$/);
    if (match) {
      return match[0].substring(1); // Remove leading /
    }
    return null;
  }

  function findEntryByStaticUrl(staticUrl) {
    if (!staticUrl || !global.OswalProductRegistry) return null;
    
    // Try findByStaticUrl first
    if (global.OswalProductRegistry.findByStaticUrl) {
      var entry = global.OswalProductRegistry.findByStaticUrl(staticUrl);
      if (entry) return entry;
    }
    
    // Manual fallback
    if (global.OswalProductRegistry.entries) {
      for (var i = 0; i < global.OswalProductRegistry.entries.length; i++) {
        if (global.OswalProductRegistry.entries[i].staticUrl === staticUrl) {
          return global.OswalProductRegistry.entries[i];
        }
      }
    }
    return null;
  }

  function renderNotFound(root) {
    root.innerHTML =
      '<section class="product-detail-empty">' +
      '<h1>Product not found</h1>' +
      '<p>We could not find that product. Try searching from the navigation bar.</p>' +
      '<a href="/#products" class="cta-btn">Browse categories</a>' +
      '</section>';
  }

  function openLightbox(src, alt) {
    var box = document.getElementById('image-lightbox');
    var img = document.getElementById('lightbox-image');
    if (!box || !img) return;
    img.src = src;
    img.alt = alt || '';
    box.hidden = false;
    document.body.classList.add('lightbox-open');
  }

  function closeLightbox() {
    var box = document.getElementById('image-lightbox');
    if (!box) return;
    box.hidden = true;
    document.body.classList.remove('lightbox-open');
  }

  function wireLightbox() {
    var closeBtn = document.getElementById('lightbox-close');
    var box = document.getElementById('image-lightbox');
    if (closeBtn) closeBtn.addEventListener('click', closeLightbox);
    if (box) {
      box.addEventListener('click', function (event) {
        if (event.target === box) closeLightbox();
      });
    }
    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape') closeLightbox();
    });
  }

  function renderProduct(entry, selectedCode) {
    var root = document.getElementById('product-detail-root');
    var product = entry.product;
    var category = entry.category;
    var variants = global.OswalProductVariants;
    var id = product.id;

    var productName = root.querySelector('h1').textContent;
    var codePicker = variants ? variants.renderCodePicker(product, 'detail-' + id, 'data-id="' + id + '"') : '';
    var colourPicker = variants ? variants.renderColourPicker(product, 'detail-' + id, 'data-id="' + id + '"') : '';
    root.querySelector('.product-detail-options').innerHTML = codePicker + colourPicker;
    root.querySelector('.product-detail-actions').innerHTML =
      '<div class="unit-segmented-control">' +
      '<button class="segmented-tab active" data-unit="carton">Cartons</button>' +
      '<button class="segmented-tab" data-unit="pieces">Pieces</button>' +
      '</div>' +
      '<div class="quantity-group" id="carton-quantity-group">' +
      '<button class="quantity-btn" data-action="decrease" data-unit="carton">-</button>' +
      '<input type="text" class="quantity-input" id="carton-input" value="1" placeholder="1" />' +
      '<span class="quantity-unit">CTN</span>' +
      '<button class="quantity-btn" data-action="increase" data-unit="carton">+</button>' +
      '</div>' +
      '<div class="quantity-group" id="pieces-quantity-group" style="display: none;">' +
      '<button class="quantity-btn" data-action="decrease" data-unit="pieces">-</button>' +
      '<input type="text" class="quantity-input" id="pieces-input" value="100" placeholder="100" />' +
      '<span class="quantity-unit">PCS</span>' +
      '<button class="quantity-btn" data-action="increase" data-unit="pieces">+</button>' +
      '</div>' +
      '<button class="cta-btn add-to-cart-detail" data-id="' + id + '">Add to Cart</button>';

    var codeSelect = root.querySelector('.item-code-select:not(.colour-select)');
    var colourSelect = root.querySelector('.colour-select');
    var mixColoursContainer = root.querySelector('.mix-colours-container');
    var allowPieces = product.allowPieces !== false; // Default to true if not specified
    var currentUnit = 'carton';
    
    // Handle Pieces tab visibility based on allowPieces
    var piecesTab = root.querySelector('.segmented-tab[data-unit="pieces"]');
    if (!allowPieces && piecesTab) {
      piecesTab.style.display = 'none';
    }
    
    // Handle segmented control tab switching
    var segmentedTabs = root.querySelectorAll('.segmented-tab');
    segmentedTabs.forEach(function (tab) {
      tab.addEventListener('click', function () {
        var unit = this.dataset.unit;
        currentUnit = unit;
        
        // Update active tab styling
        segmentedTabs.forEach(function (t) {
          t.classList.remove('active');
        });
        this.classList.add('active');
        
        // Show/hide quantity groups
        var cartonGroup = root.querySelector('#carton-quantity-group');
        var piecesGroup = root.querySelector('#pieces-quantity-group');
        
        if (unit === 'carton') {
          cartonGroup.style.display = 'flex';
          piecesGroup.style.display = 'none';
        } else {
          cartonGroup.style.display = 'none';
          piecesGroup.style.display = 'flex';
        }
      });
    });
    
    // Set initial active state
    var cartonTab = root.querySelector('.segmented-tab[data-unit="carton"]');
    if (cartonTab) {
      cartonTab.classList.add('active');
    }
    
    // Handle quantity button clicks
    var quantityBtns = root.querySelectorAll('.quantity-btn[data-action]');
    quantityBtns.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var action = this.dataset.action;
        var unit = this.dataset.unit;
        var inputId = unit === 'carton' ? 'carton-input' : 'pieces-input';
        var input = root.querySelector('#' + inputId);
        if (!input) return;
        
        var currentValue = parseInt(input.value) || 0;
        var newValue = currentValue;
        
        if (unit === 'carton') {
          // Cartons: min 1, +/- 1
          if (action === 'increase') {
            newValue = currentValue + 1;
          } else if (action === 'decrease' && currentValue > 1) {
            newValue = currentValue - 1;
          }
        } else {
          // Pieces: min 100, +/- 100
          if (action === 'increase') {
            newValue = currentValue + 100;
          } else if (action === 'decrease' && currentValue > 100) {
            newValue = currentValue - 100;
          }
        }
        
        input.value = newValue;
      });
    });
    
    // Handle Mix Colours dropdown change
    if (colourSelect && mixColoursContainer) {
      colourSelect.addEventListener('change', function () {
        if (this.value === 'mix') {
          mixColoursContainer.style.display = 'block';
        } else {
          mixColoursContainer.style.display = 'none';
        }
      });
    }
    
    if (selectedCode && codeSelect && global.OswalSearchIndex) {
      var options = Array.from(codeSelect.options);
      var normalize = global.OswalSearchIndex.normalizeQuery;
      var match = options.find(function (option) {
        return option.value.toLowerCase() === selectedCode.toLowerCase();
      }) || options.find(function (option) {
        return normalize(option.value) === normalize(selectedCode);
      });
      if (match) codeSelect.value = match.value;
    }
    if (codeSelect && colourSelect && variants) {
      variants.syncColourToCode(product, codeSelect, colourSelect);
      codeSelect.addEventListener('change', function () {
        variants.syncColourToCode(product, codeSelect, colourSelect);
      });
    }

    // Keep multi-code enquiries in sync with searches and subsequent changes.
    var quote = root.querySelector('.buyer-notes a[href^="https://wa.me/"]');
    if (quote && codeSelect && codeSelect.options.length > 1) {
      var baseQuote = quote.href;
      function updateQuote() {
        var selected = codeSelect.value;
        if (!selected) {
          quote.href = baseQuote;
          return;
        }
        var size = (product.specs.size || [])[codeSelect.selectedIndex];
        var item = product.name + ' ' + selected + (size ? ' (' + size + ')' : '');
        var url = new URL(baseQuote);
        url.searchParams.set('text', 'Please quote for ' + item + '. Quantity and delivery PIN code: ');
        quote.href = url.href;
      }
      updateQuote();
      codeSelect.addEventListener('change', updateQuote);
    }

    root.querySelector('.add-to-cart-detail').addEventListener('click', function () {
      if (!global.OswalCategoryPage) return;
      
      var selectedColour = colourSelect ? colourSelect.value : null;
      
      // Handle Mix Colours selection
      if (selectedColour === 'mix' && mixColoursContainer) {
        var checkedBoxes = mixColoursContainer.querySelectorAll('.mix-colour-checkbox:checked');
        if (checkedBoxes.length === 0) {
          alert('Please select at least one colour for your mix.');
          return;
        }
        var mixedColours = Array.prototype.slice.call(checkedBoxes).map(function (box) {
          return box.value;
        });
        selectedColour = 'Mix: ' + mixedColours.join(', ');
      }
      
      // Get quantity and unit
      var cartonInput = root.querySelector('#carton-input');
      var piecesInput = root.querySelector('#pieces-input');
      var quantity, unit;
      
      if (currentUnit === 'carton') {
        quantity = cartonInput ? parseInt(cartonInput.value) : 1;
        unit = 'carton';
      } else {
        quantity = piecesInput ? parseInt(piecesInput.value) : 100;
        unit = 'pieces';
      }
      
      var ok = global.OswalCategoryPage.addItem(
        product,
        quantity,
        category,
        codeSelect ? codeSelect.value : null,
        selectedColour,
        unit
      );
      if (ok) {
        var btn = root.querySelector('.add-to-cart-detail');
        var original = btn.textContent;
        btn.textContent = 'Added to cart ✓';
        global.setTimeout(function () { btn.textContent = original; }, 1600);
      }
    });

    var mainImage = document.getElementById('product-detail-image');
    if (mainImage) {
      mainImage.addEventListener('click', function () {
        openLightbox(mainImage.src, productName);
      });
    }

    root.querySelectorAll('.product-detail-thumb').forEach(function (thumb) {
      thumb.addEventListener('click', function () {
        root.querySelectorAll('.product-detail-thumb').forEach(function (el) {
          el.classList.remove('active');
        });
        thumb.classList.add('active');
        if (mainImage) mainImage.src = thumb.dataset.src;
      });
    });
  }

  function init() {
    wireLightbox();
    var root = document.getElementById('product-detail-root');
    
    if (!root) {
      return;
    }
    
    if (!global.OswalProductRegistry) {
      setTimeout(init, 100);
      return;
    }

    var entry = null;
    var code = getParams().code;

    // Try static URL first
    var staticUrl = getStaticUrlParams();
    
    if (!staticUrl) {
      staticUrl = getStaticUrlParamsFromPath();
    }
    
    if (staticUrl) {
      entry = findEntryByStaticUrl(staticUrl);
    }

    // Fall back to query parameters
    if (!staticUrl) {
      var params = getParams();
      if (params.page && params.id) {
        entry = global.OswalProductRegistry.find(params.page, params.id);
        code = params.code;
      }
    }

    if (!entry) {
      renderNotFound(root); 
      return;
    }
    if (!staticUrl) {
      global.location.replace(entry.staticUrl + (code ? '?code=' + encodeURIComponent(code) : ''));
      return;
    }
    renderProduct(entry, code);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})(typeof window !== 'undefined' ? window : this);
