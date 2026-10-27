#include <Arduino.h>
#include <WiFi.h>
#include <WiFiManager.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

#include <AudioFileSourceHTTPStream.h>
#include <AudioOutputI2S.h>
#include <AudioGeneratorMP3.h>
#include <AudioGeneratorWAV.h>

// =====================================================
// CONFIGURAÇÃO DJANGO
// =====================================================

const char* DJANGO_STATUS_URL =
    "http://192.168.1.152:8000/networkconfig/status/update/";

const char* DJANGO_LATEST_AUDIO =
    "http://192.168.1.152:8000/assistantapi/esp32/latest-audio/";


// =====================================================
// PINOS I2S
// =====================================================

#define I2S_DOUT 25
#define I2S_BCLK 27
#define I2S_LRC  26


// =====================================================
// OBJETOS DE ÁUDIO
// =====================================================

AudioGeneratorMP3 *mp3 = nullptr;
AudioGeneratorWAV *wav = nullptr;

AudioFileSourceHTTPStream *file = nullptr;
AudioOutputI2S *out = nullptr;


// =====================================================
// CONTROLE
// =====================================================

String ultimo_audio_url = "";

unsigned long lastStatusSend = 0;
const unsigned long statusInterval = 5000;


// =====================================================
// LIMPA OBJETOS DE ÁUDIO
// =====================================================

void limparAudio() {

    if (mp3 != nullptr) {
        delete mp3;
        mp3 = nullptr;
    }

    if (wav != nullptr) {
        delete wav;
        wav = nullptr;
    }

    if (file != nullptr) {
        delete file;
        file = nullptr;
    }

    if (out != nullptr) {
        delete out;
        out = nullptr;
    }
}


// =====================================================
// ENVIA STATUS DO ESP32 AO DJANGO
// =====================================================

void sendStatus(String status) {

    if (WiFi.status() != WL_CONNECTED) {
        Serial.println("⚠️ WiFi desconectado. Status não enviado.");
        return;
    }

    HTTPClient http;

    Serial.println();
    Serial.println("📡 Enviando status ao Django:");
    Serial.println(DJANGO_STATUS_URL);

    if (!http.begin(DJANGO_STATUS_URL)) {
        Serial.println("❌ Não foi possível iniciar conexão HTTP.");
        return;
    }

    http.addHeader("Content-Type", "application/json");

    String payload = "{";

    payload += "\"status\":\"";
    payload += status;
    payload += "\",";

    payload += "\"ip\":\"";
    payload += WiFi.localIP().toString();
    payload += "\",";

    payload += "\"signal\":\"";
    payload += String(WiFi.RSSI());
    payload += "\"";

    payload += "}";

    Serial.println("Payload:");
    Serial.println(payload);

    int code = http.POST(payload);

    Serial.println("Código HTTP: " + String(code));

    if (code > 0) {

        String response = http.getString();

        Serial.println("Resposta Django:");
        Serial.println(response);

    } else {

        Serial.println("❌ Erro HTTP:");
        Serial.println(http.errorToString(code));
    }

    http.end();
}


// =====================================================
// DETECTA FORMATO DO ÁUDIO
// =====================================================

bool ehWAV(String url) {

    url.toLowerCase();

    // Remove possíveis parâmetros
    int questionMark = url.indexOf('?');

    if (questionMark != -1) {
        url = url.substring(0, questionMark);
    }

    return url.endsWith(".wav");
}


bool ehMP3(String url) {

    url.toLowerCase();

    // Remove possíveis parâmetros
    int questionMark = url.indexOf('?');

    if (questionMark != -1) {
        url = url.substring(0, questionMark);
    }

    return (
        url.endsWith(".mp3") ||
        url.endsWith(".mpeg")
    );
}


// =====================================================
// REPRODUZ ÁUDIO
// =====================================================

