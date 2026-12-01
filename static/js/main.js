function showToast(message, isError = false) {
  const toast = document.getElementById("toast");
  if (!toast) return;
  toast.textContent = message;
  toast.style.background = isError ? "#a33a35" : "#17243d";
  toast.classList.add("show");
  window.clearTimeout(showToast.timer);
  showToast.timer = window.setTimeout(() => toast.classList.remove("show"), 3000);
}

async function fetchJson(url, options) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Request failed");
  return data;
}

function setupMenu() {
  const toggle = document.querySelector(".menu-toggle");
  const links = document.querySelector(".nav-links");
  if (!toggle || !links) return;
  toggle.addEventListener("click", () => {
    const open = links.classList.toggle("open");
    toggle.setAttribute("aria-expanded", String(open));
  });
}

function setupShop() {
  const grid = document.getElementById("shop-product-grid");
  if (!grid) return;
  const urlCategory = new URLSearchParams(window.location.search).get("category");
  const categoryControl = document.getElementById("filter-category");
  if (urlCategory && categoryControl) {
    const matching = Array.from(categoryControl.options).find((option) => option.value.toLowerCase() === urlCategory.toLowerCase());
    if (matching) categoryControl.value = matching.value;
  }
  const controls = [
    "filter-q", "filter-category", "filter-gender", "filter-min", "filter-max",
    "filter-occasion", "sort-products"
  ].map((id) => document.getElementById(id)).filter(Boolean);
  let debounceTimer;
  let currentPage = 1;

  async function loadProducts(reset = true) {
    if (reset) {
      currentPage = 1;
      grid.innerHTML = "";
    }
    const params = new URLSearchParams();
    params.set("page", String(currentPage));
    params.set("per_page", "12");
    const values = {
      q: "filter-q", category: "filter-category", gender: "filter-gender",
      min_price: "filter-min", max_price: "filter-max", occasion: "filter-occasion",
      sort: "sort-products"
    };
    Object.entries(values).forEach(([key, id]) => {
      const element = document.getElementById(id);
      if (element && element.value) params.set(key, element.value);
    });
    document.querySelectorAll('input[name="color"]:checked').forEach((input) => params.append("color", input.value));
    document.querySelectorAll('input[name="size"]:checked').forEach((input) => params.append("size", input.value));
    try {
      const data = await fetchJson(`/api/products/search?${params.toString()}`);
      data.products.forEach((product) => grid.insertAdjacentHTML("beforeend", productCardHtml(product)));
      document.getElementById("product-count").textContent = `Showing ${grid.children.length} of ${data.total} products`;
      const loadMore = document.getElementById("load-more");
      loadMore.hidden = currentPage >= data.pages;
    } catch (error) {
      showToast(error.message, true);
    }
  }

  function productCardHtml(product) {
    const image = product.primary_image
      ? `<img src="/static/${product.primary_image}" alt="${escapeHtml(product.name)}">`
      : `<div class="placeholder-image">${escapeHtml(product.name)}</div>`;
    const swatches = product.colors.map((color) =>
      `<span class="swatch" style="--swatch:${color.hex}" title="${escapeHtml(color.name)}"></span>`
    ).join("");
    const sizes = product.available_sizes.filter((size) => size.stock_qty > 0).map((size) => size.label).join(", ");
    return `<article class="product-card">
      <a class="product-image" href="/product/${product.id}">${image}</a>
      <div class="product-info">
        <p class="product-category">${escapeHtml(product.category)} · ${escapeHtml(product.gender)}</p>
        <h3><a href="/product/${product.id}">${escapeHtml(product.name)}</a></h3>
        <p class="price">₹${Math.round(product.price)}</p>
        <div class="swatches">${swatches}</div>
        <p><strong>Sizes:</strong> ${escapeHtml(sizes || "Unavailable")}</p>
        <button class="button outline wishlist-heart" type="button" data-product-id="${product.id}">♡ Wishlist</button>
        <button class="button primary shop-add-cart" type="button" data-product-id="${product.id}">Add to Cart</button>
      </div>
    </article>`;
  }

  controls.forEach((control) => control.addEventListener(control.type === "text" || control.type === "search" || control.type === "number" ? "input" : "change", () => {
    window.clearTimeout(debounceTimer);
    debounceTimer = window.setTimeout(() => loadProducts(true), 220);
  }));
  document.querySelectorAll('input[name="color"], input[name="size"]').forEach((input) => input.addEventListener("change", () => loadProducts(true)));
  document.getElementById("load-more").addEventListener("click", () => {
    currentPage += 1;
    loadProducts(false);
  });
  loadProducts(true);
}

