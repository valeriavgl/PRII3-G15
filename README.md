# PRII3-G15
Proyecto RII 3: Robots Inteligentes

**Integrantes:** 
1. [Quijia Anaguano, Marley]
2. [Milla Villavicencio, Alexa] 
3. [Garcia Ledezma, Valeria] 

---

## Descripción
El proyecto consiste en la creación de un paquete en ROS 2 diseñado para que un robot móvil dibuje automáticamente el número "15" en el suelo y, en la etapa de navegación autónoma, se desplace por el entorno del laboratorio F1L3 y por el tablero Eurobot usando Nav2, odometría y marcadores ArUco.

**Evolución del Proyecto:**
* **Sprint 1 (2D):** Desarrollo de la cinemática inicial en el simulador ideal `turtlesim`.
* **Sprint 2 (3D y Físico):** Migración del controlador al simulador Gazebo (modelo TurtleBot3 Waffle) y despliegue en hardware real (JetBot). Se ha integrado un sistema de seguridad (Collision Avoidance) mediante el escáner LiDAR y se ha adaptado la frecuencia de publicación a 10 Hz para garantizar la estabilidad del bus físico del robot.
* **Sprint 3 (Navegación Autónoma y Visión ArUco):** Integración con Nav2 (`BasicNavigator`), mapa del laboratorio F1L3 (`mapa_f1l3.yaml` / `.pgm`), detección de marcadores ArUco (`DICT_5X5_100`) y máquina de estados para navegar hacia la puerta, leer el ID del marcador y desplazarse a las coordenadas asociadas.
* **Sprint 4 (Eurobot, Cámara Cenital, Odometría y Visual Servoing):** Migración al entorno de simulación `eurobot_gazebo` (tablero de 3×2 m con vallas bajas donde AMCL no se usa por el haz del LiDAR, manteniendo TF `map -> odom` fija), detección y seguimiento de marcadores ArUco en tiempo real mediante **cámara cenital** (`/overhead_camera/image_raw`, diccionario `DICT_4X4_100`, marcadores 20–23 en tablero y rango 51–59 para robots —ID `57` asignado al grupo— publicando en `/overhead_camera/aruco_ID`), navegación guiada por odometría (`autonomous_odom`), navegación guiada por visión (`visual_servoing`) y lanzamiento unificado desde `sprint4.launch.py`.

---

## Requisitos Previos
Para ejecutar este proyecto necesitas tener instalado:
* **Sistema Operativo:** Ubuntu 22.04 LTS
* **ROS 2:** Distribución Humble Hawksbill
* **Herramientas:** `git`, `colcon`, `tree`

**Paquetes de cada sprint:**
- **Sprint 1 (Turtlesim):**
  - `ros-humble-turtlesim`
- **Sprint 2 (Gazebo y JetBot):**
  - `ros-humble-gazebo-ros-pkgs`
  - `ros-humble-turtlebot3*` (Paquetes de simulación y descripción del TurtleBot3)
- **Sprint 3 (Nav2 y ArUco):**
  - `ros-humble-navigation2`
  - `ros-humble-nav2-bringup`
  - `ros-humble-turtlebot3-navigation2`
  - `ros-humble-cv-bridge`
- **Sprint 4 (Eurobot, odometría y visual servoing):**
  - Los paquetes del Sprint 2 y del Sprint 3 (Gazebo, TurtleBot3, Nav2 y `cv_bridge`).
  - `python3-opencv` (módulo `cv2.aruco`). El código funciona tanto con OpenCV 4.5 (el de Ubuntu 22.04) como con OpenCV 4.7 o superior.
  - Solo en el robot físico: `ros-humble-robot-localization` (EKF) y el driver `jetbot_pro_ros2` (ya instalados en el JetBot del laboratorio).
- **Exportar modelo:** Antes de lanzar (en los sprints que aplique), es necesario tener exportado el modelo del robot en la terminal: `export TURTLEBOT3_MODEL=waffle`

