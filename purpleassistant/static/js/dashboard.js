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


console.log("Dashboard JS carregado - status ESP32");

async function updateESP32Status() {
    try {
        const res = await fetch("/networkconfig/status/get/");
        const data = await res.json();

        const espStatusEl = document.getElementById("esp32Status");
        const espCard = document.getElementById("esp32Card");

        if (data.status === "online") {
            espStatusEl.innerHTML = '<i class="bi bi-wifi"></i> Online';
            espCard.classList.remove("card-danger");
            espCard.classList.add("card-success");
        } else {
            espStatusEl.innerHTML = '<i class="bi bi-wifi-off"></i> Offline';
            espCard.classList.remove("card-success");
            espCard.classList.add("card-danger");
        }
    } catch (err) {
        console.error("Erro ao atualizar status ESP32:", err);
    }
}

// Atualiza a cada 3 segundos
setInterval(updateESP32Status, 3000);
updateESP32Status();

const playBtn = document.getElementById("playAudioBtn");
if (playBtn) {
    playBtn.addEventListener("click", () => {
        const url = playBtn.dataset.audio;
        const audio = new Audio(url);
        audio.play();
    });
}
