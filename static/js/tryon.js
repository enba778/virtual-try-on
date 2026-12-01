function phase3JsonHeaders(extra = {}) {
  const token = document.querySelector('meta[name="csrf-token"]');
  return Object.assign({"Content-Type": "application/json", "X-CSRFToken": token ? token.content : ""}, extra);
}

function setupTryonStudio() {
  const form = document.getElementById("tryon-form");
  if (!form) return;

  document.querySelectorAll(".studio-tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".studio-tab").forEach((item) => item.classList.remove("active"));
      tab.classList.add("active");
      document.getElementById("tryon-mode").value = tab.dataset.mode;
      document.querySelectorAll(".mode-panel").forEach((panel) => {
        panel.hidden = panel.dataset.panel !== tab.dataset.mode;
      });
    });
  });

  function preview(inputId, previewId) {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);
    if (!input || !preview) return;
    input.addEventListener("change", () => {
      if (!input.files.length) return;
      preview.src = URL.createObjectURL(input.files[0]);
      preview.hidden = false;
    });
  }
  preview("user-photo", "user-preview");
  preview("clothing-photo", "clothing-preview");

  document.querySelectorAll(".drop-zone").forEach((zone) => {
    ["dragenter", "dragover"].forEach((name) => zone.addEventListener(name, (event) => {
      event.preventDefault();
      zone.classList.add("dragging");
    }));
    ["dragleave", "drop"].forEach((name) => zone.addEventListener(name, (event) => {
      event.preventDefault();
      zone.classList.remove("dragging");
    }));
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const overlay = document.getElementById("loading-overlay");
    const result = document.getElementById("tryon-result");
    overlay.hidden = false;
    try {
      const response = await fetch("/tryon/analyze", {method: "POST", body: new FormData(form)});
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Analysis failed");
      renderTryonResult(data);
      result.hidden = false;
      showToast("Analysis complete");
    } catch (error) {
      showToast(error.message, true);
    } finally {
      overlay.hidden = true;
    }
  });
}

function renderTryonResult(data) {
  const container = document.getElementById("tryon-result-content");
  const recommendationHtml = (data.recommendations || []).map((item) => `<li>${escapeHtml(item)}</li>`).join("");
  const matchedHtml = (data.matched_products || []).map((product) =>
    `<article class="product-card"><a class="product-image" href="/product/${product.id}">${product.primary_image ? `<img src="/static/${product.primary_image}" alt="${escapeHtml(product.name)}">` : `<div class="placeholder-image">${escapeHtml(product.name)}</div>`}</a><div class="product-info"><h3>${escapeHtml(product.name)}</h3><p>Match ${product.score}%</p><p class="price">₹${Math.round(product.price)}</p></div></article>`
  ).join("");
  const saveButton = data.product ? `<button class="button primary save-wardrobe" type="button" data-session-id="${data.session_id}" data-product-id="${data.product.id}">Save to Wardrobe</button>` : "";
  container.innerHTML = `
    <div class="result-card">
      <p class="eyebrow">${escapeHtml(data.mode === "clothing_photo" ? "Clothing match" : "User photo analysis")}</p>
      ${data.product ? `<h2>${escapeHtml(data.product.name)}</h2>` : "<h2>Matched Products</h2>"}
      ${scoreBar("Fit Score", data.fit_score)}
      ${scoreBar("Color Match", data.color_match_score)}
      ${scoreBar("Overall Match", data.overall_match_score)}
      <ul class="recommendations">${recommendationHtml}</ul>
      ${saveButton}
    </div>
    ${matchedHtml ? `<div class="matched-grid product-grid">${matchedHtml}</div>` : ""}`;
  container.querySelectorAll(".progress > div").forEach((bar) => {
    requestAnimationFrame(() => { bar.style.width = bar.dataset.score + "%"; });
  });
  container.querySelectorAll(".save-wardrobe").forEach(setupSaveWardrobe);
}

function scoreBar(label, score) {
  const value = Math.round(Number(score) || 0);
  const color = value > 75 ? "green" : value >= 50 ? "yellow" : "red";
  return `<div class="score-row"><span>${label}</span><strong>${value}%</strong></div><div class="progress ${color}"><div data-score="${value}" style="width:0"></div></div>`;
}

function setupSaveWardrobe(button) {
  if (!button) return;
  button.addEventListener("click", async () => {
    try {
      const response = await fetch("/tryon/save-to-wardrobe", {
        method: "POST",
        headers: phase3JsonHeaders(),
        body: JSON.stringify({session_id: Number(button.dataset.sessionId), product_id: Number(button.dataset.productId)})
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Could not save");
      showToast(data.already_saved ? "Already in your wardrobe" : "Saved to wardrobe");
    } catch (error) {
      showToast(error.message, true);
    }
  });
}

function setupWardrobeRemove() {
  document.querySelectorAll(".wardrobe-remove").forEach((button) => {
    button.addEventListener("click", async () => {
      try {
        const response = await fetch("/wardrobe/remove", {
          method: "POST",
          headers: phase3JsonHeaders(),
          body: JSON.stringify({item_id: Number(button.dataset.itemId)})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Could not remove");
        button.closest("[data-item-id]").remove();
        showToast("Removed from wardrobe");
      } catch (error) {
        showToast(error.message, true);
      }
    });
  });
}

function setupAssistant() {
  const form = document.getElementById("assistant-form");
  if (!form) return;
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      const response = await fetch("/assistant/recommend", {
        method: "POST",
        headers: phase3JsonHeaders(),
        body: JSON.stringify(Object.fromEntries(new FormData(form)))
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "Recommendation failed");
      renderAssistantProducts(data.products);
    } catch (error) {
      showToast(error.message, true);
    }
  });
}

function renderAssistantProducts(products) {
  const grid = document.getElementById("assistant-results-grid");
  if (!products.length) {
    grid.innerHTML = "<p>No products matched these preferences.</p>";
    return;
  }
  grid.innerHTML = products.map((product) =>
    `<article class="product-card"><a class="product-image" href="/product/${product.id}">${product.primary_image ? `<img src="/static/${product.primary_image}" alt="${escapeHtml(product.name)}">` : `<div class="placeholder-image">${escapeHtml(product.name)}</div>`}</a><div class="product-info"><span class="match-badge">${product.score}% match</span><h3><a href="/product/${product.id}">${escapeHtml(product.name)}</a></h3><p>${escapeHtml(product.reason)}</p><p class="price">₹${Math.round(product.price)}</p></div></article>`
  ).join("");
}

document.addEventListener("DOMContentLoaded", () => {
  setupTryonStudio();
  setupSaveWardrobe(document.querySelector(".save-wardrobe"));
  setupWardrobeRemove();
  setupAssistant();
});
