"""
Compute profiles and a shared CPU budget for every experiment pipeline (so the laptop stays usable while flights run).

Profiles (share of the logical CPUs that flight workers may use at once, summed over ALL running pipelines):
    low       ~35 %  (8 of 24 logical CPUs)  when you are actively working
    balanced  ~60 %  (14 of 24)              default
    max       100 %  (24 of 24)              only when explicitly requested

How it works:
  * every flight takes a "CPU token" before it starts and returns it when it ends; tokens are lock files in
    ../Capstone_local_files/compute_tokens, so the limit holds across separate experiment processes, and a profile switch takes
    effect within one flight (no restart);
  * worker pools are never larger than the budget; workers run at below-normal priority with 1 BLAS/OpenMP/NumExpr thread;
  * a flight does not start while free RAM is below MIN_FREE_GB (no paging);
  * ML training uses CUDA when available (gpu() / torch_threads()).
Nothing here changes what a flight computes: seeds, parameters, time steps, sensors and scoring are untouched.

    python Code/paper/compute_profile.py status
    python Code/paper/compute_profile.py balanced      (or low / max)
    python Code/paper/compute_profile.py run 4 -- wsl bash script.sh   (hold 4 tokens while an external command runs)
The environment variable CAPSTONE_PROFILE overrides the saved choice for one process.
"""
import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path

LOCAL = Path(__file__).resolve().parents[3] / "Capstone_local_files"
PROFILE_FILE = LOCAL / "compute_profile.txt"
TOKENS = LOCAL / "compute_tokens"
PROFILES = {"low": 0.35, "balanced": 0.60, "max": 1.00}
TORCH_THREADS = {"low": 2, "balanced": 4, "max": 0}       # 0 = PyTorch default (all cores)
MIN_FREE_GB = 3.0
THREAD_VARS = ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS")


def profile():
    p = os.environ.get("CAPSTONE_PROFILE")
    if not p and PROFILE_FILE.exists():
        p = PROFILE_FILE.read_text().strip()
    return p if p in PROFILES else "balanced"


def budget(p=None):
    n = os.cpu_count() or 4
    return max(1, int(n * PROFILES[p or profile()]))


def limit_threads():
    for v in THREAD_VARS:
        os.environ[v] = "1"


def below_normal():
    """Lower this process's scheduling priority (Windows: BELOW_NORMAL_PRIORITY_CLASS; elsewhere: nice +10)."""
    try:
        if sys.platform == "win32":
            import ctypes
            ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x00004000)
        else:
            os.nice(10)
    except Exception:
        pass


def worker_init():
    limit_threads()
    below_normal()


def free_ram_gb():
    if sys.platform == "win32":
        import ctypes

        class MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong), ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong), ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        m = MS()
        m.dwLength = ctypes.sizeof(MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys / 2 ** 30
    try:
        return os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2 ** 30
    except Exception:
        return 1e9


@contextmanager
def token(poll=0.5):
    """Hold one of the shared CPU tokens for the duration of a flight."""
    TOKENS.mkdir(parents=True, exist_ok=True)
    while True:
        if free_ram_gb() >= MIN_FREE_GB:
            for i in range(budget()):
                f = open(TOKENS / f"t{i:02d}.lock", "a+")
                try:
                    _lock(f)
                except OSError:
                    f.close()
                    continue
                try:
                    yield i
                finally:
                    _unlock(f)
                    f.close()
                return
        time.sleep(poll)


def _lock(f):
    if sys.platform == "win32":
        import msvcrt
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)


def _unlock(f):
    if sys.platform == "win32":
        import msvcrt
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(f.fileno(), fcntl.LOCK_UN)


@contextmanager
def hold(n, poll=0.5):
    """Hold n CPU tokens at once, e.g. for an external process (WSL) that cannot take tokens itself."""
    from contextlib import ExitStack
    with ExitStack() as es:
        for _ in range(n):
            es.enter_context(token(poll))
        yield


def gpu():
    """'cuda' if a CUDA GPU is usable by PyTorch, else 'cpu'."""
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


def torch_threads():
    import torch
    n = TORCH_THREADS[profile()]
    if n:
        torch.set_num_threads(n)


def status():
    used = 0
    if TOKENS.exists():
        for f in TOKENS.glob("t*.lock"):
            try:
                h = open(f, "a+")
                _lock(h)
                _unlock(h)
                h.close()
            except OSError:
                used += 1
    print(f"profile {profile()}: budget {budget()} of {os.cpu_count()} logical CPUs ({100 * PROFILES[profile()]:.0f} %), "
          f"flights running now {used}, free RAM {free_ram_gb():.1f} GB, ML device {gpu()}")


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[1] == "run":            # run N -- command...: hold N tokens while the command runs
        import subprocess
        n, cmd = int(sys.argv[2]), sys.argv[sys.argv.index("--") + 1:]
        with hold(n):
            sys.exit(subprocess.call(cmd))
    if len(sys.argv) > 1 and sys.argv[1] in PROFILES:
        LOCAL.mkdir(parents=True, exist_ok=True)
        PROFILE_FILE.write_text(sys.argv[1])
    status()
# Cups_Y1106