---

## Estructura del Workspace

Cada sprint tiene su propio paquete. El sprint actual está en `src/sprint4/` y los anteriores se conservan en `src/sprints_anteriores/`. `colcon` encuentra los paquetes aunque estén en subcarpetas, así que los comandos `ros2 launch` / `ros2 run` no dependen de la carpeta.

```text
PRII3-G15/
├── README.md
├── camera/calibration/                  # Calibración de la cámara (fotos de tablero de ajedrez)
├── imagenes_sprint2/                    # Fotos y script de prueba de detección ArUco
├── mapas/                               # Mapas antiguos (F1L3)
└── src/
    ├── mundos/                          # Entornos de simulación (material de la asignatura)
    │   ├── eurobot_gazebo-1/
    │   │   └── eurobot_gazebo/
    │   │       ├── config/
    │   │       │   └── nav2_params.yaml
    │   │       ├── eurobot_gazebo/
    │   │       │   └── __init__.py
    │   │       ├── launch/
    │   │       │   ├── eurobot_world.launch.py
    │   │       │   └── navigation.launch.py
    │   │       ├── maps/
    │   │       │   ├── eurobot.pgm
    │   │       │   └── eurobot.yaml
    │   │       ├── package.xml
    │   │       ├── resource/
    │   │       │   └── eurobot_gazebo
    │   │       ├── setup.cfg
    │   │       ├── setup.py
    │   │       ├── tools/
    │   │       │   └── generate_aruco_models.py
    │   │       └── worlds/
    │   │           ├── eurobot.world
    │   │           └── models/
    │   │               ├── aruco_3/
    │   │               ├── aruco_8/
    │   │               ├── aruco_51/ ... aruco_59/  (ID 57 asignado al grupo)
    │   │               ├── eurobot_ground/
    │   │               ├── turtlebot3_waffle_aruco/
    │   │               └── valla/
    │   └── f1l3_gazebo/
    │       └── README.md
    │
    ├── sprint4/                         # Sprint 4 (actual): simulación y robot físico
    │   └── g15_prii3_sprint4/
    │       ├── config/
    │       │   ├── calibracion_camara.yml
    │       │   ├── eurobot_nav.rviz
    │       │   ├── nav2_casa_params.yaml
    │       │   └── nav2_odom_params.yaml     # Nav2 del robot físico
    │       ├── g15_prii3_sprint4/
    │       │   ├── __init__.py
    │       │   ├── aruco_detector.py         # PBI 4.1
    │       │   ├── autonomous_odom.py        # PBI 4.2
    │       │   ├── nav_struct.py             # Cliente de la acción NavigateToPose
    │       │   └── visual_servoing.py        # PBI 4.3
    │       ├── launch/
    │       │   ├── jetbot15.launch.py        # Driver + EKF del JetBot bajo /robot15
    │       │   └── sprint4.launch.py         # Launch único (entorno + modo)
    │       ├── maps/
    │       │   ├── eurobot.pgm
    │       │   └── eurobot.yaml
    │       ├── package.xml
    │       ├── resource/
    │       │   └── g15_prii3_sprint4
    │       ├── setup.cfg
    │       └── setup.py
    │
    └── sprints_anteriores/
        ├── sprint1/
        │   └── g15_prii3_turtlesim/
        │       ├── g15_prii3_turtlesim/
        │       │   ├── comandos.txt
        │       │   ├── __init__.py
        │       │   ├── number_five.py
        │       │   ├── number_one.py
        │       │   └── writer_node.py
        │       ├── launch/
        │       │   └── launch.py
        │       ├── package.xml
        │       ├── resource/
        │       │   └── g15_prii3_turtlesim
        │       ├── setup.cfg
        │       └── setup.py
        ├── sprint2/
        │   ├── g15_prii3_move_jetbot/
        │   │   ├── g15_prii3_move_jetbot/
        │   │   │   ├── collision_avoidance.py
        │   │   │   ├── draw_number_node.py
        │   │   │   ├── __init__.py
        │   │   │   ├── number_five.py
        │   │   │   └── number_one.py
        │   │   ├── launch/
        │   │   │   └── move_jetbot.launch.py
        │   │   ├── package.xml
        │   │   ├── resource/
        │   │   │   └── g15_prii3_move_jetbot
        │   │   ├── rviz/
        │   │   │   ├── dibujo.rviz
        │   │   │   ├── lidar_jetbot.rviz
        │   │   │   └── lidar_simulacion.rviz
        │   │   ├── setup.cfg
        │   │   └── setup.py
        │   └── g15_prii3_move_turtlebot/
        │       ├── g15_prii3_move_turtlebot/
        │       │   ├── collision_avoidance.py
        │       │   ├── draw_number.py
        │       │   ├── __init__.py
        │       │   ├── number_five.py
        │       │   └── number_one.py
        │       ├── launch/
        │       │   └── launch.py
        │       ├── models/
        │       │   └── cubo.sdf
        │       ├── package.xml
        │       ├── resource/
        │       │   └── g15_prii3_move_turtlebot
        │       ├── rviz/
        │       │   ├── dibujo.rviz
        │       │   ├── lidar_jetbot.rviz
        │       │   └── lidar_simulacion.rviz
        │       ├── setup.cfg
        │       └── setup.py
        └── sprint3/
            ├── g15_prii3_nav_jetbot/
            │   ├── config/
            │   │   ├── nav2_casa_params.yaml
            │   │   └── nav2_odom_params.yaml
            │   ├── g15_prii3_nav_jetbot/
            │   │   ├── aruco_detector.py
            │   │   ├── aruco_nav_lab.py
            │   │   ├── arucos/
            │   │   │   ├── detect_arucos_video.py
            │   │   │   └── __init__.py
            │   │   ├── camera/calibration/
            │   │   │   ├── calibracion_camara.yml
            │   │   │   ├── calibrate_camera.py
            │   │   │   ├── foto_tablero_2.jpg
            │   │   │   ├── foto_tablero.jpg
            │   │   │   └── rectificar.py
            │   │   ├── __init__.py
            │   │   ├── launch/
            │   │   │   ├── jetbot15.launch.py
            │   │   │   └── nav2_odom.launch.py
            │   │   ├── nav_struct.py
            │   │   └── predefined_nav_lab.py
            │   ├── package.xml
            │   ├── resource/
            │   │   └── g15_prii3_nav_jetbot
            │   ├── setup.cfg
            │   └── setup.py
            └── g15_prii3_nav_turtlebot/
                ├── camera/calibration/
                │   ├── calibracion_camara.yml
                │   ├── calibrate_camera.py
                │   ├── foto_tablero_2.jpg
                │   ├── foto_tablero.jpg
                │   └── rectificar.py
                ├── g15_prii3_nav_turtlebot/
                │   ├── aruco_detector.py
                │   ├── arucos/
                │   │   ├── detect_arucos_video.py
                │   │   └── __init__.py
                │   ├── autonomous_navigation.py
                │   ├── __init__.py
                │   ├── nav_struct.py
                │   └── predefined_nav.py
                ├── launch/
                │   └── launch.py
                ├── maps/
                │   ├── mapa_f1l3.pgm
                │   ├── mapa_f1l3.yaml
                │   ├── mapa_lab.pgm
                │   └── mapa_lab.yaml
                ├── package.xml
                ├── resource/
                │   └── g15_prii3_nav_turtlebot
                ├── setup.cfg
                └── setup.py
```
---

