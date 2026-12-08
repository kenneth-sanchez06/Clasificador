# -*- coding: utf-8 -*-
"""
Dataset de frutas (A = 1, B = 0) con sensor de color TCS230 -- versión para Spyder

CÓMO USARLO EN SPYDER
- Ejecuta CELDA POR CELDA (Ctrl+Enter, o Shift+Enter para ejecutar y avanzar).
  NO uses F5 / "Run file": correría todo de golpe, incluida la captura.
- Ejecuta SIEMPRE primero la celda 0 (configuración).
- Usa la consola IPython de Spyder (la que trae por defecto).
- Pon este archivo en la MISMA carpeta donde está tu dataset_frutas.csv: el CSV,
  los pesos y las imágenes se guardan en la carpeta de este script.
- Cierra el Monitor Serial del Arduino IDE (el puerto no se comparte).

Si la gráfica 3D sale dentro del panel "Plots" y no puedes girarla, la celda 0
no se ejecutó (o tu Spyder usa el backend "Inline"). Solución: ejecuta en la
consola  %matplotlib qt  o cambia Preferencias > Consola IPython > Gráficos >
Backend a "Automático".
"""


# %% 0. Configuración (ejecutar primero)
import os

# Gráficas interactivas (ventana aparte que se puede girar con el mouse)
try:
    get_ipython().run_line_magic('matplotlib', 'qt')
except Exception:
    pass  # fuera de IPython/Spyder se usa el backend por defecto

# Carpeta donde se guardan CSV, pesos e imágenes: la de este script
try:
    CARPETA = os.path.dirname(os.path.abspath(__file__))
except NameError:
    CARPETA = os.getcwd()

ARCHIVO_CSV = os.path.join(CARPETA, 'dataset_frutas.csv')
ARCHIVO_PESOS = os.path.join(CARPETA, 'pesos_neurona.json')
print("Carpeta de trabajo:", CARPETA)


# %% 1. Conectar y abrir el CSV
import csv, os, time, threading
from datetime import datetime
import serial

PUERTO = 'COM5'   # Linux: '/dev/ttyUSB0' o '/dev/ttyACM0'
BAUDIOS = 9600

ENCABEZADO = ['r', 'g', 'b', 'etiqueta']

# Si re-ejecutas esta celda: detiene el hilo anterior y cierra lo que haya abierto
corriendo = False
reconociendo = False
time.sleep(1.5)
for nombre in ('arduino', 'archivo'):
    try:
        globals()[nombre].close()
    except Exception:
        pass

arduino = serial.Serial(PUERTO, BAUDIOS, timeout=1)
time.sleep(2)  # el Arduino se reinicia al abrir el puerto

def contar_existentes():
    cuenta = {1: 0, 0: 0}
    with open(ARCHIVO_CSV, newline='', encoding='utf-8') as f:
        for fila in csv.DictReader(f):
            try:
                cuenta[int(fila['etiqueta'])] += 1
            except (KeyError, ValueError):
                pass
    return cuenta

archivo_nuevo = not os.path.exists(ARCHIVO_CSV) or os.path.getsize(ARCHIVO_CSV) == 0
existentes = {1: 0, 0: 0} if archivo_nuevo else contar_existentes()

# Modo 'a' (append): NUNCA borra lo que ya hay, solo agrega filas al final
archivo = open(ARCHIVO_CSV, 'a', newline='', encoding='utf-8')
escritor = csv.writer(archivo)
if archivo_nuevo:
    escritor.writerow(ENCABEZADO)
    archivo.flush()
else:
    # Por si la última fila quedó sin salto de línea (p. ej. apagado repentino)
    with open(ARCHIVO_CSV, 'rb') as f:
        f.seek(-1, os.SEEK_END)
        if f.read(1) != b'\n':
            archivo.write('\n')
            archivo.flush()

print(f"Conectado a {PUERTO}. Archivo: '{os.path.abspath(ARCHIVO_CSV)}'")
if archivo_nuevo:
    print("Archivo nuevo: se creó con encabezado.")
