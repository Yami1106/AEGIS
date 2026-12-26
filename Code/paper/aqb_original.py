"""
Entry point for the unmodified AdaptiveQuadBench (github.com/Dz298/AdaptiveQuadBench, commit d4c2738; RotorPy fork 07e6e2c).

Identical to the benchmark's own run_eval.py except that each controller is imported only when it is used: run_eval.py imports
the MPC controllers at the top, and they need the acados solver (not installed in the initial integration), so run_eval.py stops
before running anything. Same command-line options as run_eval.py. Run with the benchmark's own environment:
  ../Capstone_local_files/adaptivequadbench/venv/Scripts/python.exe Code/paper/aqb_original.py --controller geo --experiment no
Results go to the benchmark's own data/ folder (its ResultsManager), as with run_eval.py.
"""
import os
import sys
from pathlib import Path

AQB = Path(os.environ.get("AQB_ROOT", Path(__file__).resolve().parents[3] / "Capstone_local_files" / "adaptivequadbench" / "AdaptiveQuadBench"))
sys.path.insert(0, str(AQB))
os.chdir(AQB)


def _mpc_standin():
    """xadap constructs a ModelPredictiveControl and calls only its update_trajectory, which builds an acados solver that xadap never
    uses: xadap's commands come from its own embedded geometric high-level controller (embed_highlevel_run) and its neural network.
    Without acados that import fails, so a stand-in with the same constructor and a no-op update_trajectory is used for xadap only.
    It changes no command. With acados installed, the real class is used."""
    try:
        import acados_template  # noqa: F401
        return
    except ImportError:
        pass
    import types
    if "controller.quadrotor_control_mpc" in sys.modules:
        return
    mod = types.ModuleType("controller.quadrotor_control_mpc")

    class ModelPredictiveControl:
        def __init__(self, quad_params, *a, **k):
            self.quad_params = quad_params

        def update_trajectory(self, trajectory):
            pass

        def update(self, *a, **k):
            raise RuntimeError("MPC stand-in: acados is not installed")
    mod.ModelPredictiveControl = ModelPredictiveControl
    sys.modules["controller.quadrotor_control_mpc"] = mod


def _serialize_mpc_builds():
    """With acados 0.6 each solver is generated into a folder named by a hash of its model; the benchmark's check for an existing
    'c_generated_code' folder never matches, so parallel workers would build the same solver into the same folder at once. A
    cross-process file lock around update_trajectory (the only place the solver is built) serialises the builds; a built solver is
    then reused. The controller's computations are unchanged. Linux only (MPC runs in WSL)."""
    import fcntl
    from controller.quadrotor_control_mpc import ModelPredictiveControl as MPC
    from controller.quadrotor_control_mpc_l1 import L1_ModelPredictiveControl as L1MPC   # overrides update_trajectory itself
    for cls in (MPC, L1MPC):
        if "_locked" in cls.__dict__:
            continue
        orig = cls.__dict__["update_trajectory"]

        def update_trajectory(self, trajectory, _orig=orig):
            with open(os.path.join(str(AQB), ".acados_build.lock"), "w") as fh:
                fcntl.flock(fh, fcntl.LOCK_EX)
                try:
                    return _orig(self, trajectory)
                finally:
                    fcntl.flock(fh, fcntl.LOCK_UN)
        cls.update_trajectory, cls._locked = update_trajectory, True


def switch_controller(controller_type, quad_params):
    if controller_type == 'geo':
        from controller.geometric_control import GeoControl
        return GeoControl(quad_params)
    elif controller_type == 'geo-a':
        from controller.geometric_adaptive_controller import GeometricAdaptiveController
        return GeometricAdaptiveController(quad_params)
    elif controller_type == 'l1geo':
        from controller.geometric_control_l1 import L1_GeoControl
        return L1_GeoControl(quad_params)
    elif controller_type == 'indi-a':
        from controller.indi_adaptive_controller import INDIAdaptiveController
        return INDIAdaptiveController(quad_params)
    elif controller_type == 'l1mpc':
        _serialize_mpc_builds()
        from controller.quadrotor_control_mpc_l1 import L1_ModelPredictiveControl
        return L1_ModelPredictiveControl(quad_params)
    elif controller_type == 'mpc':
        _serialize_mpc_builds()
        from controller.quadrotor_control_mpc import ModelPredictiveControl
        return ModelPredictiveControl(quad_params)
    elif controller_type == 'xadap':
        _mpc_standin()
        from controller.Xadap_NN_control import Xadap_NN_control
        return Xadap_NN_control(quad_params)
    elif controller_type == 'ours_v4alloc':                 # V4 port with V4's own yaw-last allocation (aqb_ours_alloc.py; default off)
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from aqb_ours_alloc import OursControlAlloc
        return OursControlAlloc(quad_params, version="v4")
    elif controller_type.startswith('ours_'):               # our port (aqb_ours.py): ours_v1, ours_v4, ours_v5, ours_v5k<K>
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from aqb_ours import OursControl
        return OursControl(quad_params, version=controller_type[5:])
    else:
        raise ValueError(f"Controller type {controller_type} not supported yet.")


if __name__ == '__main__':
    from experiments.config_manager import parse_experiment_args
    from experiments.experiment_runner import ExperimentRunner
    ExperimentRunner(parse_experiment_args(), switch_controller).run()
# Cups_Y1106
