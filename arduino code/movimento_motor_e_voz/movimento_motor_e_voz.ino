#include <Arduino.h>
#include <WiFi.h>
#include <WiFiManager.h>
#include <HTTPClient.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include <esp_arduino_version.h>

// O ESP32 recebe somente controle de boca. O áudio permanece no computador.
const char* DJANGO_HOST = "192.168.137.1";
const uint16_t DJANGO_PORT = 8000;
const char* DEVICE_ID = "purple-esp32";
const char* ESP32_WS_TOKEN = "0NvZd60zE29lPjd58yvJ-dKNfFJa4fWE0PmptSTHQhBtiOJ_Lp6U5W0NSX14kvmz";
const char* DJANGO_STATUS_URL = "http://192.168.137.1:8000/networkconfig/status/update/";

#define PINO_BOCA 33
#define FREQUENCIA_PWM 50
#define RESOLUCAO_PWM 14
#define CANAL_PWM 0

const int BOCA_FECHADA = 40;
const int BOCA_ABERTA = 160;
const float SUAVIZACAO = 0.28f;
const unsigned long INTERVALO_SERVO_MS = 20;
const unsigned long TIMEOUT_FALA_MS = 180;
const unsigned long INTERVALO_STATUS_MS = 30000;

WebSocketsClient webSocket;
float intensidadeRecebida = 0.0f;
float intensidadeSuavizada = 0.0f;
unsigned long ultimaIntensidade = 0;
unsigned long ultimoMovimento = 0;
unsigned long ultimoStatus = 0;
bool websocketConectado = false;

void moverBoca(int angulo) {
  angulo = constrain(angulo, 0, 180);
  const int pulsoMicros = map(angulo, 0, 180, 1000, 2000);
  const uint32_t duty = (static_cast<uint32_t>(pulsoMicros) * 16384UL) / 20000UL;

#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PINO_BOCA, duty);
#else
  ledcWrite(CANAL_PWM, duty);
#endif
}

int intensidadeParaAngulo(float intensidade) {
  intensidade = constrain(intensidade, 0.0f, 1.0f);
  return static_cast<int>(BOCA_FECHADA + (BOCA_ABERTA - BOCA_FECHADA) * intensidade);
}

void fecharBoca() {
  intensidadeRecebida = 0.0f;
  intensidadeSuavizada = 0.0f;
  moverBoca(BOCA_FECHADA);
}

void atualizarBoca() {
  const unsigned long agora = millis();
  if (agora - ultimaIntensidade > TIMEOUT_FALA_MS) {
    intensidadeRecebida = 0.0f;
  }
  if (agora - ultimoMovimento < INTERVALO_SERVO_MS) return;
  ultimoMovimento = agora;

  intensidadeSuavizada += (intensidadeRecebida - intensidadeSuavizada) * SUAVIZACAO;
  if (intensidadeSuavizada < 0.01f) intensidadeSuavizada = 0.0f;
  moverBoca(intensidadeParaAngulo(intensidadeSuavizada));
}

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

void tratarMensagemWebSocket(uint8_t* payload, size_t length) {
  DynamicJsonDocument doc(512);
  DeserializationError error = deserializeJson(doc, payload, length);
  if (error) {
    Serial.printf("JSON WebSocket invalido: %s\n", error.c_str());
    return;
  }
  const char* type = doc["type"] | "";
  if (strcmp(type, "mouth") != 0) return;
  if (!doc["value"].is<float>() && !doc["value"].is<int>() && !doc["value"].is<double>()) return;
  intensidadeRecebida = constrain(doc["value"].as<float>(), 0.0f, 1.0f);
  ultimaIntensidade = millis();
}

void eventoWebSocket(WStype_t type, uint8_t* payload, size_t length) {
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
  return String("/ws/esp32/?device=") + DEVICE_ID + "&token=" + ESP32_WS_TOKEN;
}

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

void loop() {
  webSocket.loop();
  atualizarBoca();

  if (WiFi.status() != WL_CONNECTED) {
    websocketConectado = false;
    fecharBoca();
  }

  const unsigned long agora = millis();
  if (agora - ultimoStatus >= INTERVALO_STATUS_MS) {
    ultimoStatus = agora;
    enviarStatus(websocketConectado ? "online" : "offline");
  }
  delay(1);
}
