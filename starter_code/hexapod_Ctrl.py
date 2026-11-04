from machine import UART, Pin
from leg_Ctrl import Leg
from motor_Ctrl import driver_left, driver_right
import time
import math
import machine
import network
import socket
from imu import MPU6050

class Hexapod:

    def __init__(self):
        # Setting which leg with which motors goes:
        self.legs = [Leg(driver_right, 0, 1, 2, is_right_side = True),    # 0 -> Back right
                     Leg(driver_right, 4, 5, 6, is_right_side = True),    # 1 -> Middle right
                     Leg(driver_right, 8, 9, 10, is_right_side = True),   # 2 -> Front right
                     Leg(driver_left, 13, 14, 15),                        # 3 -> Back left
                     Leg(driver_left, 11, 10, 9),                         # 4 -> Middle left
                     Leg(driver_left, 7, 6, 5)]                           # 5 -> Front left
        
        #For tripod gait:
        self.team_A = [5, 3, 1] #Front left, Back left, Middle right
        self.team_B = [4, 2, 0] #Front right, Back right, Middle left
        
        # --- For gyroscope --- #
        try:
            self.gyro_i2c = machine.I2C(1, sda=machine.Pin(14), scl=machine.Pin(15), freq=400000)
            self.mpu = MPU6050(self.gyro_i2c)
            self.has_gyro = True
            print("Inner Ear: ONLINE (Library Mode)")
        except Exception as e:
            self.has_gyro = False
            print("Inner Ear: OFFLINE (Check wiring!)")
            
        self.led = machine.Pin("LED", machine.Pin.OUT) 
        self.led.value(0) 
        self.posture_z = [-100, -100, -100, -100, -100, -100]
        
        # --- Filter Memory ---
        self.pitch_history = [0, 0, 0, 0, 0]
        self.roll_history = [0, 0, 0, 0, 0]
            
    # ----------------------
    # Synch for smooth move move
    # ----------------------
    
    def sync_move(self, leg_targets, steps = 10, delay = 0.01):
        # Save start position:
        start_pos = {}
        for i in leg_targets.keys():
            start_pos[i] = (self.legs[i].current_x, self.legs[i].current_y, self.legs[i].current_z) 
        
        # Movements for all legs together:
        for step in range(1, steps + 1):
            for i, target in leg_targets.items():
                leg = self.legs[i]
                start_x, start_y, start_z = start_pos[i]
                target_x, target_y, target_z = target
                
                #Calc movement:
                cur_x = start_x + (target_x - start_x) * (step / steps)
                cur_y = start_y + (target_y - start_y) * (step / steps)
                cur_z = start_z + (target_z - start_z) * (step / steps)
                
                leg.move_to(cur_x, cur_y, cur_z)
            time.sleep(delay)
        
        #Update:
        for i, target in leg_targets.items():
            self.legs[i].current_x = target[0]
            self.legs[i].current_y = target[1]
            self.legs[i].current_z = target[2]

    # ----------------------
    # Basic movements
    # ----------------------

    # Neutral position
    def neutral(self):
        targets = {}
        for i in range(6):
            targets[i] = (110, 0, -120) ##110, 0, -150
        self.sync_move(targets, steps = 20, delay = 0.02)
    
    def sleep_pose(self):
        print("Entering Sleep Mode...")
        targets = {}
        for i in range(6):
            targets[i] = (120, 0, -80) 
        self.sync_move(targets, steps = 30, delay = 0.03)
        
    # Walking gait
    def tripod_step(self):
        
        #Walking params:
        x_stance = 110   # Keeps the leg  away from the body
        y_fwd = -15      # Swings the leg forward
        y_bwd = 15       # Pushes the leg backward
        z_up = -10       # Lifts the leg  into the air
        z_down = -130    # Pushes the leg into the floor
        
        # --- Phase 1: LIFT & SWING  ---
        targets = {}
        for i in self.team_A: targets[i] = (x_stance, y_bwd, z_down)
        for i in self.team_B: targets[i] = (x_stance, y_fwd, z_up)
        self.sync_move(targets, steps = 10, delay = 0.01)

        # --- Phase 2:  DOWN ---
        targets = {}
        for i in self.team_A: targets[i] = (x_stance, y_bwd, z_down)
        for i in self.team_B: targets[i] = (x_stance, y_fwd, z_down)
        self.sync_move(targets, steps = 10, delay = 0.01)

        # --- Phase 3: PUSH BACK ---
        targets = {}
        for i in self.team_A: targets[i] = (x_stance, y_fwd, z_up)
        for i in self.team_B: targets[i] = (x_stance, y_bwd, z_down)
        self.sync_move(targets, steps = 10, delay = 0.01)

        # --- Phase 4: WAIT ---
        targets = {}
        for i in self.team_A: targets[i] = (x_stance, y_fwd, z_down)
        for i in self.team_B: targets[i] = (x_stance, y_bwd, z_down)
        self.sync_move(targets, steps = 10, delay = 0.01)
        
        time.sleep(0.2)
        
    def walk_forward(self, steps = 3):
        for _ in range(steps):
            self.tripod_step()
            
    # Rotate (for when obstacle detetcted)
    def turn_right_step(self):
        # Walking params:
        x_stance = 110
        z_up = -30
        z_down = -150
        stride = 20
        left_side = [3, 4, 5]
        
        # --- Phase 1: Team A Swings, Team B Pushes ---
        targets = {}
        for i in self.team_A:
            y_reach = stride if i in left_side else -stride
            targets[i] = (x_stance, y_reach, z_up)
        for i in self.team_B:
            y_push = -stride if i in left_side else stride
            targets[i] = (x_stance, y_push, z_down)
        self.sync_move(targets, steps = 10, delay=0.01)

        # --- Phase 2: Team A Down ---
        targets = {}
        for i in self.team_A:
            y_reach = stride if i in left_side else -stride
            targets[i] = (x_stance, y_reach, z_down)
        for i in self.team_B:
            y_push = -stride if i in left_side else stride
            targets[i] = (x_stance, y_push, z_down)
        self.sync_move(targets, steps = 10, delay=0.01)

        # --- Phase 3: Team B Swings, Team A Pushes ---
        targets = {}
        for i in self.team_A:
            y_push = -stride if i in left_side else stride
            targets[i] = (x_stance, y_push, z_down)
        for i in self.team_B:
            y_reach = stride if i in left_side else -stride
            targets[i] = (x_stance, y_reach, z_up)
        self.sync_move(targets, steps = 10, delay=0.01)

        # --- Phase 4: Team B Down ---
        targets = {}
        for i in self.team_A:
            y_push = -stride if i in left_side else stride
            targets[i] = (x_stance, y_push, z_down)
        for i in self.team_B:
            y_reach = stride if i in left_side else -stride
            targets[i] = (x_stance, y_reach, z_down)
        self.sync_move(targets, steps =  10, delay=0.01)
        
        time.sleep(0.2)

    def spin_right(self, steps = 5):
        for _ in range(steps):
            self.turn_right_step()
            
    def tripod_step_backward(self):
        # Walking params:
        x_stance = 110   
        y_fwd = -15      
        y_bwd = 15       
        z_up = -30       
        z_down = -150    
        
        # --- Phase 1: LIFT & SWING BACKWARD ---
        targets = {}
        for i in self.team_A: targets[i] = (x_stance, y_fwd, z_down)
        for i in self.team_B: targets[i] = (x_stance, y_bwd, z_up)
        self.sync_move(targets, steps = 10, delay = 0.01)

        # --- Phase 2: DOWN ---
        targets = {}
        for i in self.team_A: targets[i] = (x_stance, y_fwd, z_down)
        for i in self.team_B: targets[i] = (x_stance, y_bwd, z_down)
        self.sync_move(targets, steps = 10, delay = 0.01)

        # --- Phase 3: PUSH FORWARD  ---
        targets = {}
        for i in self.team_A: targets[i] = (x_stance, y_bwd, z_up)
        for i in self.team_B: targets[i] = (x_stance, y_fwd, z_down)
        self.sync_move(targets, steps = 10, delay = 0.01)

        # --- Phase 4: WAIT ---
        targets = {}
        for i in self.team_A: targets[i] = (x_stance, y_bwd, z_down)
        for i in self.team_B: targets[i] = (x_stance, y_fwd, z_down)
        self.sync_move(targets, steps = 10, delay = 0.01)
        
        time.sleep(0.2)

    def turn_left_step(self):
        # Walking params:
        x_stance = 110
        z_up = -30
        z_down = -150
        stride = 20
        left_side = [3, 4, 5]
        
        # --- Phase 1: Team A Swings, Team B Pushes ---
        targets = {}
        for i in self.team_A:
            y_reach = -stride if i in left_side else stride
            targets[i] = (x_stance, y_reach, z_up)
        for i in self.team_B:
            y_push = stride if i in left_side else -stride
            targets[i] = (x_stance, y_push, z_down)
        self.sync_move(targets, steps=10, delay=0.01)

        # --- Phase 2: Team A Down ---
        targets = {}
        for i in self.team_A:
            y_reach = -stride if i in left_side else stride
            targets[i] = (x_stance, y_reach, z_down)
        for i in self.team_B:
            y_push = stride if i in left_side else -stride
            targets[i] = (x_stance, y_push, z_down)
        self.sync_move(targets, steps=10, delay=0.01)

        # --- Phase 3: Team B Swings, Team A Pushes ---
        targets = {}
        for i in self.team_A:
            y_push = stride if i in left_side else -stride
            targets[i] = (x_stance, y_push, z_down)
        for i in self.team_B:
            y_reach = -stride if i in left_side else stride
            targets[i] = (x_stance, y_reach, z_up)
        self.sync_move(targets, steps=10, delay=0.01)

        # --- Phase 4: Team B Down ---
        targets = {}
        for i in self.team_A:
            y_push = stride if i in left_side else -stride
            targets[i] = (x_stance, y_push, z_down)
        for i in self.team_B:
            y_reach = -stride if i in left_side else stride
            targets[i] = (x_stance, y_reach, z_down)
        self.sync_move(targets, steps=10, delay=0.01)
        
        time.sleep(0.2)
        
        
    def crab_dance(self):
        print("Initiating CRAB DANCE...")
        base_z = -120
        
        t = {}
        # Plant front and back legs
        for i in [0, 2, 3, 5]: 
            t[i] = (110, 0, base_z)
        
        # Lift middle legs (1 and 4) up
        t[1] = (130, 0, 0) 
        t[4] = (130, 0, 0) 
        self.sync_move(t, steps=15, delay=0.01)
        
        def side_step(direction):
            # direction: 1 for right, -1 for left
            z_up = -80
            z_down = base_z
            
            if direction == 1:
                lead, trail = [0, 2], [3, 5] 
            else:
                lead, trail = [3, 5], [0, 2]                 
            t2 = {1: t[1], 4: t[4]} 
            for i in lead: t2[i] = (140, 0, z_up)
            for i in trail: t2[i] = (80, 0, z_down)
            self.sync_move(t2, steps=8, delay=0.01)
            
            # Phase 2: Drop lead legs
            for i in lead: t2[i] = (140, 0, z_down)
            self.sync_move(t2, steps=8, delay=0.01)
            
            # Phase 3: Lift trail legs, lead legs pull body
            for i in trail: t2[i] = (110, 0, z_up)
            for i in lead: t2[i] = (110, 0, z_down)
            self.sync_move(t2, steps=8, delay=0.01)
            
            # Phase 4: Drop trail legs
            for i in trail: t2[i] = (110, 0, z_down)
            self.sync_move(t2, steps=8, delay=0.01)

        side_step(1)
        side_step(1)
        side_step(-1)
        side_step(-1)
        
        self.neutral()
        
    # ----------------------
    # Active Balance (Integral Gyro Control)
    # ----------------------
    # --- Gyros Sensor (Smoothed) ---
    def get_tilt(self):
        if not self.has_gyro: return 0, 0
        try:
            x = self.mpu.accel.x
            y = self.mpu.accel.y
            z = self.mpu.accel.z

            if z == 0: z = 0.0001 

            raw_roll = math.atan(x / z) * 57.3
            raw_pitch = math.atan(y / z) * 57.3
            
            # --- CALIBRATION OFFSETS ---
            pitch_offset = 0
            roll_offset = -5   
            
            calibrated_pitch = raw_pitch - pitch_offset
            calibrated_roll = raw_roll - roll_offset
            
            # --- MOVING AVERAGE FILTER ---
            self.pitch_history.pop(0)
            self.pitch_history.append(calibrated_pitch)
            self.roll_history.pop(0)
            self.roll_history.append(calibrated_roll)
            
            smooth_pitch = sum(self.pitch_history) / 5
            smooth_roll = sum(self.roll_history) / 5

            return int(smooth_pitch), int(smooth_roll)
        except Exception as e:
            return 0, 0
        
    def active_balance(self):
        if not hasattr(self, 'pitch_trim'):
            self.pitch_trim = 0.0
            self.roll_trim = 0.0
            
        base_z = -120 
        base_x = 110
        pitch, roll = self.get_tilt()
                
        if abs(pitch) < 2: pitch = 0
        if abs(roll) < 2: roll = 0
        
        # Accumulate the error (Integral Control)
        self.pitch_trim -= pitch * 0.3 
        self.roll_trim += roll * 0.3 
        
        # Prevent the legs from extending or crouching too far 
        # and breaking the physical servos
        self.pitch_trim = max(-80, min(80, self.pitch_trim))
        self.roll_trim = max(-80, min(80, self.roll_trim))

        targets = {}
        # Calculate the Z heights for all 6 legs
        z0 = base_z - self.pitch_trim - self.roll_trim   # BR
        z1 = base_z                   - self.roll_trim   # MR
        z2 = base_z + self.pitch_trim - self.roll_trim   # FR
        z3 = base_z - self.pitch_trim + self.roll_trim   # BL
        z4 = base_z                   + self.roll_trim   # ML
        z5 = base_z + self.pitch_trim + self.roll_trim   # FL
        
        def splay(z):
            return base_x + max(0, z - base_z) * 0.6  # 0.6 is the splay multiplier

        targets[0] = (splay(z0), 0, z0)
        targets[1] = (splay(z1), 0, z1)
        targets[2] = (splay(z2), 0, z2)
        targets[3] = (splay(z3), 0, z3)
        targets[4] = (splay(z4), 0, z4)
        targets[5] = (splay(z5), 0, z5)
        
        self.sync_move(targets, steps=2, delay=0.005)
        
    # ----------------------
    # Modes
    # ----------------------
    def calibration_test(self):
        leg = self.legs[5]

        print("1. Centering all servos to 90 degrees...")
        leg.move_leg(0, 0, -90)
        time.sleep(4)

        print("2. Testing Hip...")
        leg.move_leg(45, 0, -90)
        time.sleep(4)
        
        print("Centering...")
        leg.move_leg(0, 0, -90)
        time.sleep(2)

        print("3. Testing Knee...")
        leg.move_leg(0, 45, -90)
        time.sleep(4)
        
        print("Centering...")
        leg.move_leg(0, 0, -90)
        time.sleep(2)

        print("4. Testing Ankle...")
        leg.move_leg(0, 0, -45) 
        time.sleep(4)
        
        print("Centering...")
        leg.move_leg(0, 0, -90)
        time.sleep(2)
        
    # ----------------------
    # Active Suspension (Terrain Adaptation)
    # ----------------------
    def correct_floating_legs(self, feet_data):
        # Nano: 0=BL, 1=ML, 2=FL, 3=BR, 4=MR, 5=FR
        # Hexa : 3=BL, 4=ML, 5=FL, 0=BR, 1=MR, 2=FR
        sensor_to_leg_map = {0: 3, 1: 4, 2: 5, 3: 0, 4: 1, 5: 2}
        
        targets = {}
        for nano_idx, pressure in enumerate(feet_data):
            if pressure == 0: 
                hex_idx = sensor_to_leg_map[nano_idx]
                leg = self.legs[hex_idx]
                
                # Calculate a new Z-target
                new_z = leg.current_z - 20 
                
                # Safety limit
                if new_z >= -220: 
                    targets[hex_idx] = (leg.current_x, leg.current_y, new_z)
                    
        if targets:
            # Move only the floating legs down slowly
            self.sync_move(targets, steps=10, delay=0.01)
                
    def connect_wifi(self, ssid, password):
        print(f"Connecting to Wi-Fi: {ssid}...")
        wlan = network.WLAN(network.STA_IF)
        wlan.active(True)
        wlan.connect(ssid, password)
        
        # Wait for connection and BLINK LED
        while not wlan.isconnected():
            self.led.toggle() 
            time.sleep(0.5)
            print(".", end="")
            
        self.led.value(1)
        
        ip = wlan.ifconfig()[0]
        print(f"\n[SUCCESS] Robot IP Address: {ip}")
        return ip
    
    def master_mode(self, ssid, password):
        print("\n--- INITIATING MASTER STATE MACHINE ---")
        robot_ip = self.connect_wifi(ssid, password)
        
        udp_port = 5005
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.bind(("0.0.0.0", udp_port))
        sock.setblocking(False) 
        
        nano_link = UART(1, baudrate=9600, tx=Pin(4), rx=Pin(5))
        
        print(f"Listening for Command Station on Port {udp_port}...")
        
        self.sleep_pose()
        time.sleep(1)

        robot_mode = "MANUAL"
        terrain_mode = "FLAT"
        command = "STOP"
        safe_distance = 45 
        consecutive_close_readings = 0 
        touch_threshold = 1

        while True:
            # ----------------------------------------
            # PHASE 1: LISTEN FOR WEB APP COMMANDS
            # ----------------------------------------
            try:
                while True:
                    data, addr = sock.recvfrom(1024)
                    message = data.decode('utf-8').strip()
                    self.led.toggle()
                    
                    parts = message.split("|")
                    if len(parts) == 3:
                        robot_mode = parts[0]
                        terrain_mode = parts[1]
                        command = parts[2]
            except OSError:
                self.led.value(1)
                pass 

            # ----------------------------------------
            # PHASE 2: EXECUTE LOGIC
            # ----------------------------------------
            if robot_mode == "ESTOP":
                time.sleep(0.05)
                continue
                
            elif robot_mode == "MANUAL":
                # --- The Global Commands ---
                if command == "NEUTRAL":
                    self.neutral()
                    command = "STOP" 
                elif command == "SLEEP":
                    self.sleep_pose()
                    command = "STOP"
                elif command == "DANCE":            
                    self.crab_dance()               
                    command = "STOP"                
                elif command == "STOP":
                    time.sleep(0.05)
                    
                # --- Directional Commands ---
                elif command == "FWD":
                    self.tripod_step()
                elif command == "BWD":
                    self.tripod_step_backward()
                elif command == "RIGHT":
                    self.turn_right_step()
                elif command == "LEFT":
                    self.turn_left_step()
                else:
                    time.sleep(0.05)
                    
            elif robot_mode == "AUTO":
                if command == "STOP":
                    time.sleep(0.05) 
                elif command == "BALANCE":
                    self.active_balance()
                elif command == "START":
                    distance = None
                    feet = []
                    
                    # Grab Nano sensor data (Distance AND Pressure Sensors)
                    while nano_link.any():
                        raw_message = nano_link.readline()
                        try:
                            text = raw_message.decode('utf-8').strip()
                            if text.startswith("DATA:"):
                                clean_data = text.replace("DATA:", "")
                                values = clean_data.split(",")
                                if len(values) == 7:
                                    distance = int(values[0])
                                    feet_raw = [int(v) for v in values[1:7]]
                                    feet = [val if val > touch_threshold else 0 for val in feet_raw]
                        except Exception:
                            pass
                    
                    if distance is not None and len(feet) == 6:
                        if distance < 5: continue 
                        
                        f_BL, f_ML, f_FL = feet[0], feet[1], feet[2]
                        f_BR, f_MR, f_FR = feet[3], feet[4], feet[5]
                        
                        # Obstacle Avoidance Priority
                        if distance < safe_distance:
                            consecutive_close_readings += 1
                        else:
                            consecutive_close_readings = 0
                            
                        if consecutive_close_readings >= 2:
                            print(f"\n[!] WALL AT {distance}cm! Rotating right...")
                            self.turn_right_step()
                            
                        else:
                            # --- TERRAIN WALKING LOGIC ---
                            if terrain_mode == "FLAT":
                                self.tripod_step()
                                
                            elif terrain_mode == "UNEVEN":
                                print("\n--- TACTILE FEEDBACK ---")
                                print(f"L_Front [{f_FL:>4}]  |  [{f_FR:>4}] R_Front")
                                print(f"L_Mid   [{f_ML:>4}]  |  [{f_MR:>4}] R_Mid")
                                print(f"L_Back  [{f_BL:>4}]  |  [{f_BR:>4}] R_Back")
                                
                                floating = sum(1 for pressure in feet if pressure == 0)
                                
                                if floating > 0:
                                    print(f">> WARNING: {floating} leg(s) missed the floor!")
                                    self.correct_floating_legs(feet)
                                else:
                                    self.tripod_step()
                    else:
                        time.sleep(0.05)
