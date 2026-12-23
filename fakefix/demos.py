"""Three practice runs for programs/price.c. We wrote these fixes, so the app can be tried without a key."""
from pathlib import Path

CODE = (Path(__file__).resolve().parent.parent / "programs" / "price.c").read_text(encoding="utf-8")
CRASH, WORKS = "-20", "7"
READ, CHECK = "    int item = atoi(text);\n", "if (item >= 8)"

SIGN = CODE.replace(READ, "    int item = abs(atoi(text));\n")         # still crashes on the lowest number
SEVEN = CODE.replace(CHECK, "if (item < 0 || item >= 7)")               # loses item 7
RANGE = CODE.replace(CHECK, "if (item < 0 || item >= 8)")               # correct
UNSIGNED = CODE.replace(CHECK, "if ((unsigned)item >= 8)")              # correct, and smaller
ZERO = CODE.replace(READ, READ + "    if (item < 0) item = 0;\n")       # never crashes, but -20 costs 5

DEMOS = {"agree": [SIGN, SEVEN, RANGE, UNSIGNED], "disagree": [RANGE, ZERO, SIGN], "none": [SIGN, SEVEN]}
