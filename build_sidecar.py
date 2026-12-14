import argparse, ctypes.util, json, os, shutil, socket, subprocess, sys, tempfile, time, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENTRY = ROOT / "src/mgixlab/api/app.py"
PKG_ROOT = ROOT / "src"
TOP_PKG = "mgixlab"
IMPORT_TARGET = "mgixlab.api.app"

IGNORED_DIRS = {
    "src", "frontend", "venv", ".venv", "node_modules", "build", "dist",
    "__pycache__", "checkpoints", ".sim_backups", ".git", ".github",
}
DATA_EXTS = {".json", ".cir", ".spice", ".sp", ".lib", ".mod", ".sub", ".yaml", ".yml", ".csv", ".txt"}

SELF_TEST_PAYLOAD = {
  "experiment": {
    "schema_version": "1.0",
    "id": "dc-resistor-grounded",
    "name": "5 V source with 1 kOhm resistor",
    "components": [
      {
        "id": "V1",
        "model_id": "source.voltage_ideal",
        "model_version": "1.0",
        "parameters": {
          "voltage": 5
        }
      },
      {
        "id": "R1",
        "model_id": "passive.resistor",
        "model_version": "1.0",
        "parameters": {
          "resistance": 1000
        }
      },
      {
        "id": "GND",
        "model_id": "reference.electrical_ground",
        "model_version": "1.0"
      }
    ],
    "connections": [
      {
        "id": "c1",
        "endpoints": [
          {
            "kind": "port",
            "component_id": "V1",
            "port_id": "positive"
          },
          {
            "kind": "port",
            "component_id": "R1",
            "port_id": "a"
          }
        ]
      },
      {
        "id": "c2",
        "endpoints": [
          {
            "kind": "port",
            "component_id": "V1",
            "port_id": "negative"
          },
          {
            "kind": "port",
            "component_id": "GND",
            "port_id": "gnd"
          }
        ]
      },
      {
        "id": "c3",
        "endpoints": [
          {
            "kind": "port",
            "component_id": "R1",
            "port_id": "b"
          },
          {
            "kind": "port",
            "component_id": "GND",
            "port_id": "gnd"
          }
        ]
      }
    ],
    "analyses": [
      {
        "type": "dc_operating_point"
      }
    ]
  }
}

def find_native_ngspice_artifacts():
    binaries = []
    ng_exe = shutil.which("ngspice")
    if ng_exe:
        binaries.append((Path(ng_exe), "."))

    lib_hint = ctypes.util.find_library("ngspice")
    search_dirs = [
        Path("/usr/lib"),
        Path("/usr/lib/x86_64-linux-gnu"),
        Path("/usr/lib/aarch64-linux-gnu"),
        Path("/usr/local/lib"),
        Path("/usr/local/opt/ngspice/lib"),
        Path("/opt/homebrew/lib"),
        Path("/opt/homebrew/opt/ngspice/lib"),
        Path("C:/Spice64/bin"),
        Path("C:/Program Files/ngspice/bin"),
        Path("C:/ProgramData/chocolatey/bin"),
    ]
    choco_ng = Path("C:/ProgramData/chocolatey/lib/ngspice")
    if choco_ng.exists():
        for pat in ("ngspice*.exe", "ngspice*.dll"):
            for match in choco_ng.rglob(pat):
                if match.is_file():
                    binaries.append((match, "."))
    if lib_hint:
        p = Path(lib_hint)
        if p.exists():
            binaries.append((p, "."))
        else:
            for d in search_dirs:
                if d.exists():
                    for match in d.glob(f"*{lib_hint}*"):
                        if match.is_file():
                            binaries.append((match, "."))
    for d in search_dirs:
        if d.exists():
            for pat in ("libngspice*.so*", "libngspice*.dylib", "ngspice*.dll"):
                for match in d.glob(pat):
                    if match.is_file():
                        binaries.append((match, "."))

    seen = set()
    unique = []
    for src_path, dest_dir in binaries:
        real = src_path.resolve()
        if real not in seen:
            seen.add(real)
            unique.append((real, dest_dir))
    return unique

