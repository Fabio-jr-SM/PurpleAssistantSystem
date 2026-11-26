
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiManager.h>
#include <HTTPClient.h>
#include <WebSocketsClient.h>
#include <ArduinoJson.h>
#include <esp_arduino_version.h>

// ==========================================
// CONFIGURAÇÕES DJANGO / WEBSOCKET
// ==========================================

const char* DJANGO_HOST = "192.168.21.139";
const uint16_t DJANGO_PORT = 8000;
const char* DEVICE_ID = "purple-esp32";

const char* ESP32_WS_TOKEN =
  "0NvZd60zE29lPjd58yvJ-dKNfFJa4fWE0PmptSTHQhBtiOJ_Lp6U5W0NSX14kvmz";

const char* DJANGO_STATUS_URL =
  "http://192.168.21.139:8000/networkconfig/status/update/";

// ==========================================
// CONFIGURAÇÃO DO SERVO DA BOCA
// ==========================================

#define PINO_BOCA 33

#define FREQUENCIA_PWM 50
#define RESOLUCAO_PWM 14
#define CANAL_PWM 0

const int BOCA_FECHADA = 40;
const int BOCA_ABERTA = 160;

// Atualização rápida
const unsigned long INTERVALO_SERVO_MS = 10;

// Tempo sem receber dados antes de fechar a boca
const unsigned long TIMEOUT_FALA_MS = 500;

const unsigned long INTERVALO_STATUS_MS = 30000;

// ==========================================
// VARIÁVEIS GLOBAIS
// ==========================================

WebSocketsClient webSocket;

float intensidadeRecebida = 0.0f;

unsigned long ultimaIntensidade = 0;
unsigned long ultimoMovimento = 0;
unsigned long ultimoStatus = 0;

bool websocketConectado = false;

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

// ==========================================
// INTENSIDADE PARA ÂNGULO
// ==========================================

int intensidadeParaAngulo(float intensidade) {

  intensidade = constrain(intensidade, 0.0f, 1.0f);

  return static_cast<int>(
    BOCA_FECHADA +
    (BOCA_ABERTA - BOCA_FECHADA) * intensidade
  );
}

// ==========================================
// FECHAR BOCA
// ==========================================

void fecharBoca() {

  intensidadeRecebida = 0.0f;

  moverBoca(BOCA_FECHADA);
}

// ==========================================
// ATUALIZAÇÃO DA BOCA
// SEM SUAVIZAÇÃO
// ==========================================

void atualizarBoca() {

  const unsigned long agora = millis();

  // Verifica se parou de receber intensidade
  if (agora - ultimaIntensidade > TIMEOUT_FALA_MS) {

    intensidadeRecebida = 0.0f;
  }

  // Atualiza o servo a cada 10 ms
  if (agora - ultimoMovimento < INTERVALO_SERVO_MS) {
    return;
  }

  ultimoMovimento = agora;

  // Movimento DIRETO, sem suavização
  int angulo = intensidadeParaAngulo(intensidadeRecebida);

  moverBoca(angulo);
}

// ==========================================
// ENVIO DE STATUS PARA DJANGO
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
// RECEBER MENSAGENS WEBSOCKET
// ==========================================

void tratarMensagemWebSocket(uint8_t* payload, size_t length) {

  DynamicJsonDocument doc(512);

  DeserializationError error =
    deserializeJson(doc, payload, length);

  if (error) {

    Serial.printf(
      "JSON WebSocket invalido: %s\n",
      error.c_str()
    );

    return;
  }

  const char* type = doc["type"] | "";

  if (strcmp(type, "mouth") != 0) return;

  if (
    !doc["value"].is<float>() &&
    !doc["value"].is<int>() &&
    !doc["value"].is<double>()
  ) {
    return;
  }

  // Recebe diretamente a intensidade
  intensidadeRecebida =
    constrain(doc["value"].as<float>(), 0.0f, 1.0f);

  ultimaIntensidade = millis();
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

      Serial.println(
        "WebSocket Django desconectado; boca fechada."
      );

      break;

    case WStype_ERROR:

      websocketConectado = false;

      fecharBoca();

      Serial.println(
        "Erro no WebSocket Django; boca fechada."
      );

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

  ledcAttach(
    PINO_BOCA,
    FREQUENCIA_PWM,
    RESOLUCAO_PWM
  );

#else

  ledcSetup(
    CANAL_PWM,
    FREQUENCIA_PWM,
    RESOLUCAO_PWM
  );

  ledcAttachPin(
    PINO_BOCA,
    CANAL_PWM
  );

#endif

  fecharBoca();
}

// ==========================================
// ENDEREÇO WEBSOCKET
// ==========================================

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

  webSocket.begin(
    DJANGO_HOST,
    DJANGO_PORT,
    path.c_str()
  );

  webSocket.onEvent(eventoWebSocket);

  webSocket.setReconnectInterval(5000);

  webSocket.enableHeartbeat(15000, 3000, 2);

  enviarStatus("online");
}

// ==========================================
// LOOP PRINCIPAL
// ==========================================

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

    enviarStatus(
      websocketConectado ? "online" : "offline"
    );
  }

  delay(1);
}
