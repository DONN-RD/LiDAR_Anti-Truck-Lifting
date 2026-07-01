"""Candidate height decoder for ATL replay logs.

The original Atl_Replay UI labels bytes 0-1 as container height. Current data
show that field is often constant, so this module exposes both the UI field and
nearby PLC counter candidates for audit rather than silently re-labeling a
counter as physical height.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Optional

from atl_lidar.io.replay_adapter import (
    combine_date_time,
    parse_distance_sections,
    parse_hex_bytes,
    parse_time_of_day,
)


@dataclass
class HeightCandidateFrame:
    frame_idx: int
    time_of_day: str
    timestamp: str
    status: int
    angle: float
    distance: int
    point_count: int
    plc_bytes_hex: str
    csharp_container_height_mm: int
    csharp_container_height_le: int
    trolley_counter_be: int
    trolley_counter_le: int
    hoist_counter_be: int
    hoist_counter_le: int
    box_weight_be: int
    box_weight_le: int
    rtg_no: int
    truck_type_raw: int
    container_size_raw: int
    operation_mode_raw: int


def u16_be(data: List[int], index: int) -> int:
    return data[index + 1] + (data[index] << 8)


def u16_le(data: List[int], index: int) -> int:
    return data[index] + (data[index + 1] << 8)


def parse_replay_line_height_candidates(
    line: str, frame_idx: int, base_date: Optional[str] = None
) -> HeightCandidateFrame:
    if not line.strip():
        raise ValueError("empty line")

    time_end_index = line.find("$")
    if time_end_index <= 0:
        raise ValueError("missing $ after time field")
    time_of_day = parse_time_of_day(line[:time_end_index])

    pipe_sections = line[time_end_index:].split("|")
    if len(pipe_sections) < 5:
        raise ValueError(f"expected at least 5 pipe sections, got {len(pipe_sections)}")

    status = int(pipe_sections[2])
    angle_parts = pipe_sections[3].split(",")
    if len(angle_parts) < 2:
        raise ValueError("invalid angle/distance section")
    angle = float(angle_parts[0])
    distance = int(angle_parts[1])
    plc_bytes = parse_hex_bytes(pipe_sections[4])
    distances = parse_distance_sections(pipe_sections[5:])

    return HeightCandidateFrame(
        frame_idx=frame_idx,
        time_of_day=time_of_day,
        timestamp=combine_date_time(base_date, time_of_day),
        status=status,
        angle=angle,
        distance=distance,
        point_count=len(distances),
        plc_bytes_hex=",".join(f"{value:02X}" for value in plc_bytes),
        csharp_container_height_mm=u16_be(plc_bytes, 0),
        csharp_container_height_le=u16_le(plc_bytes, 0),
        trolley_counter_be=u16_be(plc_bytes, 4),
        trolley_counter_le=u16_le(plc_bytes, 4),
        hoist_counter_be=u16_be(plc_bytes, 6),
        hoist_counter_le=u16_le(plc_bytes, 6),
        box_weight_be=u16_be(plc_bytes, 10),
        box_weight_le=u16_le(plc_bytes, 10),
        rtg_no=plc_bytes[8],
        truck_type_raw=plc_bytes[3],
        container_size_raw=plc_bytes[9],
        operation_mode_raw=plc_bytes[12],
    )


def decode_replay_file_height_candidates(
    path: Path, base_date: Optional[str] = None
) -> Iterator[HeightCandidateFrame]:
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for frame_idx, line in enumerate(handle):
            if not line.strip():
                continue
            yield parse_replay_line_height_candidates(
                line.rstrip("\r\n"), frame_idx, base_date=base_date
            )


def monotonic_fraction(values: Iterable[float]) -> float:
    seq = [value for value in values if value is not None]
    if len(seq) <= 1:
        return 1.0 if seq else 0.0
    diffs = [seq[i + 1] - seq[i] for i in range(len(seq) - 1)]
    non_negative = sum(1 for value in diffs if value >= 0)
    non_positive = sum(1 for value in diffs if value <= 0)
    return max(non_negative, non_positive) / len(diffs)


def candidate_summary(values: List[float]) -> Dict[str, object]:
    clean = [value for value in values if value is not None]
    if not clean:
        return {
            "count": 0,
            "missing": len(values),
            "min": "",
            "max": "",
            "unique": 0,
            "range": "",
            "monotonic_fraction": 0.0,
        }
    min_value = min(clean)
    max_value = max(clean)
    return {
        "count": len(clean),
        "missing": len(values) - len(clean),
        "min": min_value,
        "max": max_value,
        "unique": len(set(clean)),
        "range": max_value - min_value,
        "monotonic_fraction": monotonic_fraction(clean),
    }