void tocarAudio(String url) {

    Serial.println();
    Serial.println("======================================");
    Serial.println("🎵 NOVO ÁUDIO");
    Serial.println("======================================");

    Serial.println("URL:");
    Serial.println(url);

    // -------------------------------------------------
    // Verifica formato
    // -------------------------------------------------

    bool formatoWAV = ehWAV(url);
    bool formatoMP3 = ehMP3(url);

    if (!formatoWAV && !formatoMP3) {

        Serial.println("⚠️ Formato de áudio desconhecido.");

        Serial.println("A URL não termina em .wav ou .mp3.");

        Serial.println("Tentando MP3 como fallback...");

        formatoMP3 = true;
    }

    if (formatoWAV) {
        Serial.println("🎧 Formato detectado: WAV");
    }

    if (formatoMP3) {
        Serial.println("🎧 Formato detectado: MP3");
    }


    // -------------------------------------------------
    // Limpa reprodução anterior
    // -------------------------------------------------

    limparAudio();


    // -------------------------------------------------
    // Cria stream HTTP
    // -------------------------------------------------

    Serial.println("🌐 Abrindo stream HTTP...");

    file = new AudioFileSourceHTTPStream(url.c_str());

    if (file == nullptr) {

        Serial.println("❌ Falha ao criar stream HTTP.");

        return;
    }


    // -------------------------------------------------
    // Cria saída I2S
    // -------------------------------------------------

    Serial.println("🔊 Configurando I2S...");

    out = new AudioOutputI2S();

    if (out == nullptr) {

        Serial.println("❌ Falha ao criar AudioOutputI2S.");

        limparAudio();

        return;
    }

    out->SetPinout(
        I2S_BCLK,
        I2S_LRC,
        I2S_DOUT
    );

    // Volume
    out->SetGain(0.8);


    // =================================================
    // WAV
    // =================================================

    if (formatoWAV) {

        wav = new AudioGeneratorWAV();

        if (wav == nullptr) {

            Serial.println("❌ Falha ao criar AudioGeneratorWAV.");

            limparAudio();

            return;
        }

        Serial.println("▶ Iniciando decoder WAV...");

        if (!wav->begin(file, out)) {

            Serial.println("❌ Não foi possível iniciar o WAV.");

            limparAudio();

            return;
        }

        Serial.println("🔊 Reproduzindo WAV...");

        while (wav->isRunning()) {

            if (!wav->loop()) {

                Serial.println("❌ Erro durante reprodução WAV.");

                break;
            }

            delay(1);
        }

        Serial.println("🎵 WAV finalizado.");
    }


    // =================================================
    // MP3
    // =================================================

    else if (formatoMP3) {

        mp3 = new AudioGeneratorMP3();

        if (mp3 == nullptr) {

            Serial.println("❌ Falha ao criar AudioGeneratorMP3.");

            limparAudio();

            return;
        }

        Serial.println("▶ Iniciando decoder MP3...");

        if (!mp3->begin(file, out)) {

            Serial.println("❌ Não foi possível iniciar o MP3.");

            limparAudio();

            return;
        }

        Serial.println("🔊 Reproduzindo MP3...");

        while (mp3->isRunning()) {

            if (!mp3->loop()) {

                Serial.println("❌ Erro durante reprodução MP3.");

                break;
            }

            delay(1);
        }

        Serial.println("🎵 MP3 finalizado.");
    }


    // -------------------------------------------------
    // Limpeza
    // -------------------------------------------------

    limparAudio();

    Serial.println("======================================");
    Serial.println("🎵 Reprodução encerrada");
    Serial.println("======================================");
}


// =====================================================
// BUSCA ÁUDIO NO DJANGO
// =====================================================

