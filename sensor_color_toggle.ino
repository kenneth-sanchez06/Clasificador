// Sensor de color TCS230 / TCS3200 con Arduino UNO
// Pulsador tipo interruptor: 1a pulsacion = EMPIEZA a medir en continuo,
// 2a pulsacion = DETIENE la medicion.
// Calibracion por Monitor Serial / Python: 'b' = blanco, 'n' = negro
// (solo con la medicion detenida)

#include <EEPROM.h>

// Pines del sensor
const int S0 = 4;
const int S1 = 5;
const int S2 = 6;
const int S3 = 7;
const int sensorOut = 8;

// Pin del pulsador (debe ser pin con interrupcion en el UNO: 2 o 3)
const int buttonPin = 2;

// Ajustes
const unsigned long ANTIREBOTE_MS = 250;           // ignora rebotes del boton
const unsigned long PAUSA_ENTRE_MEDICIONES_MS = 200; // 0 = lo mas rapido posible

// Estado compartido con la interrupcion
volatile bool midiendo = false;
volatile bool avisarCambio = false;
volatile unsigned long ultimoToque = 0;

// Valores iniciales (periodos en us). Se reemplazan al calibrar.
float blanco[3] = {33, 50, 49};     // R, G, B
float negro[3]  = {455, 474, 429};  // R, G, B

// ---- Calibracion persistente (sobrevive a reinicios y a desconectar el cable) ----
const int EEPROM_DIR = 0;
const byte EEPROM_MARCA = 0xA5;   // indica que hay una calibracion guardada

void guardarCalibracion() {
  EEPROM.update(EEPROM_DIR, EEPROM_MARCA);
  EEPROM.put(EEPROM_DIR + 1, blanco);
  EEPROM.put(EEPROM_DIR + 1 + sizeof(blanco), negro);
}

void cargarCalibracion() {
  if (EEPROM.read(EEPROM_DIR) != EEPROM_MARCA) {
    Serial.println("Sin calibracion guardada: usando valores iniciales.");
    return;
  }
  EEPROM.get(EEPROM_DIR + 1, blanco);
  EEPROM.get(EEPROM_DIR + 1 + sizeof(blanco), negro);
  Serial.print("Calibracion cargada. BLANCO -> R:"); Serial.print(blanco[0]);
  Serial.print(" G:"); Serial.print(blanco[1]);
  Serial.print(" B:"); Serial.println(blanco[2]);
  Serial.print("NEGRO -> R:"); Serial.print(negro[0]);
  Serial.print(" G:"); Serial.print(negro[1]);
  Serial.print(" B:"); Serial.println(negro[2]);
}

// Se ejecuta al instante cuando se presiona el boton (flanco de bajada)
void alPresionar() {
  unsigned long ahora = millis();
  if (ahora - ultimoToque > ANTIREBOTE_MS) {
    midiendo = !midiendo;
    avisarCambio = true;
    ultimoToque = ahora;
  }
}

// Lee el periodo del filtro seleccionado (espera a que se estabilice)
float readPeriod(bool s2, bool s3) {
  digitalWrite(S2, s2);
  digitalWrite(S3, s3);
  delay(50);
  return pulseIn(sensorOut, LOW, 100000);
}

float readAverage(bool s2, bool s3, int n) {
  float suma = 0; int validas = 0;
  for (int i = 0; i < n; i++) {
    float p = readPeriod(s2, s3);
    if (p > 0) { suma += p; validas++; }
  }
  return validas ? suma / validas : 0;
}

void readAll(float *v, int n) {
  v[0] = readAverage(LOW,  LOW,  n);  // R
  v[1] = readAverage(HIGH, HIGH, n);  // G
  v[2] = readAverage(LOW,  HIGH, n);  // B
}

void calibrate(float *destino, const char *nombre) {
  Serial.print("Calibrando "); Serial.print(nombre); Serial.println("... no muevas el sensor");
  readAll(destino, 10);
  Serial.print(nombre); Serial.print(" -> R:"); Serial.print(destino[0]);
  Serial.print(" G:"); Serial.print(destino[1]);
  Serial.print(" B:"); Serial.println(destino[2]);
  guardarCalibracion();
  Serial.println("Calibracion guardada.");
}

