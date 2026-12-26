const form = document.querySelector("#productForm");
const searchForm = document.querySelector("#searchForm");
const table = document.querySelector("#productTable");
const toast = document.querySelector("#toast");
const mode = document.querySelector("#mode");
const submitButton = document.querySelector("#submitButton");
const cancelButton = document.querySelector("#cancelButton");

const fields = {
    id: document.querySelector("#productId"),
    name: document.querySelector("#productName"),
    price: document.querySelector("#productPrice"),
    quantity: document.querySelector("#productQuantity"),
    search: document.querySelector("#searchId"),
    count: document.querySelector("#productCount"),
    items: document.querySelector("#totalItems"),
    value: document.querySelector("#totalValue"),
    low: document.querySelector("#lowStock"),
    result: document.querySelector("#searchResult"),
};

let products = [];

function money(value) {
    return Number(value).toLocaleString("en-US", {
        style: "currency",
        currency: "USD",
    });
}

function showToast(message) {
    toast.textContent = message;
    toast.classList.add("show");
    window.clearTimeout(showToast.timer);
    showToast.timer = window.setTimeout(() => {
        toast.classList.remove("show");
    }, 2600);
}

async function api(path, options = {}) {
    const response = await fetch(path, {
        headers: {
            "Content-Type": "application/json",
        },
        ...options,
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.message || "Request failed.");
    }
    return data;
}

function updateSummary(summary) {
    fields.count.textContent = summary.product_count;
    fields.items.textContent = summary.total_items;
    fields.value.textContent = money(summary.total_value);
    fields.low.textContent = summary.low_stock;
}

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (character) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[character]);
}

function statusClass(status) {
    if (status === "Out of stock") {
        return "status danger";
    }
    if (status === "Low stock") {
        return "status warn";
    }
    return "status";
}

function renderTable() {
    if (products.length === 0) {
        table.innerHTML = `
            <tr class="empty-row">
                <td colspan="6">No products available. Add your first product from the form.</td>
            </tr>
        `;
        return;
    }

    table.innerHTML = products.map((product) => `
        <tr>
            <td><strong>${escapeHtml(product.id)}</strong></td>
            <td>${escapeHtml(product.name)}</td>
            <td>${money(product.price)}</td>
            <td>${product.quantity}</td>
            <td><span class="${statusClass(product.status)}">${product.status}</span></td>
            <td>
                <div class="row-actions">
                    <button class="small" data-edit="${escapeHtml(product.id)}">Update</button>
                    <button class="small delete" data-delete="${escapeHtml(product.id)}">Delete</button>
                </div>
            </td>
        </tr>
    `).join("");
}

async function loadProducts() {
    const data = await api("/api/products");
    products = data.products;
    updateSummary(data.summary);
    renderTable();
}

function productPayload() {
    return {
        id: fields.id.value.trim(),
        name: fields.name.value.trim(),
        price: fields.price.value,
        quantity: fields.quantity.value,
    };
}

function resetForm() {
    mode.value = "add";
    form.reset();
    fields.id.disabled = false;
    submitButton.textContent = "Add Product";
}

function editProduct(productId) {
    const product = products.find((item) => item.id === productId);
    if (!product) {
        showToast("Product not found.");
        return;
    }

    mode.value = "update";
    fields.id.value = product.id;
    fields.id.disabled = true;
    fields.name.value = product.name;
    fields.price.value = product.price;
    fields.quantity.value = product.quantity;
    submitButton.textContent = "Update Product";
    fields.name.focus();
}

async function deleteProduct(productId) {
    const product = products.find((item) => item.id === productId);
    const name = product ? product.name : productId;
    const confirmed = window.confirm(`Delete ${name}?`);
    if (!confirmed) {
        return;
    }

    const data = await api(`/api/products/${encodeURIComponent(productId)}`, {
        method: "DELETE",
    });
    showToast(data.message);
    await loadProducts();
}

function renderSearchResult(product) {
    fields.result.innerHTML = `
        <strong>Product Found</strong><br>
        Product ID: ${escapeHtml(product.id)}<br>
        Product Name: ${escapeHtml(product.name)}<br>
        Price: ${money(product.price)}<br>
        Quantity: ${product.quantity}<br>
        Status: ${product.status}
    `;
}

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const payload = productPayload();

    try {
        if (mode.value === "update") {
            const data = await api(`/api/products/${encodeURIComponent(payload.id)}`, {
                method: "PUT",
                body: JSON.stringify({
                    name: payload.name,
                    price: payload.price,
                    quantity: payload.quantity,
                }),
            });
            showToast(data.message);
        } else {
            const data = await api("/api/products", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            showToast(data.message);
        }

        resetForm();
        await loadProducts();
    } catch (error) {
        showToast(error.message);
    }
});

searchForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const productId = fields.search.value.trim();
    if (!productId) {
        return;
    }

    try {
        const data = await api(`/api/search?id=${encodeURIComponent(productId)}`);
        renderSearchResult(data.product);
        showToast(data.message);
    } catch (error) {
        fields.result.innerHTML = "<strong>Product Not Found</strong>";
        showToast(error.message);
    }
});

table.addEventListener("click", async (event) => {
    const editId = event.target.dataset.edit;
    const deleteId = event.target.dataset.delete;

    if (editId) {
        editProduct(editId);
    }

    if (deleteId) {
        try {
            await deleteProduct(deleteId);
        } catch (error) {
            showToast(error.message);
        }
    }
});

cancelButton.addEventListener("click", resetForm);

loadProducts().catch((error) => {
    showToast(error.message);
});
