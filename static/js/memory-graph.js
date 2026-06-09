document.addEventListener("DOMContentLoaded", () => {
    if (!LewisAuth.requireAuth()) return;

    const canvas = document.getElementById("memory-canvas");
    const ctx = canvas.getContext("2d");

    let graph = { nodes: [], edges: [] };
    let selectedId = null;
    let linkMode = false;
    let linkSourceId = null;
    let draggingId = null;
    let pan = { x: 0, y: 0 };
    let dragOffset = { x: 0, y: 0 };

    const categoryColors = {
        fact: "#5b8def",
        preference: "#3ecf8e",
        goal: "#f0b429",
        project: "#b57bff",
        other: "#8b93a8",
    };

    function resizeCanvas() {
        const rect = canvas.parentElement.getBoundingClientRect();
        canvas.width = rect.width * devicePixelRatio;
        canvas.height = (rect.height - 60) * devicePixelRatio;
        canvas.style.width = `${rect.width}px`;
        canvas.style.height = `${rect.height - 60}px`;
        ctx.setTransform(devicePixelRatio, 0, 0, devicePixelRatio, 0, 0);
        drawGraph();
    }

    function nodeById(id) {
        return graph.nodes.find((n) => n.id === id);
    }

    async function loadGraph() {
        graph = await api("/api/ai/graph");
        renderTree();
        fillParentSelect();
        drawGraph();
        renderLinksPanel();
    }

    function childrenOf(parentId) {
        return graph.nodes.filter((n) => n.parent_id === parentId);
    }

    function renderTree() {
        const root = document.getElementById("memory-tree");
        root.innerHTML = "";

        function branch(parentId, depth) {
            const ul = document.createElement("ul");
            ul.className = depth ? "tree-children tree-branch" : "tree-branch";
            childrenOf(parentId).forEach((n) => {
                const li = document.createElement("li");
                li.className = `tree-item${n.id === selectedId ? " active" : ""}`;
                li.dataset.id = n.id;
                li.innerHTML = `<span class="tag">${n.category}</span> ${escapeHtml(n.title)}`;
                li.onclick = () => selectNode(n.id);
                ul.appendChild(li);
                const nested = branch(n.id, depth + 1);
                if (nested.childNodes.length) ul.appendChild(nested);
            });
            return ul;
        }

        const roots = childrenOf(null);
        if (!roots.length && graph.nodes.length) {
            graph.nodes.forEach((n) => {
                const li = document.createElement("div");
                li.className = `tree-item${n.id === selectedId ? " active" : ""}`;
                li.dataset.id = n.id;
                li.innerHTML = `<span class="tag">${n.category}</span> ${escapeHtml(n.title)}`;
                li.onclick = () => selectNode(n.id);
                root.appendChild(li);
            });
        } else {
            root.appendChild(branch(null, 0));
        }
    }

    function fillParentSelect() {
        const sel = document.getElementById("note-parent");
        const cur = sel.value;
        sel.innerHTML = '<option value="">— корень графа —</option>';
        graph.nodes.forEach((n) => {
            if (n.id === selectedId) return;
            const opt = document.createElement("option");
            opt.value = n.id;
            opt.textContent = n.title;
            sel.appendChild(opt);
        });
        sel.value = cur;
    }

    function selectNode(id) {
        selectedId = id;
        const n = nodeById(id);
        if (!n) return;
        document.getElementById("note-title").value = n.title;
        document.getElementById("note-body").value = n.memory;
        document.getElementById("note-category").value = n.category;
        document.getElementById("note-parent").value = n.parent_id || "";
        document.getElementById("btn-delete-note").hidden = false;
        renderPreview(n.memory);
        renderTree();
        renderLinksPanel();
        drawGraph();
    }

    function renderPreview(text) {
        const box = document.getElementById("note-preview");
        let html = escapeHtml(text || "");
        html = html.replace(/\[\[([^\]]+)\]\]/g, (_, target) => {
            const safe = escapeHtml(target.trim());
            return `<a href="#" class="wiki-link" data-wiki="${safe}">${safe}</a>`;
        });
        html = html.replace(/\n/g, "<br>");
        box.innerHTML = html;
        box.querySelectorAll(".wiki-link").forEach((a) => {
            a.onclick = (e) => {
                e.preventDefault();
                openWikiTarget(a.dataset.wiki);
            };
        });
    }

    function openWikiTarget(ref) {
        let n = null;
        if (/^\d+$/.test(ref)) {
            n = nodeById(parseInt(ref, 10));
        } else {
            n = graph.nodes.find(
                (x) => x.title.toLowerCase() === ref.toLowerCase()
            );
        }
        if (n) selectNode(n.id);
    }

    function renderLinksPanel() {
        const box = document.getElementById("note-links");
        if (!selectedId) {
            box.textContent = "";
            return;
        }
        const out = graph.edges.filter((e) => e.source === selectedId);
        const inc = graph.edges.filter((e) => e.target === selectedId);
        const parts = [];
        out.forEach((e) => {
            const t = nodeById(e.target);
            if (t) parts.push(`→ ${t.title} (${e.relation})`);
        });
        inc.forEach((e) => {
            const s = nodeById(e.source);
            if (s) parts.push(`← ${s.title} (${e.relation})`);
        });
        box.textContent = parts.length ? parts.join(" · ") : "Связей пока нет";
    }

    function drawGraph() {
        const w = canvas.width / devicePixelRatio;
        const h = canvas.height / devicePixelRatio;
        ctx.clearRect(0, 0, w, h);

        graph.edges.forEach((e) => {
            const s = nodeById(e.source);
            const t = nodeById(e.target);
            if (!s || !t) return;
            ctx.beginPath();
            ctx.moveTo(s.canvas_x + pan.x, s.canvas_y + pan.y);
            ctx.lineTo(t.canvas_x + pan.x, t.canvas_y + pan.y);
            ctx.strokeStyle =
                e.relation === "branch"
                    ? "rgba(62, 207, 142, 0.45)"
                    : "rgba(91, 141, 239, 0.35)";
            ctx.lineWidth = e.relation === "branch" ? 2 : 1;
            ctx.stroke();
        });

        graph.nodes.forEach((n) => {
            const x = n.canvas_x + pan.x;
            const y = n.canvas_y + pan.y;
            const r = n.id === selectedId ? 14 : 10;
            ctx.beginPath();
            ctx.arc(x, y, r, 0, Math.PI * 2);
            ctx.fillStyle = categoryColors[n.category] || categoryColors.other;
            ctx.fill();
            if (n.id === selectedId) {
                ctx.strokeStyle = "#fff";
                ctx.lineWidth = 2;
                ctx.stroke();
            }
            if (linkMode && n.id === linkSourceId) {
                ctx.strokeStyle = "#f0b429";
                ctx.lineWidth = 3;
                ctx.stroke();
            }
            ctx.fillStyle = "#e8ecf4";
            ctx.font = "11px system-ui";
            ctx.textAlign = "center";
            const label = n.title.length > 18 ? n.title.slice(0, 16) + "…" : n.title;
            ctx.fillText(label, x, y + r + 14);
        });
    }

    function canvasCoords(evt) {
        const rect = canvas.getBoundingClientRect();
        return {
            x: evt.clientX - rect.left - pan.x,
            y: evt.clientY - rect.top - pan.y,
        };
    }

    function hitNode(x, y) {
        let found = null;
        let best = 999;
        graph.nodes.forEach((n) => {
            const dx = n.canvas_x - x;
            const dy = n.canvas_y - y;
            const d = Math.sqrt(dx * dx + dy * dy);
            if (d < 18 && d < best) {
                best = d;
                found = n;
            }
        });
        return found;
    }

    canvas.addEventListener("mousedown", (evt) => {
        const { x, y } = canvasCoords(evt);
        const n = hitNode(x, y);
        if (!n) return;
        if (linkMode) {
            if (!linkSourceId) {
                linkSourceId = n.id;
            } else if (linkSourceId !== n.id) {
                createLink(linkSourceId, n.id).then(() => {
                    linkSourceId = null;
                    linkMode = false;
                    canvas.classList.remove("linking");
                    document.getElementById("btn-link-mode").textContent = "Связать";
                });
            }
            drawGraph();
            return;
        }
        if (evt.shiftKey && selectedId && selectedId !== n.id) {
            createLink(selectedId, n.id);
            return;
        }
        draggingId = n.id;
        dragOffset = { x: x - n.canvas_x, y: y - n.canvas_y };
        selectNode(n.id);
    });

    canvas.addEventListener("mousemove", (evt) => {
        if (!draggingId) return;
        const { x, y } = canvasCoords(evt);
        const n = nodeById(draggingId);
        if (!n) return;
        n.canvas_x = x - dragOffset.x;
        n.canvas_y = y - dragOffset.y;
        drawGraph();
    });

    canvas.addEventListener("mouseup", async () => {
        if (!draggingId) return;
        const n = nodeById(draggingId);
        draggingId = null;
        if (!n) return;
        await api(`/api/ai/graph/nodes/${n.id}`, {
            method: "PATCH",
            body: { canvas_x: n.canvas_x, canvas_y: n.canvas_y },
        });
    });

    canvas.addEventListener("mouseleave", () => {
        draggingId = null;
    });

    async function saveNote() {
        const title = document.getElementById("note-title").value.trim();
        const memory = document.getElementById("note-body").value.trim();
        const category = document.getElementById("note-category").value;
        const parentVal = document.getElementById("note-parent").value;
        const parent_id = parentVal ? parseInt(parentVal, 10) : null;
        if (!memory) return;

        if (selectedId) {
            await api(`/api/ai/graph/nodes/${selectedId}`, {
                method: "PATCH",
                body: { title, memory, category, parent_id },
            });
        } else {
            const created = await api("/api/ai/graph/nodes", {
                method: "POST",
                body: { title, memory, category, parent_id },
            });
            selectedId = created.id;
        }
        await loadGraph();
        selectNode(selectedId);
    }

    async function createNote() {
        selectedId = null;
        document.getElementById("note-title").value = "";
        document.getElementById("note-body").value = "";
        document.getElementById("note-category").value = "fact";
        document.getElementById("note-parent").value = "";
        document.getElementById("btn-delete-note").hidden = true;
        document.getElementById("note-preview").innerHTML = "";
        document.getElementById("note-body").focus();
    }

    async function deleteNote() {
        if (!selectedId || !confirm("Удалить заметку и её связи?")) return;
        await api(`/api/ai/graph/nodes/${selectedId}`, { method: "DELETE" });
        selectedId = null;
        await loadGraph();
        createNote();
    }

    async function createLink(source_id, target_id) {
        await api("/api/ai/graph/links", {
            method: "POST",
            body: { source_id, target_id, relation: "related" },
        });
        await loadGraph();
    }

    document.getElementById("btn-save-note").onclick = saveNote;
    document.getElementById("btn-new-note").onclick = createNote;
    document.getElementById("btn-delete-note").onclick = deleteNote;
    document.getElementById("note-body").oninput = (e) => renderPreview(e.target.value);
    document.getElementById("btn-layout").onclick = async () => {
        graph = await api("/api/ai/graph/layout", { method: "POST" });
        drawGraph();
        renderTree();
    };
    document.getElementById("btn-link-mode").onclick = () => {
        linkMode = !linkMode;
        linkSourceId = null;
        canvas.classList.toggle("linking", linkMode);
        document.getElementById("btn-link-mode").textContent = linkMode
            ? "Отмена"
            : "Связать";
    };

    window.addEventListener("resize", resizeCanvas);
    resizeCanvas();
    loadGraph().then(() => {
        if (graph.nodes.length) selectNode(graph.nodes[0].id);
        else createNote();
    });
});
