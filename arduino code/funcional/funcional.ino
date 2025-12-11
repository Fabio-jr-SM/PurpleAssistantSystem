#include <Arduino.h>
#include <WiFi.h>
#include <WiFiManager.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

#include <AudioFileSourceHTTPStream.h>
#include <AudioOutputI2S.h>
#include <AudioGeneratorMP3.h>

// ===============================
// CONFIG DJANGO
// ===============================
const char* DJANGO_STATUS_URL = "http://192.168.137.1:8000/networkconfig/status/update/";
const char* DJANGO_LATEST_AUDIO = "http://192.168.137.1:8000/assistantapi/esp32/latest-audio/";

// ===============================
// I2S PINOUT
// ===============================
#define I2S_DOUT 25
#define I2S_BCLK 27
#define I2S_LRC  26

AudioGeneratorMP3 *mp3 = nullptr;
AudioFileSourceHTTPStream *file = nullptr;
AudioOutputI2S *out = nullptr;

String ultimo_audio_url = "";

unsigned long lastStatusSend = 0;
const int statusInterval = 5000;


// =======================================================
// ENVIA STATUS DO ESP32 AO DJANGO
// =======================================================
void sendStatus(String status) {

    if (WiFi.status() != WL_CONNECTED) return;

    HTTPClient http;
    http.begin(DJANGO_STATUS_URL);
    http.addHeader("Content-Type", "application/json");

    String payload = "{";
    payload += "\"status\":\"" + status + "\",";
    payload += "\"ip\":\"" + WiFi.localIP().toString() + "\",";
    payload += "\"signal\":\"" + String(WiFi.RSSI()) + "\"";
    payload += "}";

    Serial.println("📡 Enviando status ao Django:");
    Serial.println(payload);

    int code = http.POST(payload);

    Serial.println("Código: " + String(code));
    Serial.println(http.getString());

    http.end();
}


// =======================================================
// REPRODUZ ÁUDIO DO DJANGO
// =======================================================
void tocarAudio(String url) {
    Serial.println("🎵 Tocando áudio: " + url);

    if (mp3) delete mp3;
    if (file) delete file;
    if (out) delete out;

    file = new AudioFileSourceHTTPStream(url.c_str());
    out = new AudioOutputI2S();
    out->SetPinout(I2S_BCLK, I2S_LRC, I2S_DOUT);
    out->SetGain(0.8);

    mp3 = new AudioGeneratorMP3();
    mp3->begin(file, out);

    while (mp3->isRunning()) {
        if (!mp3->loop()) break;
    }

    Serial.println("🎵 Áudio finalizado!");
}


// =======================================================
// SETUP
// =======================================================
void setup() {
    Serial.begin(115200);
    delay(500);

    Serial.println("===== WiFiManager Iniciando =====");

    WiFi.mode(WIFI_STA);
    WiFiManager wm;

    // ⛔ NÃO use resetSettings aqui!
    // wm.resetSettings();

    if (!wm.autoConnect("ESP32_Config", "12345678")) {
        Serial.println("❌ Falha ao conectar!");
        ESP.restart();
    }

    Serial.println("✔ Conectado ao WiFi!");
    Serial.println(WiFi.localIP());

    sendStatus("online");
}


// =======================================================
// LOOP
// =======================================================
void loop() {

    // envia status a cada 5s
    if (millis() - lastStatusSend > statusInterval) {
        lastStatusSend = millis();

        if (WiFi.status() == WL_CONNECTED)
            sendStatus("online");
        else
            sendStatus("offline");
    }

    // busca áudio no Django
    if (WiFi.status() == WL_CONNECTED) {

        HTTPClient http;
        http.begin(DJANGO_LATEST_AUDIO);

        int code = http.GET();

        if (code == 200) {
            String body = http.getString();
            Serial.println("📥 Resposta Django: " + body);

            DynamicJsonDocument doc(1024);
            if (!deserializeJson(doc, body)) {
                
                if (doc["status"] == "ok") {
                    String audio_url = doc["audio_url"];

                    if (audio_url != ultimo_audio_url) {
                        ultimo_audio_url = audio_url;
                        tocarAudio(audio_url);
                    }
                }
            }
        }

        http.end();
    }

    delay(500);
}
