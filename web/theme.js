/* ZettiaDesk — Tema Claro / Escuro sem flash (Zero FOUC) */
(function () {
    const STORAGE_KEY = 'zettiadesk_theme';
    const root = document.documentElement;

    function getSavedTheme() {
        try {
            const v = localStorage.getItem(STORAGE_KEY);
            return v === 'light' || v === 'dark' ? v : null;
        } catch (_) {
            return null;
        }
    }

    function getEffectiveTheme() {
        const attr = root.dataset.theme;
        if (attr === 'light' || attr === 'dark') return attr;
        return window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches
            ? 'light'
            : 'dark';
    }

    const saved = getSavedTheme();
    if (saved) {
        root.dataset.theme = saved;
    }

    function syncButton(btn) {
        if (!btn) return;
        const theme = getEffectiveTheme();
        const isLight = theme === 'light';
        btn.setAttribute('aria-label', isLight ? 'Ativar tema escuro' : 'Ativar tema claro');
        btn.setAttribute('title', isLight ? 'Ativar tema escuro' : 'Ativar tema claro');
        btn.innerHTML = isLight
            ? '<i class="bi bi-moon-stars-fill" aria-hidden="true"></i>'
            : '<i class="bi bi-sun-fill" aria-hidden="true"></i>';
    }

    function init() {
        const btn = document.getElementById('theme-toggle-btn');
        if (!btn) return;
        syncButton(btn);
        btn.addEventListener('click', () => {
            const next = getEffectiveTheme() === 'light' ? 'dark' : 'light';
            root.dataset.theme = next;
            try {
                localStorage.setItem(STORAGE_KEY, next);
            } catch (_) {}
            syncButton(btn);
        });
        if (window.matchMedia) {
            const mq = window.matchMedia('(prefers-color-scheme: light)');
            const onChange = () => {
                if (!getSavedTheme()) syncButton(btn);
            };
            if (typeof mq.addEventListener === 'function') {
                mq.addEventListener('change', onChange);
            }
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
