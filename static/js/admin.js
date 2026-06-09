document.addEventListener("DOMContentLoaded", () => {
    if (!LewisAuth.requireAuth() || !LewisAuth.requireAdmin()) return;

    document.querySelectorAll(".nav-item").forEach((btn) => {
        btn.onclick = () => showSection(btn.dataset.section);
    });

    loadDashboard();
    loadUsers();
    loadConversations();
    loadMemories();
    loadApiKeys();

    document.getElementById("btn-add-memory").onclick = addMemory;
    document.getElementById("btn-admin-create-key").onclick = createAdminKey;
});

function showSection(name) {
    document.querySelectorAll(".nav-item").forEach((b) => {
        b.classList.toggle("active", b.dataset.section === name);
    });
    document.querySelectorAll(".admin-section").forEach((s) => {
        s.classList.add("hidden");
    });
    document.getElementById(`sec-${name}`).classList.remove("hidden");
}

async function loadDashboard() {
    const stats = await api("/api/admin/stats");
    const grid = document.getElementById("stats-grid");
    const items = [
        ["Пользователи", stats.users],
        ["Активные", stats.active_users],
        ["Чаты", stats.chat_rooms],
        ["Сообщения", stats.chat_messages],
        ["AI диалоги", stats.ai_conversations],
        ["Память", stats.memories],
        ["API ключи", stats.api_keys],
    ];
    grid.innerHTML = items
        .map(
            ([lbl, num]) => `
        <div class="stat-card"><div class="num">${num}</div><div class="lbl">${lbl}</div></div>`
        )
        .join("");
}

async function loadUsers() {
    const users = await api("/api/admin/users");
    const tbody = document.querySelector("#users-table tbody");
    tbody.innerHTML = users
        .map(
            (u) => `
        <tr>
            <td>${u.id}</td>
            <td>${escapeHtml(u.username)}</td>
            <td>${escapeHtml(u.display_name)}</td>
            <td><span class="tag ${u.role === "admin" ? "admin" : ""}">${u.role}</span></td>
            <td>${u.is_active ? "активен" : "<span class='tag blocked'>блок</span>"}</td>
            <td>
                ${u.role !== "admin" ? `<button class="btn-ghost btn-sm" data-promote="${u.id}">→ admin</button>` : ""}
                ${u.is_active ? `<button class="btn-ghost btn-sm" data-block="${u.id}">Блок</button>` : `<button class="btn-ghost btn-sm" data-unblock="${u.id}">Разблок</button>`}
            </td>
        </tr>`
        )
        .join("");

    tbody.querySelectorAll("[data-promote]").forEach((b) => {
        b.onclick = () => patchUser(b.dataset.promote, { role: "admin" });
    });
    tbody.querySelectorAll("[data-block]").forEach((b) => {
        b.onclick = () => patchUser(b.dataset.block, { is_active: false });
    });
    tbody.querySelectorAll("[data-unblock]").forEach((b) => {
        b.onclick = () => patchUser(b.dataset.unblock, { is_active: true });
    });
}

async function patchUser(id, body) {
    await api(`/api/admin/users/${id}`, { method: "PATCH", body });
    loadUsers();
    loadDashboard();
}

async function loadConversations() {
    const rows = await api("/api/admin/conversations");
    const el = document.getElementById("conversations-list");
    el.innerHTML = rows
        .map(
            (c) => `
        <div class="log-item">
            <div class="q"><b>#${c.id}</b> ${escapeHtml(c.user_message)}</div>
            <div class="a">${escapeHtml(c.assistant_message)}</div>
            <div class="meta">${formatTime(c.created_at)} · ${c.model}
                <button class="btn-ghost btn-sm" data-del-conv="${c.id}">Удалить</button>
            </div>
        </div>`
        )
        .join("");

    el.querySelectorAll("[data-del-conv]").forEach((b) => {
        b.onclick = async () => {
            await api(`/api/admin/conversations/${b.dataset.delConv}`, { method: "DELETE" });
            loadConversations();
            loadDashboard();
        };
    });
}

async function loadMemories() {
    const rows = await api("/api/admin/memories");
    const ul = document.getElementById("memories-list");
    ul.innerHTML = rows
        .map(
            (m) => `
        <li>
            <span><span class="tag">${m.category}</span> #${m.user_id ?? "?"} — ${escapeHtml(m.memory)}</span>
            <button class="btn-ghost btn-sm" data-del-mem="${m.id}">×</button>
        </li>`
        )
        .join("");

    ul.querySelectorAll("[data-del-mem]").forEach((b) => {
        b.onclick = async () => {
            await api(`/api/admin/memories/${b.dataset.delMem}`, { method: "DELETE" });
            loadMemories();
            loadDashboard();
        };
    });
}

async function addMemory() {
    const memory = document.getElementById("new-memory").value.trim();
    const userId = parseInt(document.getElementById("new-memory-user").value, 10);
    const category = document.getElementById("new-memory-category").value;
    if (!memory || !userId) return;
    await api("/api/admin/memories", {
        method: "POST",
        body: { memory, user_id: userId, category },
    });
    document.getElementById("new-memory").value = "";
    loadMemories();
    loadDashboard();
}

async function loadApiKeys() {
    const keys = await api("/api/admin/api-keys");
    const tbody = document.querySelector("#apikeys-table tbody");
    tbody.innerHTML = keys
        .map(
            (k) => `
        <tr>
            <td>${k.id}</td>
            <td>${escapeHtml(k.name)}</td>
            <td><code>${k.key_prefix}…</code></td>
            <td>${escapeHtml(k.username)}</td>
            <td>${k.scopes}</td>
            <td>
                ${k.is_active ? `<button class="btn-ghost btn-sm" data-revoke-key="${k.id}">Отозвать</button>` : "отозван"}
            </td>
        </tr>`
        )
        .join("");

    tbody.querySelectorAll("[data-revoke-key]").forEach((b) => {
        b.onclick = async () => {
            await api(`/api/admin/api-keys/${b.dataset.revokeKey}`, { method: "DELETE" });
            loadApiKeys();
            loadDashboard();
        };
    });
}

async function createAdminKey() {
    const name = document.getElementById("admin-key-name").value.trim() || "Admin key";
    const userIdRaw = document.getElementById("admin-key-user").value.trim();
    let url = "/api/admin/api-keys";
    if (userIdRaw) url += `?user_id=${encodeURIComponent(userIdRaw)}`;

    const data = await api(url, { method: "POST", body: { name, scopes: "chat,ai" } });
    const banner = document.getElementById("admin-new-key");
    banner.classList.remove("hidden");
    banner.innerHTML = `<strong>Новый ключ:</strong><br><code>${escapeHtml(data.key)}</code>`;
    loadApiKeys();
    loadDashboard();
}
