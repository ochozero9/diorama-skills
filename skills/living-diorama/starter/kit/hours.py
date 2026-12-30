import json
import math
from pathlib import Path

PRINTS = json.loads((Path(__file__).resolve().parents[1] / "site" / "code" / "hours.json").read_text())

HOURS = {
    "night": {"sun": ((0.44, 0.6, 1.0), 1.5, 30, 3.0, 142), "sky": ((0.045, 0.08, 0.17), (0.008, 0.016, 0.05), 0.8), "fill": ((1.0, 0.74, 0.5), 0.16), "clouds": 0.0},
    "dawn": {"sun": ((1.0, 0.66, 0.44), 4.2, 12, 3.0, 112), "sky": ((0.95, 0.66, 0.56), (0.24, 0.34, 0.58), 0.62), "fill": ((0.82, 0.8, 1.0), 0.2), "clouds": 0.4},
    "day": {"sun": ((1.0, 0.93, 0.8), 5.2, 38, 1.2, 62), "sky": ((0.7, 0.84, 0.98), (0.14, 0.34, 0.74), 0.72), "fill": ((1.0, 0.96, 0.9), 0.2), "clouds": 0.35},
    "evening": {"sun": ((1.0, 0.54, 0.22), 5.6, 13, 2.5, 96), "sky": ((1.0, 0.56, 0.32), (0.2, 0.26, 0.52), 0.58), "fill": ((1.0, 0.8, 0.7), 0.2), "clouds": 0.4},
}


def toward(high, around):
    flat, up = math.radians(around), math.radians(high)
    return (math.sin(flat) * math.cos(up), -math.cos(flat) * math.cos(up), math.sin(up))


def light(studio, hour, side="left"):
    if hour not in HOURS:
        raise SystemExit(f"Error: the hour is {hour!r}. Use one of: {', '.join(HOURS)}.")
    plan = HOURS[hour]
    turn = -1 if side == "left" else 1
    color, strength, high, wide, around = plan["sun"]
    studio.sun("sun", toward(high, turn * around), color, strength, wide)
    low, top, bright = plan["sky"]
    studio.sky("sky", low, bright, top=top, clouds=plan["clouds"])
    color, strength = plan["fill"]
    studio.sun("fill", toward(38, -turn * 25), color, strength, 60)
