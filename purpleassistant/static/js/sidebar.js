// sidebar.js - VERSÃO CORRIGIDA

document.addEventListener('DOMContentLoaded', function() {
    if (window.location.pathname.includes('history') || 
        document.querySelector('.history-page')) {
        console.log('Página de histórico detectada - desativando sistema de tabs do sidebar');
        return; // Sai da função sem inicializar o sistema de tabs
    }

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
});