// static/js/product-detail.js

let colorData = [];
let currentColorId = null;
let currentVariantId = null;
let currentStock = 0;

document.addEventListener('DOMContentLoaded', function () {
    initProductDetail();
});

function initProductDetail() {
    // Load color data from django json_script
    const jsonElement = document.getElementById('color-data');
    if (jsonElement) {
        try {
            colorData = JSON.parse(jsonElement.textContent);
        } catch (e) {
            console.error("Failed to parse color data", e);
        }
    }

    initColorSelection();
    setupEventListeners();
}

function setupEventListeners() {
    // Quantity buttons are handled inline via onclick for now
    // You can convert them to event listeners later if you want
}

// ===================== URL & State Management =====================
function getUrlParams() {
    return new URLSearchParams(window.location.search);
}

function updateUrl() {
    const params = getUrlParams();
    if (currentColorId) params.set('color', currentColorId);
    if (currentVariantId) params.set('variant', currentVariantId);
    else params.delete('variant');

    const qty = parseInt(document.getElementById('quantity')?.value) || 1;
    if (qty > 1) params.set('qty', qty);
    else params.delete('qty');

    const newUrl = `${window.location.pathname}?${params.toString()}`;
    history.replaceState(null, '', newUrl);
}

// ===================== COLOR & SIZE SELECTION =====================
function selectColor(btn, colorId) {
    currentColorId = parseInt(colorId);
    currentVariantId = null;
    currentStock = 0;
    resetQuantity();
    document.getElementById('stock-info').textContent = '';

    const addButton = document.getElementById('add-to-cart-btn');
    if (addButton) {
        addButton.disabled = true;
        addButton.textContent = 'SELECT A SIZE';
    }

    // UI Update
    document.querySelectorAll('.color-swatch').forEach(b => {
        b.classList.remove('border-red-600', 'bg-red-50', 'ring-2', 'ring-red-200');
        b.classList.add('border-gray-200');
        b.setAttribute('aria-pressed', 'false');
    });
    btn.classList.remove('border-gray-200');
    btn.classList.add('border-red-600', 'ring-2', 'ring-red-200');
    btn.setAttribute('aria-pressed', 'true');

    const selected = colorData.find(c => c.color.id === currentColorId);
    if (!selected) return;

    document.getElementById('selected-color-name').textContent = selected.color.name;

    if (selected.images?.length > 0) {
        document.getElementById('main-image').src = selected.images[0].image.url;
    }

    rebuildThumbnails(selected.images);
    updateSizes(selected.variants);

    updateUrl();
}

function rebuildThumbnails(images) {
    const container = document.getElementById('thumbnail-container');
    container.innerHTML = '';

    images.forEach((img, index) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.className = `thumbnail aspect-square w-16 shrink-0 cursor-pointer overflow-hidden rounded-xl border-2 border-transparent transition-all hover:border-red-400 focus:outline-none focus-visible:ring-2 focus-visible:ring-red-500 sm:w-full ${index === 0 ? 'border-red-600' : ''}`;
        button.setAttribute('aria-label', `View product image ${index + 1}`);
        button.setAttribute('aria-pressed', index === 0 ? 'true' : 'false');
        button.innerHTML = `<img src="${img.image.url}" alt="" class="h-full w-full object-cover">`;
        button.onclick = () => changeMainImage(button);
        container.appendChild(button);
    });
}

function updateSizes(variants) {
    const container = document.getElementById('size-options');
    container.innerHTML = '';

    variants.forEach(variant => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = `min-h-11 rounded-xl border-2 px-4 py-2.5 font-medium transition-all focus:outline-none focus-visible:ring-2 focus-visible:ring-red-500 sm:rounded-2xl sm:px-6 sm:py-3 ${
            variant.stock > 0 ? 'border-gray-300 hover:border-red-600' : 'border-gray-200 text-gray-400 line-through cursor-not-allowed'
        }`;
        btn.textContent = variant.size.name;
        btn.dataset.variantId = variant.id;
        btn.disabled = variant.stock <= 0;
        btn.setAttribute('aria-label', `${variant.size.name}${variant.stock > 0 ? '' : ', out of stock'}`);
        btn.setAttribute('aria-pressed', 'false');

        if (variant.stock > 0) {
            btn.onclick = () => selectSize(btn, variant.id, variant.stock);
        }
        container.appendChild(btn);
    });
}

