#include <Arduino.h>
#include <WiFi.h>
#include <WiFiManager.h>
#include <HTTPClient.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include <esp_arduino_version.h>

#include <AudioFileSourceHTTPStream.h>
#include <AudioOutputI2S.h>
#include <AudioGenerator.h>
#include <AudioGeneratorMP3.h>
#include <AudioGeneratorWAV.h>

// ==========================================
// CONFIGURAÇÕES DJANGO / WEBSOCKET
// ==========================================

const char* DJANGO_HOST = "192.168.137.1";
const uint16_t DJANGO_PORT = 8000;
const char* DEVICE_ID = "purple-esp32";

const char* ESP32_WS_TOKEN =
  "0NvZd60zE29lPjd58yvJ-dKNfFJa4fWE0PmptSTHQhBtiOJ_Lp6U5W0NSX14kvmz";

const char* DJANGO_STATUS_URL =
  "http://192.168.137.1:8000/networkconfig/status/update/";

// ==========================================
// SERVO DA BOCA
// ==========================================

#define PINO_BOCA 33

#define FREQUENCIA_PWM 50
#define RESOLUCAO_PWM 14
#define CANAL_PWM 0

const int BOCA_FECHADA = 40;
const int BOCA_ABERTA = 160;

const unsigned long INTERVALO_SERVO_MS = 10;
const unsigned long TIMEOUT_FALA_MS = 500;
const unsigned long INTERVALO_STATUS_MS = 30000;

// ==========================================
// PINOS I2S (MAX98357A)
// ==========================================

#define I2S_DOUT 25
#define I2S_BCLK 27
#define I2S_LRC  26

float volumeAudio = 0.8f;

// ==========================================
// VARIÁVEIS GLOBAIS
// ==========================================

WebSocketsClient webSocket;

float intensidadeRecebida = 0.0f;

unsigned long ultimaIntensidade = 0;
unsigned long ultimoMovimento = 0;
unsigned long ultimoStatus = 0;

bool websocketConectado = false;

// Áudio
AudioGenerator* decoder = nullptr;
AudioFileSourceHTTPStream* arquivoAudio = nullptr;
AudioOutputI2S* saidaAudio = nullptr;

// Pedido de reprodução recebido pelo WebSocket.
// O áudio NÃO é iniciado dentro do callback do WebSocket
// (para não bloquear a conexão); é iniciado no loop().
bool audioPendente = false;
bool pararPendente = false;
String urlPendente = "";
String formatoPendente = "";
String idPendente = "";

String idAudioAtual = "";

// ==========================================
// CONTROLE DO SERVO
// ==========================================

void moverBoca(int angulo) {

  angulo = constrain(angulo, 0, 180);

  const int pulsoMicros = map(angulo, 0, 180, 1000, 2000);

  const uint32_t duty =
    (static_cast<uint32_t>(pulsoMicros) * 16384UL) / 20000UL;

#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PINO_BOCA, duty);
#else
  ledcWrite(CANAL_PWM, duty);
#endif
}

int intensidadeParaAngulo(float intensidade) {

  intensidade = constrain(intensidade, 0.0f, 1.0f);

  return static_cast<int>(
    BOCA_FECHADA +
    (BOCA_ABERTA - BOCA_FECHADA) * intensidade
  );
}

void fecharBoca() {

  intensidadeRecebida = 0.0f;

  moverBoca(BOCA_FECHADA);
}

void atualizarBoca() {

  const unsigned long agora = millis();

  if (agora - ultimaIntensidade > TIMEOUT_FALA_MS) {
    intensidadeRecebida = 0.0f;
  }

  if (agora - ultimoMovimento < INTERVALO_SERVO_MS) {
    return;
  }

  ultimoMovimento = agora;

  moverBoca(intensidadeParaAngulo(intensidadeRecebida));
}

// ==========================================
// STATUS HTTP PARA O DJANGO
// ==========================================

void enviarStatus(const char* status) {

  if (WiFi.status() != WL_CONNECTED) return;

  HTTPClient http;

  if (!http.begin(DJANGO_STATUS_URL)) return;

  http.addHeader("Content-Type", "application/json");

  DynamicJsonDocument doc(384);

  doc["status"] = status;
  doc["ip"] = WiFi.localIP().toString();
  doc["signal"] = WiFi.RSSI();
  doc["device_id"] = DEVICE_ID;

  String body;

  serializeJson(doc, body);

  http.POST(body);

  http.end();
}

