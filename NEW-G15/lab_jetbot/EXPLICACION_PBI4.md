# PBI 4 — Detección ArUco y navegación del JetBot en el tablero Eurobot (G15)

Paquete: `NEW-G15/lab_jetbot` · ArUco del robot G15: **57** · `ROS_DOMAIN_ID=28`

| PBI | Qué pide | Fichero | Cómo se ejecuta |
|---|---|---|---|
| 4.1 | Publicar id y coordenadas de cada ArUco en tiempo real con la cámara cenital | `aruco_detector.py` | `ros2 run lab_jetbot aruco_detector` |
| 4.2 | Ir del centro a los 4 ArUcos y volver, con **mapa + odometría** | `predefined_nav_lab.py` + `nav_struct.py` + `launch/nav2_odom.launch.py` | Nav2 + `ros2 run lab_jetbot predefined_nav_lab` |
| 4.3 | Ir del centro a los 4 ArUcos y volver, con **la información de la cámara cenital** | `aruco_nav_lab.py` | detector + `ros2 run lab_jetbot aruco_nav_lab` |

---

# Parte 1 — Qué hace el código

## Arquitectura general

```
                   PC del grupo                                   JetBot
 ┌────────────────────────────────────────────┐   ┌──────────────────────────────────────┐
 │ cámara cenital USB                          │   │                                      │
 │      │ (v4l2_camera)                        │   │  4.2:  predefined_nav_lab            │
 │      ▼ /image_raw                           │   │          │ acción /navigate_to_pose  │
 │ aruco_detector ── /overhead_camera/aruco_20 ├──►│          ▼                           │
 │   (PBI 4.1)    ── /overhead_camera/aruco_21 │   │        Nav2 ──► /cmd_vel ──► driver  │
 │                ── ...                       │   │         ▲ mapa + /odom               │
 │                ── /overhead_camera/aruco_57 │   │                                      │
 └────────────────────────────────────────────┘   │  4.3:  aruco_nav_lab ──► /cmd_vel ──►  │
                                                   │        (lee los topics de la cámara) │
                                                   └──────────────────────────────────────┘
```

- **4.1** es el sensor: convierte la imagen en un topic por ArUco.
- **4.2** no usa la cámara: Nav2 planifica sobre el mapa y se localiza con la odometría.
- **4.3** no usa Nav2 ni odometría: cierra el lazo con la cámara y publica `cmd_vel` directamente.

Ambas máquinas deben tener el mismo `ROS_DOMAIN_ID=28` para ver los mismos topics.

---

## PBI 4.1 — `aruco_detector.py`

### Qué hace
1. Se suscribe a la imagen de la cámara cenital (por defecto `/camera/image_raw`, se cambia con `-c`).
2. (Opcional, `-r`) Rectifica la imagen con la calibración de la cámara (`cv.undistort`).
3. Detecta marcadores con el diccionario **`DICT_4X4_100`** de OpenCV (`aruco.ArucoDetector`).
4. Filtra los IDs válidos: **20–23** (tablero) y **51–59** (robots). Cualquier otro se ignora.
5. Para cada ArUco detectado calcula:
   - **`u`, `v`**: centro del marcador en píxeles (media de sus 4 esquinas).
   - **`yaw`**: orientación del marcador en la imagen. OpenCV devuelve siempre las esquinas en el mismo orden (superior izquierda y en sentido horario), así que el punto medio del lado superior indica hacia dónde "mira" el marcador. `--offset-frente` (grados) permite alinear ese ángulo con el frente real del robot.
   - **`x`, `y`**: si hay calibración, posición en **metros** respecto a la cámara (`cv.solvePnP` con el tamaño real del marcador, `MARKER_SIZE = 0.1` m). Sin calibración se publican los píxeles y el nodo muestra un aviso.
6. Publica cada ArUco en **su propio topic** `/overhead_camera/aruco_<ID>` (`std_msgs/String` con JSON), a 10 Hz.

### Formato del mensaje
```json
{"id": 20, "x": -0.912, "y": -0.403, "yaw": 1.571, "u": 512.3, "v": 300.1}
```
(valores de ejemplo)