else:
    print(f"Archivo existente con {sum(existentes.values())} muestras "
          f"(A: {existentes[1]}, B: {existentes[0]}). Las nuevas se agregan al final.")

def asegurar_conexion():
    """Reabre el puerto y el CSV si se cerraron (p. ej. después de ejecutar 'Terminar')."""
    global archivo, escritor
    if not arduino.is_open:
        arduino.open()
        time.sleep(2)   # el Arduino se reinicia al abrir el puerto
        print("Puerto reabierto")
    if archivo.closed:
        archivo = open(ARCHIVO_CSV, 'a', newline='', encoding='utf-8')
        escritor = csv.writer(archivo)


# %% 2. Lector en segundo plano y selección de fruta
corriendo = False
conteo = dict(existentes)      # arranca con lo que ya había en el CSV
total = sum(conteo.values())
etiqueta_actual = None            # 1 = fruta A, 0 = fruta B, None = sin elegir

def lector():
    global total, corriendo
    while corriendo:
        try:
            linea = arduino.readline().decode('utf-8', errors='ignore').strip()
        except Exception as e:
            print("Error de lectura:", e)
            corriendo = False   # permite volver a iniciar()
            break
        if not linea:
            continue

        # Mensajes normales del Arduino (calibración, etc.)
        if not linea.startswith("DATA,"):
            print(linea)
            continue

        try:
            c = linea.split(",")
            r, g, b = int(c[4]), int(c[5]), int(c[6])
        except (IndexError, ValueError):
            print("Linea incompleta, la ignoro:", linea)
            continue

        hex_color = f"#{r:02X}{g:02X}{b:02X}"

        if etiqueta_actual is None:
            print(f"Medición ignorada (RGB=({r}, {g}, {b})  HEX={hex_color}): elige primero fruta_A() o fruta_B()")
            continue

        escritor.writerow([r, g, b, etiqueta_actual])
        archivo.flush()
        total += 1
        conteo[etiqueta_actual] += 1
        nombre = "A" if etiqueta_actual == 1 else "B"
        print(f"#{total} fruta {nombre} (etiqueta {etiqueta_actual})  "
              f"RGB=({r}, {g}, {b})  HEX={hex_color}")

def iniciar():
    global corriendo, hilo
    if corriendo:
        print("El lector ya está corriendo")
        return
    asegurar_conexion()
    corriendo = True
    hilo = threading.Thread(target=lector, daemon=True)
    hilo.start()
    print("Lector iniciado. Elige la fruta y presiona el botón del Arduino para medir.")

def detener():
    global corriendo
    corriendo = False
    hilo.join(timeout=3)
    print(f"Lector detenido. {total} mediciones guardadas en '{ARCHIVO_CSV}'")

def fruta_A():
    global etiqueta_actual
    etiqueta_actual = 1
    print("Capturando FRUTA A (etiqueta 1)")

def fruta_B():
    global etiqueta_actual
    etiqueta_actual = 0
    print("Capturando FRUTA B (etiqueta 0)")

def resumen():
    print(f"Fruta A (1): {conteo[1]} muestras | Fruta B (0): {conteo[0]} muestras")

iniciar()


# %% 3a. Calibrar BLANCO (una sola vez, antes de capturar)
# Sensor sobre una superficie blanca, sin moverlo. Espera el mensaje del Arduino.
arduino.write(b'b')   # BLANCO


# %% 3b. Calibrar NEGRO
# Sensor completamente tapado. Espera el mensaje del Arduino.
arduino.write(b'n')   # NEGRO


# %% 4. Capturar fruta A
# Coloca la fruta A, ejecuta la celda y presiona el botón del Arduino varias veces (cambiando un poco la posición entre medición y medición).
fruta_A()


# %% 5. Capturar fruta B
# Lo mismo con la fruta B.
fruta_B()


# %% 6. Ver cuántas muestras llevas
resumen()


# %% 7. Terminar
# Detiene el lector y cierra el puerto y el archivo.
detener()
arduino.close()
archivo.close()


