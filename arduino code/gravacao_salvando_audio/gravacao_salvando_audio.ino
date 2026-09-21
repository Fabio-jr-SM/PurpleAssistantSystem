#include <Arduino.h>
#include <WiFi.h>
#include <WebServer.h>
#include <LittleFS.h>
#include <ESP_I2S.h>

// WIFI
const char* WIFI_SSID = "fabio";
const char* WIFI_PASS = "123456789";

WebServer server(80);

// INMP441
#define I2S_BCLK 26
#define I2S_WS   25
#define I2S_DIN  33

I2SClass I2S;

// CONFIGURAÇÃO DO ÁUDIO
#define SAMPLE_RATE     16000
#define BITS_PER_SAMPLE 16
#define CHANNELS        1

#define RECORD_SECONDS  3

const char* AUDIO_FILE = "/audio.wav";

// FUNÇÕES AUXILIARES
void writeWavHeader(File &file, uint32_t dataSize) {

    uint32_t byteRate =
        SAMPLE_RATE *
        CHANNELS *
        BITS_PER_SAMPLE / 8;

    uint16_t blockAlign =
        CHANNELS *
        BITS_PER_SAMPLE / 8;

    uint32_t chunkSize = 36 + dataSize;

    uint16_t audioFormat = 1;

    // RIFF
    file.write((const uint8_t*)"RIFF", 4);

    file.write((uint8_t*)&chunkSize, 4);

    file.write((const uint8_t*)"WAVE", 4);

    // fmt
    file.write((const uint8_t*)"fmt ", 4);

    uint32_t subChunk1Size = 16;
    file.write((uint8_t*)&subChunk1Size, 4);

    file.write((uint8_t*)&audioFormat, 2);

    uint16_t channels = CHANNELS;
    file.write((uint8_t*)&channels, 2);

    uint32_t sampleRate = SAMPLE_RATE;
    file.write((uint8_t*)&sampleRate, 4);

    file.write((uint8_t*)&byteRate, 4);

    file.write((uint8_t*)&blockAlign, 2);

    uint16_t bitsPerSample = BITS_PER_SAMPLE;
    file.write((uint8_t*)&bitsPerSample, 2);

    // data
    file.write((const uint8_t*)"data", 4);

    file.write((uint8_t*)&dataSize, 4);
}


// GRAVAÇÃO DO ÁUDIO
void gravarAudio() {

    Serial.println();
    Serial.println("================================");
    Serial.println("🎤 INICIANDO GRAVAÇÃO");
    Serial.println("================================");

    // -------------------------------------------------
    // Remove o arquivo anterior
    // -------------------------------------------------

    if (LittleFS.exists(AUDIO_FILE)) {

        Serial.println("🗑️ Removendo gravação anterior...");

        LittleFS.remove(AUDIO_FILE);
    }

    // -------------------------------------------------
    // Abre novo arquivo
    // -------------------------------------------------

    File arquivo = LittleFS.open(AUDIO_FILE, FILE_WRITE);

    if (!arquivo) {

        Serial.println("❌ Erro ao criar arquivo WAV");

        return;
    }

    // -------------------------------------------------
    // Reserva espaço para o cabeçalho WAV
    // -------------------------------------------------

    uint8_t header[44] = {0};

    arquivo.write(header, 44);

    // -------------------------------------------------
    // Configuração da gravação
    // -------------------------------------------------

    const uint32_t totalSamples =
        SAMPLE_RATE * RECORD_SECONDS;

    uint32_t samplesGravados = 0;

    uint32_t dataSize = 0;

    // Buffer para leitura do I2S
    int32_t buffer[256];

    Serial.println("🔴 Gravando...");

    unsigned long inicio = millis();

    // -------------------------------------------------
    // Captura
    // -------------------------------------------------

    while (samplesGravados < totalSamples) {

        size_t bytesRead = 0;

        I2S.readBytes(
            (char*)buffer,
            sizeof(buffer)
        );

        bytesRead = sizeof(buffer);

        int samplesRead =
            bytesRead / sizeof(int32_t);

        for (int i = 0; i < samplesRead; i++) {

            if (samplesGravados >= totalSamples) {
                break;
            }

            // -----------------------------------------
            // INMP441 entrega amostra em 32 bits
            // -----------------------------------------

            int32_t sample32 = buffer[i];

            // Converte 32 bits para 16 bits
            int16_t sample16 =
                sample32 >> 14;

            // -----------------------------------------
            // Salva no WAV
            // -----------------------------------------

            arquivo.write(
                (uint8_t*)&sample16,
                sizeof(sample16)
            );

            samplesGravados++;

            dataSize += sizeof(sample16);
        }
    }

    // -------------------------------------------------
    // Atualiza cabeçalho WAV
    // -------------------------------------------------

    arquivo.seek(0);

    writeWavHeader(
        arquivo,
        dataSize
    );

    arquivo.close();

    unsigned long tempo =
        millis() - inicio;

    // -------------------------------------------------
    // Resultado
    // -------------------------------------------------

    Serial.println();
    Serial.println("================================");
    Serial.println("✅ GRAVAÇÃO FINALIZADA");
    Serial.println("================================");

    Serial.print("📁 Arquivo: ");
    Serial.println(AUDIO_FILE);

    Serial.print("📦 Tamanho: ");
    Serial.print(dataSize + 44);
    Serial.println(" bytes");

    Serial.print("⏱️ Tempo: ");
    Serial.print(tempo);
    Serial.println(" ms");

    Serial.print("🌐 Download: http://");
    Serial.print(WiFi.localIP());
    Serial.println("/download");

    Serial.println();
}