### Cómo cumple "se actualiza o desaparece"
En cada imagen el diccionario de detecciones se **rehace desde cero** (`self.ultima_deteccion = detecciones`). El temporizador solo publica lo que hay en ese diccionario:
- Si un ArUco se mueve → la siguiente imagen da otras coordenadas → el topic se actualiza.
- Si un ArUco deja de verse → no está en el diccionario → su topic deja de publicar.

### Parámetros de línea de comandos
| Opción | Por defecto | Uso |
|---|---|---|
| `-c`, `--camara` | `/camera/image_raw` | Topic de la imagen |
| `-r`, `--rectificar` | desactivado | Quita la distorsión antes de detectar |
| `--offset-frente` | `0.0` | Grados para alinear el `yaw` con el frente del robot (lo usa el 4.3) |

La ruta de calibración está en la constante `CALIB_PATH` (al principio del fichero): hay que cambiarla a la ruta del `calibracion_camara.yml` en el ordenador donde se ejecute.

### Ejecución (PC con la cámara cenital)
```bash
export ROS_DOMAIN_ID=28
ros2 run v4l2_camera v4l2_camera_node                 # publica /image_raw
ros2 run lab_jetbot aruco_detector -c /image_raw -r

# Demostración
ros2 topic list | grep overhead_camera
ros2 topic echo /overhead_camera/aruco_20
```

---

## PBI 4.2 — Navegación guiada por odometría

### Ficheros
- **`launch/nav2_odom.launch.py`** — arranca todo lo necesario:
  1. Driver del JetBot (`jetbot_pro_ros2/jetbot.py`): motores, EKF que publica `/odom` (ruedas + IMU) y sensores.
  2. `map_server` con el mapa del tablero `maps/eurobot.yaml` (3 × 2 m, resolución 1 cm).
  3. TF estática **`map → odom`** en la pose inicial (por defecto el centro: `x=1.5`, `y=1.0`, `yaw=0`).
  4. Nav2 (`navigation_launch.py`) con `config/nav2_odom_params.yaml`.
- **`nav_struct.py`** — clase `Nav2ActionClient`, cliente de la acción `NavigateToPose`:
  - `crear_posicion(x, y, grados)`: construye un `PoseStamped` en el frame `map` (yaw → cuaternión).
  - `navegar_y_esperar(coords, grados)`: envía el objetivo, espera a que termine y devuelve `True`/`False`. Muestra la distancia restante cada 1,5 s.
- **`predefined_nav_lab.py`** — el nodo del PBI: recorre la lista de objetivos.

### Objetivos (coordenadas del reglamento Eurobot, en metros)
| Orden | Destino | (x, y) |
|---|---|---|
| 1 | ArUco 20 | (0.6, 1.4) |
| 2 | ArUco 21 | (2.4, 1.4) |
| 3 | ArUco 22 | (0.6, 0.6) |
| 4 | ArUco 23 | (2.4, 0.6) |
| 5 | Centro | (1.5, 1.0) |

### Decisiones de configuración (`nav2_odom_params.yaml`)
- **Sin AMCL**: el lidar del JetBot está a 15 cm y la valla del tablero mide 7 cm, así que el lidar no la ve y no puede localizar el robot en el mapa. Por eso la posición la da solo la odometría, y `map → odom` es fija (la pone el launch).
- **Frame `map` = coordenadas del reglamento Eurobot** (0–3 × 0–2 m): los objetivos se escriben tal cual.
- Controlador **Regulated Pure Pursuit**, tolerancia de llegada **5 cm** y **0,15 rad**, radio del robot **0,108 m**.
- Costmaps solo con el mapa del tablero + inflado (sin lidar).
- Ajustes probados en el robot real: aceleración angular alta para que pueda girar en el sitio, controlador a 10 Hz.

### Por qué no usa la cámara
El PBI pide "utilizando el mapa y la odometría". Las posiciones de los ArUcos 20–23 son fijas por reglamento, así que forman parte del mapa. La pose inicial la fija el launch; sin AMCL, `/initialpose` no tiene efecto, por eso el nodo no espera a la cámara.

### Ejecución (JetBot)
```bash
export ROS_DOMAIN_ID=28
ros2 launch lab_jetbot nav2_odom.launch.py            # robot colocado en el centro, mirando a +X
ros2 run lab_jetbot predefined_nav_lab
```

