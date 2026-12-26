"""Builds the inspection scene around the TEAM's aerial manipulator (team/aerial_manipulator_custom.xml).

The team file stays the source of truth for the drone + 4-DoF arm (masses, inertias, link
lengths, joints, wrench actuators). This module reads it and only:
  * swaps the gripper fingers for the NDT probe + pre-contact sensing head (4 ToF, capacitive, load cell)
  * adds a payload body (NDT electronics) on the forearm, randomised by the env
  * replaces the joint TORQUE motors (tau1..4, +-3 N*m) with position servos that keep the
    same +-3 N*m torque limit (a 100 Hz policy cannot run a stiff torque PD on these light links)
  * adds IMU + ToF sensors and translucent prop discs, and drops its own floor/light
  * makes robot geoms collide with the world but not with each other
  * adds an aft battery counterweight (0.45 kg at x = -0.17 m). Without it the arm held out
    forward needs ~2.1 N*m of pitch moment (arm + payload + probe ~0.7 kg at ~0.25 m, plus the
    5 N push), more than the team file's +-2 N*m limit and more than 4 rotors at +-0.1 m can make
    at hover thrust (~1.7 N*m). Set COUNTERWEIGHT_KG = 0 to see the saturation.
Then it is placed in the same wall scene as the other robots (scene.build_xml(dim=3)).
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

from .scene import TOF_3D, _probe_visuals, build_xml

TEAM_XML = Path(__file__).resolve().parents[1] / "team" / "aerial_manipulator_custom.xml"

# Arm pose for wall inspection: shoulder pitched forward so the arm points along body +x.
ARM_POSE = dict(q1=0.0, q2=-np.pi / 2, q3=0.0, q4=0.0)
SERVO_KP = dict(q1=30.0, q2=40.0, q3=30.0, q4=12.0)
COUNTERWEIGHT_KG = 0.45
COUNTERWEIGHT_X = -0.17
TORQUE_LIMIT = 3.0  # from the team file's tau1..4 ctrlrange


def _frag(xml: str):
    return list(ET.fromstring(f"<root>{xml}</root>"))


def build_team_xml(team_xml: Path = TEAM_XML) -> str:
    team = ET.parse(team_xml).getroot()
    scene = ET.fromstring(build_xml(dim=3))

    # --- assets: team materials (renaming the texture to avoid clashing with ours)
    asset = scene.find("asset")
    for el in team.find("asset"):
        if el.get("name") in ("sky", "floortex", "grid"):
            continue
        el = ET.fromstring(ET.tostring(el))
        if el.tag == "texture" and el.get("name") == "carbon":
            el.set("name", "team_carbon")
        if el.get("texture") == "carbon":
            el.set("texture", "team_carbon")
        asset.append(el)

    # --- robot: replace our drone with the team drone
    wb = scene.find("worldbody")
    wb.remove(wb.find("body[@name='drone']"))
    drone = ET.fromstring(ET.tostring(team.find("worldbody/body[@name='drone']")))
    for g in drone.iter("geom"):
        g.set("contype", "1")
        g.set("conaffinity", "0")
    for j in drone.iter("joint"):
        if j.get("type", "hinge") == "hinge":
            j.set("damping", "0.02")
            j.set("armature", "0.0005")
    # translucent prop discs on the team thrusters
    for g in list(drone.findall("geom")):
        if g.get("name", "").startswith("t") and g.get("type") == "cylinder":
            x, y, z = (float(v) for v in g.get("pos").split())
            drone.append(ET.fromstring(
                f'<geom class="vis" type="cylinder" pos="{x} {y} {z + 0.006}" size="0.068 0.001" material="propdisc"/>'))
    # aft battery counterweight on a short rear boom
    if COUNTERWEIGHT_KG > 0:
        drone.append(ET.fromstring(
            f'<body name="counterweight" pos="{COUNTERWEIGHT_X} 0 0.03"><inertial pos="0 0 0" mass="{COUNTERWEIGHT_KG}" '
            f'diaginertia="2e-4 4e-4 4e-4"/><geom class="vis" type="box" size="0.045 0.03 0.02" material="battery"/>'
            f'<geom class="vis" type="box" pos="0 0 0.0205" size="0.046 0.031 0.002" material="batterystrap"/></body>'))
        drone.append(ET.fromstring(
            f'<geom class="vis" type="capsule" fromto="-0.03 0 0.012 {COUNTERWEIGHT_X + 0.03} 0 0.025" size="0.006" material="carbon"/>'))
    # payload on the forearm
    link3 = drone.find(".//body[@name='link3']")
    link3.append(ET.fromstring(
        '<body name="payload" pos="0.028 0 -0.07"><inertial pos="0 0 0" mass="0.2" diaginertia="5e-5 5e-5 5e-5"/>'
        '<geom class="vis" type="box" size="0.012 0.022 0.03" material="ndtbox"/></body>'))
    # hand: drop the fingers, mount the probe so that probe +x = hand -z
    hand = drone.find(".//body[@name='hand']")
    for g in list(hand.findall("geom")):
        if g.get("name", "").startswith("finger"):
            hand.remove(g)
    sites = "".join(f'<site name="{n}" pos="{o[0]} {o[1]} {o[2]}" zaxis="{d[0]} {d[1]} {d[2]}" size="0.003" rgba="0.6 0.2 1 0.8"/>'
                    for n, o, d in TOF_3D)
    probe = ET.fromstring(
        f'<body name="probe" pos="0 0 -0.062" euler="0 1.5708 0">'
        f'<inertial pos="0.01 0 0" mass="0.04" diaginertia="1e-5 1e-5 1e-5"/>'
        f'<geom name="tip" type="sphere" pos="0.03 0 0" size="0.012" material="tip" contype="1" conaffinity="0" '
        f'friction="0.4 0.005 0.0001" mass="0"/>{_probe_visuals(TOF_3D)}{sites}</body>')
    hand.append(probe)
    wb.append(drone)

    # --- actuators: team wrench motors + position servos with the team torque limits
    act = scene.find("actuator")
    for el in list(act):
        act.remove(el)
    for el in team.find("actuator"):
        if el.get("joint") is None:
            act.append(ET.fromstring(ET.tostring(el)))
    for q, kp in SERVO_KP.items():
        act.append(ET.fromstring(
            f'<position name="{q}_servo" joint="{q}" kp="{kp}" dampratio="1" forcerange="-{TORQUE_LIMIT} {TORQUE_LIMIT}" '
            f'ctrlrange="-3.14 3.14"/>'))

    # --- sensors: ToF beams first (env reads sensordata[0:4]), then IMU
    sen = scene.find("sensor")
    for el in list(sen):
        sen.remove(el)
    for n, _, _ in TOF_3D:
        sen.append(ET.fromstring(f'<rangefinder name="{n}" site="{n}"/>'))
    sen.append(ET.fromstring('<gyro name="gyro" site="imu"/>'))
    sen.append(ET.fromstring('<accelerometer name="accel" site="imu"/>'))
    scene.set("model", "team_aerial_manipulator_inspection")
    return ET.tostring(scene, encoding="unicode")
