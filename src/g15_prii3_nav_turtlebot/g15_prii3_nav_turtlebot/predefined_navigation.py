#!/usr/bin/env python3
import math
import rclpy
from geometry_msgs.msg import PoseStamped
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from rclpy.node import Node


class PredefinedNavigation(Node):
    def __init__(self):
        super().__init__('predefined_navigation')

        for name, val in [
            ('initial_x', -2.06), ('initial_y', -11.79), ('initial_yaw', 0.0),
            ('goal_x', 0.52), ('goal_y', -0.12), ('goal_yaw', 1.377),
        ]:
            self.declare_parameter(name, val)

        self.navigator = BasicNavigator()
        self.goal_sent = False
        self.timer = self.create_timer(0.5, self.step)

    def _pose(self, x: float, y: float, yaw: float) -> PoseStamped:
        msg = PoseStamped()
        msg.header.frame_id = 'map'
        msg.header.stamp = self.navigator.get_clock().now().to_msg()
        msg.pose.position.x, msg.pose.position.y = float(x), float(y)
        msg.pose.orientation.z = math.sin(yaw / 2.0)
        msg.pose.orientation.w = math.cos(yaw / 2.0)
        return msg

    def _param(self, name: str) -> float:
        return float(self.get_parameter(name).value)

    def step(self):
        if not self.goal_sent:
            init_pose = self._pose(
                self._param('initial_x'), self._param('initial_y'), self._param('initial_yaw')
            )
            self.navigator.setInitialPose(init_pose)
            self.navigator.waitUntilNav2Active()

            goal_pose = self._pose(
                self._param('goal_x'), self._param('goal_y'), self._param('goal_yaw')
            )
            self.get_logger().info(
                f"Enviando meta: ({goal_pose.pose.position.x:.2f}, {goal_pose.pose.position.y:.2f})"
            )
            self.navigator.goToPose(goal_pose)
            self.goal_sent = True
            return

        if self.navigator.isTaskComplete():
            ok = self.navigator.getResult() == TaskResult.SUCCEEDED
            log = self.get_logger().info if ok else self.get_logger().warn
            log('Llegada al punto predefinido completada' if ok else 'No se pudo alcanzar el punto predefinido')
            self.timer.cancel()


def main(args=None):
    rclpy.init(args=args)
    node = PredefinedNavigation()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.navigator.cancelTask()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
