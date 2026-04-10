document.addEventListener("DOMContentLoaded", () => {
  const root = document.documentElement;
  const savedTheme = localStorage.getItem("inventory-theme");
  if (savedTheme) {
    root.setAttribute("data-bs-theme", savedTheme);
  }

  const themeToggle = document.getElementById("themeToggle");
  if (themeToggle) {
    themeToggle.addEventListener("click", () => {
      const currentTheme = root.getAttribute("data-bs-theme") || "light";
      const nextTheme = currentTheme === "light" ? "dark" : "light";
      root.setAttribute("data-bs-theme", nextTheme);
      localStorage.setItem("inventory-theme", nextTheme);
    });
  }

  const tableSearch = document.getElementById("tableSearch");
  const categoryFilter = document.getElementById("categoryFilter");
  const productsTable = document.getElementById("productsTable");

  function applyTableFilter() {
    if (!productsTable) return;

    const rows = productsTable.querySelectorAll("tbody tr");
    const q = (tableSearch?.value || "").toLowerCase().trim();
    const selectedCategory = (categoryFilter?.value || "").toLowerCase().trim();

    rows.forEach((row) => {
      const rowText = row.textContent.toLowerCase();
      const rowCategory = (row.getAttribute("data-category") || "").toLowerCase();
      const matchesSearch = !q || rowText.includes(q);
      const matchesCategory = !selectedCategory || rowCategory === selectedCategory;
      row.style.display = matchesSearch && matchesCategory ? "" : "none";
    });
  }

  if (tableSearch) {
    tableSearch.addEventListener("input", applyTableFilter);
  }
  if (categoryFilter) {
    categoryFilter.addEventListener("change", applyTableFilter);
  }

  const adjustStockModal = document.getElementById("adjustStockModal");
  const adjustStockForm = document.getElementById("adjustStockForm");
  if (adjustStockModal && adjustStockForm) {
    adjustStockModal.addEventListener("show.bs.modal", (event) => {
      const button = event.relatedTarget;
      const productId = button.getAttribute("data-product-id");
      const productName = button.getAttribute("data-product-name");
      const currentQty = button.getAttribute("data-current-qty");

      adjustStockForm.action = `/products/${productId}/adjust-stock`;
      const nameEl = document.getElementById("adjustStockProductName");
      const qtyEl = document.getElementById("adjustStockCurrentQty");
      if (nameEl) nameEl.textContent = `Product: ${productName}`;
      if (qtyEl) qtyEl.textContent = `Current quantity: ${currentQty}`;
    });
  }

  const editProductModal = document.getElementById("editProductModal");
  const editProductForm = document.getElementById("editProductForm");
  if (editProductModal && editProductForm) {
    editProductModal.addEventListener("show.bs.modal", (event) => {
      const button = event.relatedTarget;
      const productId = button.getAttribute("data-product-id");
      editProductForm.action = `/products/${productId}/edit`;

      document.getElementById("editName").value = button.getAttribute("data-name");
      document.getElementById("editSku").value = button.getAttribute("data-sku");
      document.getElementById("editCategory").value = button.getAttribute("data-category");
      document.getElementById("editPrice").value = button.getAttribute("data-price");
      document.getElementById("editQuantity").value = button.getAttribute("data-quantity");
      document.getElementById("editThreshold").value = button.getAttribute("data-threshold");
      document.getElementById("editSupplier").value = button.getAttribute("data-supplier");
    });
  }
});