# %% 8. Cargar el dataset para la neurona
# Entradas normalizadas a 0-1 (`X`) y salida `y` (1 = fruta A, 0 = fruta B).
import pandas as pd

df = pd.read_csv(ARCHIVO_CSV)
print(df['etiqueta'].value_counts())

X = df[['r', 'g', 'b']].to_numpy() / 255.0
y = df['etiqueta'].to_numpy()
print(X.shape, y.shape)
print(df.head())


# %% 9. Gráfica de los colores sensados
# Cada punto se dibuja **con el color que midió el sensor**. La forma indica la fruta: círculo = fruta A (1), triángulo = fruta B (0). Puedes ejecutarla mientras sigues capturando (el CSV se guarda con cada medición).
#
# Si falta matplotlib: `pip install matplotlib`. Para poder girar la gráfica 3D con el mouse, ejecuta antes `%matplotlib widget` (requiere `ipympl`).
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

df = pd.read_csv(ARCHIVO_CSV)
X = df[['r', 'g', 'b']].to_numpy() / 255.0   # entradas 0-1
y = df['etiqueta'].to_numpy()                # 1 = fruta A, 0 = fruta B

leyenda = [Line2D([0], [0], marker='o', color='w', markerfacecolor='gray',
                  markeredgecolor='black', markersize=10, label='Fruta A (1)'),
           Line2D([0], [0], marker='^', color='w', markerfacecolor='gray',
                  markeredgecolor='black', markersize=10, label='Fruta B (0)')]

fig = plt.figure('Colores sensados', figsize=(7, 6))
fig.clf()
ax = fig.add_subplot(projection='3d')
for etiqueta, marcador in [(1, 'o'), (0, '^')]:
    m = y == etiqueta
    if m.any():
        ax.scatter(X[m, 0] * 255, X[m, 1] * 255, X[m, 2] * 255,
                   c=X[m], marker=marcador, s=70, edgecolors='black')
ax.set_xlabel('R'); ax.set_ylabel('G'); ax.set_zlabel('B')
ax.set_xlim(0, 255); ax.set_ylim(0, 255); ax.set_zlim(0, 255)
ax.set_title('Colores sensados (espacio RGB)')
ax.legend(handles=leyenda)
plt.show()


# %% 10. Entrenar la neurona
# Una sola neurona con 3 entradas (R, G, B en 0-1) y salida sigmoide: `salida = sigmoide(w1·R + w2·G + w3·B + sesgo)`. Si la salida es ≥ 0.5 predice fruta A (1); si no, fruta B (0). La **frontera de decisión** es donde la salida vale exactamente 0.5, es decir, el plano `w1·R + w2·G + w3·B + sesgo = 0`.
def sigmoide(z):
    return 1 / (1 + np.exp(-np.clip(z, -500, 500)))

rng = np.random.default_rng(0)
w = rng.normal(0, 0.1, 3)
sesgo = 0.0
lr = 0.5

for epoca in range(5000):
    p = sigmoide(X @ w + sesgo)
    error = p - y
    w -= lr * (X.T @ error) / len(y)
    sesgo -= lr * error.mean()

pred = (sigmoide(X @ w + sesgo) >= 0.5).astype(int)
print(f"Frontera: {w[0]:.2f}·R + {w[1]:.2f}·G + {w[2]:.2f}·B + {sesgo:.2f} = 0   (R, G, B en 0-1)")
print(f"Precisión sobre los datos: {(pred == y).mean() * 100:.1f}%  ({(pred == y).sum()}/{len(y)})")


# %% 11. Frontera de decisión en 3D
# El plano gris separa las dos frutas en el espacio RGB.
g = np.linspace(0, 1, 25)
k = np.argmax(np.abs(w))                     # canal que se despeja
i, j = [a for a in range(3) if a != k]
U, V = np.meshgrid(g, g)
Z = -(w[i] * U + w[j] * V + sesgo) / w[k]
Z = np.where((Z >= 0) & (Z <= 1), Z, np.nan)  # solo la parte dentro del cubo RGB
P = np.zeros((3,) + U.shape)
P[i], P[j], P[k] = U, V, Z

