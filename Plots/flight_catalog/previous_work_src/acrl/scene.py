"""MJCF builder for the aerial manipulator and the inspection scene (2-D and 3-D).

Physics and looks are kept separate:
  * collision / inertia geoms are simple and hidden (group 3), except the probe tip
  * everything you see is a massless, non-colliding visual geom (class "vis")
So the 2-D physics is identical to the original planar model and the trained
2-D policies stay valid.

    build_xml(dim=2)  planar: slide x, slide z, hinge pitch; front/back thrust pairs
    build_xml(dim=3)  free-flying: freejoint, 4 rotors with yaw reaction torque

Pitch convention (right-hand about +y): positive = nose down.
"""
from __future__ import annotations

import numpy as np

ROTOR = 0.17                      # rotor x/y offset (H-X frame, 0.48 m motor-to-motor diagonal)
YAW_COEF = 0.016                  # rotor drag torque / thrust (m)
THRUST_MAX_2D = 16.0              # per front/back pair
THRUST_MAX_3D = 8.0               # per rotor
ARM_BASE = (0.08, 0.0, -0.06)
ARM_LEN = 0.42

# ToF beams in the probe frame: (name, origin, direction)
_c, _s = np.cos(np.deg2rad(15)), np.sin(np.deg2rad(15))
TOF_2D = (
    ("tof_up", (-0.01, 0.0, 0.05), (_c, 0.0, _s)),
    ("tof_center", (-0.01, 0.0, 0.035), (1.0, 0.0, 0.0)),
    ("tof_down", (-0.01, 0.0, -0.05), (_c, 0.0, -_s)),
)
TOF_3D = (
    ("tof_up", (-0.01, 0.0, 0.05), (_c, 0.0, _s)),
    ("tof_down", (-0.01, 0.0, -0.05), (_c, 0.0, -_s)),
    ("tof_left", (-0.01, 0.05, 0.0), (_c, _s, 0.0)),
    ("tof_right", (-0.01, -0.05, 0.0), (_c, -_s, 0.0)),
)
# 3-D rotors: name, x, y, spin sign (reaction yaw torque = sign * YAW_COEF * thrust)
ROTORS_3D = (("fl", ROTOR, ROTOR, 1), ("fr", ROTOR, -ROTOR, -1), ("bl", -ROTOR, ROTOR, -1), ("br", -ROTOR, -ROTOR, 1))


def _v(*xs):
    return " ".join(f"{x:.5g}" for x in xs)


