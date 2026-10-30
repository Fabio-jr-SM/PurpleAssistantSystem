document.addEventListener('DOMContentLoaded', () => {
    const chatMessages = document.getElementById('chat-messages');
    const chatForm = document.getElementById('chat-form');
    const messageInput = document.getElementById('message-input');
    const inputType = document.getElementById('input-type');
    const sendButton = document.getElementById('send-btn');
    const micButton = document.getElementById('mic-btn');
    const recordingPanel = document.getElementById('recording-panel');
    const recordingStatusText = document.getElementById('recording-status-text');
    const cancelRecordingButton = document.getElementById('cancel-recording-btn');
    const sendRecordingButton = document.getElementById('send-recording-btn');
    const conversationList = document.getElementById('conversation-list');
    const newConversationButton = document.getElementById('new-conversation-btn');
    let mediaRecorder = null;
    let mediaStream = null;
    let audioChunks = [];
    let recordingAction = null;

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
    }

    if (micButton) {
        micButton.addEventListener('click', async () => {
            try {
                await startRecording();
            } catch (error) {
                mediaStream?.getTracks().forEach(track => track.stop());
                mediaStream = null;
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
    let liveSocket = null;
    let liveStream = null;
    let liveInputContext = null;
    let liveInputSource = null;
    let liveProcessor = null;
    let liveOutputContext = null;
    let livePlaybackTime = 0;
    let liveSources = [];
    let liveStarting = false;
    let liveCancelled = false;

    function setLiveState(state, hint = '') {
        const labels = {
            connecting: 'Conectando',
            listening: 'Ouvindo',
            responding: 'Purple está respondendo',
            ended: 'Iniciar conversa',
            error: 'Não foi possível iniciar',
        };
        if (liveStatus) liveStatus.textContent = labels[state] || state;
        if (liveHint) liveHint.textContent = hint;
        livePanel?.classList.toggle('is-active', ['listening', 'responding'].includes(state));
        if (liveButton) {
            liveButton.disabled = state === 'connecting';
            liveButton.setAttribute('aria-pressed', String(state !== 'ended' && state !== 'error'));
            liveButton.innerHTML = state === 'ended' || state === 'error'
                ? '<i class="bi bi-mic-fill"></i><span>🎙️ Conversar em tempo real</span>'
                : '<i class="bi bi-broadcast-pin"></i><span>Conversa em tempo real ativa</span>';
        }
        if (liveStopButton) liveStopButton.hidden = !['connecting', 'listening', 'responding'].includes(state);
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
        source.connect(liveOutputContext.destination);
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
    }

    function downsampleToPcm16(samples, inputRate) {
        const ratio = inputRate / 16000;
        const output = new ArrayBuffer(Math.round(samples.length / ratio) * 2);
        const view = new DataView(output);
        let outputIndex = 0;
        for (let inputIndex = 0; inputIndex < samples.length; inputIndex += ratio) {
            const sample = Math.max(-1, Math.min(1, samples[Math.floor(inputIndex)]));
            view.setInt16(outputIndex * 2, sample < 0 ? sample * 32768 : sample * 32767, true);
            outputIndex += 1;
        }
        return new Uint8Array(output, 0, outputIndex * 2);
    }

    function bytesToBase64(bytes) {
        let binary = '';
        const step = 0x8000;
        for (let index = 0; index < bytes.length; index += step) {
            binary += String.fromCharCode(...bytes.subarray(index, index + step));
        }
        return btoa(binary);
    }

    function startLiveCapture() {
        liveInputContext = new AudioContext();
        liveInputSource = liveInputContext.createMediaStreamSource(liveStream);
        liveProcessor = liveInputContext.createScriptProcessor(4096, 1, 1);
        liveProcessor.onaudioprocess = event => {
            if (liveSocket?.readyState !== WebSocket.OPEN) return;
            const pcm = downsampleToPcm16(event.inputBuffer.getChannelData(0), liveInputContext.sampleRate);
            if (pcm.length) {
                liveSocket.send(JSON.stringify({ realtimeInput: {
                    audio: { data: bytesToBase64(pcm), mimeType: 'audio/pcm;rate=16000' }
                }}));
            }
        };
        liveInputSource.connect(liveProcessor);
        const silentGain = liveInputContext.createGain();
        silentGain.gain.value = 0;
        liveProcessor.connect(silentGain);
        silentGain.connect(liveInputContext.destination);
    }

    function stopLiveCapture() {
        liveProcessor?.disconnect();
        liveInputSource?.disconnect();
        liveInputContext?.close();
        liveProcessor = null;
        liveInputSource = null;
        liveInputContext = null;
        liveStream?.getTracks().forEach(track => track.stop());
        liveStream = null;
    }

    function appendLiveTranscript(type, text) {
        if (!text) return;
        const message = addMessage(type === 'user' ? 'user' : 'bot', text);
        message.classList.add('live-transcript-message');
    }

    function handleLiveMessage(event) {
        const response = JSON.parse(event.data);
        const content = response.serverContent;
        if (!content) return;
        if (content.interrupted) stopLiveAudio();
        if (content.inputTranscription?.text) appendLiveTranscript('user', content.inputTranscription.text);
        if (content.outputTranscription?.text) appendLiveTranscript('bot', content.outputTranscription.text);
        content.modelTurn?.parts?.forEach(part => {
            if (part.inlineData?.data) {
                setLiveState('responding', 'Reproduzindo a resposta em áudio.');
                playLivePcm(part.inlineData.data);
            }
        });
        if (content.turnComplete) setLiveState('listening', 'Fale naturalmente; o Purple detecta quando você termina.');
    }

    async function startLiveConversation() {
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
            if (liveCancelled) return;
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
            liveSocket.onmessage = handleLiveMessage;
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
            startLiveCapture();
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

    function endLiveConversation() {
        liveCancelled = true;
        stopLiveCapture();
        stopLiveAudio();
        if (liveSocket) liveSocket.close(1000, 'Sessão encerrada pelo usuário');
        liveSocket = null;
        setLiveState('ended', 'Sessão encerrada. Você pode iniciar outra conversa quando quiser.');
    }

    liveButton?.addEventListener('click', () => {
        if (liveSocket || liveStarting) endLiveConversation();
        else startLiveConversation();
    });
    liveStopButton?.addEventListener('click', endLiveConversation);
    window.addEventListener('beforeunload', endLiveConversation);

    scrollToBottom();
    messageInput.focus();
});
