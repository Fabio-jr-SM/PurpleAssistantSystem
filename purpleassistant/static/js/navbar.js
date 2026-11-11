// Theme controls for the shared authenticated shell.
// Sidebar interactions are owned by sidebar.js to avoid duplicate click handlers.
document.addEventListener('DOMContentLoaded', () => {
    const themeToggle = document.getElementById('themeToggle');
    if (!themeToggle) return;

    const icon = themeToggle.querySelector('.theme-icon');
    const applyTheme = (theme) => {
        const resolvedTheme = theme === 'dark' ? 'dark' : 'light';
        document.documentElement.dataset.theme = resolvedTheme;
        if (icon) {
            icon.className = `bi ${resolvedTheme === 'dark' ? 'bi-sun' : 'bi-moon'} theme-icon`;
        }
        themeToggle.setAttribute(
            'aria-label',
            resolvedTheme === 'dark' ? 'Alternar para tema claro' : 'Alternar para tema escuro'
        );
    };

    themeToggle.addEventListener('click', () => {
        const nextTheme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
        localStorage.setItem('purple-theme', nextTheme);
        localStorage.setItem('theme', nextTheme);
        applyTheme(nextTheme);
    });

    applyTheme(document.documentElement.dataset.theme || 'light');
});
