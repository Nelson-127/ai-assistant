let currentRoomId = null;
let ws = null;
const me = () => LewisAuth.getUser();

document.addEventListener("DOMContentLoaded", () => {
    if (!LewisAuth.requireAuth()) return;
    initMessenger();
});

function initMessenger() {
    loadRooms();
    connectWebSocket();

    document.getElementById("btn-new-chat").onclick = () =>
        document.getElementById("modal-new-chat").classList.remove("hidden");
    document.getElementById("modal-close").onclick = () =>
        document.getElementById("modal-new-chat").classList.add("hidden");

    document.querySelectorAll("#modal-new-chat .tab").forEach((tab) => {
        tab.onclick = () => {
            document.querySelectorAll("#modal-new-chat .tab").forEach((t) => t.classList.remove("active"));
            tab.classList.add("active");
            const direct = tab.dataset.mode === "direct";
            document.getElementById("panel-direct").classList.toggle("hidden", !direct);
            document.getElementById("panel-group").classList.toggle("hidden", direct);
        };
    });

    document.getElementById("btn-create-direct").onclick = createDirectChat;
    document.getElementById("btn-create-group").onclick = createGroupChat;

    let searchTimer;
    document.getElementById("search-users").oninput = (e) => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => searchUsers(e.target.value), 300);
    };

    document.getElementById("btn-send").onclick = sendMessage;
    document.getElementById("message-input").onkeydown = (e) => {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    };
}

function connectWebSocket() {
    const token = LewisAuth.getToken();
    const proto = location.protocol === "https:" ? "wss" : "ws";
    ws = new WebSocket(`${proto}://${location.host}/api/messenger/ws?token=${encodeURIComponent(token)}`);

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);
        if (data.type === "message" && data.payload) {
            const p = data.payload;
            if (p.room_id === currentRoomId) {
                appendMessage(p, p.sender.id === me().id);
            }
            loadRooms();
        }
    };

    setInterval(() => {
        if (ws && ws.readyState === WebSocket.OPEN) ws.send("ping");
    }, 25000);
}

async function loadRooms() {
    const rooms = await api("/api/messenger/rooms");
    const list = document.getElementById("room-list");
    list.innerHTML = "";

    rooms.forEach((room) => {
        const li = document.createElement("li");
        li.className = "room-item" + (room.id === currentRoomId ? " active" : "");
        li.dataset.roomId = room.id;
        const title = room.is_group ? room.name : room.members.filter((m) => m.id !== me().id).map((m) => m.display_name).join(", ") || room.name;
        li.innerHTML = `<h4>${escapeHtml(title || "Чат")}</h4><p>${escapeHtml(room.last_message || "Нет сообщений")}</p>`;
        li.onclick = () => openRoom(room.id, title, room.is_group);
        list.appendChild(li);
    });
}

async function openRoom(roomId, title, isGroup) {
    currentRoomId = roomId;
    document.getElementById("chat-empty").classList.add("hidden");
    document.getElementById("chat-active").classList.remove("hidden");
    document.getElementById("chat-title").textContent = title || "Чат";
    document.getElementById("chat-meta").textContent = isGroup ? "Группа" : "Личный чат";

    document.querySelectorAll(".room-item").forEach((el) => {
        el.classList.toggle("active", Number(el.dataset.roomId) === roomId);
    });

    const messages = await api(`/api/messenger/rooms/${roomId}/messages`);
    const box = document.getElementById("messages");
    box.innerHTML = "";
    messages.forEach((m) => appendMessage(m, m.sender.id === me().id));
    box.scrollTop = box.scrollHeight;
}

function appendMessage(m, isMine) {
    const box = document.getElementById("messages");
    const div = document.createElement("div");
    div.className = `bubble ${isMine ? "mine" : "theirs"}`;
    div.innerHTML = `
        ${!isMine ? `<strong>${escapeHtml(m.sender.display_name)}</strong><br>` : ""}
        ${escapeHtml(m.body)}
        <div class="meta">${formatTime(m.created_at)}</div>
    `;
    box.appendChild(div);
    box.scrollTop = box.scrollHeight;
}

async function sendMessage() {
    if (!currentRoomId) return;
    const input = document.getElementById("message-input");
    const body = input.value.trim();
    if (!body) return;

    input.value = "";
    const msg = await api(`/api/messenger/rooms/${currentRoomId}/messages`, {
        method: "POST",
        body: { body },
    });
    appendMessage(msg, true);
    loadRooms();
}

async function searchUsers(q) {
    if (!q || q.length < 2) {
        document.getElementById("user-search-results").innerHTML = "";
        return;
    }
    const users = await api(`/api/messenger/users?q=${encodeURIComponent(q)}`);
    const ul = document.getElementById("user-search-results");
    ul.innerHTML = users.map((u) => `<li data-user="${u.username}">@${u.username} — ${escapeHtml(u.display_name)}</li>`).join("");
    ul.querySelectorAll("li").forEach((li) => {
        li.onclick = () => {
            document.getElementById("direct-username").value = li.dataset.user;
            createDirectChat();
        };
    });
}

async function createDirectChat() {
    const username = document.getElementById("direct-username").value.trim();
    if (!username) return;
    try {
        const room = await api("/api/messenger/rooms/direct", {
            method: "POST",
            body: { username },
        });
        document.getElementById("modal-new-chat").classList.add("hidden");
        document.getElementById("direct-username").value = "";
        await loadRooms();
        const title = room.members.filter((m) => m.id !== me().id).map((m) => m.display_name).join(", ");
        openRoom(room.id, title, false);
    } catch (e) {
        alert(e.message);
    }
}

async function createGroupChat() {
    const name = document.getElementById("group-name").value.trim();
    const raw = document.getElementById("group-users").value.trim();
    const usernames = raw.split(",").map((s) => s.trim()).filter(Boolean);
    if (!name || !usernames.length) return;

    try {
        const room = await api("/api/messenger/rooms/group", {
            method: "POST",
            body: { name, usernames },
        });
        document.getElementById("modal-new-chat").classList.add("hidden");
        await loadRooms();
        openRoom(room.id, room.name, true);
    } catch (e) {
        alert(e.message);
    }
}
