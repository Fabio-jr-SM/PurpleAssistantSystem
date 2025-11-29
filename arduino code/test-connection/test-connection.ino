#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

const char* server = "http://127.0.0.1:8000/networkconfig";   // ← ATENÇÃO: trocar 127.0.0.1 por IP REAL
const char* get_url = "/get/";
const char* clear_url = "/clear/";

void reportStatus(String status, String ip="", int signal=0);

void setup() {
  Serial.begin(115200);

  // Conexão temporária para buscar SSID e senha
  WiFi.begin("SSID_TEMPORARIO", "SENHA_TEMP");
  
  Serial.print("Conectando à rede temporária...");
  while (WiFi.status() != WL_CONNECTED) {
    Serial.print(".");
    delay(300);
  }
  Serial.println("\nConectado à rede temporária!");
}

void loop() {

  if (WiFi.status() == WL_CONNECTED) {
    
    HTTPClient http;
    String url = String(server) + String(get_url);

    http.begin(url);
    int httpCode = http.GET();

    if (httpCode == 200) {

        String payload = http.getString();
        http.end();

        StaticJsonDocument<256> doc;
        DeserializationError err = deserializeJson(doc, payload);

        if (err) {
          Serial.print("Erro ao ler JSON: ");
          Serial.println(err.c_str());
          return;
        }

        const char* ssid = doc["ssid"];
        const char* password = doc["password"];

        // Segurança: evitar crash se Django enviar vazio
        if (!ssid || !password || strlen(ssid) == 0) {
          Serial.println("Nenhuma configuração válida recebida.");
          return;
        }

        Serial.println(">>> CONFIG RECEBIDA:");
        Serial.println(ssid);
        Serial.println(password);

        // Tenta conectar na nova rede
        WiFi.disconnect(true);
        delay(500);

        Serial.println("Tentando conectar ao novo Wi-Fi...");
        WiFi.begin(ssid, password);

        int tentativas = 0;
        while (WiFi.status() != WL_CONNECTED && tentativas < 20) {
          Serial.print(".");
          delay(500);
          tentativas++;
        }

        if (WiFi.status() == WL_CONNECTED) {
            Serial.println("\nConectado com sucesso!");
            Serial.print("IP: ");
            Serial.println(WiFi.localIP());

            // Envia status para o Django
            reportStatus("connected", WiFi.localIP().toString(), WiFi.RSSI());

            // Limpa config no Django após conexão
            HTTPClient http2;
            http2.begin(String(server) + String(clear_url));
            http2.GET();
            http2.end();

        } else {
            Serial.println("\nFalha ao conectar no novo Wi-Fi.");
            reportStatus("failed");
        }

    } else {
      Serial.println("Nenhum Wi-Fi novo disponível.");
    }
  }

  delay(5000);
}


// -------------------------------------------
// FUNÇÃO: Enviar status para Django
// -------------------------------------------
void reportStatus(String status, String ip="", int signal=0) {
    HTTPClient http;
    // ATENÇÃO: Troque SEU_DJANGO_IP pelo IP do servidor real na sua rede
    http.begin("http://http://127.0.0.1:8000/networkconfig/status/update/");
    http.addHeader("Content-Type", "application/json");

    StaticJsonDocument<256> doc;
    doc["status"] = status;
    doc["ip"] = ip;
    doc["signal"] = signal;

    String json;
    serializeJson(doc, json);

    int code = http.POST(json);

    Serial.print("Status enviado: ");
    Serial.println(code);

    http.end();
}
