document.addEventListener("DOMContentLoaded", () => {
    if (LewisAuth.getToken()) {
        window.location.href = "/messenger";
        return;
    }

    const tabs = document.querySelectorAll(".tab");
    const formLogin = document.getElementById("form-login");
    const formRegister = document.getElementById("form-register");
    const errEl = document.getElementById("auth-error");

    tabs.forEach((tab) => {
        tab.addEventListener("click", () => {
            tabs.forEach((t) => t.classList.remove("active"));
            tab.classList.add("active");
            const isLogin = tab.dataset.tab === "login";
            formLogin.classList.toggle("hidden", !isLogin);
            formRegister.classList.toggle("hidden", isLogin);
            errEl.hidden = true;
        });
    });

    async function handleAuth(path, form) {
        errEl.hidden = true;
        const fd = new FormData(form);
        const body = Object.fromEntries(fd.entries());
        try {
            const data = await api(path, { method: "POST", body });
            LewisAuth.setSession(data.access_token, data.user);
            window.location.href = "/messenger";
        } catch (e) {
            errEl.textContent = e.message;
            errEl.hidden = false;
        }
    }

    formLogin.addEventListener("submit", (e) => {
        e.preventDefault();
        handleAuth("/api/auth/login", formLogin);
    });

    formRegister.addEventListener("submit", (e) => {
        e.preventDefault();
        handleAuth("/api/auth/register", formRegister);
    });
});