### Limitación
La odometría acumula error (deriva) y no se corrige: cuanto más largo el recorrido, más error en la llegada al último punto.

---

## PBI 4.3 — Navegación guiada por visión (`aruco_nav_lab.py`)

### Idea: visual servoing basado en imagen (IBVS), cámara fija
En cada ciclo (10 Hz):
```
imagen ─► detector ─► error en píxeles ─► ley de control ─► /cmd_vel ─► robot
   ▲                                                                     │
   └──────────────── la cámara ve al robot moverse ◄─────────────────────┘
```
No hay Nav2 ni odometría: la cámara ve a la vez el ArUco del robot (57) y el ArUco objetivo, y el error se mide entre los dos **en la misma imagen**.

### Paso a paso del nodo
1. Se suscribe a `/overhead_camera/aruco_57` (robot: `u`, `v`, `yaw`) y a `/overhead_camera/aruco_20..23` (objetivos: `u`, `v`).
2. Espera a haber visto los 4 ArUcos del tablero.
3. **Error visual**: `e = (u_obj − u_rob, v_obj − v_rob)`, `|e|` = distancia en píxeles.
4. **Error de rumbo**: `θe = atan2(e) − yaw_robot`, normalizado a [−π, π).
5. **Ley de control proporcional** (robot diferencial, no holónomo):
   - `w = FACTOR_GIRO · K_W · θe`, saturado a `W_MAX`.
   - `v = min(V_MAX, K_V · |e|)`, solo si `|θe| < ANGULO_AVANCE`; si no, gira en el sitio.
6. Si `|e| < TOLERANCIA_PX` → objetivo alcanzado, para y pasa al siguiente: **20 → 21 → 22 → 23 → centro**.
7. Al terminar (o con Ctrl+C) publica velocidad cero.

### Detalles
- **Centro del tablero**: no tiene ArUco; se calcula como el punto medio de los 4 ArUcos en la imagen (son simétricos respecto al centro). Sigue siendo solo visión.
- **Oclusión del objetivo**: al llegar, el robot puede tapar el ArUco; se usa su última posición vista.
- **Seguridad**: si el ArUco del robot no se ve durante más de 0,5 s, el robot se para.

### Parámetros (valores iniciales, se ajustan en el laboratorio)
| Parámetro | Valor | Justificación |
|---|---|---|
| `V_MAX` | 0.15 m/s | Por debajo del máximo del JetBot (0,2–0,25 m/s) |
| `W_MAX` | 1.0 rad/s | Máximo angular del JetBot |
| `K_V` | 0.001 m/s/px | Satura a ~150 px (~12 cm) y frena al acercarse |
| `K_W` | 1.0 | 1 rad de error → giro máximo |
| `FACTOR_GIRO` | −1.0 | El eje y de la imagen apunta hacia abajo e invierte el giro; signo experimental |
| `TOLERANCIA_PX` | 40 px | ≈ 3 cm (fx ≈ 1900 px, cámara a 1,52 m → ~1250 px/m) |
| `ANGULO_AVANCE` | 0.5 rad | No avanzar si el objetivo está muy de lado o detrás |
| `TIMEOUT_ROBOT` | 0.5 s | Parar si se pierde el robot |

### Calibración en el laboratorio (en este orden)
1. **Frente del robot**: robot mirando a la derecha de la imagen → `ros2 topic echo /overhead_camera/aruco_57` → el `yaw` debe ser ≈ 0. Si no, lanzar el detector con `--offset-frente <grados>`.
2. **`FACTOR_GIRO`**: si el robot gira alejándose del objetivo, cambiar a `1.0`.
3. **Ganancias**: oscila → bajar `K_W`; se queda parado cerca → subir `K_V`; se pasa → bajar `K_V` o `V_MAX`.

### Limitación: paralaje
El ArUco del robot está a ~16 cm del suelo y los del tablero en el suelo. Que coincidan en la imagen significa que están en el mismo rayo de la cámara, no uno encima del otro. Error ≈ (h/H)·d con h/H ≈ 0,105: el robot se queda **10–19 cm antes** del objetivo, desplazado hacia la cámara. Corregirlo exigiría la pose de la cámara (método híbrido, ya no IBVS puro).