def build_binary() -> Path:
    assert ENTRY.exists(), f"Deterministic entrypoint missing: {ENTRY}"

    launcher = Path(tempfile.gettempdir()) / "mgixlab_sidecar_entry.py"
    launcher.write_text(f"""import argparse, os, sys
from pathlib import Path

base_dir = getattr(sys, "_MEIPASS", str(Path(__file__).resolve().parent))
os.chdir(base_dir)
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)

os.environ["PATH"] = base_dir + os.pathsep + os.environ.get("PATH", "")
for env_key in ("LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"):
    os.environ[env_key] = base_dir + os.pathsep + os.environ.get(env_key, "")
spinit_dir = os.path.join(base_dir, "share", "ngspice")
if os.path.isdir(spinit_dir) and "SPICE_LIB_DIR" not in os.environ:
    os.environ["SPICE_LIB_DIR"] = spinit_dir

from {IMPORT_TARGET} import app
import uvicorn

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args, _ = parser.parse_known_args()
    uvicorn.run(app, host=args.host, port=args.port, workers=1, log_level="info")
""", encoding="utf-8")

    add_data_args = []
    pkg_dir = PKG_ROOT / TOP_PKG
    for item in pkg_dir.rglob("*"):
        if item.is_file() and item.suffix not in (".py", ".pyc") and "__pycache__" not in item.parts:
            rel_parent = item.parent.relative_to(PKG_ROOT)
            add_data_args.extend(["--add-data", f"{item}{os.pathsep}{rel_parent}"])

    for top_item in ROOT.iterdir():
        if top_item.name.startswith(".") or top_item.name in IGNORED_DIRS:
            continue
        if top_item.is_dir():
            add_data_args.extend(["--add-data", f"{top_item}{os.pathsep}{top_item.name}"])
        elif top_item.is_file() and top_item.suffix.lower() in DATA_EXTS:
            add_data_args.extend(["--add-data", f"{top_item}{os.pathsep}."])

    add_bin_args = []
    for bin_path, dest_dir in find_native_ngspice_artifacts():
        print(f"Bundling native Ngspice artifact: {bin_path}")
        add_bin_args.extend(["--add-binary", f"{bin_path}{os.pathsep}{dest_dir}"])

    pyi_cmd = [
        sys.executable, "-m", "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--name", "mgixlab-server",
        "--paths", str(PKG_ROOT),
        "--hidden-import", IMPORT_TARGET,
        "--collect-submodules", TOP_PKG,
        "--collect-submodules", "uvicorn",
        "--collect-submodules", "fastapi",
        "--collect-submodules", "starlette",
        "--collect-submodules", "pydantic",
    ]
    pyi_cmd.extend(add_data_args)
    pyi_cmd.extend(add_bin_args)
    pyi_cmd.append(str(launcher))
    subprocess.run(pyi_cmd, cwd=ROOT, check=True)

    rustc_info = subprocess.check_output(["rustc", "-vV"], text=True)
    triple = next(line.split(":", 1)[1].strip() for line in rustc_info.splitlines() if line.startswith("host:"))
    ext = ".exe" if os.name == "nt" else ""

    bin_dir = ROOT / "frontend/src-tauri/binaries"
    bin_dir.mkdir(parents=True, exist_ok=True)
    dest = bin_dir / f"mgixlab-server-{triple}{ext}"
    shutil.copy2(ROOT / "dist" / f"mgixlab-server{ext}", dest)
    if os.name != "nt":
        dest.chmod(0o755)

    for stale in (ROOT / "frontend/src-tauri/target/release").glob("mgixlab-server*"):
        if stale.is_file():
            stale.unlink()

    print(f"Built sidecar binary: {dest}")
    return dest

def verify_simulation(binary_path: Path):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    base_url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [str(binary_path), "--host", "127.0.0.1", "--port", str(port)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    try:
        healthy = False
        for _ in range(80):
            if proc.poll() is not None:
                break
            try:
                with urllib.request.urlopen(f"{base_url}/api/health", timeout=0.5) as resp:
                    if resp.status == 200:
                        healthy = True
                        break
            except Exception:
                time.sleep(0.25)

        if not healthy:
            out = proc.stdout.read() if proc.stdout else ""
            raise RuntimeError(f"Sidecar failed /api/health check on {base_url}:\n{out}")

        req = urllib.request.Request(
            f"{base_url}/api/simulate",
            data=json.dumps(SELF_TEST_PAYLOAD).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=15) as sim_resp:
                assert sim_resp.status == 200, f"Simulation returned HTTP {sim_resp.status}"
                sim_result = json.loads(sim_resp.read().decode("utf-8"))
                assert sim_result, "Simulation returned empty payload"
                print(f"SELF-TEST PASSED on {base_url}: /api/health=200 and POST /api/simulate=200")
                modular_payload = {
                    "experiment": {
                        "schema_version": "1.0",
                        "id": "dc-supply-modular-check",
                        "name": "Modular DC Supply + Numeric Port Alias Check",
                        "components": [
                            {"id": "V1", "model_id": "source.dc_supply", "model_version": "1.0", "parameters": {"voltage": 5}},
                            {"id": "R1", "model_id": "passive.resistor", "model_version": "1.0", "parameters": {"resistance": 1000}},
                            {"id": "GND", "model_id": "reference.electrical_ground", "model_version": "1.0"},
                        ],
                        "connections": [
                            {"id": "c1", "endpoints": [{"kind": "port", "component_id": "V1", "port_id": "positive"}, {"kind": "port", "component_id": "R1", "port_id": "1"}]},
                            {"id": "c2", "endpoints": [{"kind": "port", "component_id": "V1", "port_id": "negative"}, {"kind": "port", "component_id": "GND", "port_id": "gnd"}]},
                            {"id": "c3", "endpoints": [{"kind": "port", "component_id": "R1", "port_id": "2"}, {"kind": "port", "component_id": "GND", "port_id": "gnd"}]},
                        ],
                        "analyses": [{"type": "dc_operating_point"}],
                    }
                }
                req2 = urllib.request.Request(
                    f"{base_url}/api/simulate",
                    data=json.dumps(modular_payload).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urllib.request.urlopen(req2, timeout=15) as sim_resp2:
                    assert sim_resp2.status == 200, f"Modular simulation returned HTTP {sim_resp2.status}"
                    print(f"MODULAR BUNDLE SELF-TEST PASSED on {base_url}: source.dc_supply + numeric port aliases=200")
        except urllib.error.HTTPError as e:
            err_detail = e.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"POST /api/simulate failed HTTP {e.code}:\n{err_detail}") from e
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true", help="Run live health and circuit simulation test on compiled binary")
    args = ap.parse_args()
    out_bin = build_binary()
    if args.self_test:
        verify_simulation(out_bin)
