# Atl_Replay Probe

- Generated at: 2026-06-26T00:34:37
- Replay dir: `<REPO_ROOT>\Atl_Replay`

## Executable-Like Files

- `bin\Debug\net8.0-windows\Atl_Replay.exe`

## Important Files

- `Atl_Replay.csproj` (306 bytes)
- `Atl_Replay.sln` (1004 bytes)
- `bin\Debug\Atl_Replay.7z` (1152055 bytes)
- `bin\Debug\PortATL_20250411_070956.txt` (18452480 bytes)
- `bin\Debug\net8.0-windows\portatl_safe_0001.txt` (12236789 bytes)
- `bin\Debug\net8.0-windows\Atl_Replay.deps.json` (422 bytes)
- `bin\Debug\net8.0-windows\Atl_Replay.dll` (26624 bytes)
- `bin\Debug\net8.0-windows\Atl_Replay.exe` (151552 bytes)
- `bin\Debug\net8.0-windows\Atl_Replay.pdb` (20608 bytes)
- `bin\Debug\net8.0-windows\Atl_Replay.runtimeconfig.json` (443 bytes)
- `bin\Debug\net8.0-windows\portatl_alarm_0013.txt` (12236789 bytes)
- `frmMain.cs` (24253 bytes)
- `frmMain.Designer.cs` (9414 bytes)
- `frmMain.resx` (5951 bytes)
- `Program.cs` (509 bytes)

## Safe Help Probes

### `bin\Debug\net8.0-windows\Atl_Replay.exe`

| Arg | Status | Return code | Stdout | Stderr |
| --- | --- | --- | --- | --- |
| --help | timeout |  |  |  |
| -h | timeout |  |  |  |
| /? | timeout |  |  |  |

## Source Findings

- Program.cs defines a GUI entry point with no command-line args.
- frmMain.cs contains ParseLine and ReadReplayFile logic for replay text logs.
- PLC height formula found: containerHeight = data[1] + (data[0] << 8).

## Manual Fallback Procedure

- Open Atl_Replay.exe from Atl_Replay\bin\Debug\net8.0-windows.
- Use the GUI file-open button to select one raw replay text/log file.
- Inspect the PLC panel for container height in mm.
- If a manual CSV export is produced later, save it with columns including event_id, frame_idx or timestamp, and hoist_height_mm.
- scripts\03_decode_heights.py can load such a CSV through --exported-height-csv.

## Decision

- The bundled executable appears GUI-oriented; automatic decoding for experiments uses the Python adapter implemented from the visible C# parsing logic.
- Atl_Replay files were inspected but not modified.
