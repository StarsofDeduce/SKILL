"""Run isolated protocol tests with system OpenSSH and throwaway keys. No scene is opened."""
import argparse
import importlib
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
CORE = ("smoke", "delivery", "devices", "light_response", "studio", "regions", "print_output", "blind_review", "assembly", "cloth_report")
IMAGE = ("final_zoom","blind_flow")
MODULES = ("numpy", "cv2", "OpenEXR", "PyOpenColorIO", "PIL.Image", "psd_tools")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", action="store_true",
                        help="Also load the image dependencies and test the 16 original-size crops")
    args = parser.parse_args()
    if sys.version_info < (3, 11):
        parser.error("Python 3.11+ is required. Python 3.12 is recommended.")
    if not __debug__:
        parser.error("Run without -O. Some tests rely on assertions.")
    if args.full:
        for name in MODULES:
            try:
                importlib.import_module(name)
            except (ImportError, OSError) as exc:
                print(f"Cannot load {name}. Install requirements.txt in this Python environment.\n{exc}",
                      file=sys.stderr)
                return 2
    runs = CORE + (IMAGE if args.full else ())
    failed = []
    with tempfile.TemporaryDirectory(prefix="cos-check-") as scratch:
        for test in runs:
            target = ROOT / "tests" / f"{test}.py"
            print(f"--- {test} ---", flush=True)
            try:
                proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(target)],
                                      cwd=scratch, timeout=300, check=False)
                if proc.returncode:
                    failed.append(test)
            except subprocess.TimeoutExpired:
                print(f"Timeout in {test}", file=sys.stderr)
                failed.append(test)
    if failed:
        print("FAILED " + ", ".join(failed), file=sys.stderr)
        return 1
    print(f"CHECK_OK {len(runs)}/{len(runs)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
