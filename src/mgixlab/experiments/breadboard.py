"""
Electrical & physical geometry of the standard 830-point solderless breadboard.

Terminal strips:
    A-E on each numbered row (1..63) are electrically connected.
    F-J on each numbered row (1..63) are electrically connected.
    The centre trench separates the two groups (0.3" DIP IC straddle spacing).

Power rails:
    P1, P2 (top rails) and P3, P4 (bottom rails) are independent.
    Each rail is split into upper (1-25) and lower (26-50) isolated sections.
"""

from __future__ import annotations

import math
import re


_TERMINAL_PATTERN = re.compile(
    r"^([A-J])0*([1-9]|[1-5][0-9]|6[0-3])$"
)

_RAIL_PATTERN = re.compile(
    r"^P([1-4])[-_:.]0*([1-9]|[1-4][0-9]|50)$"
)

# Canonical 900x299 board geometry constants (synchronized with tinkercad2d.jsx)
BOARD_WIDTH = 900.0
BOARD_HEIGHT = 299.0

_TERMINAL_START_X = 58.0
_TERMINAL_STEP_X = 12.645
_TERMINAL_ROW_Y: dict[str, float] = {
    "E": 84.0,
    "D": 98.0,
    "C": 112.0,
    "B": 126.0,
    "A": 140.0,
    "F": 166.0,
    "G": 180.0,
    "H": 194.0,
    "I": 208.0,
    "J": 222.0,
}

_RAIL_Y: dict[int, float] = {
    1: 30.0,   # Top + rail
    2: 44.0,   # Top - rail
    3: 252.0,  # Bottom + rail
    4: 266.0,  # Bottom - rail
}
_RAIL_UPPER_START_X = 76.0
_RAIL_LOWER_START_X = 468.0
_RAIL_GROUP_STEP_X = 75.87   # 6 terminal pitches per 5-hole rail cluster
_RAIL_HOLE_STEP_X = 12.645


def normalize_breadboard_hole(hole_id: str) -> str:
    """Normalize user/UI hole aliases into canonical form (e.g., 'A1', 'P1-1').

    Raises ValueError for an invalid hole identifier.
    """
    if not isinstance(hole_id, str):
        raise ValueError("Breadboard hole identifier must be a string.")

    cleaned = hole_id.strip().upper()

    terminal = _TERMINAL_PATTERN.fullmatch(cleaned)
    if terminal:
        column = terminal.group(1)
        row = int(terminal.group(2))
        return f"{column}{row}"

    rail = _RAIL_PATTERN.fullmatch(cleaned)
    if rail:
        rail_number = int(rail.group(1))
        position = int(rail.group(2))
        return f"P{rail_number}-{position}"

    raise ValueError(f"Invalid 830-point breadboard hole: {hole_id!r}")


def breadboard_hole_group(hole_id: str) -> str:
    """Return the internal electrical strip containing a hole.

    Raises ValueError for an invalid hole identifier.
    """
    canonical = normalize_breadboard_hole(hole_id)

    terminal = _TERMINAL_PATTERN.fullmatch(canonical)
    if terminal:
        column = terminal.group(1)
        row = int(terminal.group(2))
        side = "left" if column in "ABCDE" else "right"
        return f"terminal:{row}:{side}"

    rail = _RAIL_PATTERN.fullmatch(canonical)
    if rail:
        rail_number = int(rail.group(1))
        position = int(rail.group(2))
        section = "upper" if position <= 25 else "lower"
        return f"rail:P{rail_number}:{section}"

    raise ValueError(f"Invalid 830-point breadboard hole: {hole_id!r}")


def is_valid_breadboard_hole(hole_id: str) -> bool:
    try:
        normalize_breadboard_hole(hole_id)
        return True
    except (ValueError, TypeError):
        return False


def all_breadboard_holes() -> list[str]:
    """Return all 830 canonical hole identifiers."""
    terminal_holes = [
        f"{column}{row}"
        for row in range(1, 64)
        for column in "ABCDEFGHIJ"
    ]

    rail_holes = [
        f"P{rail}-{position}"
        for rail in range(1, 5)
        for position in range(1, 51)
    ]

    return terminal_holes + rail_holes


