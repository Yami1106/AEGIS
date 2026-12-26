import mujoco
import mujoco.viewer
from pathlib import Path

m = mujoco.MjModel.from_xml_path(str(Path(__file__).with_name("aerial_manipulator_custom.xml")))
d = mujoco.MjData(m)
mujoco.mj_forward(m, d)

mujoco.viewer.launch(m, d)