fig = plt.figure('Frontera 3D', figsize=(8, 7))
fig.clf()
ax = fig.add_subplot(projection='3d')
ax.plot_surface(P[0] * 255, P[1] * 255, P[2] * 255, alpha=0.3, color='gray')
for etiqueta, marcador in [(1, 'o'), (0, '^')]:
    m = y == etiqueta
    if m.any():
        ax.scatter(X[m, 0] * 255, X[m, 1] * 255, X[m, 2] * 255,
                   c=X[m], marker=marcador, s=70, edgecolors='black')
ax.set_xlabel('R'); ax.set_ylabel('G'); ax.set_zlabel('B')
ax.set_xlim(0, 255); ax.set_ylim(0, 255); ax.set_zlim(0, 255)
ax.set_title('Frontera de decisión de la neurona (plano)')
ax.legend(handles=leyenda)
plt.savefig(os.path.join(CARPETA, 'frontera_3d.png'), dpi=150, bbox_inches='tight')
plt.show()


# %% 12. Frontera de decisión en 2D
# Tres vistas (R-G, R-B, G-B). La línea punteada es el corte del plano cuando el tercer canal se fija en su valor promedio; sirve como guía visual, ya que la frontera real es el plano completo de la gráfica 3D.
nombres = ['R', 'G', 'B']
fig = plt.figure('Frontera 2D', figsize=(15, 4.8))
fig.clf()
axes = fig.subplots(1, 3)

for axp, (a, c) in zip(axes, [(0, 1), (0, 2), (1, 2)]):
    t = 3 - a - c                              # canal restante, fijo en su promedio
    for etiqueta, marcador in [(1, 'o'), (0, '^')]:
        m = y == etiqueta
        if m.any():
            axp.scatter(X[m, a] * 255, X[m, c] * 255, c=X[m],
                        marker=marcador, s=70, edgecolors='black')
    xs = np.linspace(0, 1, 100)
    if abs(w[c]) > 1e-9:
        ys = -(w[a] * xs + w[t] * X[:, t].mean() + sesgo) / w[c]
        axp.plot(xs * 255, ys * 255, 'k--', label='frontera')
    axp.set_xlim(0, 255); axp.set_ylim(0, 255)
    axp.set_xlabel(nombres[a]); axp.set_ylabel(nombres[c])
    axp.set_title(f'{nombres[a]} vs {nombres[c]}  ({nombres[t]} fijo en su promedio)')
    axp.grid(alpha=0.3)

axes[0].legend(handles=leyenda + [Line2D([0], [0], color='k', linestyle='--', label='Frontera')])
plt.tight_layout()
plt.savefig(os.path.join(CARPETA, 'frontera_2d.png'), dpi=150, bbox_inches='tight')
plt.show()


# %% 13. Guardar la neurona entrenada
# Guarda los pesos en `pesos_neurona.json` para poder reconocer frutas después sin volver a entrenar (aunque apagues la laptop). Cambia `NOMBRE_A` y `NOMBRE_B` por las frutas reales. Vuelve a ejecutar esta celda cada vez que reentrenes con más datos.
import json

NOMBRE_A = 'Fruta A'   # cámbialo por el nombre real, p. ej. 'Manzana'
NOMBRE_B = 'Fruta B'   # p. ej. 'Plátano'

with open(ARCHIVO_PESOS, 'w', encoding='utf-8') as f:
    json.dump({'w': w.tolist(), 'sesgo': float(sesgo),
               'nombre_A': NOMBRE_A, 'nombre_B': NOMBRE_B,
               'muestras': X.tolist()}, f)

print(f"Neurona guardada en '{ARCHIVO_PESOS}' ({len(X)} muestras de referencia)")


