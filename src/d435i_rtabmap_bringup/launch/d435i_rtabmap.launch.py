import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _child_env():
    # The host has an unrelated MVS SDK that exports an incompatible libusb.
    # Keep ROS system libraries while preventing that SDK from overriding libusb.
    ld_library_path = os.environ.get('LD_LIBRARY_PATH', '')
    clean_paths = [
        path for path in ld_library_path.split(':')
        if path and not path.startswith('/opt/MVS')
    ]
    existing_preload = os.environ.get('LD_PRELOAD', '')
    preload_paths = ['/lib/x86_64-linux-gnu/libusb-1.0.so.0']
    if existing_preload:
        preload_paths.append(existing_preload)
    return {
        'LD_LIBRARY_PATH': ':'.join(clean_paths),
        'LD_PRELOAD': ':'.join(preload_paths),
    }


def generate_launch_description():
    color_profile = LaunchConfiguration('color_profile')
    depth_profile = LaunchConfiguration('depth_profile')
    unite_imu_method = LaunchConfiguration('unite_imu_method')
    database_path = LaunchConfiguration('database_path')
    start_viz = LaunchConfiguration('start_viz')
    wait_imu_to_init = LaunchConfiguration('wait_imu_to_init')
    child_env = _child_env()

    rtabmap_parameters = [{
        'frame_id': 'camera_link',
        'subscribe_depth': True,
        'subscribe_odom_info': True,
        'approx_sync': False,
        'wait_imu_to_init': wait_imu_to_init,
        'qos': 1,
        'qos_image': 1,
        'database_path': database_path,
        'publish_tf': True,
    }]

    image_remappings = [
        ('imu', '/imu/data'),
        ('rgb/image', '/camera/color/image_raw'),
        ('rgb/camera_info', '/camera/color/camera_info'),
        ('depth/image', '/camera/aligned_depth_to_color/image_raw'),
    ]

    return LaunchDescription([
        DeclareLaunchArgument(
            'color_profile', default_value='640x480x30',
            description='D435i color profile'),
        DeclareLaunchArgument(
            'depth_profile', default_value='848x480x30',
            description='D435i depth profile'),
        DeclareLaunchArgument(
            'unite_imu_method', default_value='2',
            description='0 none, 1 copy, 2 linear interpolation'),
        DeclareLaunchArgument(
            'database_path',
            default_value=os.path.expanduser('~/.ros/d435i_rtabmap.db'),
            description='RTAB-Map database file'),
        DeclareLaunchArgument(
            'start_viz', default_value='true',
            description='Start RTAB-Map visualization'),
        DeclareLaunchArgument(
            'wait_imu_to_init', default_value='true',
            description='Wait for IMU initialization before odometry'),

        Node(
            package='realsense2_camera',
            executable='realsense2_camera_node',
            name='camera',
            namespace='',
            output='screen',
            additional_env=child_env,
            parameters=[{
                'enable_color': True,
                'enable_depth': True,
                'enable_gyro': True,
                'enable_accel': True,
                'unite_imu_method': unite_imu_method,
                'align_depth.enable': True,
                'enable_sync': True,
                'rgb_camera.color_profile': color_profile,
                'depth_module.depth_profile': depth_profile,
                'depth_module.emitter_enabled': 1,
                'pointcloud.enable': False,
            }],
        ),

        Node(
            package='imu_filter_madgwick',
            executable='imu_filter_madgwick_node',
            name='imu_filter_madgwick',
            output='screen',
            additional_env=child_env,
            parameters=[{
                'use_mag': False,
                'world_frame': 'enu',
                'publish_tf': False,
            }],
            remappings=[('imu/data_raw', '/camera/imu')],
        ),

        Node(
            package='rtabmap_odom',
            executable='rgbd_odometry',
            name='rgbd_odometry',
            output='screen',
            additional_env=child_env,
            parameters=rtabmap_parameters,
            remappings=image_remappings,
        ),

        Node(
            package='rtabmap_slam',
            executable='rtabmap',
            name='rtabmap',
            output='screen',
            additional_env=child_env,
            parameters=rtabmap_parameters,
            remappings=image_remappings,
        ),

        Node(
            package='rtabmap_viz',
            executable='rtabmap_viz',
            name='rtabmap_viz',
            output='screen',
            condition=IfCondition(start_viz),
            additional_env=child_env,
            parameters=rtabmap_parameters,
            remappings=image_remappings,
        ),
    ])
