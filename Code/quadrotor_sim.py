"""
Quadrotor SE(3) Geometric Controller — MuJoCo Implementation based on the paper "Geometric Tracking Control of a Quadrotor UAV on SE(3)"

Usage: python quadrotor_sim.py { --mode fall or hover or control} 

MuJoCo actuator layout (from XML):
    ctrl[0] = body thrust (force along body +z, range [0, 40] N)
    ctrl[1] = Mx (body-frame torque,range [-0.5, 0.5] Nm)
    ctrl[2] = My (body-frame torque,range[-0.5, 0.5] Nm)
    ctrl[3] = Mz (body-frame torque,range[-0.5, 0.5] Nm)

Convention difference from the paper:
    Paper:  z-down, thrust = -f*R*e3 (pushes opposite to b3)
    MuJoCo: z-up,   thrust = +f*R*e3 (pushes along b3)
    This flips some signs in the outer loop. Inner loop (SO(3)) is unchanged.
"""

import argparse
import time
import numpy as np
import mujoco
from pathlib import Path
MODELS = Path(__file__).resolve().parent
MODEL_PATH = str(MODELS / "quadrotor_verify_mass_inertia.xml")

#SO(3) helper functions
def quat_to_rot(q):
    #Each column of R is a body axis expressed in world frame
    w, x, y, z = q
    return np.array([
        [1 - 2*(y*y + z*z), 2*(x*y - w*z), 2*(x*z + w*y)],
        [2*(x*y + w*z), 1 - 2*(x*x + z*z), 2*(y*z - w*x)],
        [2*(x*z - w*y), 2*(y*z + w*x), 1 - 2*(x*x + y*y)]
    ])

def hat(v):
    #3x3 skew-symmetric matrix.
    return np.array([
        [ 0.0, -v[2], v[1]],
        [ v[2], 0.0, -v[0]],
        [-v[1], v[0], 0.0 ]
    ])

def vee(M):
    #Inverse of hat. Extracts the 3-vector from a skew-symmetric matrix
    return np.array([M[2, 1], M[0, 2], M[1, 0]])

# SE(3) Geometric Controller
class SE3Controller:
    #Two layers:Outer (position): errors e_x, e_v --> thrust f + desired attitude R_d; Inner (attitude): errors e_R, e_Omega --> moment M

    def __init__(self, mass, inertia_diag, gravity=9.81):
        self.m = mass
        self.J = np.diag(inertia_diag) 
        self.g = gravity
        self.e3 = np.array([0.0, 0.0, 1.0])  # z-up in MuJoCo

        # Position PD (outer loop)
        self.k_x = 6.0 
        self.k_v = 4.0
        # Attitude PD (inner loop)
        self.k_R = 0.4 # proportional
        self.k_Omega = 0.15 # derivative

    def compute(self, x, v, R, Omega,x_d, v_d, x_dd, b1_d,Omega_d=None, Omega_d_dot=None):
        
        if Omega_d is None:
            Omega_d = np.zeros(3)
        if Omega_d_dot is None:
            Omega_d_dot = np.zeros(3)

        m = self.m
        g = self.g
        J = self.J
        e3 = self.e3

        # outer layer - moving to the Position control the thrust
        # Position and velocity errors
        e_x = x - x_d
        e_v = v - v_d

        #Desired force vector (proportional + damper +gravit)
        A = -self.k_x * e_x - self.k_v * e_v + m * g * e3 + m * x_dd

        #Thrust magnitude
        f = np.dot(A, R @ e3)

        # Desired body z-axis
        A_norm = np.linalg.norm(A)
        if A_norm < 1e-6:
            b3_d = e3
        else:
            b3_d = A / A_norm

        b3_cross_b1 = np.cross(b3_d, b1_d)
        b3_cross_b1_norm = np.linalg.norm(b3_cross_b1)

        if b3_cross_b1_norm < 1e-6:
            # b1_d is parallel to b3_d —pick an arbitrary perpendicular heading
            if abs(b3_d[0]) < 0.9:
                fallback = np.array([1.0, 0.0, 0.0])
            else:
                fallback = np.array([0.0, 1.0, 0.0])
            b3_cross_b1 = np.cross(b3_d, fallback)
            b3_cross_b1_norm = np.linalg.norm(b3_cross_b1)

        b2_d = b3_cross_b1 / b3_cross_b1_norm
        b1_d_actual = np.cross(b2_d, b3_d)
        R_d = np.column_stack([b1_d_actual, b2_d, b3_d])# to keep the 

        # Inner Layer — Attitude control
        #Attitude error- the drone needs to rotate about to reach R_d.
        e_R = 0.5 * vee(R_d.T @ R - R.T @ R_d)

        #Angular velocity error
        e_Omega = Omega - R.T @ R_d @ Omega_d

        #Control moment
        feedforward = J @ (hat(Omega) @ R.T @ R_d @ Omega_d- R.T @ R_d @ Omega_d_dot)
        #Final moment that decides the tilt of the robot 
        M = (-self.k_R * e_R - self.k_Omega * e_Omega + np.cross(Omega, J @ Omega) - feedforward)
        return f, M
