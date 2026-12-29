from motor_Ctrl import set_motor
from kinematics import inverse_kinematics
import time

class Leg:

    def __init__(self, driver, hip, knee, ankle, is_right_side = False):
        self.driver = driver
        self.hip = hip
        self.knee = knee
        self.ankle = ankle
        self.is_right_side = is_right_side
        
        # neutal positon with hip and knee straight and ankle perpendicular
        self.current_x = 110
        self.current_y = 0
        self.current_z = -120

    def move_leg(self, h, k, a):
        right_hip_trim = 0
        right_knee_trim = -40
        right_ankle_trim = -40 #40 before
        
        left_hip_trim = 10
        left_knee_trim = -10
        left_ankle_trim = -25 #40 before

        if self.is_right_side:
            h = (90 - h) + right_hip_trim
            k = (90 - k) + right_knee_trim
            a = -a + right_ankle_trim
        else:
            h = 110 - h + left_hip_trim
            k = (90 - k) + left_knee_trim 
            a = -a + left_ankle_trim
        
        # clamp
        h = max(0, min(180, h))
        k = max(0, min(180, k))
        a = max(0, min(180, a))

        set_motor(self.driver, self.hip, h)
        set_motor(self.driver, self.knee, k)
        set_motor(self.driver, self.ankle, a)

    def move_to(self, x, y, z):
        if self.is_right_side:
            y = -y
        h, k, a = inverse_kinematics(x, y, z)
        self.move_leg(h, k, a)
        
    def move_smooth(self, target_x, target_y, target_z, steps=10, delay=0.02):
        # Calc how far need to move on each axis per step
        step_x = (target_x - self.current_x) / steps
        step_y = (target_y - self.current_y) / steps
        step_z = (target_z - self.current_z) / steps

        # Do movement
        for i in range(1, steps + 1):
            next_x = self.current_x + (step_x * i)
            next_y = self.current_y + (step_y * i)
            next_z = self.current_z + (step_z * i)

            self.move_to(next_x, next_y, next_z)
            time.sleep(delay)

        # Update leg to new pos
        self.current_x = target_x
        self.current_y = target_y
        self.current_z = target_z

