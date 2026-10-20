document.addEventListener('DOMContentLoaded', function () {

    const welcomeGreeting = document.getElementById('welcomeGreeting');
    const playWelcomeButton = document.getElementById('playWelcomeAudioButton');

    if (welcomeGreeting) {
        const welcomeAudio = new Audio(welcomeGreeting.dataset.audio);
        welcomeAudio.preload = 'auto';

        const showManualWelcomeButton = () => {
            if (playWelcomeButton) {
                playWelcomeButton.classList.remove('d-none');
                playWelcomeButton.addEventListener('click', () => {
                    welcomeAudio.play().catch((error) => {
                        console.error('Não foi possível reproduzir a saudação:', error);
                    });
                }, { once: true });
            }
        };

        window.setTimeout(() => {
            welcomeAudio.play().catch(() => {
                showManualWelcomeButton();
            });
        }, 250);
    }

    const messageInput = document.getElementById('messageInput');
    const charCount = document.getElementById('charCount');
    
    function updateCharCount() {
        const count = messageInput.value.length;
        charCount.textContent = `${count}/1000`;
    }

    if (messageInput && charCount) {
        updateCharCount();

        messageInput.addEventListener('input', updateCharCount);
        messageInput.addEventListener('keydown', function (e) {
            if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
                e.target.form.submit();
            }
        });
    }

});

console.log("Dashboard JS carregado - status ESP32");

async function updateESP32Status() {
    const espStatusEl = document.getElementById("esp32Status");
    const espCard = document.getElementById("esp32Card");
    if (!espStatusEl || !espCard) return;

    try {
        const res = await fetch("/networkconfig/status/get/");
        const data = await res.json();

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


// === LOADING AO ENVIAR PERGUNTA ===
document.addEventListener('DOMContentLoaded', function () {
    const form = document.querySelector('form');
    const sendBtn = document.getElementById('sendButton');
    const processingBadge = document.getElementById('processingBadge');

    if (form && sendBtn && processingBadge) {
        form.addEventListener('submit', function () {
            // Ativa badge Loading
            processingBadge.classList.remove("d-none");

            // Desabilita botão
            sendBtn.disabled = true;
            sendBtn.innerHTML = `
                <span class="spinner-border spinner-border-sm me-2"></span>
                Enviando...
            `;

            // Evita duplo clique
            sendBtn.classList.add("disabled");
        });
    }
});