function selectSize(btn, variantId, stock) {
    currentVariantId = variantId;
    currentStock = stock || 0;

    document.querySelectorAll('#size-options button').forEach(b => {
        b.classList.remove('border-red-600', 'bg-red-50');
        b.setAttribute('aria-pressed', 'false');
    });
    btn.classList.add('border-red-600', 'bg-red-50');
    btn.setAttribute('aria-pressed', 'true');

    resetQuantity();
    const addButton = document.getElementById('add-to-cart-btn');
    if (addButton) {
        addButton.disabled = false;
        addButton.textContent = 'ADD TO CART';
    }
    updateUrl();
}

// ===================== IMAGE GALLERY =====================
function changeMainImage(thumb) {
    document.querySelectorAll('.thumbnail').forEach(t => {
        t.classList.remove('border-red-600');
        t.setAttribute('aria-pressed', 'false');
    });
    thumb.classList.add('border-red-600');
    thumb.setAttribute('aria-pressed', 'true');
    document.getElementById('main-image').src = thumb.querySelector('img').src;
}

// ===================== QUANTITY =====================
function changeQty(change) {
    const input = document.getElementById('quantity');
    let qty = parseInt(input.value) || 1;
    qty = Math.max(1, Math.min(qty + change, currentStock || 1));
    input.value = qty;

    updateQuantityButtons();
    showStockInfo();
    updateUrl();
}

function updateQuantityButtons() {
    const qty = parseInt(document.getElementById('quantity').value) || 1;
    const minusBtn = document.querySelector('.qty-minus');
    const plusBtn = document.querySelector('.qty-plus');

    if (minusBtn) minusBtn.disabled = qty <= 1;
    if (plusBtn) plusBtn.disabled = qty >= currentStock;
}

function resetQuantity() {
    const input = document.getElementById('quantity');
    input.value = 1;
    updateQuantityButtons();
    showStockInfo();
}

function showStockInfo() {
    const stockEl = document.getElementById('stock-info');
    const qty = parseInt(document.getElementById('quantity').value) || 1;
    const remaining = currentStock - qty;

    if (remaining <= 0) {
        stockEl.textContent = "Out of stock";
        stockEl.className = "text-red-600 font-medium";
    } else if (remaining <= 5) {
        stockEl.textContent = `Only ${remaining} left in stock!`;
        stockEl.className = "text-amber-600 font-medium";
    } else {
        stockEl.textContent = "";
        stockEl.className = "";
    }
}

