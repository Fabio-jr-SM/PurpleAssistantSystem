// Estado da aplicação
let networkStatus = {
    status: "disconnected",
    message: "ESP32 não conectado a nenhuma rede"
};

let currentNetwork = {
    ssid: "ESP32_Network",
    signal: -45,
    connected: false
};

let isConnecting = false;
let showPassword = false;

// Elementos DOM
const statusIcon = document.getElementById('statusIcon');
const statusBadge = document.getElementById('statusBadge');
const currentNetworkInfo = document.getElementById('currentNetworkInfo');
const statusTimestamp = document.getElementById('statusTimestamp');
const timestampValue = document.getElementById('timestampValue');
const ssidInput = document.getElementById('ssid');
const passwordInput = document.getElementById('password');
const togglePassword = document.getElementById('togglePassword');
const connectButton = document.getElementById('connectButton');
const disconnectButton = document.getElementById('disconnectButton');
const statusAlert = document.getElementById('statusAlert');
const statusMessage = document.getElementById('statusMessage');
const currentSSID = document.getElementById('currentSSID');
const currentSignal = document.getElementById('currentSignal');

// Inicialização
document.addEventListener('DOMContentLoaded', function () {
    updateUI();
    setupEventListeners();
});

function setupEventListeners() {
    // Toggle password visibility
    togglePassword.addEventListener('click', function () {
        showPassword = !showPassword;
        passwordInput.type = showPassword ? 'text' : 'password';
        togglePassword.innerHTML = showPassword ?
            '<i class="bi bi-eye-slash"></i>' :
            '<i class="bi bi-eye"></i>';
    });

    // Connect button
    connectButton.addEventListener('click', handleConnect);

    // Disconnect button
    disconnectButton.addEventListener('click', handleDisconnect);

    // Input validation
    ssidInput.addEventListener('input', updateConnectButtonState);
    passwordInput.addEventListener('input', updateConnectButtonState);
}

function updateConnectButtonState() {
    const hasSsid = ssidInput.value.trim().length > 0;
    const hasPassword = passwordInput.value.trim().length > 0;
    connectButton.disabled = isConnecting || !hasSsid || !hasPassword;
}

function handleConnect() {
    const ssid = ssidInput.value.trim();
    const password = passwordInput.value.trim();

    if (!ssid || !password) {
        setNetworkStatus({
            status: "error",
            message: "Por favor, preencha o SSID e a senha da rede",
            timestamp: new Date().toLocaleString('pt-BR')
        });
        return;
    }

    isConnecting = true;
    updateUI();

    // ENVIAR PARA DJANGO
    fetch("/networkconfig/save/", {
        method: "POST",
        headers: {
            "Content-Type": "application/json",
            "X-CSRFToken": document.querySelector('[name=csrfmiddlewaretoken]').value
        },
        body: JSON.stringify({
            ssid: ssid,
            password: password
        })
    })
    .then(r => r.json())
    .then(data => {

        if (data.status === "ok") {

            setNetworkStatus({
                status: "connected",
                message: `Credenciais salvas! Agora o ESP32 irá buscá-las.`,
                timestamp: new Date().toLocaleString('pt-BR')
            });

            setCurrentNetwork({
                ssid: ssid,
                signal: -42,
                connected: true
            });

        } else {
            setNetworkStatus({
                status: "error",
                message: "Erro ao salvar no servidor",
                timestamp: new Date().toLocaleString('pt-BR')
            });
        }

        isConnecting = false;
        updateUI();
    })
    .catch(() => {
        setNetworkStatus({
            status: "error",
            message: "Falha de comunicação com o servidor",
            timestamp: new Date().toLocaleString('pt-BR')
        });
        isConnecting = false;
        updateUI();
    });
}


function handleDisconnect() {
    fetch("/networkconfig/clear/", {
        method: "POST",
        headers: {
            "X-CSRFToken": document.querySelector('[name=csrfmiddlewaretoken]').value
        }
    })
    .then(r => r.json())
    .then(() => {
        setNetworkStatus({
            status: "disconnected",
            message: "Credenciais removidas",
            timestamp: new Date().toLocaleString('pt-BR')
        });

        setCurrentNetwork({
            ssid: "",
            signal: 0,
            connected: false
        });

        updateUI();
    });
}


function setNetworkStatus(newStatus) {
    networkStatus = newStatus;
    updateUI();
}

function setCurrentNetwork(newNetwork) {
    currentNetwork = newNetwork;
    updateUI();
}

function updateUI() {
    // Atualizar ícone de status
    updateStatusIcon();

    // Atualizar badge de status
    updateStatusBadge();

    // Atualizar informações da rede atual
    updateCurrentNetworkInfo();

    // Atualizar alerta de status
    updateStatusAlert();

    // Atualizar estado dos botões
    updateButtonsState();

    // Atualizar timestamp
    updateTimestamp();
}

function updateStatusIcon() {
    switch (networkStatus.status) {
        case "connected":
            statusIcon.className = "bi bi-check-circle text-success";
            break;
        case "connecting":
            statusIcon.className = "bi bi-arrow-repeat text-primary animate-spin";
            break;
        case "error":
            statusIcon.className = "bi bi-x-circle text-danger";
            break;
        default:
            statusIcon.className = "bi bi-wifi-off text-muted";
    }
}

function updateStatusBadge() {
    switch (networkStatus.status) {
        case "connected":
            statusBadge.className = "badge-custom badge-success";
            statusBadge.textContent = "Conectado";
            break;
        case "connecting":
            statusBadge.className = "badge-custom badge-secondary";
            statusBadge.textContent = "Conectando...";
            break;
        case "error":
            statusBadge.className = "badge-custom badge-danger";
            statusBadge.textContent = "Erro";
            break;
        default:
            statusBadge.className = "badge-custom badge-outline";
            statusBadge.textContent = "Desconectado";
    }
}

function updateCurrentNetworkInfo() {
    if (currentNetwork.connected) {
        currentNetworkInfo.classList.remove('d-none');
        currentSSID.textContent = currentNetwork.ssid;
        currentSignal.textContent = currentNetwork.signal + " dBm";
    } else {
        currentNetworkInfo.classList.add('d-none');
    }
}

function updateStatusAlert() {
    if (networkStatus.message) {
        statusAlert.classList.remove('d-none');
        statusMessage.textContent = networkStatus.message;

        // Atualizar estilo do alerta
        if (networkStatus.status === "error") {
            statusAlert.className = "alert-custom alert-danger";
        } else {
            statusAlert.className = "alert-custom alert-default";
        }
    } else {
        statusAlert.classList.add('d-none');
    }
}

function updateButtonsState() {
    // Botão de conectar
    if (isConnecting) {
        connectButton.innerHTML = '<i class="bi bi-arrow-repeat animate-spin"></i> Conectando...';
        connectButton.disabled = true;
    } else {
        connectButton.innerHTML = '<i class="bi bi-save"></i> Salvar e Conectar';
        updateConnectButtonState();
    }

    // Botão de desconectar
    if (currentNetwork.connected) {
        disconnectButton.classList.remove('d-none');
    } else {
        disconnectButton.classList.add('d-none');
    }

    // Desabilitar inputs durante conexão
    ssidInput.disabled = isConnecting;
    passwordInput.disabled = isConnecting;
    togglePassword.disabled = isConnecting;
    disconnectButton.disabled = isConnecting;
}

function updateTimestamp() {
    if (networkStatus.timestamp) {
        statusTimestamp.classList.remove('d-none');
        timestampValue.textContent = networkStatus.timestamp;
    } else {
        statusTimestamp.classList.add('d-none');
    }
}