def _drone_visuals():
    g = []
    # frame arms + motors + props
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        x, y = sx * ROTOR, sy * ROTOR
        g.append(f'<geom class="vis" type="capsule" fromto="{_v(0.03 * sx, 0.03 * sy, 0.012, x, y, 0.012)}" size="0.0105" material="carbon"/>')
        g.append(f'<geom class="vis" type="cylinder" pos="{_v(x, y, 0.024)}" size="0.021 0.012" material="metal"/>')
        g.append(f'<geom class="vis" type="cylinder" pos="{_v(x, y, 0.04)}" size="0.016 0.005" material="motorbell"/>')
        g.append(f'<geom class="vis" type="cylinder" pos="{_v(x, y, 0.05)}" size="0.115 0.0012" material="propdisc"/>')
        ang = 0.6 + 1.1 * i
        blade = "propfront" if sx > 0 else "propback"
        g.append(f'<geom class="vis" type="box" pos="{_v(x, y, 0.051)}" euler="0 0 {ang:.3f}" size="0.105 0.011 0.0018" material="{blade}"/>')
        g.append(f'<geom class="vis" type="sphere" pos="{_v(x, y, 0.004)}" size="0.008" material="{"ledgreen" if sx > 0 else "ledred"}"/>')
    # body plates, flight controller, battery, GPS mast
    g += [
        '<geom class="vis" type="box" pos="0 0 0.034" size="0.085 0.06 0.0035" material="carbon"/>',
        '<geom class="vis" type="box" pos="0 0 0.0" size="0.075 0.055 0.0035" material="carbon"/>',
        '<geom class="vis" type="box" pos="0.01 0 0.017" size="0.035 0.035 0.013" material="pcb"/>',
        '<geom class="vis" type="cylinder" fromto="0.06 0 0.017 0.085 0 0.017" size="0.012" material="lens"/>',
        '<geom class="vis" type="box" pos="-0.045 0 0.062" size="0.075 0.036 0.024" material="battery"/>',
        '<geom class="vis" type="box" pos="-0.045 0 0.087" size="0.076 0.037 0.0025" material="batterystrap"/>',
        '<geom class="vis" type="cylinder" fromto="0.03 0 0.037 0.03 0 0.15" size="0.0035" material="metal"/>',
        '<geom class="vis" type="cylinder" pos="0.03 0 0.153" size="0.028 0.005" material="white"/>',
        # landing gear
        '<geom class="vis" type="capsule" fromto="0.05 0.05 -0.004 0.07 0.11 -0.12" size="0.006" material="carbon"/>',
        '<geom class="vis" type="capsule" fromto="-0.05 0.05 -0.004 -0.07 0.11 -0.12" size="0.006" material="carbon"/>',
        '<geom class="vis" type="capsule" fromto="0.05 -0.05 -0.004 0.07 -0.11 -0.12" size="0.006" material="carbon"/>',
        '<geom class="vis" type="capsule" fromto="-0.05 -0.05 -0.004 -0.07 -0.11 -0.12" size="0.006" material="carbon"/>',
        '<geom class="vis" type="capsule" fromto="-0.13 0.11 -0.12 0.13 0.11 -0.12" size="0.008" material="skid"/>',
        '<geom class="vis" type="capsule" fromto="-0.13 -0.11 -0.12 0.13 -0.11 -0.12" size="0.008" material="skid"/>',
        # arm servo bracket under the nose
        f'<geom class="vis" type="box" pos="{_v(ARM_BASE[0] - 0.01, 0, -0.028)}" size="0.02 0.03 0.026" material="metal"/>',
        f'<geom class="vis" type="box" pos="{_v(ARM_BASE[0], 0, ARM_BASE[2])}" size="0.022 0.026 0.02" material="servo"/>',
    ]
    return "\n        ".join(g)


def _arm_visuals():
    return "\n          ".join([
        '<geom class="vis" type="cylinder" fromto="0 -0.03 0 0 0.03 0" size="0.016" material="orange"/>',
        f'<geom class="vis" type="capsule" fromto="0.01 0 0 {ARM_LEN - 0.02} 0 0" size="0.0095" material="carbon"/>',
        '<geom class="vis" type="cylinder" fromto="0.02 0 0 0.045 0 0" size="0.0125" material="orange"/>',
        f'<geom class="vis" type="cylinder" fromto="{ARM_LEN - 0.045} 0 0 {ARM_LEN - 0.015} 0 0" size="0.0125" material="orange"/>',
    ])


def _payload_visuals():
    return "\n            ".join([
        '<geom class="vis" type="box" size="0.038 0.032 0.024" material="ndtbox"/>',
        '<geom class="vis" type="box" pos="0 0 0.0245" size="0.034 0.028 0.002" material="black"/>',
        '<geom class="vis" type="box" pos="0.0385 0 0.005" size="0.001 0.018 0.01" material="screen"/>',
    ])


def _probe_visuals(beams):
    g = [
        '<geom class="vis" type="box" pos="-0.018 0 0" size="0.004 0.062 0.011" material="pcb"/>',
        '<geom class="vis" type="box" pos="-0.018 0 0" size="0.004 0.011 0.062" material="pcb"/>',
        '<geom class="vis" type="box" pos="-0.006 0 0" size="0.008 0.014 0.014" material="aluminium"/>',
        '<geom class="vis" type="cylinder" fromto="0 0 0 0.024 0 0" size="0.0065" material="metal"/>',
        '<geom class="vis" type="cylinder" fromto="0.017 0 0 0.02 0 0" size="0.021" material="copper"/>',
    ]
    for _, o, _d in beams:
        g.append(f'<geom class="vis" type="box" pos="{_v(o[0] - 0.006, o[1], o[2])}" size="0.004 0.009 0.006" material="black"/>')
        g.append(f'<geom class="vis" type="sphere" pos="{_v(o[0] - 0.002, o[1], o[2])}" size="0.0028" material="tofLens"/>')
    return "\n            ".join(g)


