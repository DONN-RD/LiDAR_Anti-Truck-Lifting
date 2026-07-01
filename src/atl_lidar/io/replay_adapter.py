"""Adapter for ATL replay text logs and optional exported height CSV files."""

from __future__ import annotations

import csv
import datetime as dt
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional


@dataclass
class ReplayFrame:
    frame_idx: int
    time_of_day: str
    timestamp: str
    status: int
    angle: float
    distance: int
    hoist_height_mm: int
    trolley_counter: int
    hoist_counter: int
    truck_type_raw: int
    container_size_raw: int
    box_weight_kg: int
    operation_mode_raw: int
    point_count: int
    distances: Dict[int, int]


def parse_time_of_day(raw: str) -> str:
    value = raw.strip().rstrip(":")
    for fmt in ("%H:%M:%S.%f", "%H:%M:%S"):
        try:
            parsed = dt.datetime.strptime(value, fmt)
            if "." in value:
                return parsed.strftime("%H:%M:%S.%f")[:-3]
            return parsed.strftime("%H:%M:%S")
        except ValueError:
            continue
    raise ValueError(f"invalid time field: {raw!r}")


def combine_date_time(base_date: Optional[str], time_of_day: str) -> str:
    if not base_date:
        return ""
    date_part = base_date[:10]
    return f"{date_part}T{time_of_day}"


def parse_hex_bytes(raw: str) -> List[int]:
    parts = [part.strip() for part in raw.split(",")]
    if len(parts) != 16:
        raise ValueError(f"expected 16 PLC bytes, got {len(parts)}")
    values: List[int] = []
    for part in parts:
        if not part:
            values.append(0)
            continue
        values.append(int(part, 16))
    return values


def parse_distance_sections(sections: Iterable[str]) -> Dict[int, int]:
    distances: Dict[int, int] = {}
    for section in sections:
        clean = section.split("*", 1)[0]
        parts = clean.split(",")
        if len(parts) < 2:
            continue
        try:
            angle = int(parts[0])
            distance = int(parts[1])
        except ValueError:
            continue
        if angle == 0 and distance == 0:
            break
        distances[angle] = distance
    return distances


def parse_replay_line(line: str, frame_idx: int, base_date: Optional[str] = None) -> ReplayFrame:
    if not line.strip():
        raise ValueError("empty line")

    time_end_index = line.find("$")
    if time_end_index <= 0:
        raise ValueError("missing $ after time field")
    time_of_day = parse_time_of_day(line[:time_end_index])

    data_part = line[time_end_index:]
    pipe_sections = data_part.split("|")
    if len(pipe_sections) < 5:
        raise ValueError(f"expected at least 5 pipe sections, got {len(pipe_sections)}")

    try:
        status = int(pipe_sections[2])
    except ValueError as exc:
        raise ValueError(f"invalid status: {pipe_sections[2]!r}") from exc

    angle_parts = pipe_sections[3].split(",")
    if len(angle_parts) < 2:
        raise ValueError("invalid angle/distance section")
    angle = float(angle_parts[0])
    distance = int(angle_parts[1])

    pcl_data = parse_hex_bytes(pipe_sections[4])
    hoist_height_mm = pcl_data[1] + (pcl_data[0] << 8)
    trolley_counter = pcl_data[5] + (pcl_data[4] << 8)
    hoist_counter = pcl_data[7] + (pcl_data[6] << 8)
    truck_type_raw = pcl_data[3]
    container_size_raw = pcl_data[9]
    box_weight_kg = pcl_data[11] + (pcl_data[10] << 8)
    operation_mode_raw = pcl_data[12]
    distances = parse_distance_sections(pipe_sections[5:])

    return ReplayFrame(
        frame_idx=frame_idx,
        time_of_day=time_of_day,
        timestamp=combine_date_time(base_date, time_of_day),
        status=status,
        angle=angle,
        distance=distance,
        hoist_height_mm=hoist_height_mm,
        trolley_counter=trolley_counter,
        hoist_counter=hoist_counter,
        truck_type_raw=truck_type_raw,
        container_size_raw=container_size_raw,
        box_weight_kg=box_weight_kg,
        operation_mode_raw=operation_mode_raw,
        point_count=len(distances),
        distances=distances,
    )


def decode_replay_file(path: Path, base_date: Optional[str] = None) -> Iterator[ReplayFrame]:
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for frame_idx, line in enumerate(handle):
            if not line.strip():
                continue
            yield parse_replay_line(line.rstrip("\r\n"), frame_idx, base_date=base_date)


def load_exported_height_csv(path: Path) -> List[Dict[str, str]]:
    """Load a manual height export CSV if the GUI has already produced one.

    Expected useful columns include event_id, frame_idx, timestamp, and
    hoist_height_mm. Extra columns are preserved by csv.DictReader.
    """
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
    required_any = {"hoist_height_mm", "height_mm", "container_height_mm"}
    if not reader.fieldnames or not (set(reader.fieldnames) & required_any):
        raise ValueError(
            "manual CSV must contain one of: hoist_height_mm, height_mm, container_height_mm"
        )
    return rows