### Ejecución
```bash
# PC
ros2 run v4l2_camera v4l2_camera_node
ros2 run lab_jetbot aruco_detector -c /image_raw -r --offset-frente <grados>
# JetBot (sin Nav2)
ros2 launch jetbot_pro_ros2 jetbot.py
ros2 run lab_jetbot aruco_nav_lab
```

---

## Comparativa 4.2 vs 4.3

| | 4.2 Odometría | 4.3 Visión |
|---|---|---|
| Dónde están los objetivos | Escritos en el código (reglamento) | Medidos por la cámara |
| Dónde está el robot | Odometría (ruedas + IMU) | Cámara (ArUco 57) |
| Quién genera `cmd_vel` | Nav2 (planificador + RPP) | Nuestra ley de control |
| Unidades | Metros (frame `map`) | Píxeles |
| Error típico | Deriva acumulada | Paralaje (10–19 cm) |
| Si se mueve un ArUco | Va a la posición antigua | Va a la nueva |
| Evita obstáculos del mapa | Sí (costmap) | No (va en línea recta) |

---

# Parte 2 — Presentación sugerida

Unas 12 diapositivas (~10 min + demo). En cada una: **qué poner** y **qué decir**.

### 1. Portada
**Poner:** título "PBI 4 — Detección ArUco y navegación autónoma en Eurobot", grupo G15, integrantes, foto del JetBot sobre el tablero.
**Decir:** "Presentamos el sprint 4: detección de ArUcos con la cámara cenital y dos formas de navegar el JetBot por el tablero: con odometría y con visión."

### 2. Objetivos del sprint
**Poner:** tabla de los 3 PBI (qué pide cada uno) y el recorrido común: centro → 20 → 21 → 22 → 23 → centro.
**Decir:** "Los tres PBI se apoyan entre sí: el 4.1 es el sensor, y el 4.2 y el 4.3 hacen el mismo recorrido con fuentes de información distintas."

### 3. Arquitectura del sistema
**Poner:** el diagrama de nodos y topics de la Parte 1 (PC con cámara + JetBot, `ROS_DOMAIN_ID=28`).
**Decir:** "El detector corre en el PC con la cámara USB y publica un topic por ArUco. El robot recibe esos topics por la red. En el 4.2 manda Nav2; en el 4.3 manda nuestro nodo de visual servoing."

### 4. PBI 4.1 — Detector
**Poner:** pipeline (imagen → rectificar → `DICT_4X4_100` → filtrar IDs → centro, yaw, posición → topic por ID), ejemplo del mensaje JSON.
**Decir:** "Usamos el diccionario 4X4_100 y solo aceptamos los IDs 20–23 y 51–59. Para cada marcador publicamos su id, su posición en metros con `solvePnP` y la calibración, su centro en píxeles y su orientación. La orientación sale del orden fijo de las esquinas que devuelve OpenCV."

### 5. PBI 4.1 — Tiempo real
**Poner:** fragmento de `callback_imagen` (`self.ultima_deteccion = detecciones`) y captura de `ros2 topic echo`.
**Decir:** "En cada imagen rehacemos la lista de detecciones. Si movemos un ArUco, sus coordenadas cambian; si lo tapamos, desaparece de la lista y su topic deja de publicar. Lo vamos a ver en la demo."

### 6. PBI 4.2 — Configuración de Nav2
**Poner:** esquema del launch (driver + EKF, map_server, TF `map→odom`, Nav2), mapa del tablero, recuadro "¿Por qué sin AMCL?".
**Decir:** "El lidar del JetBot está a 15 cm y la valla mide 7 cm, así que no la ve y AMCL no puede localizar. Por eso nos localizamos solo con la odometría del EKF, y fijamos `map→odom` en el centro, donde arranca el robot. El frame `map` coincide con las coordenadas del reglamento."

### 7. PBI 4.2 — Código
**Poner:** tabla de objetivos y el bucle de `predefined_nav_lab.py` con `navegar_y_esperar`.
**Decir:** "La clase `Nav2ActionClient` encapsula la acción `NavigateToPose`. El nodo solo recorre la lista: envía un objetivo, espera a que Nav2 llegue y pasa al siguiente. Nav2 planifica el camino evitando las vallas y lo sigue con Regulated Pure Pursuit."

