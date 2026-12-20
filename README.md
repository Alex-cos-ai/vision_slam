# D435i + RTAB-Map ROS 2 Humble 建图工作区

这个工作区提供 Intel RealSense D435i 的 RGB-D、IMU 和 RTAB-Map 建图启动包，适合先用手持相机熟悉视觉 SLAM，再迁移到 RoboCon 机器人平台。

## 当前配置

- ROS 2 Humble
- 相机：Intel RealSense D435i
- 彩色：640x480 @ 30 Hz
- 深度：848x480 @ 30 Hz
- IMU：加速度计 + 陀螺仪，通过 RealSense 驱动合并
- 深度对齐到彩色图
- 默认关闭点云，降低 CPU 和内存占用
- RTAB-Map RGB-D 视觉里程计、回环检测和建图
- 默认启动 RViz/RTAB-Map 可视化；无桌面或低配置设备可关闭

## 安装系统依赖

Ubuntu 22.04 + ROS 2 Humble：

```bash
sudo apt update
sudo apt install -y \
  ros-humble-librealsense2 \
  ros-humble-realsense2-camera \
  ros-humble-rtabmap-ros \
  ros-humble-imu-filter-madgwick \
  v4l-utils
```

安装 RealSense USB 和 IMU 权限规则：

```bash
sudo install -m 0644 udev/99-realsense-libusb.rules \
  /etc/udev/rules.d/99-realsense-libusb.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
```

执行完后重新插拔 D435i。规则文件覆盖 D435i 的 USB VID/PID `8086:0b3a`，并允许普通用户访问 IMU 的 IIO 节点。

## 构建工作区

在工作区根目录执行：

```bash
rosdep update
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

## 启动 D435i 建图

在工作区根目录执行：

```bash
source install/setup.bash
ros2 launch d435i_rtabmap_bringup d435i_rtabmap.launch.py
```

启动后先保持相机静止几秒，让 IMU 初始化，然后缓慢手持相机移动。让画面持续看到墙面、门框或其他纹理，并尽量减少快速旋转和运动模糊。

### 不启动可视化

```bash
source install/setup.bash
ros2 launch d435i_rtabmap_bringup d435i_rtabmap.launch.py \
  start_viz:=false
```

### 指定地图数据库

```bash
source install/setup.bash
ros2 launch d435i_rtabmap_bringup d435i_rtabmap.launch.py \
  database_path:=$PWD/maps/d435i_rtabmap.db
```

数据库会持续写入，结束建图时在启动终端按 `Ctrl-C`，再复制或备份该 `.db` 文件。再次启动时会继续使用已有数据库；需要从零开始建图时，先手动删除对应的 `.db` 文件。

## 启动后的检查

```bash
source install/setup.bash
ros2 topic list | grep -E 'camera|imu|odom|scan'
ros2 topic hz /camera/color/image_raw
ros2 topic hz /camera/aligned_depth_to_color/image_raw
ros2 topic hz /camera/imu
ros2 topic hz /odom
ros2 topic echo /tf --once
```

正常情况下应看到 RGB、对齐深度、IMU、`/odom` 和 `map -> odom -> camera_link` TF 数据。

## 常见问题

- 如果 IMU 话题停止发布，可以尝试 `unite_imu_method:=1`。
- 如果 CPU 或内存占用高，保持点云关闭、使用 `start_viz:=false`，并把分辨率或帧率调低。
- 如果建图漂移严重，先降低手持速度，保持画面中有足够纹理，并避免纯白墙面、玻璃和强反光。
- 如果相机无法打开，先检查 USB 3.0 连接、`lsusb -d 8086:0b3a` 和设备权限。
- 如果系统安装了 MVS SDK，可能会覆盖系统 `libusb`。本项目的 launch 文件会为 ROS 子进程自动清理 `/opt/MVS` 并优先使用系统 `libusb`。

## Git 中的内容

`build/`、`install/`、`log/`、运行日志、RTAB-Map 数据库和可视化导出文件属于本机运行产物，已由 `.gitignore` 排除。`maps/.gitkeep` 仅用于保留地图目录。
