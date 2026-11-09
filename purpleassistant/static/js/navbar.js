// navbar.js - VERSÃO CORRIGIDA

document.addEventListener('DOMContentLoaded', function() {
    // Verificar se os elementos existem antes de adicionar event listeners
    const themeToggle = document.getElementById('themeToggle');
    const menuButton = document.getElementById('menuButton');
    const sidebar = document.getElementById('sidebar');
    
    // Theme Toggle - apenas se o elemento existir
    if (themeToggle) {
        themeToggle.addEventListener('click', function() {
            const currentTheme = document.documentElement.getAttribute('data-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            document.documentElement.setAttribute('data-theme', newTheme);
            localStorage.setItem('theme', newTheme);
            localStorage.setItem('purple-theme', newTheme);
            
            // Atualizar ícone
            const themeIcon = themeToggle.querySelector('.theme-icon');
            if (themeIcon) {
                themeIcon.innerHTML = newTheme === 'dark' ? 
                    '<path d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"/>' :
                    '<path d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"/>';
            }
        });
    }
    
    // Menu Button - apenas se o elemento existir
    if (menuButton && sidebar) {
        menuButton.addEventListener('click', function() {
            sidebar.classList.toggle('closed');
            // Atualizar estado no localStorage
            const isClosed = sidebar.classList.contains('closed');
            localStorage.setItem('sidebarClosed', isClosed);
        });
    }
    
    // Restaurar estado do sidebar
    if (sidebar) {
        const sidebarClosed = localStorage.getItem('sidebarClosed') === 'true';
        if (sidebarClosed) {
            sidebar.classList.add('closed');
        }
    }
    
    // Restaurar tema
    const savedTheme = localStorage.getItem('purple-theme') || localStorage.getItem('theme') ||
        (window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    document.documentElement.setAttribute('data-theme', savedTheme);
    
    // Atualizar ícone do tema baseado no tema salvo
    if (themeToggle) {
        const themeIcon = themeToggle.querySelector('.theme-icon');
        if (themeIcon) {
            themeIcon.innerHTML = savedTheme === 'dark' ? 
                '<path d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"/>' :
                '<path d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"/>';
        }
    }
});
