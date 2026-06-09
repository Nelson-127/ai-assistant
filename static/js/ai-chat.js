document.addEventListener("DOMContentLoaded", () => {
    if (!LewisAuth.requireAuth()) return;

    const user = LewisAuth.getUser();
    if (user.role === "admin") {
        document.getElementById("ai-admin-link").hidden = false;
    }

    loadHistory();

    document.getElementById("ai-send").onclick = sendAiMessage;
    document.getElementById("ai-input").onkeydown = (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendAiMessage();
        }
    };

    document.getElementById("btn-manage-keys").onclick = () => {
        document.getElementById("modal-keys").classList.remove("hidden");
        loadKeys();
    };

    document.querySelector('[data-close="modal-keys"]').onclick = () =>
        document.getElementById("modal-keys").classList.add("hidden");

    document.getElementById("btn-create-key").onclick = createKey;
});

function showWelcomeIfEmpty() {
    const box = document.getElementById("ai-messages");
    const welcome = box.dataset.welcome;
    if (!welcome || box.querySelector(".bubble")) return;
    appendAiBubble("ai welcome", welcome, new Date().toISOString());
}

async function loadHistory() {
    const box = document.getElementById("ai-messages");
    box.innerHTML = "";
    try {
        const rows = await api("/api/ai/history");
        rows.forEach((c) => {
            appendAiBubble("user-ai", c.user_message, c.created_at);
            appendAiBubble("ai", c.assistant_message, c.created_at);
        });
    } catch {
        /* empty history */
    }
    if (!box.querySelector(".bubble")) {
        showWelcomeIfEmpty();
    }
    box.scrollTop = box.scrollHeight;
}

function appendAiBubble(cls, text, time) {
    const box = document.getElementById("ai-messages");
    const div = document.createElement("div");
    div.className = `bubble ${cls}`;
    const html = marked.parse(text);

    div.innerHTML =
        `${html}
        <div class="meta">${formatTime(time)}</div>`;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
}

async function sendAiMessage() {
    const input = document.getElementById("ai-input");
    const message = input.value.trim();
    if (!message) return;

    const model = document.getElementById("ai-model").value;
    const useStream = document.getElementById("ai-stream")?.checked;
    input.value = "";
    appendAiBubble("user-ai", message, new Date().toISOString());

    const typing = document.createElement("div");
    typing.className = "typing";
    typing.id = "ai-typing";
    typing.textContent = "Lewis думает...";
    document.getElementById("ai-messages").appendChild(typing);

    const btn = document.getElementById("ai-send");
    btn.disabled = true;

    try {
        if (useStream) {
            await sendAiStream(message, model, typing);
        } else {
            const data = await api("/api/ai/chat", {
                method: "POST",
                body: { message, model: model === "auto" ? "auto" : model },
            });
            typing.remove();
            appendAiBubble("ai", data.answer, new Date().toISOString());
        }
    } catch (e) {
        typing.remove();
        appendAiBubble("ai", `Ошибка: ${e.message}`, new Date().toISOString());
    } finally {
        btn.disabled = false;
    }
}

async function sendAiStream(message, model, typingEl) {
    const token = LewisAuth.getToken();
    const res = await fetch("/api/ai/chat/stream", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ message, model: model === "auto" ? "auto" : model }),
    });
    if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || res.statusText);
    }

    typingEl.remove();
    const box = document.getElementById("ai-messages");
    const div = document.createElement("div");
    div.className = "bubble ai";
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.textContent = formatTime(new Date().toISOString());
    div.appendChild(document.createTextNode(""));
    div.appendChild(meta);
    box.appendChild(div);
    const textNode = div.firstChild;

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";
        for (const line of lines) {
            if (!line.startsWith("data: ")) continue;
            const payload = JSON.parse(line.slice(6));
            if (payload.delta) {
                textNode.textContent += payload.delta;
                box.scrollTop = box.scrollHeight;
            }
            if (payload.error) throw new Error(payload.error);
        }
    }
}

async function loadKeys() {
    const keys = await api("/api/keys");
    const ul = document.getElementById("keys-list");
    ul.innerHTML = keys
        .map(
            (k) => `
        <li>
            <span>${escapeHtml(k.name)} (${k.key_prefix}…)</span>
            ${k.is_active ? `<button class="btn-ghost btn-sm" data-revoke="${k.id}">Отозвать</button>` : "<span class='tag blocked'>отозван</span>"}
        </li>`
        )
        .join("");

    ul.querySelectorAll("[data-revoke]").forEach((btn) => {
        btn.onclick = async () => {
            await api(`/api/keys/${btn.dataset.revoke}`, { method: "DELETE" });
            loadKeys();
        };
    });
}

async function createKey() {
    const name = document.getElementById("key-name").value.trim() || "API Key";
    const data = await api("/api/keys", {
        method: "POST",
        body: { name, scopes: "chat,ai" },
    });
    const banner = document.getElementById("new-key-banner");
    banner.classList.remove("hidden");
    banner.innerHTML = `<strong>Сохраните ключ (больше не покажем):</strong><br><code>${escapeHtml(data.key)}</code>`;
    loadKeys();
}
