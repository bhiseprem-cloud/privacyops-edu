"""Seed the fictional demonstration workspace from the repository root."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.seed import seed  # noqa: E402


if __name__ == "__main__":
    seed()
    print("Synthetic demo data seeded. Seed passwords are for local demonstration only.")