void buscarAudio() {

    if (WiFi.status() != WL_CONNECTED) {
        return;
    }

    HTTPClient http;

    Serial.println();
    Serial.println("🔎 Consultando último áudio...");

    Serial.println(DJANGO_LATEST_AUDIO);

    if (!http.begin(DJANGO_LATEST_AUDIO)) {

        Serial.println("❌ Não foi possível iniciar HTTP.");

        return;
    }

    int code = http.GET();

    Serial.println("Código HTTP: " + String(code));

    // -------------------------------------------------
    // Erro de conexão
    // -------------------------------------------------

    if (code < 0) {

        Serial.println("❌ Erro ao consultar Django:");

        Serial.println(
            http.errorToString(code)
        );

        http.end();

        return;
    }


    // -------------------------------------------------
    // Resposta HTTP
    // -------------------------------------------------

    String body = http.getString();

    Serial.println("📥 Resposta Django:");

    Serial.println(body);


    // -------------------------------------------------
    // HTTP 200
    // -------------------------------------------------

    if (code == 200) {

        DynamicJsonDocument doc(2048);

        DeserializationError error =
            deserializeJson(doc, body);

        if (error) {

            Serial.println("❌ Erro ao interpretar JSON:");

            Serial.println(error.c_str());

            http.end();

            return;
        }


        // -------------------------------------------------
        // Verifica status
        // -------------------------------------------------

        const char* status =
            doc["status"] | "";

        Serial.print("Status do áudio: ");
        Serial.println(status);


        // -------------------------------------------------
        // Existe áudio?
        // -------------------------------------------------

        if (strcmp(status, "ok") == 0) {

            const char* audioUrl =
                doc["audio_url"] | "";

            if (strlen(audioUrl) == 0) {

                Serial.println(
                    "❌ audio_url está vazio."
                );

                http.end();

                return;
            }

            String audio_url = String(audioUrl);

            Serial.println("🎧 Audio URL:");
            Serial.println(audio_url);


            // -------------------------------------------------
            // Verifica se é um novo áudio
            // -------------------------------------------------

            if (audio_url != ultimo_audio_url) {

                Serial.println(
                    "🆕 Novo áudio encontrado!"
                );

                ultimo_audio_url = audio_url;

                // Fecha HTTP antes de tocar
                http.end();

                tocarAudio(audio_url);

                return;
            }

            else {

                Serial.println(
                    "ℹ️ Esse áudio já foi reproduzido."
                );
            }
        }

        else {

            Serial.println(
                "ℹ️ Nenhum áudio novo disponível."
            );
        }
    }

    else {

        Serial.println(
            "⚠️ Django retornou HTTP "
            + String(code)
        );
    }

    http.end();
}


// =====================================================
// SETUP
// =====================================================

void setup() {

    Serial.begin(115200);

    delay(1000);

    Serial.println();
    Serial.println("======================================");
    Serial.println("       PURPLE ASSISTANT");
    Serial.println("       ESP32 AUDIO CLIENT");
    Serial.println("======================================");


    // -------------------------------------------------
    // WiFi
    // -------------------------------------------------

    WiFi.mode(WIFI_STA);

    WiFiManager wm;

    // NÃO utilizar resetSettings()
    // wm.resetSettings();


    if (!wm.autoConnect(
        "ESP32_Config",
        "12345678"
    )) {

        Serial.println(
            "❌ Falha ao conectar ao WiFi."
        );

        ESP.restart();
    }


    // -------------------------------------------------
    // Informações da conexão
    // -------------------------------------------------

    Serial.println();
    Serial.println("======================================");

    Serial.println("✅ WiFi conectado!");

    Serial.print("📡 IP ESP32: ");
    Serial.println(WiFi.localIP());

    Serial.print("📶 RSSI: ");
    Serial.println(WiFi.RSSI());

    Serial.println("======================================");


    // -------------------------------------------------
    // Status inicial
    // -------------------------------------------------

    sendStatus("online");

    delay(1000);
}


// =====================================================
// LOOP
// =====================================================

void loop() {


    // =================================================
    // STATUS
    // =================================================

    if (
        millis() - lastStatusSend
        >= statusInterval
    ) {

        lastStatusSend = millis();


        if (WiFi.status() == WL_CONNECTED) {

            sendStatus("online");

        } else {

            sendStatus("offline");
        }
    }


    // =================================================
    // BUSCA ÁUDIO
    // =================================================

    if (WiFi.status() == WL_CONNECTED) {

        buscarAudio();
    }


    // =================================================
    // PEQUENO INTERVALO
    // =================================================

    delay(500);
}