def connected_breadboard_holes(hole_id: str) -> list[str]:
    """Return all canonical holes electrically tied to `hole_id`."""
    canonical = normalize_breadboard_hole(hole_id)

    terminal = _TERMINAL_PATTERN.fullmatch(canonical)
    if terminal:
        column = terminal.group(1)
        row = int(terminal.group(2))
        cols = "ABCDE" if column in "ABCDE" else "FGHIJ"
        return [f"{c}{row}" for c in cols]

    rail = _RAIL_PATTERN.fullmatch(canonical)
    if rail:
        rail_number = int(rail.group(1))
        position = int(rail.group(2))
        start = 1 if position <= 25 else 26
        return [f"P{rail_number}-{pos}" for pos in range(start, start + 25)]

    raise ValueError(f"Invalid 830-point breadboard hole: {hole_id!r}")


def breadboard_groups() -> dict[str, list[str]]:
    """Return a mapping of every electrical group ID to its member holes."""
    groups: dict[str, list[str]] = {}
    for row in range(1, 64):
        groups[f"terminal:{row}:left"] = [f"{c}{row}" for c in "ABCDE"]
        groups[f"terminal:{row}:right"] = [f"{c}{row}" for c in "FGHIJ"]
    for rail in range(1, 5):
        groups[f"rail:P{rail}:upper"] = [f"P{rail}-{pos}" for pos in range(1, 26)]
        groups[f"rail:P{rail}:lower"] = [f"P{rail}-{pos}" for pos in range(26, 51)]
    return groups


def breadboard_hole_coordinates(
    hole_id: str,
    normalized_1024: bool = False,
) -> tuple[float, float]:
    """Return (x, y) coordinates for a hole on the 900x299 board (or 1024x1024 grid)."""
    canonical = normalize_breadboard_hole(hole_id)

    terminal = _TERMINAL_PATTERN.fullmatch(canonical)
    if terminal:
        column = terminal.group(1)
        row = int(terminal.group(2))
        x = _TERMINAL_START_X + (row - 1) * _TERMINAL_STEP_X
        y = _TERMINAL_ROW_Y[column]
    else:
        rail = _RAIL_PATTERN.fullmatch(canonical)
        assert rail is not None
        rail_number = int(rail.group(1))
        position = int(rail.group(2))
        is_upper = position <= 25
        local_idx = (position - 1) if is_upper else (position - 26)
        group_idx = local_idx // 5
        within_group = local_idx % 5
        base_x = _RAIL_UPPER_START_X if is_upper else _RAIL_LOWER_START_X
        x = base_x + group_idx * _RAIL_GROUP_STEP_X + within_group * _RAIL_HOLE_STEP_X
        y = _RAIL_Y[rail_number]

    if normalized_1024:
        return (
            round((x / BOARD_WIDTH) * 1024.0, 2),
            round((y / BOARD_HEIGHT) * 1024.0, 2),
        )
    return (round(x, 2), round(y, 2))


def all_breadboard_hole_geometry(
    normalized_1024: bool = False,
) -> dict[str, dict[str, object]]:
    """Return full coordinate & electrical group metadata for all 830 holes."""
    layout: dict[str, dict[str, object]] = {}
    for hole_id in all_breadboard_holes():
        x, y = breadboard_hole_coordinates(hole_id, normalized_1024=normalized_1024)
        layout[hole_id] = {
            "hole_id": hole_id,
            "group": breadboard_hole_group(hole_id),
            "x": x,
            "y": y,
        }
    return layout


def nearest_breadboard_hole(
    x: float,
    y: float,
    max_distance: float = 14.0,
) -> str | None:
    """Snap a 900x299 board-local coordinate to the nearest hole within `max_distance`."""
    best_hole: str | None = None
    best_dist = float(max_distance)
    for hole_id in all_breadboard_holes():
        hx, hy = breadboard_hole_coordinates(hole_id, normalized_1024=False)
        dist = math.hypot(x - hx, y - hy)
        if dist <= best_dist:
            best_dist = dist
            best_hole = hole_id
    return best_hole


def dip_ic_breadboard_holes(start_row: int, pin_count: int) -> list[str]:
    """Return canonical DIP-package breadboard holes straddling the center trench.

    Pins 1..(N/2) sit along row E (left-to-right), and pins (N/2 + 1)..N sit along
    row F (right-to-left) following standard JEDEC DIP numbering.
    """
    if pin_count < 4 or pin_count % 2 != 0:
        raise ValueError("DIP pin_count must be an even integer >= 4.")
    half = pin_count // 2
    if start_row < 1 or (start_row + half - 1) > 63:
        raise ValueError(
            f"DIP-{pin_count} starting at row {start_row} exceeds breadboard bounds (1..63)."
        )
    bottom_pins = [f"E{start_row + i}" for i in range(half)]
    top_pins = [f"F{start_row + half - 1 - i}" for i in range(half)]
    return bottom_pins + top_pins