// ==========================================
// ENVIO DE EVENTOS DE ÁUDIO PELO WEBSOCKET
// ==========================================

void enviarStatusAudio(const char* status, const String& id) {

  if (!websocketConectado) return;

  DynamicJsonDocument doc(256);

  doc["type"] = "audio_status";
  doc["device_id"] = DEVICE_ID;
  doc["status"] = status;   // playing | finished | error | stopped
  doc["id"] = id;

  String body;

  serializeJson(doc, body);

  webSocket.sendTXT(body);
}

// ==========================================
// ÁUDIO
// ==========================================

void limparAudio() {

  if (decoder != nullptr) {
    if (decoder->isRunning()) decoder->stop();
    delete decoder;
    decoder = nullptr;
  }

  if (arquivoAudio != nullptr) {
    delete arquivoAudio;
    arquivoAudio = nullptr;
  }

  if (saidaAudio != nullptr) {
    delete saidaAudio;
    saidaAudio = nullptr;
  }
}

bool audioTocando() {
  return decoder != nullptr && decoder->isRunning();
}

bool urlTermina(String url, const char* ext) {

  url.toLowerCase();

  int q = url.indexOf('?');
  if (q != -1) url = url.substring(0, q);

  return url.endsWith(ext);
}

// Se o Django mandar um caminho relativo (/media/x.mp3),
// completa com host e porta.
String montarUrlAudio(const String& url) {

  if (url.startsWith("http://") || url.startsWith("https://")) {
    return url;
  }

  return String("http://") + DJANGO_HOST + ":" + DJANGO_PORT +
         (url.startsWith("/") ? "" : "/") + url;
}

void iniciarAudio(const String& urlOriginal,
                  const String& formato,
                  const String& id) {

  limparAudio();

  const String url = montarUrlAudio(urlOriginal);

  Serial.println("Novo audio: " + url);

  bool wav = formato.equalsIgnoreCase("wav") || urlTermina(url, ".wav");

  arquivoAudio = new AudioFileSourceHTTPStream(url.c_str());

  saidaAudio = new AudioOutputI2S();
  saidaAudio->SetPinout(I2S_BCLK, I2S_LRC, I2S_DOUT);
  saidaAudio->SetGain(volumeAudio);

  if (wav) {
    decoder = new AudioGeneratorWAV();
  } else {
    // MP3 é o padrão (inclusive como fallback)
    decoder = new AudioGeneratorMP3();
  }

  if (!decoder->begin(arquivoAudio, saidaAudio)) {

    Serial.println("Nao foi possivel iniciar o decoder.");

    limparAudio();

    enviarStatusAudio("error", id);

    return;
  }

  idAudioAtual = id;

  enviarStatusAudio("playing", id);
}

// Chamada a cada volta do loop(): NÃO bloqueia.
void atualizarAudio() {

  if (decoder == nullptr) return;

  if (decoder->isRunning()) {

    if (!decoder->loop()) {
      decoder->stop();
    }

    return;
  }

  // Terminou
  Serial.println("Audio finalizado.");

  const String id = idAudioAtual;

  limparAudio();

  idAudioAtual = "";

  enviarStatusAudio("finished", id);
}

// ==========================================
// RECEBER MENSAGENS WEBSOCKET
// ==========================================

void tratarMensagemWebSocket(uint8_t* payload, size_t length) {

  DynamicJsonDocument doc(1024);

  DeserializationError error =
    deserializeJson(doc, payload, length);

  if (error) {
    Serial.printf("JSON WebSocket invalido: %s\n", error.c_str());
    return;
  }

  const char* type = doc["type"] | "";

  // ----- Boca -----
  if (strcmp(type, "mouth") == 0) {

    if (
      !doc["value"].is<float>() &&
      !doc["value"].is<int>() &&
      !doc["value"].is<double>()
    ) {
      return;
    }

    intensidadeRecebida =
      constrain(doc["value"].as<float>(), 0.0f, 1.0f);

    ultimaIntensidade = millis();

    return;
  }

  // ----- Tocar áudio -----
  // {"type":"audio","id":"123","url":"http://.../a.mp3","format":"mp3"}
  if (strcmp(type, "audio") == 0) {

    const char* url = doc["url"] | "";

    if (strlen(url) == 0) {
      Serial.println("Mensagem audio sem url.");
      return;
    }

    urlPendente = String(url);
    formatoPendente = String(doc["format"] | "");
    idPendente = String(doc["id"] | "");
    audioPendente = true;

    return;
  }

  // ----- Parar áudio -----
  if (strcmp(type, "audio_stop") == 0) {
    pararPendente = true;
    return;
  }

  // ----- Volume -----
  // {"type":"volume","value":0.8}
  if (strcmp(type, "volume") == 0) {

    volumeAudio = constrain(doc["value"] | volumeAudio, 0.0f, 1.0f);

    if (saidaAudio != nullptr) saidaAudio->SetGain(volumeAudio);

    return;
  }
}

