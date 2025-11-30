#include <WiFi.h>
#include <WiFiManager.h>
#include <HTTPClient.h>

// ========================
//// CONFIGURAÇÕES DO DJANGO
// ========================
const char* django_status_url = "http://192.168.1.4:8000/networkconfig/status/update/";

// ========================
// VARIÁVEIS GLOBAIS
// ========================
unsigned long lastStatusSend = 0;
const unsigned long statusInterval = 5000; // 5 segundos

// ========================
// FUNÇÃO PARA ENVIAR STATUS AO DJANGO
// ========================
void sendStatusToDjango(const char* status) {
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("❌ Sem WiFi — não é possível enviar status.");
        return;
    }

    HTTPClient http;
    http.begin(django_status_url);
    http.addHeader("Content-Type", "application/json");

    String payload = "{";
    payload += "\"status\":\"" + String(status) + "\",";
    payload += "\"ip\":\"" + WiFi.localIP().toString() + "\",";
    payload += "\"signal\":\"" + String(WiFi.RSSI()) + "\"";
    payload += "}";

    Serial.println("📡 Enviando status ao Django:");
    Serial.println(payload);

    int code = http.POST(payload);

    if (code > 0) {
        Serial.printf("✔ Django respondeu: %d\n", code);
        Serial.println(http.getString());
    } else {
        Serial.printf("❌ Erro ao enviar status: %s\n", http.errorToString(code).c_str());
    }

    http.end();
}

// ========================
// SETUP
// ========================
void setup() {
    Serial.begin(115200);
    delay(500);
    Serial.println("\n===========================================");
    Serial.println("🚀 INICIANDO ESP32 COM WIFIMANAGER");
    Serial.println("===========================================\n");

    // Modo AP+STA
    WiFi.mode(WIFI_STA);

    // Cria portal de configuração
    WiFiManager wm;

    // Optional - resetar credenciais segurando por botao
    wm.resetSettings();

    Serial.println("📡 Tentando conectar com credenciais salvas...");

    if (!wm.autoConnect("ESP32_Config", "12345678")) {
        Serial.println("❌ Falha ao conectar. Reiniciando...");
        delay(3000);
        ESP.restart();
    }

    // CONECTADO!
    Serial.println("\n===========================================");
    Serial.println("✔ CONECTADO AO Wi-Fi!");
    Serial.print("📶 IP: ");
    Serial.println(WiFi.localIP());
    Serial.print("📡 RSSI: ");
    Serial.println(WiFi.RSSI());
    Serial.println("===========================================\n");

    sendStatusToDjango("online");
}

// ========================
// LOOP
// ========================
void loop() {

    // Verificar conexão constantemente
    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("❌ ESP perdeu WiFi!");
        sendStatusToDjango("offline");
    }

    // Enviar status a cada X segundos
    if (millis() - lastStatusSend > statusInterval) {
        lastStatusSend = millis();

        if (WiFi.status() == WL_CONNECTED) {
            sendStatusToDjango("online");
        } else {
            sendStatusToDjango("offline");
        }
    }

    delay(50);
}