# %% 14. Cargar la neurona y definir el clasificador
# Ejecútala siempre antes de reconocer (también después de reiniciar la consola; en ese caso basta con ejecutar antes las celdas 0 y 1).
#
# Además de la neurona, hay dos protecciones:
# - `UMBRAL_CONFIANZA`: si la neurona no está segura (salida cerca de 0.5) responde "Indeciso".
# - `DISTANCIA_MAX`: si el color medido no se parece a ninguna muestra de entrenamiento (por ejemplo, sensor sin fruta o un objeto distinto) responde "Desconocido". Una sola neurona siempre elige A o B, así que sin esto clasificaría cualquier cosa como una de las dos frutas.
import json
import numpy as np

with open(ARCHIVO_PESOS, encoding='utf-8') as f:
    datos = json.load(f)

w = np.array(datos['w'])
sesgo = datos['sesgo']
NOMBRE_A, NOMBRE_B = datos['nombre_A'], datos['nombre_B']
X_ref = np.array(datos['muestras'])

UMBRAL_CONFIANZA = 0.80   # por debajo de esto: "Indeciso"
DISTANCIA_MAX = 0.15      # escala 0-1 (≈ 64 en escala 0-255): más lejos: "Desconocido"

def sigmoide(z):
    return 1 / (1 + np.exp(-np.clip(z, -500, 500)))

def clasificar(r, g, b):
    """Devuelve (veredicto, confianza). confianza es None si es 'Desconocido'."""
    x = np.array([r, g, b]) / 255.0
    distancia = float(np.min(np.linalg.norm(X_ref - x, axis=1)))
    if distancia > DISTANCIA_MAX:
        return 'Desconocido', None
    p = float(sigmoide(x @ w + sesgo))     # probabilidad de fruta A
    confianza = max(p, 1 - p)
    if confianza < UMBRAL_CONFIANZA:
        return 'Indeciso', confianza
    return (NOMBRE_A if p >= 0.5 else NOMBRE_B), confianza

print(f"Neurona cargada: A = '{NOMBRE_A}' (1), B = '{NOMBRE_B}' (0)")


# %% 15. Modo reconocimiento
# Pone al Arduino a **identificar** en vez de capturar datos: cada vez que midas (botón del Arduino) mostrará la fruta detectada y la confianza. Detiene automáticamente el lector de captura, porque ambos usan el mismo puerto. No guarda nada en el CSV.
reconociendo = False

def lector_reconocer():
    global reconociendo
    while reconociendo:
        try:
            linea = arduino.readline().decode('utf-8', errors='ignore').strip()
        except Exception as e:
            print("Error de lectura:", e)
            reconociendo = False   # permite volver a ejecutar reconocer()
            break
        if not linea:
            continue

        if not linea.startswith("DATA,"):
            print(linea)
            continue

        try:
            c = linea.split(",")
            r, g, b = int(c[4]), int(c[5]), int(c[6])
        except (IndexError, ValueError):
            continue

        veredicto, confianza = clasificar(r, g, b)
        hex_color = f"#{r:02X}{g:02X}{b:02X}"
        detalle = f"  (confianza {confianza * 100:.0f}%)" if confianza is not None else ""
        print(f">>> {veredicto.upper()}{detalle}   RGB=({r}, {g}, {b})  HEX={hex_color}")

def reconocer():
    global reconociendo, hilo_rec
    if reconociendo:
        print("El reconocimiento ya está activo")
        return
    if corriendo:
        detener()   # el lector de captura y este usan el mismo puerto
    asegurar_conexion()
    reconociendo = True
    hilo_rec = threading.Thread(target=lector_reconocer, daemon=True)
    hilo_rec.start()
    print("Modo reconocimiento activo. Coloca una fruta y presiona el botón del Arduino.")

def detener_reconocimiento():
    global reconociendo
    reconociendo = False
    hilo_rec.join(timeout=3)
    print("Reconocimiento detenido.")

reconocer()


# %% 16. Detener el reconocimiento
# Detiene el modo reconocimiento y cierra el puerto y el archivo. Si quieres volver a capturar datos, ejecuta en su lugar `detener_reconocimiento()` y luego `iniciar()` (celda 2).
detener_reconocimiento()
arduino.close()
archivo.close()