## Preparación de la Terminal
Cada terminal nueva que se abra para lanzar o probar algo del proyecto necesita estos comandos, ejecutados desde la raíz `PRII3-G15`:

```bash
# 1. Cargar ROS 2
source /opt/ros/humble/setup.bash

# 2. Cargar nuestro workspace (una vez compilado)
source install/setup.bash

# 3. Modelo del robot para Gazebo (simulación de los Sprints 2, 3 y 4)
export TURTLEBOT3_MODEL=waffle
```

**Solo en el laboratorio (robot físico):** todos los grupos comparten la misma red, así que hay que usar el dominio del laboratorio:

```bash
export ROS_DOMAIN_ID=28
```

En casa, para la simulación, **no** se define (se usa el dominio 0 por defecto).

*(Nota: como no se usa `--symlink-install`, después de cambiar un `.py` o un launch hay que volver a ejecutar `colcon build` y `source install/setup.bash`; si no, se ejecuta la versión antigua).*

---

## Estructura de Desarrollo 
El proyecto ha sido dividido de manera modular para evitar conflictos de integración en Git:
- `writer_node.py` (Sprint 1) y `draw_number.py` (Sprint 2): Administran la lógica principal de ROS 2 y publican los comandos de velocidad en `cmd_vel`.
- `number_one.py` y `number_five.py`: Contienen la lógica matemática aislada (cinemática) para los trazos de cada número.
- `collision_avoidance.py`: Nodo de seguridad basado en el procesamiento de datos del LiDAR.
- `detect_arucos_video.py` / `aruco_detector.py` (Sprint 3–4): Detectan marcadores ArUco en tiempo real; en Sprint 4 se suscriben a la **cámara cenital** (`/overhead_camera/image_raw`) usando `DICT_4X4_100` y publican ID y posición de cada marcador en su topic `/overhead_camera/aruco_ID`.
- `autonomous_navigation.py` (Sprint 3): Gestiona la navegación con Nav2 (`IR_PUERTA` → `LEER_ARUCO` → `IR_DESTINO`) y enlaza el ID leído con las coordenadas destino configuradas.
- `predefined_nav.py` (Sprint 3): Script de prueba de navegación directa a coordenadas predefinidas.
- `nav_struct.py` (Sprint 3–4): Clase `Nav2ActionClient`, cliente de la acción `NavigateToPose` de Nav2. `navegar_y_esperar()` envía un objetivo y espera al resultado (`SUCCEEDED` o fallo).
- `autonomous_odom.py` (Sprint 4, PBI 4.2): Navegación guiada por mapa y odometría sobre el tablero Eurobot (recorrido centro → 20 → 21 → 22 → 23 → centro con Nav2).
- `visual_servoing.py` (Sprint 4, PBI 4.3): Navegación guiada por visión (visual servoing basado en imagen). Detecta los ArUcos en la imagen de la **cámara cenital** (`/overhead_camera/image_raw`), calcula en píxeles el error entre el ArUco del robot (`57`) y el objetivo, y publica `cmd_vel` con un control proporcional de giro y avance. No usa Nav2 ni odometría.
- `sprint4.launch.py` (Sprint 4): Launch único con dos argumentos: `entorno` (`sim` o `fisico`) y `modo` (`odom` o `vision`).
- `jetbot15.launch.py` (Sprint 4): Driver del JetBot, EKF y TF fijas dentro del namespace `/robot15`. Lo incluye `sprint4.launch.py` con `entorno:=fisico`.

