# Clasificación de Frutas mediante Sensor de Color TCS230/TCS3200 y Neurona Artificial

Proyecto de adquisición de datos de color (RGB) y clasificación binaria de frutas combinando un microcontrolador **Arduino UNO**, un sensor de color **TCS230 / TCS3200** y un modelo de **neurona artificial con activación sigmoide** implementado en **Python**.

---

## Características principales

* **Adquisición y control en Arduino:** Lectura de pulsos del sensor TCS230/TCS3200 (frecuencia escalada al 20% y filtros R/G/B), control de medición continua mediante pulsador con interrupción y antirrebote, calibración de blanco (`b`) y negro (`n`) almacenada en **EEPROM**, y transmisión serial a `9600` baudios.
* **Captura y etiquetado de dataset:** Lectura serial en segundo plano hacia `dataset_frutas.csv` con etiquetas binarias (`1` para Fruta A y `0` para Fruta B), disponible tanto en script modular para **Spyder** (`# %%`) como en **Jupyter Notebook**.
* **Entrenamiento y visualización:** Normalización de valores RGB (`0–1`), exploración visual en 3D, entrenamiento de una neurona sigmoide por descenso de gradiente, generación de fronteras de decisión en 3D y 2D (`frontera_3d.png` y `frontera_2d.png`) y guardado de parámetros en `pesos_neurona.json`.
* **Reconocimiento en tiempo real:** Clasificación de nuevas lecturas seriales aplicando filtros de confianza (`UMBRAL_CONFIANZA`) y distancia máxima (`DISTANCIA_MAX`).

---

## Estructura del repositorio

* `*.ino` — Sketch de Arduino para el control del sensor TCS230/TCS3200, calibración en EEPROM, manejo del pulsador y envío de datos por puerto serial.
* `dataset_frutas_spyder.py` — Script organizado en celdas (`# %%`) para captura de datos, calibración, visualización, entrenamiento de la neurona y reconocimiento en Spyder.
* `*.ipynb` — Notebook de Jupyter para conexión serial, etiquetado interactivo (`fruta_A()` / `fruta_B()`) y carga/exploración del conjunto de datos.
* `dataset_frutas.csv` — Conjunto de datos capturado con columnas `r,g,b,etiqueta`.
* `pesos_neurona.json` — Pesos y sesgo del modelo entrenado.
* `frontera_3d.png` y `frontera_2d.png` — Gráficas generadas de la frontera de decisión del clasificador.

---

## Requisitos y configuración

### Hardware y software base
* **Arduino UNO** (programado desde el entorno IDE de Arduino)
* **Sensor de color TCS230 / TCS3200** y pulsador conectado al pin digital `2`
* **Python 3** con librerías habituales para cómputo numérico, gráficos y comunicación serial (por ejemplo: `numpy`, `pandas`, `matplotlib`, `pyserial`)

### Dependencias de Python
Instala las librerías necesarias en tu entorno de Python:

```bash
pip install numpy pandas matplotlib pyserial
```
## Ejecución 
- Abre el sketch .ino en el IDE de Arduino y selecciona la placa Arduino UNO y el puerto correspondiente.
- Sube el código y verifica la conexión serial a 9600 baudios.
- Usa el pulsador en el pin 2 para alternar el inicio/detención de la medición continua. Cuando la medición esté detenida, puedes enviar 'b' (blanco) o 'n' (negro) por serial para calibrar y guardar en la EEPROM.
## Ejecución en spyder
- Abre dataset_frutas_spyder.py en Spyder y ajusta PUERTO (por ejemplo, COM5 en Windows o /dev/ttyUSB0 en Linux) según tu equipo.
- Ejecuta el script celda por celda (# %%) en la consola IPython (evita ejecutar todo el archivo de golpe con F5 para mantener el control de la captura y el etiquetado).
- Etiqueta las muestras (1 o 0), revisa el conteo con resumen(), entrena la neurona sigmoide y guarda las gráficas junto con pesos_neurona.json.
- Ejecuta la sección de reconocimiento para probar predicciones en vivo usando UMBRAL_CONFIANZA y DISTANCIA_MAX.
## Ejecución en Jupyter Notebook
- Si prefieres trabajar de forma interactiva en celdas de notebook, abre el archivo .ipynb, configura el puerto serial y ejecuta las celdas en orden secuencial para evitar errores de orden de ejecución
## Autor
Angel Kenneth Sánchez Sandoval
