/**
 * Online Library Management System - Frontend Controller
 */

const state = {
    books: [],
    statusFilter: "all",
    categoryFilter: "all",
    searchQuery: "",
};

const elements = {
    sidebar: document.getElementById("sidebar"),
    sidebarBackdrop: document.getElementById("sidebarBackdrop"),
    menuToggleBtn: document.getElementById("menuToggleBtn"),
    viewTitle: document.getElementById("viewTitle"),
    statTotal: document.getElementById("statTotal"),
    statAvailable: document.getElementById("statAvailable"),
    statIssued: document.getElementById("statIssued"),
    navBadgeAll: document.getElementById("navBadgeAll"),
    navBadgeAvailable: document.getElementById("navBadgeAvailable"),
    navBadgeIssued: document.getElementById("navBadgeIssued"),
    searchInput: document.getElementById("searchInput"),
    categoryFilter: document.getElementById("categoryFilter"),
    booksTableBody: document.getElementById("booksTableBody"),
    emptyState: document.getElementById("emptyState"),
    healthPill: document.getElementById("healthPill"),
    healthStatusText: document.getElementById("healthStatusText"),
    addBookForm: document.getElementById("addBookForm"),
    issueBookForm: document.getElementById("issueBookForm"),
    confirmDeleteBtn: document.getElementById("confirmDeleteBtn"),
    toastContainer: document.getElementById("toastContainer"),
};

function escapeHtml(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function showToast(message, isError = false) {
    const toast = document.createElement("div");
    toast.className = `toast ${isError ? "toast-error" : ""}`;
    toast.textContent = message;
    elements.toastContainer.appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, 3200);
}

function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    modal.classList.remove("hidden");
    const firstInput = modal.querySelector("input:not([type='hidden'])");
    if (firstInput) {
        setTimeout(() => firstInput.focus(), 50);
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    modal.classList.add("hidden");
}

function closeSidebar() {
    elements.sidebar.classList.remove("open");
    elements.sidebarBackdrop.classList.remove("open");
}

async function apiRequest(url, options = {}) {
    const response = await fetch(url, {
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {}),
        },
        ...options,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.error || "Something went wrong.");
    }
    return data;
}

function updateStats(stats) {
    const total = stats?.total ?? 0;
    const available = stats?.available ?? 0;
    const issued = stats?.issued ?? 0;

    elements.statTotal.textContent = total;
    elements.statAvailable.textContent = available;
    elements.statIssued.textContent = issued;

    elements.navBadgeAll.textContent = total;
    elements.navBadgeAvailable.textContent = available;
    elements.navBadgeIssued.textContent = issued;
}

function updateCategoryOptions(categories = []) {
    const current = state.categoryFilter;
    const options = ['<option value="all">All Categories</option>'];
    categories.forEach((cat) => {
        const safeCat = escapeHtml(cat);
        options.push(`<option value="${safeCat}">${safeCat}</option>`);
    });
    elements.categoryFilter.innerHTML = options.join("");
    if ([...elements.categoryFilter.options].some((opt) => opt.value === current)) {
        elements.categoryFilter.value = current;
    } else {
        state.categoryFilter = "all";
        elements.categoryFilter.value = "all";
    }
}

function renderBooks(books) {
    state.books = books;
    if (!books.length) {
        elements.booksTableBody.innerHTML = "";
        elements.emptyState.classList.remove("hidden");
        return;
    }

    elements.emptyState.classList.add("hidden");
    elements.booksTableBody.innerHTML = books
        .map((book) => {
            const initial = escapeHtml((book.title || "B").charAt(0).toUpperCase());
            const isAvailable = book.status === "available";
            const statusBadge = isAvailable
                ? '<span class="status-badge status-available">Available</span>'
                : '<span class="status-badge status-issued">Issued</span>';

            const issuedCell = isAvailable
                ? '<span class="book-author">—</span>'
                : `<span class="issued-student">${escapeHtml(book.issued_to)}</span>
                   <span class="issued-date">Issued ${escapeHtml(book.issued_at || "")}</span>`;

            const primaryAction = isAvailable
                ? `<button type="button" class="btn btn-sm btn-primary" data-action="issue" data-id="${book.id}">Issue Book</button>`
                : `<button type="button" class="btn btn-sm btn-outline-navy" data-action="return" data-id="${book.id}">Return Book</button>`;

            return `
                <tr>
                    <td>
                        <div class="book-cell">
                            <div class="book-avatar" aria-hidden="true">${initial}</div>
                            <div>
                                <span class="book-title">${escapeHtml(book.title)}</span>
                                <span class="book-author">by ${escapeHtml(book.author)}</span>
                            </div>
                        </div>
                    </td>
                    <td><span class="category-badge">${escapeHtml(book.category)}</span></td>
                    <td>${statusBadge}</td>
                    <td>${issuedCell}</td>
                    <td class="text-right">
                        <div class="row-actions">
                            ${primaryAction}
                            <button type="button" class="btn btn-sm btn-danger-ghost" data-action="delete" data-id="${book.id}">Delete</button>
                        </div>
                    </td>
                </tr>
            `;
        })
        .join("");
}