def _scene_props():
    return """
    <!-- industrial props (visual only), kept out of the camera's line of sight -->
    <geom class="vis" type="cylinder" fromto="-3 2.6 0.14 4 2.6 0.14" size="0.14" material="pipe"/>
    <geom class="vis" type="cylinder" fromto="-3 2.25 0.09 4 2.25 0.09" size="0.09" material="pipeyellow"/>
    <geom class="vis" type="cylinder" pos="-1.6 1.9 0.4" size="0.25 0.4" material="barrel"/>
    <geom class="vis" type="cylinder" pos="-1.0 2.0 0.4" size="0.25 0.4" material="barrel"/>
    <geom class="vis" type="box" pos="-2.2 1.7 0.3" size="0.3 0.3 0.3" material="crate"/>
    <geom class="vis" type="cylinder" pos="0 0 0.003" size="0.35 0.003" material="pad"/>
    <geom class="vis" type="cylinder" pos="0 0 0.0065" size="0.25 0.0008" material="padmark"/>"""


def _wall():
    seams = []
    for y in (-0.9, 0.9):
        seams.append(f'<geom class="vis" type="box" pos="{_v(-0.002, y, 0)}" size="0.003 0.012 1.25" material="weld"/>')
    for z in (-0.55, 0.65):
        seams.append(f'<geom class="vis" type="box" pos="{_v(-0.002, 0, z)}" size="0.003 1.5 0.012" material="weld"/>')
    for y in (-0.9, 0.9):
        for z in np.linspace(-0.9, 1.15, 8):
            seams.append(f'<geom class="vis" type="sphere" pos="{_v(-0.002, y + 0.03, z)}" size="0.008" material="weld"/>')
    seams = "\n      ".join(seams)
    return f"""
    <body name="wall" pos="1.5 0 0.94">
      <geom name="wall" type="box" pos="0.08 0 0" size="0.08 1.5 1.25" material="steel"
            contype="0" conaffinity="1" priority="1" friction="0.4 0.005 0.0001"
            solref="-5000 -40" solimp="0.95 0.99 0.001"/>
      {seams}
      <!-- inspection target painted on the wall face -->
      <geom name="target0" class="vis" type="cylinder" pos="-0.0002 0 0" euler="0 1.5708 0" size="0.06 0.0002" material="targetout"/>
      <geom name="target1" class="vis" type="cylinder" pos="-0.0004 0 0" euler="0 1.5708 0" size="0.04 0.0002" material="targetin"/>
      <geom name="target2" class="vis" type="cylinder" pos="-0.0006 0 0" euler="0 1.5708 0" size="0.012 0.0002" material="targetout"/>
    </body>"""


