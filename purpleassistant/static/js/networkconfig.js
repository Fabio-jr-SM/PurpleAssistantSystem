console.log("NetworkConfig JS carregado");

async function loadStatus() {
    try {
        const res = await fetch("/networkconfig/status/get/");
        const data = await res.json();

        const statusBadge = document.getElementById("statusBadge");
        const statusIcon = document.getElementById("statusIcon");
        const currentInfo = document.getElementById("currentNetworkInfo");

        const ssid = document.getElementById("currentSSID");
        const signal = document.getElementById("currentSignal");
        const ip = document.getElementById("currentIP");
        const timestamp = document.getElementById("timestampValue");
        const timestampBox = document.getElementById("statusTimestamp");

        // remove classes antigas
        statusBadge.classList.remove("badge-success", "badge-danger");

        // ===================== SE ESTIVER ONLINE ========================
        if (data.status === "online") {
            statusBadge.textContent = "Conectado";
            statusBadge.classList.add("badge-success");
            statusIcon.className = "bi bi-wifi text-success";

            ssid.innerText = data.ssid || "-";
            signal.innerText = data.signal || "-";
            ip.innerText = data.ip || "-";

            currentInfo.classList.remove("d-none");

            timestampBox.classList.remove("d-none");
            timestamp.innerText = new Date().toLocaleString();
        }

        // ===================== OFFLINE ========================
        else {
            statusBadge.textContent = "Offline";
            statusBadge.classList.add("badge-danger");
            statusIcon.className = "bi bi-wifi-off text-danger";

            currentInfo.classList.add("d-none");
            timestampBox.classList.add("d-none");
        }

    } catch (err) {
        console.error("Erro ao buscar status da rede:", err);
    }
}

// Atualiza a cada 3 segundos
setInterval(loadStatus, 3000);
loadStatus();