function escapeHtml(value) {
  const div = document.createElement("div");
  div.textContent = value == null ? "" : String(value);
  return div.innerHTML;
}

function setupProductDetail() {
  document.querySelectorAll(".swatch-button").forEach((button) => {
    button.addEventListener("click", () => {
      const detail = document.getElementById("detail-image");
      if (detail) detail.style.background = button.dataset.hex;
    });
  });
  document.querySelectorAll(".size-button:not(.out-of-stock)").forEach((button) => {
    button.addEventListener("click", () => {
      const selected = button.classList.toggle("selected");
      if (selected) document.querySelectorAll(".size-button.selected").forEach((other) => { if (other !== button) other.classList.remove("selected"); });
    });
  });
}

async function setupWishlist() {
  document.querySelectorAll(".wishlist-heart").forEach((button) => {
    button.addEventListener("click", async () => {
      const productId = Number(button.dataset.productId);
      try {
        const data = await fetchJson("/api/wishlist/add", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({product_id: productId})
        });
        showToast(data.already_saved ? "Already in your wishlist" : "Added to wishlist");
      } catch (error) {
        if (error.message === "Login required") window.location.href = "/auth/login";
        else showToast(error.message, true);
      }
    });
  });
  document.querySelectorAll(".wishlist-remove").forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        await fetchJson("/api/wishlist/remove", {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({product_id: Number(button.dataset.productId)})
        });
        button.closest("[data-wishlist-product]").remove();
        showToast("Removed from wishlist");
      } catch (error) {
        showToast(error.message, true);
      }
    });
  });
}

async function checkHomepageHealth() {
  if (!document.querySelector(".hero")) return;
  try { await fetch("/api/health"); } catch (_) {}
}

document.addEventListener("DOMContentLoaded", () => {
  setupMenu();
  setupShop();
  setupProductDetail();
  setupWishlist();
  checkHomepageHealth();
  setupCart();
  setupReviews();
  updateCartCount();
});

function csrfHeaders(extra = {}) {
  const token = document.querySelector('meta[name="csrf-token"]');
  return Object.assign({"Content-Type": "application/json", "X-CSRFToken": token ? token.content : ""}, extra);
}

async function updateCartCount() {
  const badge = document.getElementById("cart-count");
  if (!badge) return;
  try {
    const response = await fetch("/api/cart/count");
    if (!response.ok) return;
    const data = await response.json();
    badge.textContent = data.count;
  } catch (_) {}
}

