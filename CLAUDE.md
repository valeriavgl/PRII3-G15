# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

UPV "Proyecto RII 3" (group G15): a ROS 2 colcon workspace of `ament_python` packages. A mobile robot first draws the number "15", then navigates autonomously with Nav2 using ArUco markers. Code, comments, logs, and commit messages are in Spanish; keep that convention.

The work was done in sprints, and each sprint lives in its own package rather than replacing the previous one:

| Sprint | Package(s) | Target |
|---|---|---|
| 1 | `g15_prii3_turtlesim` | turtlesim (2D) |
| 2 | `g15_prii3_move_turtlebot`, `g15_prii3_move_jetbot` | Gazebo TurtleBot3 Waffle / physical JetBot, LiDAR collision avoidance |
| 3 | `g15_prii3_nav_turtlebot`, `g15_prii3_nav_jetbot` | Nav2 + ArUco on map F1L3 (sim) / lab |
| Lab final | `NEW-G15/lab_jetbot` | Physical JetBot on the Eurobot board (robot runs ROS 2 **Humble**) |

`src/eurobot_gazebo-1/eurobot_gazebo` is the Eurobot simulation world (from the course). `src/f1l3_gazebo` only holds a README: download the course zip and unzip it into the workspace.

## Build & run

The main workspace targets Ubuntu 22.04 with ROS 2 **Humble**. `build/`, `install/`, and `log/` are gitignored but exist locally.

```bash
source /opt/ros/humble/setup.bash
colcon build                                   # or: colcon build --packages-select <pkg>
source install/setup.bash
export TURTLEBOT3_MODEL=waffle                 # required for any Gazebo/TurtleBot3 launch

ros2 launch g15_prii3_turtlesim launch.py      # Sprint 1
ros2 launch g15_prii3_move_turtlebot launch.py # Sprint 2 sim (Gazebo + draw_number + collision_avoidance)
ros2 launch g15_prii3_move_jetbot move_jetbot.launch.py   # Sprint 2 real robot
ros2 launch g15_prii3_nav_turtlebot launch.py  # Sprint 3 sim (Nav2 + aruco_detector + autonomous_navigation)
```

To switch the Sprint 3 launch to `predefined_nav`, comment or uncomment the node blocks in `src/g15_prii3_nav_turtlebot/launch/launch.py` and rebuild. The launch file has no argument for this.

To control the drawing nodes:
```bash
ros2 service call /control_dibujo std_srvs/srv/SetBool "{data: false}"   # pause (true = resume)
ros2 service call /reiniciar_dibujo std_srvs/srv/Trigger {}
```

To test collision avoidance in simulation, spawn `src/g15_prii3_move_turtlebot/models/cubo.sdf` with `gazebo_ros spawn_entity.py`, then remove it with `/delete_entity`.

### Lab JetBot (`NEW-G15/lab_jetbot`)
This package was copied from the robot (`~/g15_prii3_ws` / `/home/jetbot/NEW-G15/...` on the JetBot). It is not under `src/`, so the root `colcon build` does not pick it up. On the robot (Humble, despite `comandos.txt` saying jazzy): `source /opt/ros/humble/setup.bash`, `export ROS_DOMAIN_ID=28`, `colcon build --symlink-install`. `NEW-G15/lab_jetbot/comandos.txt` lists the full lab command sequence:
```bash
ros2 launch lab_jetbot jetbot15.launch.py      # driver + EKF only, under /robot15 (PBI 4.3)
ros2 launch lab_jetbot nav2_odom.launch.py     # jetbot15 driver + map_server + static map->odom TF + Nav2 (no AMCL), all under /robot15
ros2 run lab_jetbot aruco_detector -c /image_raw -r   # PC with overhead camera; no -a flag exists
ros2 run lab_jetbot predefined_nav_lab         # PBI 4.2: Nav2 + map + odometry, hard-coded targets
ros2 run lab_jetbot aruco_nav_lab              # PBI 4.3: visual servoing, needs the jetbot driver + aruco_detector, NOT Nav2
```

### Tests / lint
The only tests are the standard ament templates (`test_flake8`, `test_pep257`, `test_copyright`) in each package:
```bash
colcon test --packages-select <pkg> && colcon test-result --verbose
```

## Architecture

**Drawing nodes (Sprints 1–2).** `writer_node.py` / `draw_number.py` / `draw_number_node.py` own the ROS side. They publish `Twist` on `cmd_vel` at 10 Hz and expose the `control_dibujo` (SetBool) and `reiniciar_dibujo` (Trigger) services. The stroke geometry for each digit is kept separate, in `number_one.py` and `number_five.py`. `collision_avoidance.py` subscribes to `/scan`. When an obstacle is closer than 0.5 m in a 60° front cone, it pauses drawing by calling the **same `control_dibujo` service as a client**, and resumes the same way. Each package has its own copy of these files.

