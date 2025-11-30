#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

#include <AudioFileSourceHTTPStream.h>
#include <AudioOutputI2S.h>
#include <AudioGeneratorMP3.h>

// =======================================
// CONFIGURAÇÕES
// =======================================
const char* WIFI_SSID = "GABRIEL_2G";
const char* WIFI_PASS = "Gabriip2@";

// IP do Django (MUDE AQUI)
const char* DJANGO_LATEST_AUDIO = "http://192.168.1.4:8000/assistantapi/esp32/latest-audio/";

// I2S PINOUT (MAX98357)
#define I2S_DOUT 25
#define I2S_BCLK 27
#define I2S_LRC  26

AudioGeneratorMP3 *mp3 = nullptr;
AudioFileSourceHTTPStream *file = nullptr;
AudioOutputI2S *out = nullptr;

// Guarda o último áudio executado
String ultimo_audio_url = "";


// =======================================
// Conectar WiFi
// =======================================
void conectarWifi() {
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Conectando ao WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi conectado!");
  Serial.print("IP: ");
  Serial.println(WiFi.localIP());
}


// =======================================
// Tocar Áudio via Streaming
// =======================================
void tocarAudio(String url) {
  Serial.println("🎵 Reproduzindo áudio: " + url);

  if (mp3) { delete mp3; mp3 = nullptr; }
  if (file) { delete file; file = nullptr; }
  if (out) { delete out; out = nullptr; }

  file = new AudioFileSourceHTTPStream(url.c_str());
  out = new AudioOutputI2S();
  out->SetPinout(I2S_BCLK, I2S_LRC, I2S_DOUT);
  out->SetGain(0.8);

  mp3 = new AudioGeneratorMP3();
  mp3->begin(file, out);

  while (mp3->isRunning()) {
    if (!mp3->loop()) break;
  }

  Serial.println("🎵 Áudio finalizado.");
}


// =======================================
// SETUP
// =======================================
void setup() {
  Serial.begin(115200);
  conectarWifi();
}


// =======================================
// LOOP
// =======================================
void loop() {

  if (WiFi.status() == WL_CONNECTED) {
    
    HTTPClient http;
    http.begin(DJANGO_LATEST_AUDIO);

    int code = http.GET();
    if (code == 200) {

      String body = http.getString();
      Serial.println("📥 Resposta Django: " + body);

      DynamicJsonDocument doc(1024);
      auto err = deserializeJson(doc, body);

      if (!err) {

        String status = doc["status"].as<String>();

        if (status == "ok") {
          String audio_url = doc["audio_url"].as<String>();

          if (audio_url.length() > 0 && audio_url != ultimo_audio_url) {
            ultimo_audio_url = audio_url;
            tocarAudio(audio_url);
          }
        }
      }
    }

    http.end();
  }

  delay(2000);  // ESP busca novo áudio a cada 2 segundos
}
