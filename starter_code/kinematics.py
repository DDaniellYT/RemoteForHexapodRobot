import math

L1 = 70 #90
L2 = 150
L3 = 160
A = 50 # From ground to body offset #10

def inverse_kinematics(Px, Py, Pz):
    
    # HIP:
    hip = math.atan2(Py, Px)

    r = math.sqrt(Px*Px + Py*Py)
    r1 = r - L1 # From top view
        
    z = Pz - A # From side view
    d = math.sqrt(r1*r1 + z*z)
    
    # ANKLE:
    D = (d*d - L2*L2 - L3*L3) / (2*L2*L3) # Law of cosine
    D = max(-1, min(1, D)) # Safety clamp
    ankle = math.atan2(-math.sqrt(1 - D*D), D) # was - before math.sqrt
        
    # KNEE:
    knee = math.atan2(z, r1) - math.atan2(L3 * math.sin(ankle), L2 + L3 * math.cos(ankle))
    return math.degrees(hip), math.degrees(knee), math.degrees(ankle)