// Reflectancias (0..1) a tono 0-360, saturacion 0-1, brillo 0-1
void toHSV(float r, float g, float b, float &h, float &s, float &v) {
  float mx = max(r, max(g, b));
  float mn = min(r, min(g, b));
  float d = mx - mn;
  v = mx;
  s = (mx > 0) ? d / mx : 0;
  if (d < 0.001) { h = 0; return; }
  if (mx == r)      h = 60.0 * ((g - b) / d);
  else if (mx == g) h = 60.0 * (2.0 + (b - r) / d);
  else              h = 60.0 * (4.0 + (r - g) / d);
  if (h < 0) h += 360.0;
}

const char* colorName(float h, float s, float v) {
  if (v < 0.10) return "NEGRO";
  if (s < 0.25) return (v > 0.45) ? "BLANCO" : "NEGRO";

  if (h >= 320 || h < 15) return "ROJO";
  if (h < 38)             return "NARANJA";
  if (h < 70)             return "AMARILLO";
  if (h < 175)            return "VERDE";
  if (h < 290)            return "AZUL";
  return "ROJO";
}

// Hace una medicion completa e imprime el resultado procesado
void measureColor() {
  float raw[3];
  readAll(raw, 1);

  // Si se presiono el boton durante la lectura, descarta esta medicion
  if (!midiendo) return;

  // Reflectancia 0..1 usando frecuencia = 1/periodo
  float rf[3];
  for (int i = 0; i < 3; i++) {
    if (raw[i] <= 0) { rf[i] = 0; continue; }
    float f  = 1.0 / raw[i];
    float f0 = 1.0 / negro[i];
    float fw = 1.0 / blanco[i];
    rf[i] = constrain((f - f0) / (fw - f0), 0.0, 1.0);
  }

  float h, s, v;
  toHSV(rf[0], rf[1], rf[2], h, s, v);

  int R = (int)(rf[0] * 255);
  int G = (int)(rf[1] * 255);
  int B = (int)(rf[2] * 255);

  // Linea de datos para Python:
  // DATA,rawR,rawG,rawB,R,G,B,H,S,V,color
  Serial.print("DATA,");
  Serial.print(raw[0], 0); Serial.print(",");
  Serial.print(raw[1], 0); Serial.print(",");
  Serial.print(raw[2], 0); Serial.print(",");
  Serial.print(R); Serial.print(",");
  Serial.print(G); Serial.print(",");
  Serial.print(B); Serial.print(",");
  Serial.print(h, 0); Serial.print(",");
  Serial.print(s, 2); Serial.print(",");
  Serial.print(v, 2); Serial.print(",");
  Serial.println(colorName(h, s, v));
}

void setup() {
  pinMode(S0, OUTPUT);
  pinMode(S1, OUTPUT);
  pinMode(S2, OUTPUT);
  pinMode(S3, OUTPUT);
  pinMode(sensorOut, INPUT);
  pinMode(buttonPin, INPUT_PULLUP);

  // Escala de frecuencia al 20%
  digitalWrite(S0, HIGH);
  digitalWrite(S1, LOW);

  Serial.begin(9600);
  Serial.println("Listo. Presiona el boton para INICIAR la medicion; otra vez para DETENERLA.");
  Serial.println("Calibracion (con la medicion detenida): envia 'b' sobre BLANCO o 'n' con sensor TAPADO.");

  cargarCalibracion();

  attachInterrupt(digitalPinToInterrupt(buttonPin), alPresionar, FALLING);
}

void loop() {
  // Calibracion por Serial (solo si no se esta midiendo)
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'b' || c == 'n') {
      if (midiendo) {
        Serial.println("Deten la medicion con el boton antes de calibrar.");
      } else if (c == 'b') {
        calibrate(blanco, "BLANCO");
      } else {
        calibrate(negro, "NEGRO");
      }
    }
  }

  // Avisa el cambio de estado (no se puede imprimir dentro de la interrupcion)
  if (avisarCambio) {
    avisarCambio = false;
    Serial.println(midiendo ? "Medicion INICIADA" : "Medicion DETENIDA");
  }

  // Medicion continua mientras este activada
  if (midiendo) {
    measureColor();
    delay(PAUSA_ENTRE_MEDICIONES_MS);
  }
}