// ===================== ADD TO CART =====================
function addToCartDetail() {
    if (!currentVariantId) {
        alert("Please select a size first.");
        return;
    }

    const qty = parseInt(document.getElementById('quantity').value) || 1;

    if (qty > currentStock) {
        alert(`Sorry, only ${currentStock} items available.`);
        document.getElementById('quantity').value = currentStock;
        return;
    }

    const addBtn = document.getElementById('add-to-cart-btn');
    const originalText = addBtn.textContent;

    addBtn.textContent = "ADDING...";
    addBtn.disabled = true;

    fetch(`/cart/add/${currentVariantId}/`, {
        method: 'POST',
        headers: {
            'X-CSRFToken': getCSRFToken(),
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: `quantity=${qty}`
    })
    .then(res => res.json())
    .then(data => {
        if (data.status === 'success') {
            addBtn.textContent = "✓ ADDED!";
            addBtn.classList.add('bg-green-600');
            showToast(data.message);

            // Update navbar cart count
            document.dispatchEvent(new CustomEvent('cartUpdated', {
                detail: { cart_count: data.cart_count }
            }));

            setTimeout(() => {
                addBtn.textContent = originalText;
                addBtn.classList.remove('bg-green-600');
                addBtn.disabled = false;
            }, 1800);
        } else {
            alert(data.message || "Failed to add to cart");
            addBtn.textContent = originalText;
            addBtn.disabled = false;
        }
    })
    .catch(() => {
        alert("Something went wrong");
        addBtn.textContent = originalText;
        addBtn.disabled = false;
    });
}

// ===================== UTILITIES =====================
function getCSRFToken() {
    return document.querySelector('[name=csrfmiddlewaretoken]')?.value || getCookie('csrftoken');
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie) {
        const cookies = document.cookie.split(';');
        for (let cookie of cookies) {
            cookie = cookie.trim();
            if (cookie.startsWith(name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

function showToast(message) {
    let toast = document.getElementById('toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'toast';
        toast.style.cssText = `
            position:fixed; bottom:20px; left:50%; transform:translateX(-50%);
            background:#166534; color:white; padding:16px 24px; border-radius:12px;
            z-index:10000; box-shadow:0 10px 15px -3px rgb(0 0 0 / 0.1);
        `;
        document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.style.opacity = '1';
    setTimeout(() => { toast.style.opacity = '0'; }, 2500);
}

// ===================== RESTORE FROM URL =====================
function initColorSelection() {
    const params = getUrlParams();
    let colorParam = params.get('color');
    let variantParam = params.get('variant');
    let qtyParam = parseInt(params.get('qty'));

    let targetBtn = colorParam 
        ? document.querySelector(`.color-swatch[data-color-id="${colorParam}"]`)
        : document.querySelector('.color-swatch');

    if (targetBtn) {
        targetBtn.click();

        setTimeout(() => {
            if (variantParam) {
                const sizeBtn = document.querySelector(`#size-options button[data-variant-id="${variantParam}"]`);
                if (sizeBtn) sizeBtn.click();
            }

            if (qtyParam && qtyParam > 1) {
                const qtyInput = document.getElementById('quantity');
                if (qtyInput) {
                    qtyInput.value = Math.min(qtyParam, currentStock || qtyParam);
                    updateQuantityButtons();
                    showStockInfo();
                }
            }
        }, 120);
    }
}

function toggleAccordion(btn) {
    const content = btn.nextElementSibling;
    const icon = btn.querySelector('span:last-child');

    content.classList.toggle('hidden');
    const isExpanded = !content.classList.contains('hidden');
    btn.setAttribute('aria-expanded', isExpanded);
    icon.textContent = isExpanded ? '−' : '+';
}

// ===================== PINCODE CHECKER =====================
function checkPincodeAvailability() {
    const input = document.getElementById('pincode-input');
    const result = document.getElementById('pincode-result');
    const btn = document.getElementById('check-pincode-btn');

    if (!input || !result || !btn) return;

    const pincode = input.value.trim();
    const productId = btn.dataset.productId;   // comes from data-product-id

    if (!/^\d{6}$/.test(pincode)) {
        result.textContent = "Please enter a valid 6-digit pincode.";
        result.className = "text-sm mt-3 text-red-600";
        return;
    }

    result.textContent = "Checking...";
    result.className = "text-sm mt-3 text-gray-500";

    fetch(`/products/check-pincode/?pincode=${pincode}&product_id=${productId}`)
        .then(res => res.json())
        .then(data => {
            result.textContent = data.message;
            result.className = data.available
                ? "text-sm mt-3 text-green-600 font-medium"
                : "text-sm mt-3 text-red-600 font-medium";
        })
        .catch(() => {
            result.textContent = "Something went wrong. Please try again.";
            result.className = "text-sm mt-3 text-red-600";
        });
}

// Attach events when the page is ready
document.addEventListener('DOMContentLoaded', function () {
    const btn = document.getElementById('check-pincode-btn');
    const input = document.getElementById('pincode-input');

    if (btn) {
        btn.addEventListener('click', checkPincodeAvailability);
    }

    if (input) {
        input.addEventListener('keypress', function (e) {
            if (e.key === 'Enter') {
                e.preventDefault();
                checkPincodeAvailability();
            }
        });
    }
});