**Navigation (Sprint 3 / lab).** The core is `nav_struct.py`'s `Nav2ActionClient(Node)`. It wraps the `NavigateToPose` action client (`navegar_y_esperar(coords, grados)` blocks until the goal finishes). It also sets the initial pose by reading the robot's own ArUco (ID 57 for G15) from the overhead camera and publishing it to `/initialpose`. `predefined_nav_lab.py` (PBI 4.2) visits hard-coded Eurobot board coordinates through Nav2. It relies on the static map->odom TF from `nav2_odom.launch.py` for the start pose (there is no AMCL, so `/initialpose` is ignored).

`aruco_nav_lab.py` (PBI 4.3) does **not** use Nav2 or odometry. It is image-based visual servoing with a fixed camera: each cycle the error is computed in pixels (`u`, `v`) from the robot's ArUco 57 to the target ArUco, then a proportional heading/distance law publishes `/robot15/cmd_vel` directly (professor requires every robot under namespace `robot<group>`). The robot heading is the detector's `yaw` field, which is calibrated with `--offset-frente`. The board centre is the mean pixel of the 4 board markers. Known limitation (from course material): parallax, because the robot's marker sits about 16 cm above the floor, so the robot stops 10–19 cm short of each target.

**ArUco data contract.** `aruco_detector.py` publishes one topic per marker, `/overhead_camera/aruco_<ID>`, carrying a `std_msgs/String` JSON payload `{id, x, y, yaw, u, v}`. The navigation nodes `json.loads` that payload. The versions differ, so check which copy you are editing:
- `NEW-G15/lab_jetbot` (latest): `DICT_4X4_100`, String/JSON only, hard-coded `CALIB_PATH` pointing at the robot's filesystem, CLI flags parsed with argparse after `remove_ros_args`.
- `src/g15_prii3_nav_*`: tries both 4X4 and 5X5 dictionaries, publishes `PoseStamped` per marker plus an aggregate `/arucos` String and an annotated `/image_arucos`. The ROS parameters are documented in `paramtros codigo aruco.md`.
- `src/g15_prii3_nav_jetbot/nav_struct.py` uses the namespaced action `/robot15/navigate_to_pose`. The lab copy uses `/navigate_to_pose`.

`autonomous_navigation.py` (sim only) is a state machine `IR_PUERTA → LEER_ARUCO → IR_DESTINO` that maps a read marker ID to a destination.

Camera calibration (`calibracion_camara.yml`, with `cameraMatrix`/`distCoeffs`) comes from `camera/calibration/calibrate_camera.py`, which uses chessboard photos. Copies of it live in several packages. Maps: `mapa_f1l3`/`mapa_lab` (sim packages), `eurobot.yaml` (lab), and older ones in `mapas/`.

**Namespacing (professor requirement).** Every robot lives under `/robot<group>` (`/robot15`); the overhead camera topics `/overhead_camera/*` stay global (the lab's own `overhead_camera` node already publishes them on the shared domain). `jetbot15.launch.py` re-declares the nodes of `jetbot_pro_ros2/launch/jetbot.py` instead of including it, for two reasons. First, that file uses absolute names (`/wheel/odometry`, `/imu/data`, `/odom`, `/tf`) that ignore the namespace. Second, its calibration yaml is keyed `jetbot:` and would not match `/robot15/jetbot`, so it is loaded as a dict. TF is namespaced too (`/robot15/tf`), because Humble's `navigation_launch.py` remaps `/tf`→`tf`. RViz therefore needs `-r /tf:=/robot15/tf -r /tf_static:=/robot15/tf_static`. Nav2 is included with `namespace:=robot15` inside a `PushRosNamespace` group, and `nav_struct.py` targets `/robot15/navigate_to_pose`.

## Known pitfalls
- `src/g15_prii3_nav_jetbot` has no tracked `setup.py`, so colcon cannot build it as-is. Its launch file and calibration are inside the Python module directory.
- `g15_prii3_move_turtlebot/setup.py` declares `predefined_navigation` / `autonomous_navigation` entry points for modules that don't exist in that package.
- Logic is duplicated across sim/JetBot/lab packages. A fix in one copy is not reflected in the others.
- Remember the `--symlink-install` / rebuild requirement: without it, edits to Python files or launch files only take effect after `colcon build`.