// ==========================================
// EVENTOS WEBSOCKET
// ==========================================

void eventoWebSocket(
  WStype_t type,
  uint8_t* payload,
  size_t length
) {

  switch (type) {

    case WStype_CONNECTED: {

      websocketConectado = true;

      Serial.println("WebSocket Django conectado.");

      DynamicJsonDocument registerDoc(256);

      registerDoc["type"] = "register";
      registerDoc["device_id"] = DEVICE_ID;
      registerDoc["token"] = ESP32_WS_TOKEN;

      String body;

      serializeJson(registerDoc, body);

      webSocket.sendTXT(body);

      enviarStatus("online");

      break;
    }

    case WStype_TEXT:

      tratarMensagemWebSocket(payload, length);

      break;

    case WStype_DISCONNECTED:

      websocketConectado = false;

      fecharBoca();

      Serial.println("WebSocket Django desconectado; boca fechada.");

      break;

    case WStype_ERROR:

      websocketConectado = false;

      fecharBoca();

      Serial.println("Erro no WebSocket Django; boca fechada.");

      break;

    default:

      break;
  }
}

// ==========================================
// CONFIGURAR SERVO
// ==========================================

void configurarServo() {

#if ESP_ARDUINO_VERSION_MAJOR >= 3

  ledcAttach(PINO_BOCA, FREQUENCIA_PWM, RESOLUCAO_PWM);

#else

  ledcSetup(CANAL_PWM, FREQUENCIA_PWM, RESOLUCAO_PWM);

  ledcAttachPin(PINO_BOCA, CANAL_PWM);

#endif

  fecharBoca();
}

String websocketPath() {

  return String("/ws/esp32/?device=") +
    DEVICE_ID +
    "&token=" +
    ESP32_WS_TOKEN;
}

// ==========================================
// SETUP
// ==========================================

void setup() {

  Serial.begin(115200);

  configurarServo();

  WiFiManager wifiManager;

  wifiManager.setConnectTimeout(30);

  if (!wifiManager.autoConnect("PurpleAssistant-ESP32")) {

    Serial.println("Falha ao conectar ao Wi-Fi.");

    ESP.restart();
  }

  WiFi.setAutoReconnect(true);
  WiFi.persistent(true);

  Serial.print("Wi-Fi conectado. IP: ");
  Serial.println(WiFi.localIP());

  String path = websocketPath();

  webSocket.begin(DJANGO_HOST, DJANGO_PORT, path.c_str());

  webSocket.onEvent(eventoWebSocket);

  webSocket.setReconnectInterval(5000);

  webSocket.enableHeartbeat(15000, 3000, 2);

  enviarStatus("online");
}

// ==========================================
// LOOP PRINCIPAL (NÃO BLOQUEANTE)
// ==========================================

void loop() {

  webSocket.loop();

  // Parar áudio solicitado
  if (pararPendente) {

    pararPendente = false;

    const String id = idAudioAtual;

    limparAudio();

    idAudioAtual = "";

    enviarStatusAudio("stopped", id);
  }

  // Iniciar novo áudio solicitado
  if (audioPendente) {

    audioPendente = false;

    iniciarAudio(urlPendente, formatoPendente, idPendente);
  }

  // Alimenta o decoder/I2S o mais rápido possível
  atualizarAudio();

  atualizarBoca();

  if (WiFi.status() != WL_CONNECTED) {

    websocketConectado = false;

    fecharBoca();
  }

  const unsigned long agora = millis();

  // Evita o POST HTTP (bloqueante) no meio de uma reprodução
  if (!audioTocando() && agora - ultimoStatus >= INTERVALO_STATUS_MS) {

    ultimoStatus = agora;

    enviarStatus(websocketConectado ? "online" : "offline");
  }

  // Sem delay(): o I2S precisa ser alimentado continuamente.
  yield();
}