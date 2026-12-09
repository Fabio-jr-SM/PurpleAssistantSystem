#include <Arduino.h>
#include <ArduinoJson.h>
#include <ESP_I2S.h>
#include <WiFi.h>
#include <WebSocketsClient.h>

#if __has_include("secrets.h")
#include "secrets.h"
#else
#define WIFI_SSID "configure-me"
#define WIFI_PASSWORD "configure-me"
#define PURPLE_HOST "192.168.1.100"
#define PURPLE_PORT 8000
#define PURPLE_WS_TOKEN "configure-me"
#endif

constexpr int MIC_SCK = 4;
constexpr int MIC_WS = 5;
constexpr int MIC_SD = 6;
constexpr int AMP_BCLK = 7;
constexpr int AMP_LRC = 8;
constexpr int AMP_DIN = 9;
constexpr uint32_t MIC_RATE = 16000;
constexpr uint32_t AMP_RATE = 24000;
constexpr size_t FRAME_SAMPLES = 256;
constexpr size_t WS_CHUNK_BYTES = 1024;
constexpr size_t PLAYBACK_BUFFER_BYTES = 16384;
constexpr uint32_t MAX_CAPTURE_MS = 10000;
constexpr uint32_t SILENCE_END_MS = 700;
constexpr int MIC_SHIFT = 14; // INMP441/compatível; ajuste conforme o módulo real.
constexpr int VAD_THRESHOLD = 500;

I2SClass i2s;
WebSocketsClient webSocket;
enum class DeviceState { Disconnected, Idle, Capturing, Processing, Playing, Error };
DeviceState state = DeviceState::Disconnected;
uint8_t playbackBuffer[PLAYBACK_BUFFER_BYTES];
size_t playbackHead = 0, playbackTail = 0;
String sessionId;
uint32_t captureStartedAt = 0, lastVoiceAt = 0;
bool captureHasVoice = false;

size_t bufferedPlayback() {
  return playbackHead >= playbackTail ? playbackHead - playbackTail
                                      : PLAYBACK_BUFFER_BYTES - playbackTail + playbackHead;
}

void clearPlaybackBuffer() { playbackHead = playbackTail = 0; }

bool enqueuePlayback(const uint8_t* data, size_t length) {
  if (length >= PLAYBACK_BUFFER_BYTES - bufferedPlayback()) return false;
  for (size_t i = 0; i < length; ++i) {
    playbackBuffer[playbackHead] = data[i];
    playbackHead = (playbackHead + 1) % PLAYBACK_BUFFER_BYTES;
  }
  return true;
}

size_t dequeuePlayback(uint8_t* data, size_t length) {
  length = min(length, bufferedPlayback());
  for (size_t i = 0; i < length; ++i) {
    data[i] = playbackBuffer[playbackTail];
    playbackTail = (playbackTail + 1) % PLAYBACK_BUFFER_BYTES;
  }
  return length;
}

void sendControl(JsonDocument& document) {
  String payload;
  serializeJson(document, payload);
  webSocket.sendTXT(payload);
}

void configureMicrophone() {
  i2s.end();
  i2s.setPins(MIC_SCK, MIC_WS, -1, MIC_SD);
  if (!i2s.begin(I2S_MODE_STD, MIC_RATE, I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO)) {
    state = DeviceState::Error;
    Serial.println("Falha ao iniciar I2S do microfone.");
  }
}

void configureAmplifier() {
  i2s.end();
  i2s.setPins(AMP_BCLK, AMP_LRC, AMP_DIN, -1);
  if (!i2s.begin(I2S_MODE_STD, AMP_RATE, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO)) {
    state = DeviceState::Error;
    Serial.println("Falha ao iniciar I2S do MAX98357A.");
  }
}

void startCapture() {
  if (state != DeviceState::Idle || !webSocket.isConnected()) return;
  sessionId = String(millis());
  JsonDocument message;
  message["type"] = "audio_start";
  message["session_id"] = sessionId;
  message["format"] = "pcm_s16le";
  message["sample_rate"] = MIC_RATE;
  message["channels"] = 1;
  sendControl(message);
  captureStartedAt = lastVoiceAt = millis();
  captureHasVoice = false;
  state = DeviceState::Capturing;
}