## Arquitectura y Novedades (Sprint 2)
Para el paso a hardware real y simulación 3D, el proyecto incorpora las siguientes mejoras:
1. **Evitación de Colisiones (LiDAR):** Un nodo independiente (`collision_avoidance`) procesa los datos del tópico `/scan`. Si detecta un obstáculo a menos de 0.5 metros en un cono frontal de 60º, pausa la rutina a través de un servicio personalizado y la reanuda al despejarse.
2. **Estabilidad Hardware (10 Hz):** La frecuencia de publicación del `cmd_vel` se ha reducido a 10 Hz para evitar la saturación de red y los tirones mecánicos en los motores del robot real.
3. **Graceful Shutdown:** Se ha implementado un bloque de apagado seguro (`try-except-finally`) para garantizar que el nodo destruye todas sus conexiones y detiene los motores de forma limpia al recibir una interrupción manual (Ctrl+C).

## Arquitectura y Novedades (Sprint 4)
1. **Tablero Eurobot sin AMCL:** Se utiliza `eurobot_gazebo` (`eurobot_world.launch.py` y `navigation.launch.py`) con TF `map -> odom` fija y `eurobot.yaml`, ya que el haz del LiDAR pasa por encima de la valla del tablero.
2. **Seguimiento de ArUco con cámara cenital:** Se emplea la imagen de la **cámara cenital** (`/overhead_camera/image_raw`) para detectar y seguir en tiempo real los marcadores ArUco (`DICT_4X4_100`: 20–23 en tablero y 51–59 para robots, con el ID `57` asignado al grupo), publicando las coordenadas e ID de cada marcador en `/overhead_camera/aruco_ID`.
3. **Un único launch para simulación y robot físico:** `sprint4.launch.py` se controla con dos argumentos, sin editar ni comentar código:
   - `entorno:=sim` (Gazebo) o `entorno:=fisico` (JetBot del laboratorio).
   - `modo:=odom` (PBI 4.2, `autonomous_odom` con Nav2) o `modo:=vision` (PBI 4.3, `visual_servoing`).

   Aplica esperas (`TimerAction`) para que Gazebo o el driver terminen de arrancar antes de lanzar Nav2/RViz y los nodos.
