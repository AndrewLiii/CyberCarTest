#!/usr/bin/env python
import rospy
from dbw_fca_msgs.msg import ThrottleCmd, BrakeCmd, WheelSpeedReport

class TwoMeterTest:
    def __init__(self):
        rospy.init_node('two_meter_test_node')
        
        # Trackers
        self.current_speed = 0.0 # meters per second
        self.distance_traveled = 0.0
        self.last_time = rospy.get_time()
        
        # Publishers & Subscribers
        self.throttle_pub = rospy.Publisher('/vehicle/throttle_cmd', ThrottleCmd, queue_size=1)
        self.brake_pub = rospy.Publisher('/vehicle/brake_cmd', BrakeCmd, queue_size=1)
        
        # Listen to the car's wheel speed sensors
        rospy.Subscriber('/vehicle/wheel_speed_report', WheelSpeedReport, self.speed_callback)
        
        # 50Hz Loop rate for Dataspeed safety heartbeat
        self.rate = rospy.Rate(50)

    def speed_callback(self, msg):
        # Average the speed of the two rear wheels (converted from kph to m/s if necessary)
        # Dataspeed usually reports this in rad/s or m/s depending on your firmware version.
        # Assuming msg.rear_left and msg.rear_right are in m/s:
        self.current_speed = (msg.rear_left + msg.rear_right) / 2.0

    def run(self):
        rospy.loginfo("Waiting for valid time...")
        while rospy.get_time() == 0:
            pass
        self.last_time = rospy.get_time()
        
        rospy.loginfo("Target: Move 2 Meters. Awaiting DBW system engagement...")

        while not rospy.is_shutdown():
            # 1. Calculate how much distance was covered since the last loop iteration
            now = rospy.get_time()
            dt = now - self.last_time
            self.last_time = now
            
            # Distance = Speed * Time
            self.distance_traveled += self.current_speed * dt
            
            # Log progress to terminal
            rospy.loginfo_throttle(0.5, f"Distance traveled: {self.distance_traveled:.2f} / 2.00 meters")

            # 2. Define our command structures
            throttle_msg = ThrottleCmd()
            throttle_msg.pedal_cmd_type = ThrottleCmd.CMD_PEDAL
            throttle_msg.enable = True
            
            brake_msg = BrakeCmd()
            brake_msg.pedal_cmd_type = BrakeCmd.CMD_PEDAL
            brake_msg.enable = True

            # 3. THE CONTROL LOGIC
            if self.distance_traveled < 2.0:
                # --- PHASE 1: CREEP FORWARD ---
                throttle_msg.pedal_cmd = 0.12  # Very gentle 12% throttle to crawl forward
                brake_msg.pedal_cmd = 0.0      # Brakes completely off
            else:
                # --- PHASE 2: TARGET REACHED! SLAM BRAKES ---
                throttle_msg.pedal_cmd = 0.0   # Gas off
                brake_msg.pedal_cmd = 0.50     # Apply 50% solid braking pressure
                rospy.loginfo_once("2 Meters reached! Applying brakes.")

            # 4. Continuously publish to satisfy the 100ms safety timeout
            self.throttle_pub.publish(throttle_msg)
            self.brake_pub.publish(brake_msg)
            
            self.rate.sleep()

if __name__ == '__main__':
    try:
        tester = TwoMeterTest()
        tester.run()
    except rospy.ROSInterruptException:
        pass