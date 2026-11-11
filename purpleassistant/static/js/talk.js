document.addEventListener('DOMContentLoaded', () => {
    const chatMessages = document.getElementById('chat-messages');
    const chatForm = document.getElementById('chat-form');
    const chatWindow = document.querySelector('.chat-window');
    const messageInput = document.getElementById('message-input');
    const inputType = document.getElementById('input-type');
    const sendButton = document.getElementById('send-btn');
    const inputWrapper = chatForm.querySelector('.input-wrapper');
    const textModeTab = document.getElementById('text-mode-tab');
    const liveModeTab = document.getElementById('live-mode-tab');
    const textModeControls = document.getElementById('text-mode-controls');
    const liveModeControls = document.getElementById('live-mode-controls');
    const micButton = document.getElementById('mic-btn');
    const recordingPanel = document.getElementById('recording-panel');
    const recordingStatusText = document.getElementById('recording-status-text');
    const cancelRecordingButton = document.getElementById('cancel-recording-btn');
    const sendRecordingButton = document.getElementById('send-recording-btn');
    const recordingTimer = document.getElementById('recording-timer');
    const recordingWaveform = document.getElementById('recording-waveform');
    const conversationList = document.getElementById('conversation-list');
    const newConversationButton = document.getElementById('new-conversation-btn');
    let mediaRecorder = null;
    let mediaStream = null;
    let audioChunks = [];
    let recordingAction = null;
    let recordingAudioContext = null;
    let recordingAnalyser = null;
    let recordingAnimationFrame = null;
    let recordingStartedAt = 0;
    let recordingTimerId = null;

    function scrollToBottom() {
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    function addMessage(type, text, audioUrl = null) {
        const wrapper = document.createElement('div');
        wrapper.className = `message ${type}-message`;

        const bubble = document.createElement('div');
        bubble.className = 'bubble';

        const sender = document.createElement('span');
        sender.className = 'sender-name';
        sender.textContent = type === 'user' ? 'Você' : 'PurpleAssistant';

        const paragraph = document.createElement('p');
        paragraph.textContent = text;
        bubble.append(sender, paragraph);

        if (type === 'bot' && audioUrl) {
            const button = document.createElement('button');
            button.type = 'button';
            button.className = 'audio-btn';
            button.dataset.audio = audioUrl;
            button.innerHTML = '<i class="bi bi-volume-up"></i> Ouvir resposta';
            bubble.appendChild(button);
        }

        wrapper.appendChild(bubble);
        chatMessages.appendChild(wrapper);
        scrollToBottom();
        return wrapper;
    }

    function addLoadingMessage() {
        const wrapper = document.createElement('div');
        wrapper.className = 'message bot-message loading-message';
        wrapper.setAttribute('aria-live', 'polite');

        const bubble = document.createElement('div');
        bubble.className = 'bubble loading-bubble';
        bubble.innerHTML = `
            <span class="sender-name">PurpleAssistant</span>
            <span class="loading-label">Pensando na sua resposta...</span>
            <span class="loading-dots" aria-hidden="true">
                <span></span><span></span><span></span>
            </span>
        `;

        wrapper.appendChild(bubble);
        chatMessages.appendChild(wrapper);
        scrollToBottom();
        return wrapper;
    }

    function addLiveConversation(text, targetId) {
        if (!conversationList) return;

        let todayGroup = conversationList.querySelector('.conversation-date-group');
        if (!todayGroup || todayGroup.querySelector('h3')?.textContent !== 'Hoje') {
            todayGroup = document.createElement('section');
            todayGroup.className = 'conversation-date-group';
            todayGroup.innerHTML = '<h3>Hoje</h3>';
            conversationList.prepend(todayGroup);
        }

        const link = document.createElement('a');
        link.className = 'conversation-link active';
        link.href = `#${targetId}`;
        link.dataset.target = targetId;
        link.innerHTML = '<i class="bi bi-chat-left-text"></i>';

        const label = document.createElement('span');
        label.textContent = text;
        const time = document.createElement('time');
        time.textContent = new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
        link.append(label, time);
        todayGroup.insertBefore(link, todayGroup.children[1] || null);
    }

    function setSending(isSending) {
        chatForm.dataset.sending = String(isSending);
        sendButton.disabled = isSending;
        messageInput.disabled = isSending;
        sendButton.textContent = isSending ? 'Enviando...' : 'Enviar';
    }

    function setRecording(isRecording) {
        if (!micButton) return;
        micButton.classList.toggle('recording', isRecording);
        micButton.disabled = isRecording;
        micButton.innerHTML = isRecording
            ? '<i class="bi bi-stop-fill"></i>'
            : '<i class="bi bi-mic"></i>';
        micButton.title = isRecording ? 'Parar gravação' : 'Gravar áudio';
        micButton.setAttribute('aria-label', micButton.title);
    }

    function setRecordingPanel(visible, status = 'Gravando audio...', processing = false) {
        if (!recordingPanel) return;
        recordingPanel.hidden = !visible;
        if (recordingStatusText) recordingStatusText.textContent = status;
        if (cancelRecordingButton) cancelRecordingButton.disabled = processing;
        if (sendRecordingButton) sendRecordingButton.disabled = processing;
        if (micButton) micButton.disabled = processing || mediaRecorder?.state === 'recording';
    }

    function resetRecordingVisuals() {
        if (recordingAnimationFrame !== null) cancelAnimationFrame(recordingAnimationFrame);
        recordingAnimationFrame = null;
        window.clearInterval(recordingTimerId);
        recordingTimerId = null;
        recordingStartedAt = 0;
        if (recordingTimer) {
            recordingTimer.textContent = '00:00';
            recordingTimer.dateTime = 'PT0S';
        }
        if (recordingAudioContext) recordingAudioContext.close().catch(() => {});
        recordingAudioContext = null;
        recordingAnalyser = null;
        const context = recordingWaveform?.getContext('2d');
        if (context) context.clearRect(0, 0, recordingWaveform.width, recordingWaveform.height);
    }

    function updateRecordingVisuals() {
        if (!recordingAnalyser || !recordingWaveform) return;
        const context = recordingWaveform.getContext('2d');
        const data = new Uint8Array(recordingAnalyser.fftSize);
        const draw = () => {
            recordingAnimationFrame = requestAnimationFrame(draw);
            recordingAnalyser.getByteTimeDomainData(data);
            let energy = 0;
            for (const value of data) { const sample = (value - 128) / 128; energy += sample * sample; }
            const level = Math.min(1, Math.sqrt(energy / data.length) * 4);
            context.clearRect(0, 0, recordingWaveform.width, recordingWaveform.height);
            context.fillStyle = getComputedStyle(document.documentElement).getPropertyValue('--pa-brand').trim() || '#8b5cf6';
            const bars = 24;
            const width = recordingWaveform.width / bars;
            for (let index = 0; index < bars; index += 1) {
                const modulation = 0.25 + Math.abs(Math.sin(index * 1.7)) * 0.75;
                const height = Math.max(3, recordingWaveform.height * level * modulation);
                context.fillRect(index * width + 1, (recordingWaveform.height - height) / 2, Math.max(2, width - 3), height);
            }
        };
        draw();
    }

    function getAudioMimeType() {
        const mimeTypes = [
            'audio/webm;codecs=opus',
            'audio/webm',
            'audio/ogg;codecs=opus',
            'audio/mp4'
        ];
        return mimeTypes.find(type => MediaRecorder.isTypeSupported(type)) || '';
    }

    async function transcribeRecording(blob) {
        const formData = new FormData();
        const extension = blob.type.includes('mp4') ? 'mp4' : blob.type.includes('ogg') ? 'ogg' : 'webm';
        formData.append('audio', blob, `gravacao.${extension}`);

        const csrfToken = chatForm.querySelector('[name="csrfmiddlewaretoken"]')?.value;

        const controller = new AbortController();
        const timeout = window.setTimeout(() => controller.abort(), 180000);
        let response;
        let data;
        try {
            response = await fetch(micButton.dataset.transcribeUrl, {
                method: 'POST',
                body: formData,
                credentials: 'same-origin',
                signal: controller.signal,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest',
                    'X-CSRFToken': csrfToken || ''
                }
            });
            const responseText = await response.text();
            try {
                data = responseText ? JSON.parse(responseText) : {};
            } catch (parseError) {
                throw new Error(`O servidor retornou uma resposta invÃ¡lida (HTTP ${response.status}).`);
            }
        } catch (error) {
            if (error.name === 'AbortError') {
                throw new Error('A transcriÃ§Ã£o demorou mais que o esperado. Tente gravar um Ã¡udio menor.');
            }
            if (error instanceof TypeError) {
                throw new Error('NÃ£o foi possÃ­vel conectar ao servidor de transcriÃ§Ã£o. Verifique se o Django estÃ¡ em execuÃ§Ã£o.');
            }
            throw error;
        } finally {
            window.clearTimeout(timeout);
        }
        if (!response.ok) throw new Error(data.error || 'Não foi possível transcrever o áudio.');
        return data.text;
    }

    async function startRecording() {
        if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
            throw new Error('Seu navegador não oferece suporte à gravação de áudio.');
        }

        const mimeType = getAudioMimeType();
        mediaStream = await navigator.mediaDevices.getUserMedia({
            audio: {
                channelCount: 1,
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true
            }
        });
        recordingAudioContext = new (window.AudioContext || window.webkitAudioContext)();
        await recordingAudioContext.resume();
        recordingAnalyser = recordingAudioContext.createAnalyser();
        recordingAnalyser.fftSize = 128;
        recordingAnalyser.smoothingTimeConstant = 0.72;
        recordingAudioContext.createMediaStreamSource(mediaStream).connect(recordingAnalyser);
        recordingStartedAt = performance.now();
        recordingTimerId = window.setInterval(() => {
            const elapsed = Math.floor((performance.now() - recordingStartedAt) / 1000);
            if (recordingTimer) {
                recordingTimer.textContent = `${String(Math.floor(elapsed / 60)).padStart(2, '0')}:${String(elapsed % 60).padStart(2, '0')}`;
                recordingTimer.dateTime = `PT${elapsed}S`;
            }
        }, 250);
        updateRecordingVisuals();
        mediaRecorder = new MediaRecorder(
            mediaStream,
            mimeType ? { mimeType, audioBitsPerSecond: 128000 } : undefined
        );
        audioChunks = [];

        mediaRecorder.addEventListener('dataavailable', event => {
            if (event.data.size > 0) audioChunks.push(event.data);
        });
        mediaRecorder.addEventListener('stop', async () => {
            const action = recordingAction;
            const recorderMimeType = mediaRecorder?.mimeType || mimeType || 'audio/webm';
            const blob = new Blob(audioChunks, { type: recorderMimeType });
            mediaStream?.getTracks().forEach(track => track.stop());
            mediaStream = null;
            mediaRecorder = null;
            resetRecordingVisuals();
            setRecording(false);

            if (action !== 'send') {
                audioChunks = [];
                recordingAction = null;
                setRecordingPanel(false);
                messageInput.disabled = false;
                sendButton.disabled = false;
                return;
            }

            try {
                setRecordingPanel(true, 'Enviando audio para transcricao...', true);
                messageInput.disabled = true;
                const text = await transcribeRecording(blob);
                if (!text) throw new Error('Nenhuma fala foi identificada no áudio.');
                messageInput.disabled = false;
                messageInput.value = text;
                inputType.value = 'audio';
                chatForm.requestSubmit();
            } catch (error) {
                messageInput.disabled = false;
                addMessage('bot', error.message || 'Não foi possível processar o áudio.');
            } finally {
                audioChunks = [];
                recordingAction = null;
                setRecordingPanel(false);
                setRecording(false);
                messageInput.disabled = false;
                sendButton.disabled = false;
            }
        });

        mediaRecorder.start(250);
        setRecording(true);
        setRecordingPanel(true);
        messageInput.disabled = true;
        sendButton.disabled = true;
    }

    function stopRecording(action = 'send') {
        recordingAction = action;
        if (mediaRecorder && mediaRecorder.state === 'recording') mediaRecorder.stop();
    }

    function cancelRecording() {
        if (mediaRecorder?.state === 'recording') {
            stopRecording('cancel');
            return;
        }
        audioChunks = [];
        recordingAction = null;
        setRecordingPanel(false);
        setRecording(false);
        resetRecordingVisuals();
    }

    if (micButton) {
        micButton.addEventListener('click', async () => {
            try {
                await startRecording();
            } catch (error) {
                mediaStream?.getTracks().forEach(track => track.stop());
                mediaStream = null;
                resetRecordingVisuals();
                setRecording(false);
                addMessage('bot', error.message || 'Não foi possível acessar o microfone.');
            }
        });
    }

    cancelRecordingButton?.addEventListener('click', cancelRecording);
    sendRecordingButton?.addEventListener('click', () => stopRecording('send'));

    async function playAudio(button) {
        const audio = new Audio(button.dataset.audio);
        button.disabled = true;
        try {
            await audio.play();
            audio.addEventListener('ended', () => { button.disabled = false; }, { once: true });
        } catch (error) {
            console.error('Não foi possível reproduzir o áudio:', error);
            button.disabled = false;
        }
    }

    chatMessages.addEventListener('click', (event) => {
        const button = event.target.closest('.audio-btn');
        if (button) playAudio(button);
    });

    if (conversationList) {
        conversationList.addEventListener('click', (event) => {
            const link = event.target.closest('.conversation-link');
            if (!link) return;

            conversationList.querySelectorAll('.conversation-link.active').forEach(item => item.classList.remove('active'));
            link.classList.add('active');
        });
    }

    if (newConversationButton) {
        newConversationButton.addEventListener('click', () => {
            messageInput.focus();
            chatMessages.scrollTo({ top: chatMessages.scrollHeight, behavior: 'smooth' });
        });
    }


    chatForm.addEventListener('submit', async (event) => {
        event.preventDefault();

        const text = messageInput.value.trim();
        if (!text || chatForm.dataset.sending === 'true') return;

        inputType.value = inputType.value === 'audio' ? 'audio' : 'text';

        const userMessage = addMessage('user', text);
        const liveMessageId = `live-interaction-${Date.now()}`;
        userMessage.id = liveMessageId;
        addLiveConversation(text, liveMessageId);
        const formData = new FormData(chatForm);
        messageInput.value = '';
        setSending(true);
        const loadingMessage = addLoadingMessage();

        try {
            const response = await fetch(chatForm.action, {
                method: 'POST',
                body: formData,
                headers: { 'X-Requested-With': 'XMLHttpRequest' }
            });
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Não foi possível processar sua mensagem.');
            }

            addMessage('bot', data.response, data.audio_url);
        } catch (error) {
            addMessage('bot', error.message || 'Não foi possível processar sua mensagem.');
        } finally {
            loadingMessage.remove();
            inputType.value = 'text';
            setSending(false);
            messageInput.focus();
        }
    });

    // Gemini Live: o token efêmero é emitido pelo Django; o áudio não passa
    // pelo servidor, reduzindo a latência e mantendo a chave permanente fora do navegador.
    const liveButton = document.getElementById('live-talk-btn');
    const livePanel = document.getElementById('live-talk-panel');
    const liveStatus = document.getElementById('live-talk-status');
    const liveHint = document.getElementById('live-talk-hint');
    const liveStopButton = document.getElementById('live-talk-stop-btn');
    const liveInterruptButton = document.getElementById('live-interrupt-btn');
    const liveViewTools = document.getElementById('live-view-tools');
    const liveViewButtons = document.querySelectorAll('[data-live-view]');
    const liveSessionStatus = document.getElementById('live-session-status');
    const liveSessionStatusText = liveSessionStatus?.querySelector('.live-session-status-text');
    const liveInputDevice = document.getElementById('live-input-device');
    const liveDeviceToggle = document.getElementById('live-device-toggle');
    const liveDevicePicker = document.getElementById('live-device-picker');
    const liveEventLogPanel = document.getElementById('live-event-log-panel');
    const liveEventLogList = document.getElementById('live-event-log-list');
    const liveVoiceOrb = document.getElementById('live-voice-orb');
    const liveEventLogToggle = document.getElementById('live-event-log-toggle');
    const liveEventLogContent = document.getElementById('live-event-log-content');
    const liveEventLogActivity = document.getElementById('live-event-log-activity');
    let liveSocket = null;
    let liveStream = null;
    let liveInputContext = null;
    let liveInputSource = null;
    let liveProcessor = null;
    let liveOutputContext = null;
    let liveOutputAnalyser = null;
    let liveOutputAnalyserData = null;
    let liveOrbAnimationFrame = null;
    let liveOrbAmplitude = 0;
    let livePlaybackTime = 0;
    let liveSources = [];
    let liveStarting = false;
    let liveCancelled = false;
    let liveTurns = new Map();
    let liveActiveTurn = null;
    let liveTurnSequence = 0;
    let liveResumptionHandle = null;
    let liveReconnectAttempts = 0;
    let liveIntentionalClose = false;
    let liveAudioWorkletNode = null;
    let liveAudioWorkletUrl = null;
    let liveInputBuffer = [];
    let liveResampleBuffer = new Float32Array(0);
    let liveResamplePosition = 0;
    let liveDeviceId = '';
    let liveHandshakeTimer = null;
    let liveSetupConfirmed = false;
    let liveFirstServerMessage = false;
    let mouthSocket = null;
    let mouthReconnectTimer = null;
    let mouthReconnectAttempts = 0;
    let mouthLastSentAt = 0;
    let mouthLastValue = -1;
    const liveMetrics = {};
    const LIVE_SAMPLE_RATE = 16000;
    const LIVE_OUTPUT_SAMPLE_RATE = 24000;
    const LIVE_MAX_BUFFERED_BYTES = 256 * 1024;
    const LIVE_HANDSHAKE_TIMEOUT_MS = 10000;

    function setLiveEventLogOpen(open) {
        liveEventLogToggle?.setAttribute('aria-expanded', String(open));
        if (liveEventLogContent) liveEventLogContent.hidden = !open;
        if (open && liveEventLogActivity) {
            liveEventLogActivity.hidden = true;
            liveEventLogActivity.textContent = '';
        }
    }

    function mouthWebSocketUrl() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const path = liveButton?.dataset.mouthWsPath || '/ws/live/mouth/';
        const device = encodeURIComponent(liveButton?.dataset.mouthDevice || 'purple-esp32');
        return `${protocol}//${window.location.host}${path}?device=${device}`;
    }

    function sendMouthIntensity(value) {
        const normalized = Math.max(0, Math.min(1, Number(value) || 0));
        const now = performance.now();
        if (!mouthSocket || mouthSocket.readyState !== WebSocket.OPEN) return;
        if (now - mouthLastSentAt < 40 && Math.abs(normalized - mouthLastValue) < 0.025) return;
        mouthSocket.send(JSON.stringify({ type: 'mouth', value: Number(normalized.toFixed(3)) }));
        mouthLastSentAt = now;
        mouthLastValue = normalized;
    }

    function closeMouthBridge() {
        window.clearTimeout(mouthReconnectTimer);
        mouthReconnectTimer = null;
        mouthReconnectAttempts = 0;
        sendMouthIntensity(0);
        if (mouthSocket) {
            mouthSocket.onclose = null;
            mouthSocket.close(1000, 'Live encerrado');
        }
        mouthSocket = null;
        mouthLastValue = -1;
    }

    function connectMouthBridge() {
        closeMouthBridge();
        const socket = new WebSocket(mouthWebSocketUrl());
        mouthSocket = socket;
        socket.onopen = () => {
            mouthReconnectAttempts = 0;
            recordLiveEvent('ponte da boca conectada', 'Canal de intensidade do áudio conectado ao Django.', 'info', 'device');
        };
        socket.onmessage = event => {
            try {
                const payload = JSON.parse(event.data);
                if (payload.type === 'bridge_status' && payload.status !== 'online') {
                    recordLiveEvent('ESP32 indisponível', 'A conversa continua no computador; a sincronização da boca está indisponível.', 'warning', 'device');
                }
            } catch (_) {
                recordLiveEvent('resposta inválida da ponte', 'O canal de controle do ESP32 enviou uma mensagem inválida.', 'warning', 'device');
            }
        };
        socket.onerror = () => recordLiveEvent('falha na ponte da boca', 'Não foi possível enviar intensidade ao ESP32.', 'warning', 'device');
        socket.onclose = () => {
            if (mouthSocket !== socket || liveIntentionalClose || mouthReconnectAttempts >= 3) return;
            mouthReconnectAttempts += 1;
            window.clearTimeout(mouthReconnectTimer);
            mouthReconnectTimer = window.setTimeout(connectMouthBridge, mouthReconnectAttempts * 1000);
            recordLiveEvent('reconexão da ponte agendada', `Tentativa ${mouthReconnectAttempts} de 3.`, 'warning', 'device');
        };
    }

    liveEventLogToggle?.addEventListener('click', () => {
        setLiveEventLogOpen(liveEventLogToggle.getAttribute('aria-expanded') !== 'true');
    });

    liveDeviceToggle?.addEventListener('click', () => {
        const open = liveDeviceToggle.getAttribute('aria-expanded') !== 'true';
        liveDeviceToggle.setAttribute('aria-expanded', String(open));
        if (liveDevicePicker) liveDevicePicker.hidden = !open;
        if (open) liveInputDevice?.focus();
    });

    function recordLiveEvent(event, details = '', level = 'info', phase = 'client') {
        const safeDetails = String(details || '').replace(/access_token=[^\s&]+/gi, 'access_token=[redacted]').slice(0, 1000);
        if (liveEventLogList) {
            const item = document.createElement('li');
            item.className = `live-event-${level}`;
            const time = new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
            const timeElement = document.createElement('time');
            const eventElement = document.createElement('strong');
            const detailsElement = document.createElement('span');
            timeElement.textContent = time;
            eventElement.textContent = event;
            detailsElement.textContent = safeDetails;
            item.append(timeElement, eventElement, detailsElement);
            liveEventLogList.prepend(item);
            while (liveEventLogList.children.length > 100) liveEventLogList.lastElementChild.remove();
        }
        if (liveEventLogActivity && liveEventLogToggle?.getAttribute('aria-expanded') !== 'true') {
            liveEventLogActivity.hidden = false;
            liveEventLogActivity.textContent = 'Novo evento';
        }
        if (window.PURPLE_DEBUG_LIVE === true) console.debug(`[Purple Live] ${event}`, safeDetails);
        const url = liveButton?.dataset.eventUrl;
        if (!url) return;
        fetch(url, {
            method: 'POST', credentials: 'same-origin', keepalive: true,
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': chatForm.querySelector('[name="csrfmiddlewaretoken"]')?.value || '',
            },
            body: JSON.stringify({ event, level, phase, details: safeDetails }),
        }).catch(() => {
            // A falha de telemetria não interrompe a conversa Live.
        });
    }

    function markLiveMetric(name) {
        liveMetrics[name] = performance.now();
        if (window.PURPLE_DEBUG_LIVE === true) {
            console.debug(`[Purple Live] ${name}`, { ...liveMetrics });
        }
    }

    function logLiveMetrics() {
        if (window.PURPLE_DEBUG_LIVE !== true) return;
        const start = liveMetrics.sessionStart || performance.now();
        const elapsed = Object.fromEntries(Object.entries(liveMetrics).map(([key, value]) => [
            key,
            Math.round((value - start) * 10) / 10,
        ]));
        console.debug('[Purple Live] latência relativa em ms', elapsed);
    }

    function selectConversationMode(mode) {
        const isLive = mode === 'live';
        chatWindow?.classList.toggle('is-live-mode', isLive);
        if (liveViewTools) liveViewTools.hidden = !isLive;
        [textModeTab, liveModeTab].forEach(tab => {
            const selected = tab?.dataset.mode === mode;
            tab?.classList.toggle('is-active', selected);
            tab?.setAttribute('aria-selected', String(selected));
        });
        if (textModeControls) textModeControls.hidden = isLive;
        if (liveModeControls) liveModeControls.hidden = !isLive;
        if (livePanel) livePanel.hidden = !isLive;
        if (liveEventLogPanel) liveEventLogPanel.hidden = !isLive;
        if (isLive) liveModeTab?.focus();
        else textModeTab?.focus();
    }

    function setLiveView(view) {
        const nextView = view === 'transcript' ? 'transcript' : 'orb';
        if (chatWindow) chatWindow.dataset.liveView = nextView;
        liveViewButtons.forEach(button => {
            const selected = button.dataset.liveView === nextView;
            button.classList.toggle('is-active', selected);
            button.setAttribute('aria-pressed', String(selected));
        });
    }

    liveViewButtons.forEach(button => {
        button.addEventListener('click', () => setLiveView(button.dataset.liveView));
    });
    setLiveView('orb');
    let liveSessionStartedAt = 0;

    function mergeTranscript(previous, incoming) {
        const next = String(incoming || '').trim();
        if (!next) return previous;
        if (!previous) return next;
        if (next === previous || next.startsWith(previous)) return next;
        if (previous.startsWith(next)) return previous;
        return `${previous} ${next}`.replace(/\s+/g, ' ').trim();
    }

    function createLiveMessage(type) {
        const message = addMessage(type, '');
        message.id = `live-interaction-${Date.now()}-${type}`;
        message.classList.add('live-transcript-message', 'is-partial');
        const timestamp = document.createElement('time');
        timestamp.className = 'live-message-time';
        timestamp.textContent = 'Transcrição em andamento';
        message.querySelector('.bubble').appendChild(timestamp);
        return message;
    }

    function updateLiveMessage(message, text, isFinal = false) {
        if (!message || !text) return;
        message.querySelector('.bubble p').textContent = text;
        message.classList.toggle('is-partial', !isFinal);
        const timestamp = message.querySelector('.live-message-time');
        if (timestamp) timestamp.textContent = isFinal
            ? new Date().toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })
            : 'Transcrição em andamento';
        scrollToBottom();
    }

    function setLiveState(state, hint = '') {
        const labels = {
            connecting: 'Conectando',
            listening: 'Ouvindo',
            transcribing: 'Transcrevendo',
            processing: 'Processando',
            speaking: 'Falando',
            responding: 'Purple está respondendo',
            interrupted: 'Resposta interrompida',
            reconnecting: 'Reconectando',
            ended: 'Iniciar conversa',
            error: 'Não foi possível iniciar',
        };
        const visibleStatusLabels = {
            connecting: 'Conectando',
            listening: 'Pronta para ouvir',
            transcribing: 'Transcrevendo',
            processing: 'Processando',
            speaking: 'Purple respondendo',
            responding: 'Purple respondendo',
            interrupted: 'Pronta para continuar',
            reconnecting: 'Reconectando',
            ended: 'Pronta para comunicar',
            error: 'Falha na comunicação',
        };
        if (liveStatus) liveStatus.textContent = labels[state] || state;
        if (liveSessionStatusText) liveSessionStatusText.textContent = visibleStatusLabels[state] || state;
        if (liveSessionStatus) {
            liveSessionStatus.dataset.liveStatus = state;
            liveSessionStatus.title = hint || visibleStatusLabels[state] || state;
        }
        if (liveHint) liveHint.textContent = hint;
        if (liveVoiceOrb) liveVoiceOrb.dataset.liveState = state;
        livePanel?.classList.toggle('is-active', ['listening', 'transcribing', 'processing', 'responding', 'speaking', 'reconnecting'].includes(state));
        if (['ended', 'error', 'interrupted'].includes(state)) stopLiveOrbAnimation();
        else startLiveOrbAnimation();
        if (liveButton) {
            liveButton.disabled = false;
            liveButton.setAttribute('aria-pressed', String(state !== 'ended' && state !== 'error'));
            liveButton.innerHTML = state === 'ended' || state === 'error'
                ? '<i class="bi bi-mic-fill"></i><span class="live-talk-label">Iniciar conversa</span>'
                : '<i class="bi bi-stop-circle"></i><span class="live-talk-label">Encerrar conversa</span>';
        }
        if (liveStopButton) liveStopButton.hidden = !['connecting', 'listening', 'transcribing', 'processing', 'responding', 'speaking', 'interrupted', 'reconnecting'].includes(state);
        if (liveInterruptButton) liveInterruptButton.hidden = !['responding', 'speaking'].includes(state);
    }

    function base64ToBytes(value) {
        const binary = atob(value);
        const bytes = new Uint8Array(binary.length);
        for (let index = 0; index < binary.length; index += 1) bytes[index] = binary.charCodeAt(index);
        return bytes;
    }

    function pcmToFloat32(bytes) {
        const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
        const samples = new Float32Array(Math.floor(bytes.byteLength / 2));
        for (let index = 0; index < samples.length; index += 1) {
            samples[index] = view.getInt16(index * 2, true) / 32768;
        }
        return samples;
    }

    function playLivePcm(base64) {
        if (!liveOutputContext) liveOutputContext = new AudioContext();
        const samples = pcmToFloat32(base64ToBytes(base64));
        const buffer = liveOutputContext.createBuffer(1, samples.length, 24000);
        buffer.copyToChannel(samples, 0);
        const source = liveOutputContext.createBufferSource();
        source.buffer = buffer;
        source.connect(ensureLiveOutputAnalyser() || liveOutputContext.destination);
        livePlaybackTime = Math.max(livePlaybackTime, liveOutputContext.currentTime);
        source.start(livePlaybackTime);
        livePlaybackTime += buffer.duration;
        liveSources.push(source);
        source.addEventListener('ended', () => {
            liveSources = liveSources.filter(item => item !== source);
        }, { once: true });
    }

    function stopLiveAudio() {
        liveSources.forEach(source => { try { source.stop(); } catch (_) { /* já terminou */ } });
        liveSources = [];
        livePlaybackTime = 0;
        liveOrbAmplitude = 0;
        sendMouthIntensity(0);
        stopLiveOrbAnimation();
    }

    function ensureLiveOutputAnalyser() {
        if (!liveOutputContext) return null;
        if (liveOutputAnalyser) return liveOutputAnalyser;
        liveOutputAnalyser = liveOutputContext.createAnalyser();
        liveOutputAnalyser.fftSize = 256;
        liveOutputAnalyser.smoothingTimeConstant = 0.78;
        liveOutputAnalyser.minDecibels = -90;
        liveOutputAnalyser.maxDecibels = -10;
        liveOutputAnalyserData = new Uint8Array(liveOutputAnalyser.fftSize);
        liveOutputAnalyser.connect(liveOutputContext.destination);
        return liveOutputAnalyser;
    }

    function stopLiveOrbAnimation() {
        if (liveOrbAnimationFrame !== null) cancelAnimationFrame(liveOrbAnimationFrame);
        liveOrbAnimationFrame = null;
        liveOrbAmplitude = 0;
        liveVoiceOrb?.style.setProperty('--live-orb-scale', '1');
        liveVoiceOrb?.style.setProperty('--live-orb-glow', '.35');
    }

    function startLiveOrbAnimation() {
        if (liveOrbAnimationFrame !== null || !liveVoiceOrb) return;
        const reducedMotion = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
        const animate = () => {
            liveOrbAnimationFrame = requestAnimationFrame(animate);
            if (reducedMotion) return;
            const state = liveVoiceOrb.dataset.liveState;
            let target = ['connecting', 'processing', 'responding', 'reconnecting'].includes(state) ? 0.04 : 0;
            if (state === 'speaking' && liveOutputAnalyser && liveOutputAnalyserData) {
                liveOutputAnalyser.getByteTimeDomainData(liveOutputAnalyserData);
                let energy = 0;
                for (let index = 0; index < liveOutputAnalyserData.length; index += 1) {
                    const sample = (liveOutputAnalyserData[index] - 128) / 128;
                    energy += sample * sample;
                }
                target = Math.min(1, Math.sqrt(energy / liveOutputAnalyserData.length) * 4.5);
            }
            sendMouthIntensity(state === 'speaking' ? target : 0);
            liveOrbAmplitude += (target - liveOrbAmplitude) * 0.14;
            liveVoiceOrb.style.setProperty('--live-orb-scale', (1 + Math.min(0.32, liveOrbAmplitude * 0.32)).toFixed(3));
            liveVoiceOrb.style.setProperty('--live-orb-glow', (0.35 + Math.min(0.45, liveOrbAmplitude * 0.55)).toFixed(3));
        };
        animate();
    }

    function appendInputSamples(samples) {
        const combined = new Float32Array(liveResampleBuffer.length + samples.length);
        combined.set(liveResampleBuffer);
        combined.set(samples, liveResampleBuffer.length);
        liveResampleBuffer = combined;
    }

    function downsampleToPcm16(inputRate) {
        const ratio = inputRate / LIVE_SAMPLE_RATE;
        const available = liveResampleBuffer.length - 1;
        if (available <= liveResamplePosition) return new Uint8Array(0);
        const sampleCount = Math.floor((available - liveResamplePosition) / ratio);
        if (sampleCount <= 0) return new Uint8Array(0);
        const output = new ArrayBuffer(sampleCount * 2);
        const view = new DataView(output);
        for (let index = 0; index < sampleCount; index += 1) {
            const position = liveResamplePosition + index * ratio;
            const left = Math.floor(position);
            const fraction = position - left;
            const sample = liveResampleBuffer[left] * (1 - fraction) + liveResampleBuffer[left + 1] * fraction;
            const clamped = Math.max(-1, Math.min(1, sample));
            view.setInt16(index * 2, clamped < 0 ? clamped * 32768 : clamped * 32767, true);
        }
        liveResamplePosition += sampleCount * ratio;
        const consumed = Math.floor(liveResamplePosition);
        if (consumed > 0) {
            liveResampleBuffer = liveResampleBuffer.slice(consumed);
            liveResamplePosition -= consumed;
        }
        return new Uint8Array(output);
    }

    function bytesToBase64(bytes) {
        let binary = '';
        const step = 0x8000;
        for (let index = 0; index < bytes.length; index += step) {
            binary += String.fromCharCode(...bytes.subarray(index, index + step));
        }
        return btoa(binary);
    }

    function queueLiveInput(samples, inputRate) {
        if (!liveSetupConfirmed || !liveInputContext || liveInputContext.state !== 'running') return;
        appendInputSamples(samples);
        const pcm = downsampleToPcm16(inputRate);
        if (pcm.length) liveInputBuffer.push(pcm);
        let totalBytes = liveInputBuffer.reduce((total, chunk) => total + chunk.length, 0);
        while (totalBytes >= 640) {
            if (liveSocket?.readyState !== WebSocket.OPEN || liveSocket.bufferedAmount > LIVE_MAX_BUFFERED_BYTES) {
                liveInputBuffer = [];
                return;
            }
            const packet = new Uint8Array(640);
            let offset = 0;
            while (offset < packet.length && liveInputBuffer.length) {
                const chunk = liveInputBuffer[0];
                const take = Math.min(chunk.length, packet.length - offset);
                packet.set(chunk.subarray(0, take), offset);
                offset += take;
                if (take === chunk.length) liveInputBuffer.shift();
                else liveInputBuffer[0] = chunk.subarray(take);
            }
            liveSocket.send(JSON.stringify({ realtimeInput: {
                audio: { data: bytesToBase64(packet), mimeType: 'audio/pcm;rate=16000' }
            }}));
            if (!liveMetrics.firstAudioSent) {
                markLiveMetric('firstAudioSent');
                recordLiveEvent('first_pcm_chunk_sent', 'Primeiro pacote PCM válido enviado.', 'info', 'audio');
                recordLiveEvent('primeiro áudio enviado', 'PCM mono 16 kHz enviado ao Gemini Live.', 'info', 'audio');
            }
            totalBytes -= packet.length;
        }
    }

    async function startLiveCapture() {
        if (liveInputContext || !liveStream) return;
        liveInputContext = new AudioContext();
        await liveInputContext.resume();
        if (liveInputContext.state !== 'running') throw new Error('O contexto de áudio não foi ativado.');
        liveInputSource = liveInputContext.createMediaStreamSource(liveStream);
        const inputSampleRate = liveInputContext.sampleRate;
        liveInputBuffer = [];
        liveResampleBuffer = new Float32Array(0);
        liveResamplePosition = 0;

        const silentGain = liveInputContext.createGain();
        silentGain.gain.value = 0;
        if (liveInputContext.audioWorklet) {
            const workletCode = `class PurpleInputProcessor extends AudioWorkletProcessor {
                process(inputs) { const channel = inputs[0] && inputs[0][0]; if (channel) this.port.postMessage(channel.slice()); return true; }
            } registerProcessor('purple-input-processor', PurpleInputProcessor);`;
            liveAudioWorkletUrl = URL.createObjectURL(new Blob([workletCode], { type: 'application/javascript' }));
            try {
                await liveInputContext.audioWorklet.addModule(liveAudioWorkletUrl);
                liveAudioWorkletNode = new AudioWorkletNode(liveInputContext, 'purple-input-processor');
                liveAudioWorkletNode.port.onmessage = event => queueLiveInput(event.data, inputSampleRate);
                liveInputSource.connect(liveAudioWorkletNode);
                liveAudioWorkletNode.connect(silentGain);
            } catch (error) {
                liveAudioWorkletNode?.disconnect();
                liveAudioWorkletNode = null;
                liveProcessor = liveInputContext.createScriptProcessor(1024, 1, 1);
                liveProcessor.onaudioprocess = event => queueLiveInput(event.inputBuffer.getChannelData(0), inputSampleRate);
                liveInputSource.connect(liveProcessor);
                liveProcessor.connect(silentGain);
            }
        } else {
            liveProcessor = liveInputContext.createScriptProcessor(1024, 1, 1);
            liveProcessor.onaudioprocess = event => queueLiveInput(event.inputBuffer.getChannelData(0), inputSampleRate);
            liveInputSource.connect(liveProcessor);
            liveProcessor.connect(silentGain);
        }
        silentGain.connect(liveInputContext.destination);
        markLiveMetric('captureActive');
        recordLiveEvent('audio_capture_started', `Captura PCM iniciada em ${inputSampleRate} Hz; saída será 16 kHz.`, 'info', 'microphone');
    }

    function stopLiveCapture() {
        liveAudioWorkletNode?.port.postMessage({ type: 'stop' });
        liveAudioWorkletNode?.disconnect();
        liveProcessor?.disconnect();
        liveInputSource?.disconnect();
        liveInputContext?.close().catch(() => {});
        if (liveAudioWorkletUrl) URL.revokeObjectURL(liveAudioWorkletUrl);
        liveAudioWorkletUrl = null;
        liveAudioWorkletNode = null;
        liveProcessor = null;
        liveInputSource = null;
        liveInputContext = null;
        liveInputBuffer = [];
        liveResampleBuffer = new Float32Array(0);
        liveResamplePosition = 0;
        liveStream?.getTracks().forEach(track => track.stop());
        liveStream = null;
    }

    function legacyEnsureLiveTurn() {
        if (!liveTurn) {
            liveTurn = {
                question: '',
                response: '',
                userMessage: createLiveMessage('user'),
                assistantMessage: null,
            };
        }
        return liveTurn;
    }

    function legacyUpdateLiveTranscript(type, text, isFinal = false) {
        const turn = legacyEnsureLiveTurn();
        if (type === 'user') {
            turn.question = mergeTranscript(turn.question, text);
            updateLiveMessage(turn.userMessage, turn.question, isFinal);
        } else {
            if (!turn.assistantMessage) turn.assistantMessage = createLiveMessage('bot');
            turn.response = mergeTranscript(turn.response, text);
            updateLiveMessage(turn.assistantMessage, turn.response, isFinal);
        }
    }

    async function legacyPersistLiveTurn() {
        if (!liveTurn?.question || !liveTurn.response) return;
        const turn = liveTurn;
        liveTurn = null;
        try {
            await fetch(liveButton.dataset.interactionUrl, {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': chatForm.querySelector('[name="csrfmiddlewaretoken"]')?.value || '',
                },
                body: JSON.stringify({
                    question: turn.question,
                    response: turn.response,
                    duration: (performance.now() - liveSessionStartedAt) / 1000,
                }),
            });
            addLiveConversation(turn.question, turn.userMessage.id);
        } catch (error) {
            console.warn('Não foi possível registrar a interação Live no histórico:', error);
        }
    }

    function legacyHandleLiveMessage(event) {
        const response = JSON.parse(event.data);
        if (response.setupComplete) {
            const historyElement = document.getElementById('live-history-data');
            const history = historyElement ? JSON.parse(historyElement.textContent || '[]') : [];
            if (history.length && liveSocket?.readyState === WebSocket.OPEN) {
                liveSocket.send(JSON.stringify({
                    clientContent: {
                        turns: history.map(item => ({ role: item.role, parts: [{ text: item.text }] })),
                        turnComplete: false,
                    },
                }));
            }
            startLiveCapture();
            setLiveState('listening', 'Fale naturalmente; o Purple detecta quando vocÃª termina.');
            return;
        }
        const content = response.serverContent;
        if (!content) return;
        if (content.interrupted) stopLiveAudio();
        if (content.interimInputTranscription?.text) {
            setLiveState('transcribing', 'Transcrevendo o que você está dizendo...');
            legacyUpdateLiveTranscript('user', content.interimInputTranscription.text);
        }
        if (content.inputTranscription?.text) {
            setLiveState('processing', 'Processando sua fala...');
            legacyUpdateLiveTranscript('user', content.inputTranscription.text, true);
        }
        if (content.outputTranscription?.text) {
            setLiveState('speaking', 'Reproduzindo resposta');
            legacyUpdateLiveTranscript('bot', content.outputTranscription.text);
        }
        content.modelTurn?.parts?.forEach(part => {
            if (part.inlineData?.data) {
                setLiveState('speaking', 'Reproduzindo resposta');
                playLivePcm(part.inlineData.data);
            }
        });
        if (content.turnComplete) {
            if (liveTurn?.assistantMessage) updateLiveMessage(liveTurn.assistantMessage, liveTurn.response, true);
            // A transcrição final pode chegar imediatamente antes ou depois de
            // turnComplete; aguarde um pequeno intervalo para consolidar o turno.
            window.setTimeout(legacyPersistLiveTurn, 250);
            setLiveState('listening', 'Fale naturalmente; o Purple detecta quando você termina.');
        }
    }

    async function legacyStartLiveConversation() {
        if (liveStarting || liveSocket) return;
        liveStarting = true;
        liveCancelled = false;
        livePanel.hidden = false;
        setLiveState('connecting', 'Solicitando acesso ao microfone e conectando ao Gemini Live...');
        try {
            liveStream = await navigator.mediaDevices.getUserMedia({ audio: {
                channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true
            }});
            liveOutputContext = new AudioContext();
            await liveOutputContext.resume();
            const response = await fetch(liveButton.dataset.tokenUrl, {
                method: 'POST', credentials: 'same-origin',
                headers: { 'X-CSRFToken': chatForm.querySelector('[name="csrfmiddlewaretoken"]')?.value || '' }
            });
            const data = await response.json();
            if (!response.ok || !data.token) throw new Error(data.error || 'Token Live indisponível.');
            if (liveCancelled) {
                stopLiveCapture();
                liveOutputContext?.close().catch(() => {});
                liveOutputContext = null;
                return;
            }
            liveSocket = new WebSocket(
                `wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContentConstrained?access_token=${encodeURIComponent(data.token)}`
            );
            liveSocket.onopen = () => {
                liveSocket.send(JSON.stringify({ setup: {
                    model: 'gemini-3.8-live',
                    generationConfig: { responseModalities: ['AUDIO'] },
                    inputAudioTranscription: {},
                    outputAudioTranscription: {},
                    systemInstruction: { parts: [{ text: 'Você é Purple, um assistente pessoal. Responda em português do Brasil, de forma natural, acolhedora e concisa, pois sua resposta será falada.' }] }
                }}));
            };
            liveSocket.onmessage = legacyHandleLiveMessage;
            liveSocket.onerror = () => {
                setLiveState('error', 'Não foi possível conectar ao Gemini Live.');
                liveSocket?.close();
            };
            liveSocket.onclose = () => {
                stopLiveCapture();
                stopLiveAudio();
                liveSocket = null;
                if (liveStatus?.textContent !== 'Iniciar conversa') setLiveState('ended', 'Sessão encerrada. Você pode iniciar outra conversa quando quiser.');
            };
            liveSessionStartedAt = performance.now();
            setLiveState('listening', 'Fale naturalmente; o Purple detecta quando você termina.');
        } catch (error) {
            stopLiveCapture();
            liveSocket?.close();
            liveSocket = null;
            setLiveState('error', error.message || 'Verifique a permissão do microfone e tente novamente.');
        } finally {
            liveStarting = false;
        }
    }

    function legacyEndLiveConversation() {
        liveCancelled = true;
        stopLiveCapture();
        stopLiveAudio();
        if (liveSocket) liveSocket.close(1000, 'Sessão encerrada pelo usuário');
        liveSocket = null;
        setLiveState('ended', 'Sessão encerrada. Você pode iniciar outra conversa quando quiser.');
    }

    // Implementação final do ciclo Live: cada turno possui estado próprio,
    // permitindo consolidar transcrições sem duplicar parciais e finais.
    function createLiveTurn() {
        const turn = {
            id: `live-turn-${++liveTurnSequence}`,
            question: '', response: '', partialQuestion: '',
            userMessage: null, assistantMessage: null,
            startedAt: performance.now(), complete: false,
            persisted: false, persisting: false, interrupted: false,
        };
        liveTurns.set(turn.id, turn);
        liveActiveTurn = turn;
        return turn;
    }

    function activeLiveTurn() {
        if (!liveActiveTurn || liveActiveTurn.complete) return createLiveTurn();
        return liveActiveTurn;
    }

    function updateLiveTranscript(type, text, kind = 'partial') {
        const value = String(text || '').trim();
        if (!value) return liveActiveTurn;
        const turn = activeLiveTurn();
        if (type === 'user') {
            if (!turn.userMessage) turn.userMessage = createLiveMessage('user');
            if (kind === 'partial') {
                turn.partialQuestion = value;
                updateLiveMessage(turn.userMessage, value, false);
            } else {
                turn.question = mergeTranscript(turn.question, value);
                turn.partialQuestion = '';
                updateLiveMessage(turn.userMessage, turn.question, true);
            }
        } else {
            if (!turn.assistantMessage) turn.assistantMessage = createLiveMessage('bot');
            turn.response = mergeTranscript(turn.response, value);
            updateLiveMessage(turn.assistantMessage, turn.response, kind === 'final');
        }
        return turn;
    }

    async function persistLiveTurn(turn) {
        if (!turn || !turn.complete || turn.persisted || turn.persisting || !turn.question || !turn.response) return;
        turn.persisting = true;
        recordLiveEvent('persistência iniciada', `Pergunta com ${turn.question.length} caracteres.`, 'info', 'history');
        try {
            const response = await fetch(liveButton.dataset.interactionUrl, {
                method: 'POST', credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': chatForm.querySelector('[name="csrfmiddlewaretoken"]')?.value || '',
                },
                body: JSON.stringify({
                    question: turn.question,
                    response: turn.response,
                    duration: (performance.now() - turn.startedAt) / 1000,
                }),
            });
            if (!response.ok) throw new Error(`HTTP ${response.status}`);
            turn.persisted = true;
            addLiveConversation(turn.question, turn.userMessage?.id || turn.id);
            recordLiveEvent('persistência concluída', 'Turno salvo no histórico compartilhado.', 'info', 'history');
        } catch (error) {
            recordLiveEvent('falha na persistência', error.message, 'error', 'history');
            console.warn('Não foi possível registrar a interação Live no histórico:', error);
        } finally {
            turn.persisting = false;
        }
    }

    function completeLiveTurn() {
        const turn = liveActiveTurn;
        if (!turn) return;
        turn.complete = true;
        if (turn.userMessage && turn.question) updateLiveMessage(turn.userMessage, turn.question, true);
        if (turn.assistantMessage && turn.response) updateLiveMessage(turn.assistantMessage, turn.response, true);
        liveActiveTurn = null;
        persistLiveTurn(turn);
    }

    async function handleLiveMessage(event) {
        let payload = event.data;
        let response;
        try {
            if (typeof Blob !== 'undefined' && payload instanceof Blob) payload = await payload.text();
            if (payload instanceof ArrayBuffer) payload = new TextDecoder().decode(payload);
            response = JSON.parse(payload);
        } catch (error) {
            recordLiveEvent('mensagem inválida do servidor', error.message, 'error', 'websocket');
            handleLiveFailure(new Error('O Gemini Live enviou uma mensagem inválida.'));
            return;
        }
        if (!liveFirstServerMessage) {
            liveFirstServerMessage = true;
            markLiveMetric('firstServerMessage');
            recordLiveEvent('first_server_message', 'Primeira mensagem recebida do Gemini Live.', 'info', 'websocket');
            recordLiveEvent('primeira mensagem do servidor', 'Mensagem recebida do Gemini Live.', 'info', 'websocket');
        }
        if (response.error) {
            const serverError = response.error.message || response.error.status || JSON.stringify(response.error);
            recordLiveEvent('erro retornado pelo Gemini', serverError, 'error', 'websocket');
            handleLiveFailure(new Error(`Gemini Live: ${serverError}`));
            return;
        }
        if (response.sessionResumptionUpdate?.newHandle) liveResumptionHandle = response.sessionResumptionUpdate.newHandle;
        if (response.setupComplete) {
            window.clearTimeout(liveHandshakeTimer);
            liveHandshakeTimer = null;
            liveSetupConfirmed = true;
            markLiveMetric('setupComplete');
            recordLiveEvent('setup_complete_received', 'Confirmação de setup recebida.', 'info', 'websocket');
            recordLiveEvent('setupComplete recebido', 'Gemini Live confirmou a configuração da sessão.', 'info', 'websocket');
            const historyElement = document.getElementById('live-history-data');
            const history = historyElement ? JSON.parse(historyElement.textContent || '[]') : [];
            if (history.length && liveSocket?.readyState === WebSocket.OPEN) {
                liveSocket.send(JSON.stringify({ clientContent: {
                    turns: history.map(item => ({ role: item.role, parts: [{ text: item.text }] })),
                    turnComplete: false,
                }}));
            }
            try {
                await startLiveCapture();
                connectMouthBridge();
                recordLiveEvent('captura ativa', 'AudioContext e processamento PCM iniciados.', 'info', 'microphone');
                setLiveState('listening', 'Fale naturalmente; o Purple detecta quando você termina.');
            } catch (error) {
                recordLiveEvent('falha na captura', error.message, 'error', 'microphone');
                handleLiveFailure(error);
            }
            return;
        }
        const content = response.serverContent;
        if (!content) return;
        if (content.interrupted) {
            stopLiveAudio();
            recordLiveEvent('resposta interrompida', 'A fila de reprodução foi limpa.', 'warning', 'audio');
            if (liveActiveTurn) liveActiveTurn.interrupted = true;
            setLiveState('interrupted', 'Resposta interrompida. Pode falar novamente.');
        }
        if (content.interimInputTranscription?.text) {
            if (!liveMetrics.firstInputTranscript) {
                markLiveMetric('firstInputTranscript');
                recordLiveEvent('first_transcription', 'Primeira transcrição recebida.', 'info', 'transcription');
            }
            setLiveState('transcribing', 'Transcrevendo o que você está dizendo...');
            recordLiveEvent('transcrição parcial recebida', 'Transcrição do usuário atualizada.', 'info', 'transcription');
            updateLiveTranscript('user', content.interimInputTranscription.text, 'partial');
        }
        if (content.inputTranscription?.text) {
            if (!liveMetrics.firstInputTranscript) {
                markLiveMetric('firstInputTranscript');
                recordLiveEvent('first_transcription', 'Primeira transcrição recebida.', 'info', 'transcription');
            }
            setLiveState('processing', 'Processando sua fala...');
            recordLiveEvent('transcrição final recebida', 'Fala do usuário finalizada.', 'info', 'transcription');
            updateLiveTranscript('user', content.inputTranscription.text, 'final');
        }
        if (content.outputTranscription?.text) {
            if (!liveMetrics.firstOutputTranscript) markLiveMetric('firstOutputTranscript');
            setLiveState('responding', 'Purple está respondendo');
            recordLiveEvent('transcrição da resposta recebida', 'Resposta do assistente em streaming.', 'info', 'transcription');
            updateLiveTranscript('bot', content.outputTranscription.text, 'stream');
        }
        content.modelTurn?.parts?.forEach(part => {
            if (part.inlineData?.data) {
                if (!liveMetrics.firstAudioReceived) {
                    markLiveMetric('firstAudioReceived');
                    recordLiveEvent('first_audio_received', 'Primeiro áudio PCM recebido.', 'info', 'audio');
                }
                setLiveState('speaking', 'Reproduzindo resposta');
                if (!liveMetrics.firstAudioReceived) recordLiveEvent('primeiro áudio recebido', 'PCM de resposta recebido do Gemini Live.', 'info', 'audio');
                playLivePcm(part.inlineData.data);
            }
        });
        if (content.turnComplete) {
            markLiveMetric('turnComplete');
            recordLiveEvent('turn_complete', 'Turno concluído pelo Gemini Live.', 'info', 'websocket');
            recordLiveEvent('turnComplete recebido', 'Turno encerrado pelo Gemini Live.', 'info', 'websocket');
            completeLiveTurn();
            logLiveMetrics();
            setLiveState('listening', 'Fale naturalmente; o Purple detecta quando você termina.');
        }
    }

    function handleLiveFailure(error) {
        window.clearTimeout(liveHandshakeTimer);
        liveHandshakeTimer = null;
        liveIntentionalClose = true;
        closeMouthBridge();
        stopLiveCapture();
        stopLiveAudio();
        liveOutputContext?.close().catch(() => {});
        liveOutputAnalyser?.disconnect();
        liveOutputAnalyser = null;
        liveOutputAnalyserData = null;
        liveOutputContext = null;
        const message = error?.name === 'NotAllowedError'
            ? 'Permissão do microfone negada. Autorize o acesso e tente novamente.'
            : error?.name === 'NotFoundError'
                ? 'Nenhum microfone disponível foi encontrado.'
                : error?.message || 'Não foi possível conectar ao Gemini Live.';
        recordLiveEvent('falha na sessão', message, 'error', 'session');
        if (liveSocket) liveSocket.close(1000, 'Falha no handshake Live');
        liveSocket = null;
        setLiveState('error', message);
    }

    async function refreshLiveDevices() {
        if (!navigator.mediaDevices?.enumerateDevices || !liveInputDevice) return;
        const devices = (await navigator.mediaDevices.enumerateDevices()).filter(device => device.kind === 'audioinput');
        liveInputDevice.replaceChildren(new Option('Padrão do sistema', ''));
        devices.forEach(device => liveInputDevice.appendChild(new Option(device.label || `Microfone ${liveInputDevice.length}`, device.deviceId)));
        liveInputDevice.disabled = devices.length === 0;
        liveInputDevice.value = liveDeviceId;
    }

    async function openLiveSocket(token) {
        return new Promise((resolve, reject) => {
            const socket = new WebSocket(`wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContentConstrained?access_token=${encodeURIComponent(token)}`);
            liveSocket = socket;
            recordLiveEvent('websocket_connecting', 'Iniciando conexão WebSocket com Gemini Live.', 'info', 'websocket');
            recordLiveEvent('WebSocket conectando', 'Conexão segura com o endpoint Gemini Live iniciada.', 'info', 'websocket');
            socket.onopen = () => {
                liveSetupConfirmed = false;
                liveFirstServerMessage = false;
                markLiveMetric('websocketOpen');
                recordLiveEvent('websocket_open', 'WebSocket aberto.', 'info', 'websocket');
                recordLiveEvent('setup_sent', 'Setup enviado ao Gemini Live.', 'info', 'websocket');
                recordLiveEvent('WebSocket aberto', 'Enviando setup da sessão.', 'info', 'websocket');
                recordLiveEvent('setup enviado', 'Modelo e transcrições Live configurados.', 'info', 'websocket');
                socket.send(JSON.stringify({ setup: {
                    model: 'models/gemini-3.8-live',
                    generationConfig: { responseModalities: ['AUDIO'] },
                    inputAudioTranscription: {}, outputAudioTranscription: {},
                    sessionResumption: liveResumptionHandle ? { handle: liveResumptionHandle } : {},
                    contextWindowCompression: { slidingWindow: {} },
                    systemInstruction: { parts: [{ text: 'Você é Purple, um assistente pessoal. Responda em português do Brasil, de forma natural, acolhedora e concisa, pois sua resposta será falada.' }] },
                }}));
                window.clearTimeout(liveHandshakeTimer);
                liveHandshakeTimer = window.setTimeout(() => {
                    if (!liveSetupConfirmed && liveSocket === socket) {
                        recordLiveEvent('timeout do setup', 'setupComplete não foi recebido em 10 segundos.', 'error', 'websocket');
                        handleLiveFailure(new Error('O Gemini Live não confirmou o setup em 10 segundos.'));
                    }
                }, LIVE_HANDSHAKE_TIMEOUT_MS);
                resolve();
            };
            socket.onmessage = handleLiveMessage;
            socket.onerror = () => {
                recordLiveEvent('erro no WebSocket', 'O navegador reportou erro na conexão Gemini Live.', 'error', 'websocket');
                reject(new Error('Não foi possível conectar ao Gemini Live.'));
            };
            socket.onclose = event => {
                recordLiveEvent('websocket_closed', `Código ${event.code}. Motivo: ${event.reason || 'não informado'}.`, event.code === 1000 ? 'info' : 'warning', 'websocket');
                recordLiveEvent('WebSocket fechado', `Código ${event.code}. Motivo: ${event.reason || 'não informado'}.`, event.code === 1000 ? 'info' : 'warning', 'websocket');
                if (liveSocket === socket) liveSocket = null;
                if (!liveIntentionalClose && liveReconnectAttempts < 1 && liveResumptionHandle) {
                    liveReconnectAttempts += 1;
                    recordLiveEvent('reconexão iniciada', 'Solicitando novo token efêmero.', 'warning', 'websocket');
                    setLiveState('reconnecting', 'Reconectando a conversa em tempo real...');
                    window.setTimeout(async () => {
                        try {
                            const response = await fetch(liveButton.dataset.tokenUrl, {
                                method: 'POST', credentials: 'same-origin',
                                headers: { 'X-CSRFToken': chatForm.querySelector('[name="csrfmiddlewaretoken"]')?.value || '' },
                            });
                            const data = await response.json();
                            if (!response.ok || !data.token) throw new Error('Não foi possível renovar a sessão de voz.');
                            recordLiveEvent('token de reconexão recebido', 'Token efêmero renovado sem registrar o valor.', 'info', 'token');
                            await openLiveSocket(data.token);
                        } catch (error) { handleLiveFailure(error); }
                    }, 300);
                } else if (!liveIntentionalClose && event.code !== 1000) {
                    handleLiveFailure(new Error('A conexão de voz foi encerrada.'));
                }
            };
        });
    }

    async function startLiveConversation() {
        if (liveStarting || liveSocket) return;
        liveStarting = true;
        liveCancelled = false;
        liveIntentionalClose = false;
        liveReconnectAttempts = 0;
        Object.keys(liveMetrics).forEach(key => delete liveMetrics[key]);
        markLiveMetric('sessionStart');
        liveEventLogList?.replaceChildren();
        recordLiveEvent('sessão iniciada', 'Nova sessão de conversação Live solicitada.', 'info', 'session');
        livePanel.hidden = false;
        setLiveState('connecting', 'Solicitando acesso ao microfone e conectando ao Gemini Live...');
        try {
            if (!navigator.mediaDevices?.getUserMedia) throw new Error('Seu navegador não oferece suporte ao microfone.');
            markLiveMetric('microphoneRequest');
            recordLiveEvent('microphone_requested', 'Solicitação de acesso ao microfone.', 'info', 'microphone');
            recordLiveEvent('solicitação de microfone', 'Solicitando permissão e dispositivo de entrada.', 'info', 'microphone');
            liveStream = await navigator.mediaDevices.getUserMedia({ audio: {
                deviceId: liveDeviceId ? { exact: liveDeviceId } : undefined,
                channelCount: { ideal: 1 }, echoCancellation: true, noiseSuppression: true, autoGainControl: true,
            }});
            await refreshLiveDevices();
            if (liveCancelled) {
                stopLiveCapture();
                return;
            }
            liveOutputContext = new AudioContext();
            await liveOutputContext.resume();
            recordLiveEvent('audio_context_resumed', 'AudioContext de saída em estado running.', 'info', 'audio');
            markLiveMetric('microphoneGranted');
            recordLiveEvent('microphone_granted', 'Microfone autorizado.', 'info', 'microphone');
            recordLiveEvent('microfone autorizado', 'Dispositivo de entrada disponível.', 'info', 'microphone');
            markLiveMetric('tokenRequest');
            recordLiveEvent('token_requested', 'Solicitação de token efêmero.', 'info', 'token');
            recordLiveEvent('solicitação de token', 'Chamando o endpoint autenticado de token efêmero.', 'info', 'token');
            const response = await fetch(liveButton.dataset.tokenUrl, {
                method: 'POST', credentials: 'same-origin',
                headers: { 'X-CSRFToken': chatForm.querySelector('[name="csrfmiddlewaretoken"]')?.value || '' },
            });
            const data = await response.json();
            if (!response.ok || !data.token) throw new Error(data.error || 'Token Live indisponível.');
            markLiveMetric('tokenReceived');
            recordLiveEvent('token_received', 'Token efêmero recebido; valor omitido.', 'info', 'token');
            recordLiveEvent('token recebido', 'Token efêmero recebido; valor omitido do log.', 'info', 'token');
            if (liveCancelled) {
                stopLiveCapture();
                liveOutputContext?.close().catch(() => {});
                liveOutputContext = null;
                return;
            }
            liveSessionStartedAt = performance.now();
            await openLiveSocket(data.token);
        } catch (error) {
            recordLiveEvent('falha ao iniciar', error.message, 'error', 'session');
            handleLiveFailure(error);
            liveSocket?.close();
            liveSocket = null;
        } finally { liveStarting = false; }
    }

    function interruptLiveResponse() {
        stopLiveAudio();
        if (liveActiveTurn) liveActiveTurn.interrupted = true;
        if (liveSocket?.readyState === WebSocket.OPEN) liveSocket.send(JSON.stringify({ clientContent: { turnComplete: true } }));
        recordLiveEvent('interrupção solicitada', 'Reprodução interrompida pelo usuário.', 'warning', 'audio');
        setLiveState('interrupted', 'Resposta interrompida. Pode falar novamente.');
    }

    function endLiveConversation() {
        liveCancelled = true;
        liveIntentionalClose = true;
        closeMouthBridge();
        recordLiveEvent('sessão encerrada', 'Sessão finalizada pelo usuário.', 'info', 'session');
        stopLiveCapture();
        stopLiveAudio();
        window.clearTimeout(liveHandshakeTimer);
        liveHandshakeTimer = null;
        liveSetupConfirmed = false;
        liveOutputContext?.close().catch(() => {});
        liveOutputAnalyser?.disconnect();
        liveOutputAnalyser = null;
        liveOutputAnalyserData = null;
        liveOutputContext = null;
        if (liveSocket) liveSocket.close(1000, 'Sessão encerrada pelo usuário');
        liveSocket = null;
        setLiveState('ended', 'Sessão encerrada. Você pode iniciar outra conversa quando quiser.');
        selectConversationMode('text');
    }

    liveButton?.addEventListener('click', () => {
        if (liveSocket || liveStarting) endLiveConversation();
        else startLiveConversation();
    });
    liveStopButton?.addEventListener('click', endLiveConversation);
    liveInterruptButton?.addEventListener('click', interruptLiveResponse);
    liveInputDevice?.addEventListener('change', event => {
        liveDeviceId = event.target.value;
        if (liveSocket || liveStarting) endLiveConversation();
    });
    [textModeTab, liveModeTab].forEach(tab => tab?.addEventListener('click', () => selectConversationMode(tab.dataset.mode)));
    selectConversationMode('text');
    window.addEventListener('beforeunload', endLiveConversation);

    scrollToBottom();
    messageInput.focus();
});