// ENDPOINT /DOWNLOAD
void handleDownload() {

    Serial.println("📥 Solicitação de download recebida");

    // -------------------------------------------------
    // Verifica se existe
    // -------------------------------------------------

    if (!LittleFS.exists(AUDIO_FILE)) {

        Serial.println("❌ audio.wav não encontrado");

        server.send(
            404,
            "text/plain",
            "Arquivo audio.wav nao encontrado"
        );

        return;
    }

    // -------------------------------------------------
    // Abre arquivo
    // -------------------------------------------------

    File arquivo =
        LittleFS.open(AUDIO_FILE, "r");

    if (!arquivo) {

        Serial.println("❌ Erro ao abrir audio.wav");

        server.send(
            500,
            "text/plain",
            "Erro ao abrir o arquivo"
        );

        return;
    }

    // -------------------------------------------------
    // Força download
    // -------------------------------------------------

    server.sendHeader(
        "Content-Disposition",
        "attachment; filename=\"audio.wav\""
    );

    // -------------------------------------------------
    // Envia arquivo
    // -------------------------------------------------

    server.streamFile(
        arquivo,
        "audio/wav"
    );

    arquivo.close();

    Serial.println("✅ Download enviado");
}


// ENDPOINT /
void handleRoot() {

    String html = R"rawliteral(
<!DOCTYPE html>
<html>

<head>

<meta charset="UTF-8">

<title>ESP32 - Áudio</title>

<style>

body {
    font-family: Arial;
    text-align: center;
    margin-top: 50px;
}

button {
    padding: 15px 30px;
    font-size: 18px;
    cursor: pointer;
}

</style>

</head>

<body>

<h1>ESP32 - Gravação de Áudio</h1>

<p>Arquivo armazenado no LittleFS:</p>

<p>
    <strong>/audio.wav</strong>
</p>

<a href="/download">

<button>
    Baixar áudio
</button>

</a>

</body>

</html>
)rawliteral";

    server.send(
        200,
        "text/html",
        html
    );
}


// CONECTAR WIFI
void conectarWiFi() {

    Serial.println();
    Serial.println("================================");
    Serial.println("📡 CONECTANDO AO WIFI");
    Serial.println("================================");

    WiFi.mode(WIFI_STA);

    WiFi.begin(
        WIFI_SSID,
        WIFI_PASS
    );

    Serial.print("Conectando");

    while (
        WiFi.status() != WL_CONNECTED
    ) {

        delay(500);

        Serial.print(".");
    }

    Serial.println();

    Serial.println("✅ WiFi conectado!");

    Serial.print("📡 SSID: ");
    Serial.println(WiFi.SSID());

    Serial.print("🌐 IP do ESP32: ");
    Serial.println(WiFi.localIP());

    Serial.print("🌐 Página: http://");
    Serial.println(WiFi.localIP());

    Serial.print("📥 Download: http://");
    Serial.print(WiFi.localIP());
    Serial.println("/download");
}


// CONFIGURAR I2S
void configurarMicrofone() {

    Serial.println();
    Serial.println("================================");
    Serial.println("🎤 CONFIGURANDO INMP441");
    Serial.println("================================");

    I2S.setPins(
        I2S_BCLK,
        I2S_WS,
        -1,
        I2S_DIN
    );

    if (!I2S.begin(
            I2S_MODE_STD,
            SAMPLE_RATE,
            I2S_DATA_BIT_WIDTH_32BIT,
            I2S_SLOT_MODE_MONO
        )) {

        Serial.println(
            "❌ Erro ao iniciar I2S"
        );

        while (true) {
            delay(1000);
        }
    }

    Serial.println("✅ I2S iniciado");
}


// SETUP
void setup() {

    Serial.begin(115200);

    delay(1000);

    Serial.println();
    Serial.println("================================");
    Serial.println("ESP32 - GRAVADOR WAV");
    Serial.println("================================");

    // -------------------------------------------------
    // LittleFS
    // -------------------------------------------------

    if (!LittleFS.begin(true)) {

        Serial.println(
            "❌ Erro ao montar LittleFS"
        );

        while (true) {
            delay(1000);
        }
    }

    Serial.println(
        "✅ LittleFS montado"
    );

    // -------------------------------------------------
    // WiFi
    // -------------------------------------------------

    conectarWiFi();

    // -------------------------------------------------
    // Microfone
    // -------------------------------------------------

    configurarMicrofone();

    // -------------------------------------------------
    // Rotas HTTP
    // -------------------------------------------------

    server.on(
        "/",
        HTTP_GET,
        handleRoot
    );

    server.on(
        "/download",
        HTTP_GET,
        handleDownload
    );

    // -------------------------------------------------
    // Inicia servidor
    // -------------------------------------------------

    server.begin();

    Serial.println();
    Serial.println("================================");
    Serial.println("🌐 SERVIDOR HTTP INICIADO");
    Serial.println("================================");

    Serial.print("Página: http://");
    Serial.println(WiFi.localIP());

    Serial.print("Download: http://");
    Serial.print(WiFi.localIP());
    Serial.println("/download");

    Serial.println();
    Serial.println(
        "Pressione ENTER no Serial Monitor para gravar."
    );
}


// LOOP
void loop() {

    // Mantém servidor HTTP funcionando
    server.handleClient();

    // -------------------------------------------------
    // Verifica Serial
    // -------------------------------------------------

    if (Serial.available()) {

        char c = Serial.read();

        if (c == '\n' || c == '\r') {

            gravarAudio();

            Serial.println(
                "Pressione ENTER para gravar novamente."
            );
        }
    }
}