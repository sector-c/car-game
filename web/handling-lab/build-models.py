"""Build the browser lab's original Carkit GLBs from the repository source specs."""
import argparse, concurrent.futures, pathlib, shutil, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent
CARKIT = ROOT.parents[1] / "tools" / "carkit"
KEYS = "bubbi coyote dachs falcata hakuba hibari kestrel pronghorn suzaku tabi vantir".split()

def build(key, target, blender):
    with tempfile.TemporaryDirectory(prefix="carkit-lab-") as out:
        args = ["build.py", f"cars/{key}.py", out, "--no-render"]
        expr = f"import sys,runpy;sys.path.insert(0,'.');sys.argv={args!r};runpy.run_path('build.py',run_name='__main__')"
        cmd = [blender, "-t", "1", "--background", "--python-expr", expr] if blender else [sys.executable, *args]
        proc = subprocess.run(cmd, cwd=CARKIT, capture_output=True, text=True)
        models = list(pathlib.Path(out).glob("*.glb"))
        model = models[0] if len(models)==1 else pathlib.Path(out) / "missing.glb"
        if proc.returncode or not model.is_file():
            raise RuntimeError(f"{key}: {proc.stdout}\n{proc.stderr}")
        shutil.copyfile(model, target / f"{key}.glb")
        return key

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--blender", default=shutil.which("blender"), help="Blender executable; without one, use this Python's bpy module")
    parser.add_argument("--jobs", default=3, type=int)
    opts = parser.parse_args()
    target = ROOT / "dist" / "models"
    target.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=opts.jobs) as pool:
        for key in pool.map(lambda key: build(key, target, opts.blender), KEYS):
            print("Built", key, flush=True)