async function loadBooks() {
    const params = new URLSearchParams();
    if (state.searchQuery.trim()) {
        params.set("q", state.searchQuery.trim());
    }
    if (state.statusFilter !== "all") {
        params.set("status", state.statusFilter);
    }
    if (state.categoryFilter !== "all") {
        params.set("category", state.categoryFilter);
    }

    try {
        const data = await apiRequest(`/api/books?${params.toString()}`);
        updateStats(data.stats);
        updateCategoryOptions(data.categories);
        renderBooks(data.books);
    } catch (error) {
        showToast(error.message, true);
    }
}

async function checkHealth() {
    try {
        const data = await apiRequest("/health");
        elements.healthPill.classList.remove("unhealthy");
        elements.healthStatusText.textContent = `${data.status.toUpperCase()} • SQLite OK`;
    } catch {
        elements.healthPill.classList.add("unhealthy");
        elements.healthStatusText.textContent = "UNHEALTHY";
    }
}

function setStatusFilter(filter) {
    state.statusFilter = filter;

    document.querySelectorAll(".nav-item[data-filter]").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.filter === filter);
    });
    document.querySelectorAll(".filter-tab[data-filter]").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.filter === filter);
    });

    const titles = {
        all: "Library Dashboard",
        available: "Available Books",
        issued: "Issued Books",
    };
    elements.viewTitle.textContent = titles[filter] || "Library Dashboard";

    closeSidebar();
    loadBooks();
}

function setupEventListeners() {
    // Sidebar & Filter Tabs
    document.querySelectorAll("[data-filter]").forEach((btn) => {
        btn.addEventListener("click", () => setStatusFilter(btn.dataset.filter));
    });

    // Mobile Menu
    elements.menuToggleBtn.addEventListener("click", () => {
        elements.sidebar.classList.toggle("open");
        elements.sidebarBackdrop.classList.toggle("open");
    });
    elements.sidebarBackdrop.addEventListener("click", closeSidebar);

    // Add Book Modal triggers
    document.getElementById("openAddModalBtn").addEventListener("click", () => {
        elements.addBookForm.reset();
        openModal("addBookModal");
    });
    document.getElementById("sidebarAddBookBtn").addEventListener("click", () => {
        closeSidebar();
        elements.addBookForm.reset();
        openModal("addBookModal");
    });

    // Close Modal handlers
    document.querySelectorAll("[data-close-modal]").forEach((el) => {
        el.addEventListener("click", () => closeModal(el.dataset.closeModal));
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            ["addBookModal", "issueBookModal", "deleteBookModal"].forEach(closeModal);
            closeSidebar();
        }
    });

    // Live Search with debounce
    let searchTimer;
    elements.searchInput.addEventListener("input", (event) => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => {
            state.searchQuery = event.target.value;
            loadBooks();
        }, 200);
    });

    // Category Filter
    elements.categoryFilter.addEventListener("change", (event) => {
        state.categoryFilter = event.target.value;
        loadBooks();
    });

    // Add Book Submit
    elements.addBookForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const formData = new FormData(elements.addBookForm);
        const payload = {
            title: formData.get("title"),
            author: formData.get("author"),
            category: formData.get("category"),
        };

        try {
            const data = await apiRequest("/api/books", {
                method: "POST",
                body: JSON.stringify(payload),
            });
            closeModal("addBookModal");
            showToast(data.message || "Book added successfully.");
            await loadBooks();
        } catch (error) {
            showToast(error.message, true);
        }
    });

    // Table Row Actions (Issue / Return / Delete)
    elements.booksTableBody.addEventListener("click", async (event) => {
        const button = event.target.closest("button[data-action]");
        if (!button) return;

        const bookId = Number(button.dataset.id);
        const action = button.dataset.action;
        const book = state.books.find((item) => item.id === bookId);
        if (!book) return;

        if (action === "issue") {
            document.getElementById("issueBookId").value = book.id;
            document.getElementById("issueBookTitle").textContent = book.title;
            document.getElementById("issueBookAuthor").textContent = `by ${book.author}`;
            document.getElementById("studentName").value = "";
            openModal("issueBookModal");
        } else if (action === "return") {
            try {
                const data = await apiRequest(`/api/books/${bookId}/return`, {
                    method: "POST",
                });
                showToast(data.message || "Book returned.");
                await loadBooks();
            } catch (error) {
                showToast(error.message, true);
            }
        } else if (action === "delete") {
            document.getElementById("deleteBookId").value = book.id;
            document.getElementById("deleteBookTitle").textContent = `"${book.title}"`;
            openModal("deleteBookModal");
        }
    });

    // Issue Book Submit
    elements.issueBookForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        const bookId = document.getElementById("issueBookId").value;
        const studentName = document.getElementById("studentName").value;

        try {
            const data = await apiRequest(`/api/books/${bookId}/issue`, {
                method: "POST",
                body: JSON.stringify({ student_name: studentName }),
            });
            closeModal("issueBookModal");
            showToast(data.message || "Book issued successfully.");
            await loadBooks();
        } catch (error) {
            showToast(error.message, true);
        }
    });

    // Confirm Delete
    elements.confirmDeleteBtn.addEventListener("click", async () => {
        const bookId = document.getElementById("deleteBookId").value;
        try {
            const data = await apiRequest(`/api/books/${bookId}`, {
                method: "DELETE",
            });
            closeModal("deleteBookModal");
            showToast(data.message || "Book deleted.");
            await loadBooks();
        } catch (error) {
            showToast(error.message, true);
        }
    });
}

document.addEventListener("DOMContentLoaded", () => {
    setupEventListeners();
    loadBooks();
    checkHealth();
});