### 8. PBI 4.3 — Visual servoing
**Poner:** el lazo de control (imagen → error → ley → `cmd_vel` → robot → imagen), "IBVS con cámara fija".
**Decir:** "Aquí no usamos ni Nav2 ni odometría. La cámara ve al robot y al objetivo en la misma imagen; medimos el error en píxeles entre los dos y calculamos la velocidad para reducirlo, diez veces por segundo."

### 9. PBI 4.3 — Ley de control
**Poner:** dibujo con `e`, `yaw` del robot y `θe`, las fórmulas de `w` y `v`, tabla de parámetros.
**Decir:** "El robot no se puede mover de lado, así que separamos el error en rumbo y distancia. El giro es proporcional al error de rumbo y el avance a la distancia, con saturación. Si el objetivo queda muy de lado, primero gira en el sitio. Al acercarse frena solo. El centro, que no tiene ArUco, lo calculamos como el punto medio de los cuatro."

### 10. PBI 4.3 — Calibración y limitaciones
**Poner:** cómo calibramos `--offset-frente` y `FACTOR_GIRO`; dibujo del paralaje.
**Decir:** "Hay que calibrar hacia dónde mira el robot en la imagen y el sentido de giro, porque el eje y de la imagen apunta hacia abajo. La limitación principal es el paralaje: el ArUco del robot está a 16 cm del suelo, así que el robot se queda entre 10 y 19 cm antes del objetivo. Corregirlo necesitaría la pose de la cámara."

### 11. Comparativa y resultados
**Poner:** la tabla comparativa 4.2 vs 4.3 y los resultados medidos en el laboratorio: error de llegada a cada ArUco, tiempo total *(completar con vuestras medidas)*.
**Decir:** "La odometría es precisa al principio pero acumula deriva; la visión no deriva pero tiene el error de paralaje y no evita obstáculos. [Comentar vuestros números]."

### 12. Problemas encontrados y conclusiones
**Poner:** problemas reales del sprint, por ejemplo:
- Lidar por encima de la valla → sin AMCL.
- El robot no giraba en el sitio → aceleración angular más alta en RPP.
- Las coordenadas de la cámara no están en el frame del mapa → en el 4.3 se trabaja en píxeles.
- Calibración de la cámara con error de reproyección alto (3,1 px).

**Decir:** "Hemos cubierto los tres PBI en el robot real. Como mejoras: recalibrar la cámara, corregir el paralaje con la pose de la cámara, y usar la cámara para corregir la deriva de la odometría del 4.2."

---

## Guion de la demo

1. **4.1** — Lanzar cámara + detector. `ros2 topic list | grep overhead` (un topic por ArUco). `ros2 topic echo /overhead_camera/aruco_20`: mover el ArUco (cambian `x`, `y`) y taparlo (deja de salir).
2. **4.2** — Robot en el centro mirando a +X. `nav2_odom.launch.py` + `predefined_nav_lab`. Enseñar en RViz (`config/eurobot_nav.rviz`) el camino planificado.
3. **4.3** — Parar Nav2. Driver + detector + `aruco_nav_lab`. Enseñar en la terminal el error en píxeles bajando. Si da tiempo: mover un ArUco del tablero antes de lanzar y ver que el robot va a la nueva posición (en el 4.2 no lo haría).

## Posibles preguntas del profesor

- **¿Por qué no usáis AMCL?** El lidar está a 15 cm y la valla a 7 cm: no la ve, no hay referencias para localizar.
- **¿Qué pasa si un ArUco deja de verse?** Su topic deja de publicar. En el 4.3 se usa la última posición del objetivo; si se pierde el robot más de 0,5 s, se para.
- **¿Por qué el 4.3 trabaja en píxeles y no en metros?** Es IBVS: el error se mide en la imagen y es robusto a errores de calibración. Para usar metros en el frame del mapa haría falta la pose de la cámara respecto al tablero.
- **¿Por qué el robot no llega exactamente al ArUco en el 4.3?** Paralaje: el marcador del robot está 16 cm más alto que los del tablero.
- **¿Cómo sabéis hacia dónde mira el robot?** Por el orden fijo de las esquinas del ArUco que da OpenCV, más un offset calibrado (`--offset-frente`).
- **¿Cómo se calcula el centro en el 4.3?** Punto medio de los 4 ArUcos en la imagen, que son simétricos respecto al centro del tablero.
