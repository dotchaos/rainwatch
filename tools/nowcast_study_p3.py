"""Part 3 of the nowcast data pass (storms split across parallel runs): Dec 3, Dec 24."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nowcast_study  # noqa: E402

if __name__ == "__main__":
    nowcast_study.main(only=['Dec 3', 'Dec 24'], tag="nowcast_study_p3")
