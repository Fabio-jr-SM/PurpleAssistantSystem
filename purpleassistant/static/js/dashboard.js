
document.addEventListener('DOMContentLoaded', function () {
    // State variables
    let isOnline = true;
    let isLoading = false;
    let isRecording = false;
    let recordingTime = 0;
    let recordingInterval;
    let processingItems = [];
    let currentProcessingItem = null;

    // DOM Elements
    const esp32Card = document.getElementById('esp32Card');
    const esp32Status = document.getElementById('esp32Status');
    const toggleESP32 = document.getElementById('toggleESP32');
    const processingBadge = document.getElementById('processingBadge');
    const tabsList = document.getElementById('tabsList');
    const textTab = document.getElementById('textTab');
    const audioTab = document.getElementById('audioTab');
    const messageInput = document.getElementById('messageInput');
    const charCount = document.getElementById('charCount');
    const sendMessageBtn = document.getElementById('sendMessageBtn');
    const recordButton = document.getElementById('recordButton');
    const recordingInfo = document.getElementById('recordingInfo');
    const recordingTimeElement = document.getElementById('recordingTime');
    const stopRecording = document.getElementById('stopRecording');
    const inputTypeBadge = document.getElementById('inputTypeBadge');
    const lastResponse = document.getElementById('lastResponse');
    const playAudioBtn = document.getElementById('playAudioBtn');
    const processingHistory = document.getElementById('processingHistory');
    const emptyHistory = document.getElementById('emptyHistory');
    const processingModal = document.getElementById('processingModal');
    const processingSteps = document.getElementById('processingSteps');
    const closeModal = document.getElementById('closeModal');

    // CORREÇÃO URGENTE: Força a exibição do conteúdo
    const mainContent = document.querySelector('.main-content');
    const tabContent = document.querySelector('.tab-content');



    // Remove qualquer overlay ou elemento escondendo o conteúdo
    document.querySelectorAll('*').forEach(element => {
        const style = window.getComputedStyle(element);
        if (style.display === 'none' && element.closest('.main-content')) {
            element.style.display = 'block';
        }
    });

    console.log('Dashboard carregado - correção aplicada');

    // Initialize
    updateCharCount();

    // Toggle ESP32 Status
    toggleESP32.addEventListener('click', function () {
        isOnline = !isOnline;

        if (isOnline) {
            esp32Card.classList.remove('card-danger');
            esp32Card.classList.add('card-success');
            esp32Status.innerHTML = '<i class="bi bi-wifi"></i> Online';
            toggleESP32.textContent = 'Desconectar';
        } else {
            esp32Card.classList.remove('card-success');
            esp32Card.classList.add('card-danger');
            esp32Status.innerHTML = '<i class="bi bi-wifi-off"></i> Offline';
            toggleESP32.textContent = 'Conectar';
        }
    });

    // Tab Switching
    tabsList.querySelectorAll('.tab-trigger').forEach(tab => {
        tab.addEventListener('click', function () {
            // Update active tab
            tabsList.querySelectorAll('.tab-trigger').forEach(t => t.classList.remove('active'));
            this.classList.add('active');

            // Show corresponding content
            const tabId = this.getAttribute('data-tab');
            document.querySelectorAll('.tab-content').forEach(content => {
                content.classList.remove('active');
            });
            document.getElementById(tabId + 'Tab').classList.add('active');
        });
    });

    // Message Input Handling
    messageInput.addEventListener('input', function () {
        updateCharCount();
        sendMessageBtn.disabled = !this.value.trim();
    });

    messageInput.addEventListener('keydown', function (e) {
        if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) {
            handleSendMessage();
        }
    });

    // Send Message
    sendMessageBtn.addEventListener('click', handleSendMessage);

    function handleSendMessage() {
        if (!messageInput.value.trim() || isLoading) return;

        isLoading = true;
        updateUIState();

        const question = messageInput.value;
        setLastResponse(`Você perguntou: "${question}". Esta é uma resposta simulada do ChatGPT para demonstração.`);
        setInputType('text');

        startProcessing(question, 'text');
        messageInput.value = '';
        updateCharCount();
        sendMessageBtn.disabled = true;
    }

    // Audio Recording
    recordButton.addEventListener('click', startRecording);
    stopRecording.addEventListener('click', stopRecordingAudio);

    function startRecording() {
        if (isLoading) return;

        isRecording = true;
        recordingTime = 0;
        updateUIState();

        recordButton.classList.add('recording');
        recordButton.innerHTML = '<i class="bi bi-record-circle fs-5"></i>';
        recordingInfo.classList.remove('d-none');

        recordingInterval = setInterval(function () {
            recordingTime++;
            recordingTimeElement.textContent = recordingTime + 's';
        }, 1000);
    }

    function stopRecordingAudio() {
        if (!isRecording) return;

        isRecording = false;
        clearInterval(recordingInterval);

        recordButton.classList.remove('recording');
        recordButton.innerHTML = '<i class="bi bi-mic fs-5"></i>';
        recordingInfo.classList.add('d-none');

        // Simulate sending audio
        isLoading = true;
        updateUIState();

        const duration = recordingTime;
        const audioQuestion = `Pergunta em áudio (${duration}s)`;
        setLastResponse(`Você enviou um áudio de ${duration} segundos. Esta é uma resposta simulada do ChatGPT para a pergunta em áudio.`);
        setInputType('audio');

        startProcessing(audioQuestion, 'audio');
    }

    // Play Audio
    playAudioBtn.addEventListener('click', function () {
        alert("Reproduzindo áudio da resposta (funcionalidade simulada)");
    });

    // Processing Functions
    function startProcessing(question, questionType) {
        const newItem = {
            id: Date.now().toString(),
            timestamp: new Date().toISOString(),
            question,
            questionType,
            response: `Esta é uma resposta simulada do ChatGPT para: "${question}"`,
            steps: createProcessingSteps(),
            isActive: true
        };

        currentProcessingItem = newItem;
        processingItems.unshift(newItem);
        showProcessingModal(newItem);
        updateProcessingHistory();

        simulateProcessing(newItem, function (updatedSteps) {
            // Update steps in the item
            const itemIndex = processingItems.findIndex(item => item.id === newItem.id);
            if (itemIndex !== -1) {
                processingItems[itemIndex].steps = updatedSteps;
            }

            // Update modal if open
            if (currentProcessingItem && currentProcessingItem.id === newItem.id) {
                updateProcessingSteps(updatedSteps);
            }

            updateProcessingHistory();
        });

        // Complete processing after 9 seconds
        setTimeout(function () {
            const itemIndex = processingItems.findIndex(item => item.id === newItem.id);
            if (itemIndex !== -1) {
                processingItems[itemIndex].isActive = false;
            }

            if (currentProcessingItem && currentProcessingItem.id === newItem.id) {
                currentProcessingItem.isActive = false;
            }

            isLoading = false;
            updateUIState();
            updateProcessingHistory();
        }, 9000);
    }

    function createProcessingSteps() {
        return [
            { id: 1, name: 'Recebendo entrada', status: 'pending' },
            { id: 2, name: 'Processando áudio (se aplicável)', status: 'pending' },
            { id: 3, name: 'Enviando para ChatGPT', status: 'pending' },
            { id: 4, name: 'Processando resposta', status: 'pending' },
            { id: 5, name: 'Convertendo para áudio', status: 'pending' },
            { id: 6, name: 'Preparando saída', status: 'pending' }
        ];
    }

    function simulateProcessing(item, callback) {
        const steps = [...item.steps];
        let currentStep = 0;

        const processStep = function () {
            if (currentStep < steps.length) {
                steps[currentStep].status = 'active';
                callback([...steps]);

                setTimeout(function () {
                    steps[currentStep].status = 'completed';
                    callback([...steps]);
                    currentStep++;
                    processStep();
                }, 1500);
            }
        };

        processStep();
    }

    function showProcessingModal(item) {
        processingModal.classList.remove('d-none');
        updateProcessingSteps(item.steps);
    }

    function updateProcessingSteps(steps) {
        processingSteps.innerHTML = '';

        steps.forEach(step => {
            const stepElement = document.createElement('div');
            stepElement.className = `processing-step ${step.status === 'completed' ? 'completed' : ''} ${step.status === 'active' ? 'active' : ''}`;

            let iconClass = 'pending';
            let icon = '<i class="bi bi-clock"></i>';

            if (step.status === 'active') {
                iconClass = 'active';
                icon = '<i class="bi bi-arrow-repeat animate-spin"></i>';
            } else if (step.status === 'completed') {
                iconClass = 'completed';
                icon = '<i class="bi bi-check-lg"></i>';
            }

            stepElement.innerHTML = `
                        <div class="step-icon ${iconClass}">
                            ${icon}
                        </div>
                        <div>
                            <p class="mb-0 fw-medium">${step.name}</p>
                        </div>
                    `;

            processingSteps.appendChild(stepElement);
        });
    }

    function updateProcessingHistory() {
        if (processingItems.length === 0) {
            emptyHistory.classList.remove('d-none');
            return;
        }

        emptyHistory.classList.add('d-none');
        processingHistory.innerHTML = '';

        processingItems.forEach(item => {
            const historyItem = document.createElement('div');
            historyItem.className = `history-item ${item.isActive ? 'active' : ''}`;

            const typeIcon = item.questionType === 'audio' ?
                '<i class="bi bi-mic me-1"></i>' :
                '<i class="bi bi-type me-1"></i>';

            const typeText = item.questionType === 'audio' ? 'Áudio' : 'Texto';

            historyItem.innerHTML = `
                        <div class="d-flex justify-content-between align-items-start mb-2">
                            <div>
                                <span class="badge badge-custom border border-secondary text-secondary">
                                    ${typeIcon}
                                    ${typeText}
                                </span>
                                <span class="text-muted small ms-2">
                                    ${new Date(item.timestamp).toLocaleTimeString()}
                                </span>
                            </div>
                            ${item.isActive ?
                    '<span class="badge badge-custom bg-primary bg-opacity-10 text-primary border-primary border-opacity-20">Processando...</span>' :
                    '<button class="btn btn-sm btn-outline-primary replay-btn">Repetir</button>'
                }
                        </div>
                        <p class="mb-2"><strong>Pergunta:</strong> ${item.question}</p>
                        <p class="mb-0"><strong>Resposta:</strong> ${item.response}</p>
                    `;

            if (!item.isActive) {
                const replayBtn = historyItem.querySelector('.replay-btn');
                replayBtn.addEventListener('click', function () {
                    handleReplay(item.id);
                });
            }

            processingHistory.appendChild(historyItem);
        });
    }

    function handleReplay(itemId) {
        const item = processingItems.find(i => i.id === itemId);
        if (!item) return;

        isLoading = true;
        updateUIState();

        const replayItem = {
            ...item,
            id: Date.now().toString(),
            timestamp: new Date().toISOString(),
            steps: createProcessingSteps(),
            isActive: true
        };

        processingItems.unshift(replayItem);
        updateProcessingHistory();

        simulateProcessing(replayItem, function (updatedSteps) {
            const itemIndex = processingItems.findIndex(i => i.id === replayItem.id);
            if (itemIndex !== -1) {
                processingItems[itemIndex].steps = updatedSteps;
            }
            updateProcessingHistory();
        });

        setTimeout(function () {
            const itemIndex = processingItems.findIndex(i => i.id === replayItem.id);
            if (itemIndex !== -1) {
                processingItems[itemIndex].isActive = false;
            }
            isLoading = false;
            updateUIState();
            updateProcessingHistory();
        }, 9000);
    }

    // Close Modal
    closeModal.addEventListener('click', function () {
        processingModal.classList.add('d-none');
        currentProcessingItem = null;
    });

    // Helper Functions
    function updateCharCount() {
        const count = messageInput.value.length;
        charCount.textContent = `${count}/1000`;
    }

    function setLastResponse(response) {
        lastResponse.textContent = response;
    }

    function setInputType(type) {
        if (type === 'audio') {
            inputTypeBadge.innerHTML = '<i class="bi bi-mic me-1"></i> Entrada por Áudio';
        } else {
            inputTypeBadge.innerHTML = '<i class="bi bi-type me-1"></i> Entrada por Texto';
        }
    }

    function updateUIState() {
        if (isLoading) {
            processingBadge.classList.remove('d-none');
            sendMessageBtn.disabled = true;
            sendMessageBtn.innerHTML = '<i class="bi bi-hourglass-split me-2"></i>Enviando...';
            recordButton.disabled = true;
        } else {
            processingBadge.classList.add('d-none');
            sendMessageBtn.disabled = !messageInput.value.trim();
            sendMessageBtn.innerHTML = '<i class="bi bi-send me-2"></i>Enviar Pergunta';
            recordButton.disabled = false;
        }
    }
});
