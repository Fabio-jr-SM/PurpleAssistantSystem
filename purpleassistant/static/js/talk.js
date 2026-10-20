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

    scrollToBottom();
    messageInput.focus();
});
