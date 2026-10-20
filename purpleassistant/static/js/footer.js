// Definir ano atual
document.getElementById('currentYear').textContent = new Date().getFullYear();

// Função para mostrar alertas (simulando os alerts do React)
function showAlert(message) {
    alert(message);
    return false;
}

// Inicializar tooltips do Bootstrap
document.addEventListener('DOMContentLoaded', function () {
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // Adicionar tooltips aos ícones sociais
    var socialIcons = document.querySelectorAll('.social-icon');
    socialIcons.forEach(function (icon) {
        icon.setAttribute('data-bs-toggle', 'tooltip');
        icon.setAttribute('data-bs-placement', 'top');

        if (icon.querySelector('.bi-github')) {
            icon.setAttribute('title', 'GitHub');
        } else if (icon.querySelector('.bi-envelope')) {
            icon.setAttribute('title', 'Enviar e-mail');
        }
    });
});