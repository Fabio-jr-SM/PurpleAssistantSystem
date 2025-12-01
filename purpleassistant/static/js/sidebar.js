// sidebar.js - VERSÃO CORRIGIDA E UNIFICADA

document.addEventListener('DOMContentLoaded', function() {
    // ========== SISTEMA DE TABS (APENAS PARA PÁGINAS ESPECÍFICAS) ==========
    
    // Verificar se estamos em uma página que deve usar o sistema de tabs
    const shouldUseTabSystem = !window.location.pathname.includes('history') && 
                              !document.querySelector('.history-page');
    
    if (shouldUseTabSystem) {
        console.log('Inicializando sistema de tabs do sidebar');
        
        // Elementos do sidebar - com verificações de existência
        const navButtons = document.querySelectorAll('.nav-button');
        const tabContents = document.querySelectorAll('.tab-content');
        const currentTabElement = document.getElementById('currentTab');
        const tabTitleElement = document.getElementById('tabTitle');
        
        // Função para atualizar a UI de forma segura
        function updateUI(activeTab) {
            console.log('Atualizando UI para tab:', activeTab);
            
            // Atualizar título da tab apenas se o elemento existir
            if (tabTitleElement) {
                tabTitleElement.textContent = getTabTitle(activeTab);
            }
            
            // Atualizar tab atual apenas se o elemento existir
            if (currentTabElement) {
                currentTabElement.textContent = getTabTitle(activeTab);
            }
            
            // Atualizar botões de navegação
            navButtons.forEach(button => {
                const buttonTab = button.getAttribute('data-tab');
                if (buttonTab === activeTab) {
                    button.classList.add('active');
                } else {
                    button.classList.remove('active');
                }
            });
            
            // Atualizar conteúdo das tabs
            tabContents.forEach(content => {
                const contentTab = content.getAttribute('data-tab-content');
                if (contentTab === activeTab) {
                    content.style.display = 'block';
                    content.classList.add('active');
                } else {
                    content.style.display = 'none';
                    content.classList.remove('active');
                }
            });
            
            // Salvar tab ativa
            localStorage.setItem('activeTab', activeTab);
        }
        
        // Função auxiliar para obter título da tab
        function getTabTitle(tab) {
            const titles = {
                'dashboard': 'Dashboard Principal',
                'history': 'Histórico de Processamento',
                'settings': 'Configurações',
                'profile': 'Perfil do Usuário',
                'analytics': 'Análises e Relatórios'
            };
            return titles[tab] || 'Dashboard';
        }
        
        // Função para mudar de tab
        function changeTab(tab) {
            console.log('Mudando para tab:', tab);
            updateUI(tab);
        }
        
        // Adicionar event listeners aos botões de navegação
        navButtons.forEach(button => {
            button.addEventListener('click', function() {
                const tab = this.getAttribute('data-tab');
                if (tab) {
                    changeTab(tab);
                }
            });
        });
        
        // Restaurar tab ativa ou usar padrão
        const savedTab = localStorage.getItem('activeTab') || 'dashboard';
        changeTab(savedTab);
        
        // Debug: verificar elementos
        console.log('Nav buttons encontrados:', navButtons.length);
        console.log('Tab contents encontrados:', tabContents.length);
        console.log('Current tab element:', !!currentTabElement);
        console.log('Tab title element:', !!tabTitleElement);
    } else {
        console.log('Sistema de tabs desativado para esta página');
    }
    
    // ========== SISTEMA DE COLLAPSE DO SIDEBAR ==========
    
    const sidebar = document.getElementById('sidebar');
    const menuButton = document.getElementById('menuButton');
    
    // Verificar se elementos existem
    if (!sidebar || !menuButton) {
        console.error('Elementos do sidebar não encontrados');
        return;
    }
    
    // Verificar estado salvo do collapse
    const isCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
    
    // Aplicar estado inicial
    if (isCollapsed) {
        sidebar.classList.add('collapsed');
    } else {
        sidebar.classList.remove('collapsed');
    }
    
    // Toggle do sidebar
    menuButton.addEventListener('click', function() {
        sidebar.classList.toggle('collapsed');
        
        // Salvar estado no localStorage
        const isNowCollapsed = sidebar.classList.contains('collapsed');
        localStorage.setItem('sidebarCollapsed', isNowCollapsed);
        
        console.log('Sidebar collapsed:', isNowCollapsed);
    });
    
    // Fechar sidebar ao clicar em um link (apenas mobile)
    const navButtons = document.querySelectorAll('.nav-button');
    navButtons.forEach(button => {
        button.addEventListener('click', function() {
            if (window.innerWidth < 768) {
                sidebar.classList.add('collapsed');
                localStorage.setItem('sidebarCollapsed', 'true');
                console.log('Sidebar fechado no mobile após clique no link');
            }
        });
    });
    
    // Responsividade - auto colapsar em mobile
    function handleResize() {
        if (window.innerWidth < 768) {
            sidebar.classList.add('collapsed');
            localStorage.setItem('sidebarCollapsed', 'true');
        } else {
            // Restaurar estado salvo em desktop
            const isCollapsed = localStorage.getItem('sidebarCollapsed') === 'true';
            if (isCollapsed) {
                sidebar.classList.add('collapsed');
            } else {
                sidebar.classList.remove('collapsed');
            }
        }
        console.log('Resize handled - sidebar collapsed:', sidebar.classList.contains('collapsed'));
    }
    
    // Listeners de resize
    window.addEventListener('resize', handleResize);
    
    // Aplicar inicialmente
    handleResize();
    
    // ========== FUNÇÃO PARA FORÇAR ESTADO DO SIDEBAR ==========
    
    // Função global para controlar o sidebar externamente
    window.sidebarController = {
        collapse: function() {
            sidebar.classList.add('collapsed');
            localStorage.setItem('sidebarCollapsed', 'true');
        },
        expand: function() {
            sidebar.classList.remove('collapsed');
            localStorage.setItem('sidebarCollapsed', 'false');
        },
        toggle: function() {
            sidebar.classList.toggle('collapsed');
            const isNowCollapsed = sidebar.classList.contains('collapsed');
            localStorage.setItem('sidebarCollapsed', isNowCollapsed);
            return isNowCollapsed;
        },
        getState: function() {
            return sidebar.classList.contains('collapsed');
        }
    };
    
    console.log('Sistema de sidebar inicializado com sucesso');
});