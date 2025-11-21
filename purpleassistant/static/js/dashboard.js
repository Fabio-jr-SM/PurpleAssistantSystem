document.addEventListener('DOMContentLoaded', function () {

    // ELEMENTOS
    const messageInput = document.getElementById('messageInput');
    const charCount = document.getElementById('charCount');
    const sendMessageBtn = document.getElementById('sendMessageBtn');

    // ATUALIZA O CONTADOR DE CARACTERES
    function updateCharCount() {
        const count = messageInput.value.length;
        charCount.textContent = `${count}/1000`;
    }

    updateCharCount();

    // MONITORA DIGITAÇÃO
    messageInput.addEventListener('input', function () {
        updateCharCount();
        sendMessageBtn.disabled = !this.value.trim();
    });

    // PERMITE ENVIAR COM CTRL+ENTER
    messageInput.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
            e.target.form.submit();
        }
    });

});