void finishCapture() {
  JsonDocument message;
  message["type"] = "audio_end";
  message["session_id"] = sessionId;
  sendControl(message);
  state = DeviceState::Processing;
}

void captureAudio() {
  int32_t raw[FRAME_SAMPLES];
  int16_t pcm[FRAME_SAMPLES];
  size_t bytesRead = i2s.readBytes((char*)raw, sizeof(raw));
  size_t samples = bytesRead / sizeof(int32_t);
  if (!samples) return;
  uint32_t energy = 0;
  for (size_t i = 0; i < samples; ++i) {
    int32_t converted = raw[i] >> MIC_SHIFT;
    pcm[i] = (int16_t)constrain(converted, -32768, 32767);
    energy += abs((int)pcm[i]);
  }
  int average = energy / samples;
  if (state == DeviceState::Idle && average >= VAD_THRESHOLD) startCapture();
  if (state != DeviceState::Capturing) return;
  if (average >= VAD_THRESHOLD) { captureHasVoice = true; lastVoiceAt = millis(); }
  webSocket.sendBIN((uint8_t*)pcm, samples * sizeof(int16_t));
  uint32_t now = millis();
  if (captureHasVoice && now - lastVoiceAt >= SILENCE_END_MS) finishCapture();
  if (now - captureStartedAt >= MAX_CAPTURE_MS) finishCapture();
}

void playbackAudio() {
  if (state != DeviceState::Playing || !bufferedPlayback()) return;
  uint8_t chunk[WS_CHUNK_BYTES];
  size_t length = dequeuePlayback(chunk, sizeof(chunk));
  if (length) i2s.write(chunk, length);
}

void handleText(uint8_t* payload, size_t length) {
  JsonDocument message;
  if (deserializeJson(message, payload, length)) return;
  const char* type = message["type"] | "";
  if (!strcmp(type, "registered") || !strcmp(type, "ready") || !strcmp(type, "capture_started")) {
    if (state == DeviceState::Disconnected) state = DeviceState::Idle;
  } else if (!strcmp(type, "processing")) {
    state = DeviceState::Processing;
  } else if (!strcmp(type, "playback_start")) {
    if (strcmp(message["format"] | "", "pcm_s16le") != 0 || (uint32_t)(message["sample_rate"] | 0) != AMP_RATE) {
      state = DeviceState::Error;
      return;
    }
    clearPlaybackBuffer();
    configureAmplifier();
    state = DeviceState::Playing;
  } else if (!strcmp(type, "playback_end")) {
    while (bufferedPlayback()) playbackAudio();
    configureMicrophone();
    state = DeviceState::Idle;
  } else if (!strcmp(type, "error")) {
    clearPlaybackBuffer();
    configureMicrophone();
    state = DeviceState::Error;
  }
}

void webSocketEvent(WStype_t type, uint8_t* payload, size_t length) {
  if (type == WStype_CONNECTED) {
    state = DeviceState::Idle;
    JsonDocument message;
    message["type"] = "device_connected";
    message["device"] = "esp32_c3";
    message["device_id"] = "purple-esp32";
    message["protocol_version"] = 1;
    sendControl(message);
  } else if (type == WStype_TEXT) {
    handleText(payload, length);
  } else if (type == WStype_BIN) {
    if (state == DeviceState::Playing && !enqueuePlayback(payload, length)) state = DeviceState::Error;
  } else if (type == WStype_DISCONNECTED || type == WStype_ERROR) {
    state = DeviceState::Disconnected;
    clearPlaybackBuffer();
    i2s.end();
  }
}

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) delay(250);
  configureMicrophone();
  String path = String("/ws/esp32/?device=purple-esp32&token=") + PURPLE_WS_TOKEN;
  webSocket.begin(PURPLE_HOST, PURPLE_PORT, path.c_str());
  webSocket.onEvent(webSocketEvent);
  webSocket.setReconnectInterval(5000);
  webSocket.enableHeartbeat(15000, 3000, 2);
}

void loop() {
  webSocket.loop();
  if (WiFi.status() != WL_CONNECTED) { state = DeviceState::Disconnected; return; }
  if (state == DeviceState::Idle || state == DeviceState::Capturing) captureAudio();
  playbackAudio();
  delay(1);
}