function setupCart() {
  document.querySelectorAll(".shop-add-cart").forEach((button) => {
    button.addEventListener("click", async () => {
      const sizes = await fetch(`/api/products/search?per_page=1&q=&page=1`).catch(() => null);
      window.location.href = `/product/${button.dataset.productId}`;
    });
  });

  const detailCart = document.querySelector(".add-to-cart");
  if (detailCart) {
    detailCart.addEventListener("click", async () => {
      const selectedSize = document.querySelector(".size-button.selected");
      const selectedColor = document.querySelector(".swatch-button.active");
      if (!selectedSize) {
        showToast("Please select a size", true);
        return;
      }
      const color = selectedColor ? selectedColor.dataset.color : (document.querySelector(".swatch-button")?.dataset.color || "");
      try {
        const response = await fetch("/api/cart/add", {
          method: "POST",
          headers: csrfHeaders(),
          body: JSON.stringify({product_id: Number(detailCart.dataset.productId), color, size: selectedSize.dataset.size, quantity: 1})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not add to cart");
        showToast(data.message);
        const badge = document.getElementById("cart-count");
        if (badge) badge.textContent = data.cart_count;
      } catch (error) {
        showToast(error.message, true);
      }
    });
  }

  document.querySelectorAll(".swatch-button").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".swatch-button").forEach((item) => item.classList.remove("active"));
      button.classList.add("active");
    });
  });

  document.querySelectorAll(".cart-row").forEach((row) => {
    const input = row.querySelector(".quantity-control input");
    let timer;
    async function saveQuantity(quantity) {
      try {
        const response = await fetch("/api/cart/update", {
          method: "POST",
          headers: csrfHeaders(),
          body: JSON.stringify({cart_item_id: Number(row.dataset.cartId), quantity})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not update cart");
        if (quantity <= 0) row.remove();
        else row.querySelector(".cart-line-total").textContent = "Updated";
        const badge = document.getElementById("cart-count");
        if (badge) badge.textContent = data.cart_count;
      } catch (error) {
        showToast(error.message, true);
      }
    }
    row.querySelector('[data-action="minus"]').addEventListener("click", () => {
      input.value = Math.max(0, Number(input.value) - 1);
      saveQuantity(Number(input.value));
    });
    row.querySelector('[data-action="plus"]').addEventListener("click", () => {
      input.value = Number(input.value) + 1;
      saveQuantity(Number(input.value));
    });
    input.addEventListener("input", () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => saveQuantity(Number(input.value)), 350);
    });
    row.querySelector(".cart-remove").addEventListener("click", () => saveQuantity(0));
  });

  const cancelButton = document.querySelector(".cancel-order");
  if (cancelButton) {
    cancelButton.addEventListener("click", async () => {
      if (!window.confirm("Cancel this order?")) return;
      try {
        const response = await fetch(`/orders/${cancelButton.dataset.orderId}/cancel`, {
          method: "POST",
          headers: csrfHeaders()
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not cancel");
        showToast("Order cancelled");
        window.location.reload();
      } catch (error) {
        showToast(error.message, true);
      }
    });
  }

  const checkout = document.getElementById("checkout-form");
  if (checkout) {
    checkout.addEventListener("submit", (event) => {
      if (!checkout.checkValidity()) {
        event.preventDefault();
        showToast("Please complete the required checkout fields", true);
      }
    });
  }
}

function setupReviews() {
  const section = document.getElementById("reviews-section");
  if (!section) return;
  const productId = section.dataset.productId;

  async function loadReviews() {
    try {
      const response = await fetch(`/api/reviews/${productId}`);
      const reviews = await response.json();
      const average = reviews.length ? reviews.reduce((sum, review) => sum + review.rating, 0) / reviews.length : 0;
      document.getElementById("review-average").textContent = reviews.length ? `${average.toFixed(1)} / 5 (${reviews.length} reviews)` : "No reviews yet";
      document.getElementById("review-list").innerHTML = reviews.map((review) =>
        `<article class="review-card"><div><strong>${escapeHtml(review.username)}</strong>${review.verified_purchase ? '<span class="verified-badge">Verified purchase</span>' : ""}</div><p class="stars">${"★".repeat(review.rating)}${"☆".repeat(5-review.rating)}</p><h3>${escapeHtml(review.title)}</h3><p>${escapeHtml(review.body)}</p><button type="button" class="button outline helpful-review" data-review-id="${review.id}">Helpful (${review.helpful_count})</button></article>`
      ).join("");
      document.querySelectorAll(".helpful-review").forEach((button) => {
        button.addEventListener("click", async () => {
          try {
            const response = await fetch("/reviews/helpful", {method:"POST", headers:csrfHeaders(), body:JSON.stringify({review_id:Number(button.dataset.reviewId)})});
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || "Could not mark helpful");
            button.textContent = `Helpful (${data.helpful_count})`;
          } catch (error) { showToast(error.message, true); }
        });
      });
    } catch (_) {
      document.getElementById("review-average").textContent = "Could not load reviews";
    }
  }

  document.querySelectorAll("#star-selector button").forEach((star) => {
    star.addEventListener("click", () => {
      const rating = Number(star.dataset.rating);
      document.getElementById("review-rating").value = rating;
      document.querySelectorAll("#star-selector button").forEach((item) => {
        item.textContent = Number(item.dataset.rating) <= rating ? "★" : "☆";
      });
    });
  });
  const form = document.getElementById("review-form");
  if (form) {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const formData = new FormData(form);
      formData.set("product_id", productId);
      try {
        const response = await fetch("/reviews/add", {
          method:"POST",
          headers:{"X-CSRFToken":document.querySelector('meta[name="csrf-token"]')?.content || ""},
          body:formData
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not submit review");
        showToast("Review submitted");
        form.reset();
        loadReviews();
      } catch (error) { showToast(error.message, true); }
    });
  }
  loadReviews();
}