4. **Mismo código en simulación y en el robot (namespace `/robot15`):** los nodos `.py` son los mismos en los dos entornos; lo que cambia lo decide el launch:

   | | `entorno:=sim` | `entorno:=fisico` |
   |---|---|---|
   | Namespace | ninguno | `/robot15` (regla de la asignatura: cada robot en `/robot<grupo>`) |
   | Reloj | `use_sim_time: true` | reloj real |
   | Robot | Gazebo (`eurobot_world.launch.py`) | `jetbot15.launch.py` (driver + EKF) |
   | Nav2 (modo `odom`) | `navigation.launch.py` de `eurobot_gazebo` | Nav2 bajo `/robot15` con `nav2_odom_params.yaml` |
   | `cmd_vel` (modo `vision`) | `/cmd_vel` | redirigido a `/robot15/cmd_vel` desde el launch |

   La cámara cenital (`/overhead_camera/...`) es global en los dos casos.
5. **Validación:** todo el Sprint 4 se ha probado en simulación. En el robot físico, el PBI 4.2 se probó en el laboratorio con la versión anterior del código (mismos nodos, parámetros y namespace); el PBI 4.3 en el robot físico no se pudo validar. Limitaciones conocidas del 4.3 real: la cámara debe ver el ArUco 57, los umbrales en píxeles están ajustados a la cámara de Gazebo y existe paralaje (el ArUco del robot está ~16 cm por encima del suelo). La última versión ejecutada en el robot se conserva en el historial de Git (commit `185cf47`).

## Guía de Instalación y Ejecución

Sigue estos pasos en orden para descargar, compilar y ejecutar el proyecto.

### 1. Descargar el Workspace 
El repositorio de Git ya cuenta con la estructura necesaria de Workspace. Para descargarlo, abre una terminal (`Ctrl` + `Alt` + `T`) y ejecuta:

```bash
# Clonar el repositorio completo
git clone https://github.com/valeriavgl/PRII3-G15.git PRII3-G15

# Entrar a la carpeta del proyecto
cd PRII3-G15
```

### 2. Compilar el Paquete
Una vez dentro de la carpeta `PRII3-G15`, utilizamos `colcon` para compilar el código fuente. Esto generará automáticamente las carpetas `build`, `install` y `log`.