ASSETS = """
    <texture name="sky" type="skybox" builtin="gradient" rgb1="0.62 0.7 0.82" rgb2="0.2 0.23 0.3" width="512" height="512"/>
    <texture name="floor" type="2d" builtin="checker" rgb1="0.42 0.42 0.42" rgb2="0.38 0.38 0.39" mark="edge" markrgb="0.3 0.3 0.3" width="512" height="512"/>
    <texture name="steel" type="2d" builtin="flat" rgb1="0.56 0.58 0.6" mark="random" markrgb="0.5 0.36 0.25" random="0.012" width="512" height="512"/>
    <material name="floor" texture="floor" texrepeat="12 12" reflectance="0.05"/>
    <material name="steel" texture="steel" texrepeat="3 3" specular="0.4" shininess="0.3" reflectance="0.08"/>
    <material name="weld" rgba="0.38 0.36 0.34 1" specular="0.2"/>
    <material name="targetout" rgba="0.1 0.75 0.3 1" emission="0.2"/>
    <material name="targetin" rgba="0.95 0.95 0.95 1"/>
    <material name="carbon" rgba="0.1 0.1 0.11 1" specular="0.6" shininess="0.8"/>
    <material name="metal" rgba="0.72 0.73 0.76 1" specular="0.9" shininess="0.9" reflectance="0.2"/>
    <material name="aluminium" rgba="0.82 0.83 0.86 1" specular="0.8" shininess="0.7"/>
    <material name="motorbell" rgba="0.85 0.35 0.1 1" specular="0.7" shininess="0.8"/>
    <material name="propdisc" rgba="0.85 0.85 0.9 0.16"/>
    <material name="propfront" rgba="0.95 0.45 0.1 0.95"/>
    <material name="propback" rgba="0.12 0.12 0.12 0.95"/>
    <material name="ledgreen" rgba="0.1 1 0.3 1" emission="1"/>
    <material name="ledred" rgba="1 0.15 0.1 1" emission="1"/>
    <material name="pcb" rgba="0.05 0.35 0.2 1" specular="0.3"/>
    <material name="lens" rgba="0.05 0.05 0.08 1" specular="1" shininess="1"/>
    <material name="battery" rgba="0.15 0.3 0.75 1" specular="0.3"/>
    <material name="batterystrap" rgba="0.95 0.75 0.1 1"/>
    <material name="white" rgba="0.95 0.95 0.95 1"/>
    <material name="skid" rgba="0.2 0.2 0.22 1"/>
    <material name="servo" rgba="0.1 0.12 0.2 1" specular="0.4"/>
    <material name="orange" rgba="0.95 0.5 0.08 1" specular="0.5"/>
    <material name="ndtbox" rgba="0.98 0.78 0.1 1" specular="0.3"/>
    <material name="black" rgba="0.05 0.05 0.05 1"/>
    <material name="screen" rgba="0.2 0.8 1.0 1" emission="0.6"/>
    <material name="copper" rgba="0.8 0.45 0.2 1" specular="0.9" shininess="0.9"/>
    <material name="tofLens" rgba="0.55 0.2 0.9 1" emission="0.5"/>
    <material name="tip" rgba="0.55 0.55 0.6 1"/>
    <material name="pipe" rgba="0.5 0.52 0.55 1" specular="0.6"/>
    <material name="pipeyellow" rgba="0.9 0.72 0.1 1" specular="0.4"/>
    <material name="barrel" rgba="0.15 0.35 0.65 1" specular="0.3"/>
    <material name="crate" rgba="0.55 0.4 0.22 1"/>
    <material name="pad" rgba="0.25 0.25 0.27 1"/>
    <material name="padmark" rgba="0.95 0.8 0.1 1"/>"""


