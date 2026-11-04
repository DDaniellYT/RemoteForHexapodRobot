from machine import I2C, Pin
import time
import pca9685 #-12 bit
#from adafruit_pca9685 import PCA9685 # - 16 bit

## ---Setup for driver PCA9685 and mottors:--- ##
## - connection between Pico and driver;       ##
## - standard freq;                            ##
## - motor ranges                              ##

i2c_right = I2C(0, sda=Pin(0), scl=Pin(1), freq = 100000)  # Pins for SDA, SCL on Pico; 0 is the bus number => for communicating between boards
i2c_left = I2C(0, sda=Pin(0), scl=Pin(1), freq = 100000)   # Pins for SDA, SCL on Pico; 1 is the bus number => for communicating between boards

driver_right = pca9685.PCA9685(i2c_right, address = 0x40)  # Creates first driver-type object to connect to the bus => can ctrl servos on channels 0-15 (16 total)
driver_right.freq(50)                                      # Standard frequency <=> they expect pulses 20 times / sec => 50 Hz freq.
time.sleep(0.1)

driver_left = pca9685.PCA9685(i2c_left, address = 0x41)    # Creates second driver-type object to connect to the bus => can ctrl servos on channels 0-15 (16 total)
driver_left.freq(50)                                       # Standard frequency <=> they expect pulses 20 times / sec => 50 Hz freq.

# Standard Servo motor ranges:
min_pw_servo = 600                                         # 0.6 ms <=> 0 degrees            
max_pw_servo = 2400                                        # 2.4 ms <=> 180 degrees

## --------------------- Functions ----------------------- ##
## 1. angle to duty cycle - basic one for motors           ##
## 2. set output to servo channel to move respective motor ##

# 1. Function to tranform ANGLE to DUTY CYCLE / ticks (for how many ticks the signal stays up) for servo:
def convert_angle(angle):
    
    # Convert 0–180° to pulse width range (approx. 1000–2000):
    pw_motor =  int(min_pw_servo + (angle / 180) * (max_pw_servo - min_pw_servo))
    
    # Convert pulse width of motor to duty cycle:
    duty_cycle_motor = int(pw_motor / 20000 * 4095)        # 20000 microsec ~= 20 ms; 65535 for 16 bit; *4095 for converting to a 12-bit nr for driver
    return duty_cycle_motor


# 2. Function to send angle to motors:
def set_motor(driver, channel, angle):
    duty_cycle = convert_angle(angle)
    driver.duty(channel, duty_cycle)

        