```bash
# Ejecutar la compilación desde la raíz del workspace
colcon build

# (Opcional) Compilar solo el paquete del Sprint 4
colcon build --packages-select g15_prii3_sprint4
```

### 3. Cargar el Entorno 
Para que ROS 2 pueda encontrar los nodos y el archivo launch, es necesario cargar las variables de entorno de la instalación principal y de nuestro workspace recién compilado.

```bash
# Cargar la configuración principal de ROS 2
source /opt/ros/humble/setup.bash

# Cargar la configuración de nuestro workspace local
source install/setup.bash
```
*(Nota: El comando de source local debe ejecutarse cada vez que se abra una terminal nueva para probar el código. Ver [Preparación de la Terminal](#preparación-de-la-terminal)).*

### 4. Ejecución en Simulación 2D (Turtlesim - Sprint 1)
Luego de estos comandos, se ha preparado un archivo `launch` que levanta simultáneamente el simulador (`turtlesim_node`) y un nodo principal de dibujo (`writer_node`). En la misma terminal donde se realizó el paso anterior, ejecuta:

```bash
ros2 launch g15_prii3_turtlesim launch.py
```

**Resultado esperado:**
1. Se abrirá la ventana azul del simulador *Turtlesim*.
2. La terminal mostrará los *logs* (mensajes informativos) indicando el progreso.
3. La tortuga se moverá trazando el número "1" y, a continuación, el número "5".

**Pausa, reanudación y reinicio:**
- Es posible pausar, reanudar y reiniciar la simulación ejecutando los siguientes comandos en una nueva terminal:

```bash
# Para pausar la simulación
ros2 service call /control_dibujo std_srvs/srv/SetBool "{data: false}"

# Para reanudar la simulación
ros2 service call /control_dibujo std_srvs/srv/SetBool "{data: true}"

# Para reiniciar la simulación
ros2 service call /reiniciar_dibujo std_srvs/srv/Trigger {}

```
### 5. Ejecución en Simulación 3D (Gazebo y RViz - Sprint 2)
En este Sprint 2, hemos dado el salto del entorno 2D a la simulación física en 3D. Además de Gazebo, utilizamos la herramienta **RViz** para visualizar en tiempo real los datos del sensor LiDAR y monitorizar el sistema de evasión de colisiones.

Para ejecutar la simulación completa, abre dos terminales nuevas (recuerda ejecutar el comando `source install/setup.bash` en ambas):

**Terminal 1: Iniciar y Configurar RViz**
Carga la interfaz gráfica ejecutando:
```bash
ros2 run rviz2 rviz2 --ros-args -p use_sim_time:=true 
```

**Configuración inicial (solo la primera vez):**
1. En el panel izquierdo, establece el **Fixed Frame** en `odom`.
2. Haz clic en el botón **Add** (abajo a la izquierda) -> selecciona **By display type** -> **Odometry**. En su apartado **Topic**, escribe `/odom`.
3. Para que no se borre el rastro del dibujo a medida que avanza, cambia el valor de **Keep** a `10000`.
4. Desmarca la casilla **Covariance** (para que las marcas de error no tapen toda la pantalla).
5. En los ajustes de visualización (Shape), pon **Head Length** en `0.05` y **Head Radius** en `0.03`.
6. Para no tener que repetir este proceso, guarda la configuración en el menú superior yendo a **File → Save Config As...** (puedes guardarlo como `dibujo.rviz`).

**Terminal 2: Lanzar Entorno Virtual y Controladores**
Gracias al nuevo archivo de lanzamiento integrado, este comando despliega simultáneamente el simulador Gazebo, el nodo de dibujo y el sistema de seguridad anticolisiones:
```bash
# Exportar el modelo del robot (Waffle)
export TURTLEBOT3_MODEL=waffle

# Lanzar simulación y nodos de control
ros2 launch g15_prii3_move_turtlebot launch.py
```
*(Se abrirá Gazebo y el robot comenzará a trazar los números).*

**Terminal 3: Prueba del Sistema Anticolisiones (LiDAR)**
Para verificar el funcionamiento del nodo `collision_avoidance`, en lugar de hacerlo gráficamente, podemos inyectar un obstáculo directamente en la trayectoria usando la terminal:

1. **Aparecer el obstáculo (El robot debe detenerse):**
```bash
# Asegúrate de estar ejecutando esto desde la raíz del workspace (PRII3-G15)
ros2 run gazebo_ros spawn_entity.py -entity cubo -file src/sprints_anteriores/sprint2/g15_prii3_move_turtlebot/models/cubo.sdf -x -1.0 -y -0.8 -z 0.0
```
*En RViz observarás cómo el láser detecta la silueta del cubo. Al estar a menos de 0.5m en el cono frontal, el robot se detendrá de forma segura.*

2. **Eliminar el obstáculo (El robot debe reanudar):**
```bash
ros2 service call /delete_entity gazebo_msgs/srv/DeleteEntity "{name: 'cubo'}"
```
*El cubo se eliminará del entorno de Gazebo y el robot reanudará su trazo automáticamente.*

### 6. Navegación Autónoma y ArUco en Simulación (Gazebo + Nav2 - Sprint 3)
Por defecto, el lanzamiento de navegación ejecuta el flujo autónomo (`autonomous_navigation` + detector ArUco) sobre el mapa `mapa_f1l3.yaml`:

```bash
export TURTLEBOT3_MODEL=waffle
ros2 launch g15_prii3_nav_turtlebot launch.py
```

- **Flujo por defecto (`autonomous_navigation`):** Establece la pose inicial, espera a Nav2, navega hacia la puerta del laboratorio, lee el ID del ArUco y, según ese ID, busca las coordenadas destino configuradas en el código para enviar el robot hacia allí con Nav2.
- **Probar `predefined_nav` en simulación:** Si se desea probar la navegación directa a coordenadas predefinidas en simulación, abre `src/sprints_anteriores/sprint3/g15_prii3_nav_turtlebot/launch/launch.py`, **comenta** el nodo de `autonomous_navigation` (y su entrada en `LaunchDescription`), **descomenta** el bloque de `predefined_nav` (y su entrada en `LaunchDescription`), recompila con `colcon build --packages-select g15_prii3_nav_turtlebot` y vuelve a ejecutar `ros2 launch g15_prii3_nav_turtlebot launch.py`.

### 7. Eurobot: Odometría y Visual Servoing (Sprint 4)
Todo el Sprint 4 se lanza con un único fichero, `sprint4.launch.py`, eligiendo el **entorno** y el **modo**:

```bash
ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=<sim|fisico> modo:=<odom|vision>
```

#### 7.1 Simulación (Gazebo)
Con la terminal preparada (ver [Preparación de la Terminal](#preparación-de-la-terminal)):

* **PBI 4.2: navegación por odometría (`modo:=odom`):** abre Gazebo (`eurobot_world.launch.py`), a los 6 s lanza Nav2 + RViz (`navigation.launch.py` con `eurobot.yaml`) y a los 16 s arranca `autonomous_odom`:

  ```bash
  ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=sim modo:=odom
  ```
  **Resultado esperado:** el robot recorre centro → 20 → 21 → 22 → 23 → centro y en la terminal aparece `Objetivo alcanzado` en cada punto.

* **PBI 4.3: navegación por visión (`modo:=vision`):** abre Gazebo con el ArUco `57` encima del robot (`aruco:=57`) y a los 10 s arranca `visual_servoing`, que lee la imagen de la **cámara cenital** (`/overhead_camera/image_raw`):

  ```bash
  ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=sim modo:=vision
  ```
  **Resultado esperado:** mensajes `20: error ... px, rumbo ... deg`, luego `Llegó a 20`, `Llegó a 21`… hasta `Ruta completa: de vuelta en el centro`.

* **PBI 4.1: detector ArUco (opcional en simulación):** añadiendo `detector:=true` al modo `vision` se lanza también `aruco_detector`, que publica cada marcador en su topic. Para comprobarlo, en otra terminal:

  ```bash
  ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=sim modo:=vision detector:=true
  ros2 topic list | grep aruco
  ros2 topic echo /overhead_camera/aruco_20
  ```

**Si el robot no se mueve en el modo `odom`:** a veces Nav2 se queda a medio arrancar al cargar Gazebo y RViz a la vez (en el log aparece `failed to send response to /planner_server/change_state (timeout)` y nunca sale `Managed nodes are active`). Cierra con `Ctrl + C`, limpia y vuelve a lanzar:

```bash
pkill -f gzserver; pkill -f gzclient; ros2 daemon stop
ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=sim modo:=odom
```

*(Si en vuestro PC Gazebo tarda más de lo previsto, ajustad los `period` de `TimerAction` dentro de `sprint4.launch.py` y recompilad el paquete).*

#### 7.2 Robot físico (JetBot del laboratorio)
Todo se ejecuta **en el JetBot**, con `ROS_DOMAIN_ID=28`. Todos los topics del robot quedan bajo `/robot15` para no interferir con los robots de otros grupos.

```bash
cd ~/PRII3-G15
source /opt/ros/humble/setup.bash
export ROS_DOMAIN_ID=28
colcon build --packages-select g15_prii3_sprint4
source install/setup.bash
```

* **PBI 4.2: navegación por odometría:** lanza el driver + EKF, el mapa, la TF fija `map -> odom`, Nav2 bajo `/robot15` y, a los 15 s, `autonomous_odom`. El robot debe empezar en el centro del tablero mirando hacia +X (o indicar su pose con `x`, `y`, `yaw`):

  ```bash
  ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=fisico modo:=odom
  # Pose inicial distinta (metros y radianes):
  ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=fisico modo:=odom x:=1.5 y:=1.0 yaw:=0.0
  ```

* **PBI 4.3: navegación por visión:** lanza el driver + EKF y `visual_servoing` bajo `/robot15` (publica en `/robot15/cmd_vel`). Si la imagen de la cámara cenital del laboratorio no está en `/overhead_camera/image_raw`, se indica con `camara`:

  ```bash
  ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=fisico modo:=vision
  # Otro topic de imagen:
  ros2 launch g15_prii3_sprint4 sprint4.launch.py entorno:=fisico modo:=vision camara:=/image_raw
  ```

* **PBI 4.1: detector ArUco** (en el PC con la cámara cenital):

  ```bash
  ros2 run g15_prii3_sprint4 aruco_detector -c /image_raw -r
  ```

**Comprobaciones (en otra terminal del JetBot):**

```bash
ros2 action list | grep robot15        # modo odom: /robot15/navigate_to_pose
ros2 topic info /robot15/cmd_vel       # publicador: nuestro nodo; suscriptor: jetbot
ros2 topic info /cmd_vel               # NO debe aparecer ningún nodo nuestro
```

**RViz con el robot físico:** como la TF también está bajo el namespace, hay que redirigirla:

```bash
rviz2 -d install/g15_prii3_sprint4/share/g15_prii3_sprint4/config/eurobot_nav.rviz \
  --ros-args -r /tf:=/robot15/tf -r /tf_static:=/robot15/tf_static
```

### 8. Cierre y Detención
Para detener la ejecución de manera segura:
1. Ve a la terminal donde ejecutaste el comando `ros2 launch ...` (en el Sprint 2, la **Terminal 2**).
2. Presiona **`Ctrl + C`** para detener los nodos y la simulación de forma limpia (el bloque *Graceful Shutdown* detiene los motores antes de cerrar).
3. En los casos donde hayas abierto ventanas independientes en otra terminal (como **RViz en el Sprint 2**), repite **`Ctrl + C`** en esa terminal para cerrarla.

---