def build_xml(dim: int = 2) -> str:
    assert dim in (2, 3)
    beams = TOF_2D if dim == 2 else TOF_3D
    if dim == 2:
        joints = """<joint name="x" type="slide" axis="1 0 0" damping="0.05"/>
      <joint name="z" type="slide" axis="0 0 1" damping="0.05"/>
      <joint name="pitch" type="hinge" axis="0 1 0" damping="0.002"/>"""
        rotor_sites = f"""<site name="rotor_front" pos="{ROTOR} 0 0.03"/>
      <site name="rotor_back"  pos="-{ROTOR} 0 0.03"/>"""
        motors = f"""<motor name="thrust_front" site="rotor_front" gear="0 0 1 0 0 0" ctrlrange="0 {THRUST_MAX_2D}"/>
    <motor name="thrust_back"  site="rotor_back"  gear="0 0 1 0 0 0" ctrlrange="0 {THRUST_MAX_2D}"/>"""
        inertia = 'diaginertia="0.012 0.012 0.02"'
    else:
        joints = '<freejoint name="root"/>'
        rotor_sites = "\n      ".join(f'<site name="rotor_{n}" pos="{_v(x, y, 0.03)}"/>' for n, x, y, _ in ROTORS_3D)
        motors = "\n    ".join(
            f'<motor name="thrust_{n}" site="rotor_{n}" gear="0 0 1 0 0 {s * YAW_COEF}" ctrlrange="0 {THRUST_MAX_3D}"/>'
            for n, _, _, s in ROTORS_3D)
        inertia = 'diaginertia="0.012 0.012 0.02"'

    tof_sites = "\n            ".join(
        f'<site name="{n}" pos="{_v(*o)}" zaxis="{_v(*d)}" size="0.003" rgba="0.6 0.2 1 0.8"/>' for n, o, d in beams)
    tof_sensors = "\n    ".join(f'<rangefinder name="{n}" site="{n}"/>' for n, _, _ in beams)

    return f"""<mujoco model="aerial_manipulator_{dim}d">
  <compiler angle="radian" autolimits="true"/>
  <option timestep="0.001" gravity="0 0 -9.81" integrator="implicitfast"/>
  <visual>
    <global offwidth="1920" offheight="1080" fovy="40"/>
    <quality shadowsize="2048" offsamples="4"/>
    <headlight ambient="0.3 0.3 0.3" diffuse="0.45 0.45 0.45" specular="0.1 0.1 0.1"/>
    <map force="0.01" znear="0.01"/>
    <scale forcewidth="0.012" contactwidth="0.03" contactheight="0.008"/>
    <rgba contactforce="1 0.15 0.1 1" rangefinder="1 0.85 0.1 0.6"/>
  </visual>
  <default>
    <default class="robot">
      <geom contype="1" conaffinity="0" group="3" rgba="0.2 0.4 0.8 1"/>
    </default>
    <default class="vis">
      <geom contype="0" conaffinity="0" group="2" density="0"/>
    </default>
  </default>
  <asset>{ASSETS}
  </asset>

  <worldbody>
    <light name="sun" pos="-1 -2 5" dir="0.3 0.4 -1" diffuse="0.75 0.75 0.72" specular="0.2 0.2 0.2" castshadow="true"/>
    <light name="fill" pos="3 2 3" dir="-0.5 -0.3 -0.6" diffuse="0.25 0.25 0.3" castshadow="false"/>
    <geom name="floor" type="plane" size="8 8 0.1" material="floor" contype="0" conaffinity="1"/>
    {_scene_props()}
    {_wall()}

    <body name="drone" pos="0 0 1.0" childclass="robot">
      {joints}
      <!-- battery mounted aft as a counterweight for the arm: CoM 5 cm behind the body origin -->
      <inertial pos="-0.05 0 0" mass="1.2" {inertia}/>
      <geom type="box" size="0.09 0.09 0.025" mass="0"/>
      <geom type="capsule" fromto="-0.17 0 0.02 0.17 0 0.02" size="0.012" mass="0"/>
      {rotor_sites}
      <site name="imu" pos="0 0 0"/>
      {_drone_visuals()}

      <body name="arm" pos="{_v(*ARM_BASE)}">
        <joint name="arm" type="hinge" axis="0 1 0" range="-1.0 1.0" damping="0.3" armature="0.002"/>
        <geom type="capsule" fromto="0 0 0 {ARM_LEN} 0 0" size="0.01" mass="0.08"/>
          {_arm_visuals()}

        <body name="payload" pos="0.18 0 -0.02">
          <inertial pos="0 0 0" mass="0.2" diaginertia="5e-5 5e-5 5e-5"/>
            {_payload_visuals()}
        </body>

        <body name="probe" pos="{ARM_LEN} 0 0">
          <inertial pos="0.01 0 0" mass="0.04" diaginertia="1e-5 1e-5 1e-5"/>
          <geom name="tip" type="sphere" pos="0.03 0 0" size="0.012" group="1" material="tip"
                friction="0.4 0.005 0.0001" mass="0"/>
            {_probe_visuals(beams)}
            {tof_sites}
        </body>
      </body>
    </body>
  </worldbody>

  <actuator>
    {motors}
    <position name="arm_servo" joint="arm" kp="40" dampratio="1" ctrlrange="-1.0 1.0"/>
  </actuator>

  <sensor>
    {tof_sensors}
    <gyro name="gyro" site="imu"/>
    <accelerometer name="accel" site="imu"/>
  </sensor>
</mujoco>
"""
