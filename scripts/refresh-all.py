"""Run the complete weekly flyer refresh and build pipeline for Matjakta.

Steps:
  1. Refresh the 5 core chains (REMA 1000, KIWI, Extra, MENY, SPAR) directly + standalone hotspots
  2. Refresh the 4 extra chains (Obs, Bunnpris, Joker, Matkroken) directly + standalone hotspots
  3. Refresh the 6 regional editions (Extra Vest/Midt/Nord, KIWI/SPAR Nord, Helgø MENY)
  4. Match offers against Oda.com (non-fatal if Oda API is temporarily unavailable)
  5. Build the deployable static site into dist/
"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
FORCE_ARGS = ["--force"] if "--force" in sys.argv else []
SKIP_ODA = "--skip-oda" in sys.argv
SKIP_REGIONS = "--skip-regions" in sys.argv


def run_step(label: str, args: list[str], *, optional: bool = False):
    print(f"\n=== {label} ===", flush=True)
    result = subprocess.run([sys.executable, *args], cwd=ROOT)
    if result.returncode != 0:
        if optional:
            print(f"WARNING: {label} exited with code {result.returncode}; continuing.", flush=True)
        else:
            raise SystemExit(result.returncode)


def main():
    run_step("Core chains (REMA, KIWI, Extra, MENY, SPAR)", ["scripts/refresh-core-chains.py", *FORCE_ARGS])
    run_step("Extra chains (Obs, Bunnpris, Joker, Matkroken)", ["scripts/fetch-extra-chains.py", *FORCE_ARGS])
    if not SKIP_REGIONS:
        run_step("Regional editions", ["scripts/fetch-regions.py", *FORCE_ARGS])
    if not SKIP_ODA:
        run_step("Oda price matching", ["scripts/match-oda.py"], optional=True)
    run_step("Build static site (dist/)", ["build.py"])
    print("\nRefresh pipeline completed successfully.", flush=True)


if __name__ == "__main__":
    main()
