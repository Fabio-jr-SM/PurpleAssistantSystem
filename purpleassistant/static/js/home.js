document.addEventListener('DOMContentLoaded', () => {
    const menuButton = document.querySelector('.menu-toggle');
    const menu = document.querySelector('.site-nav');
    const year = document.getElementById('currentYear');
    const themeButton = document.querySelector('.theme-toggle');
    const initialTheme = document.documentElement.dataset.theme || 'light';
    document.body.classList.toggle('dark-theme', initialTheme === 'dark');
    themeButton?.setAttribute('aria-pressed', String(initialTheme === 'dark'));
    if (themeButton) themeButton.textContent = initialTheme === 'dark' ? '☾' : '☼';
    if (year) year.textContent = new Date().getFullYear();
    themeButton?.addEventListener('click', () => {
        const dark = document.body.classList.toggle('dark-theme');
        document.documentElement.dataset.theme = dark ? 'dark' : 'light';
        localStorage.setItem('theme', dark ? 'dark' : 'light');
        localStorage.setItem('purple-theme', dark ? 'dark' : 'light');
        themeButton.setAttribute('aria-pressed', String(dark));
        themeButton.textContent = dark ? '☾' : '☼';
    });
    menuButton?.addEventListener('click', () => {
        const isOpen = menu.classList.toggle('open');
        menuButton.setAttribute('aria-expanded', String(isOpen));
        menuButton.setAttribute('aria-label', isOpen ? 'Fechar menu' : 'Abrir menu');
    });
    menu?.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => {
        menu.classList.remove('open');
        menuButton?.setAttribute('aria-expanded', 'false');
    }));
    const elements = document.querySelectorAll('.reveal');
    if (!('IntersectionObserver' in window)) { elements.forEach((element) => element.classList.add('visible')); return; }
    const observer = new IntersectionObserver((entries, currentObserver) => entries.forEach((entry) => {
        if (entry.isIntersecting) { entry.target.classList.add('visible'); currentObserver.unobserve(entry.target); }
    }), { threshold: 0.12 });
    elements.forEach((element) => observer.observe(element));
});
