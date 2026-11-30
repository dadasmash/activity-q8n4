#!/usr/bin/env python
import os
import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
RUNTIME = Path(os.environ.get("LOCALAPPDATA", "")) / "partisan_survey_runtime" / "pydeps"
if RUNTIME.exists():
    sys.path.insert(0, str(RUNTIME))
sys.path.insert(0, str(APP))
os.environ["DJANGO_SETTINGS_MODULE"] = "alternative_project.settings"


def main():
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
