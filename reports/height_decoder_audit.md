# Atl_Replay Height Encoding Audit

- Generated at: 2026-06-26T15:03:44
- Replay dir: `<REPO_ROOT>\Atl_Replay`
- File inventory: `<REPO_ROOT>\processed\replay_file_inventory.csv`

## Inventory Summary

| Category | Files |
| --- | --- |
| config | 5 |
| dll | 1 |
| exe | 1 |
| sample | 3 |
| source | 4 |

## Height-Related Source Matches

| File | Line | Snippet |
| --- | --- | --- |
| Atl_Replay\Atl_Replay.csproj | 3 | <PropertyGroup> |
| Atl_Replay\Atl_Replay.csproj | 9 | </PropertyGroup> |
| Atl_Replay\Atl_Replay.sln | 19 | GlobalSection(SolutionProperties) = preSolution |
| Atl_Replay\bin\Debug\net8.0-windows\Atl_Replay.runtimeconfig.json | 14 | "configProperties": { |
| Atl_Replay\frmMain.cs | 78 | if (i < relay.pclData.Length) |
| Atl_Replay\frmMain.cs | 79 | relay.pclData[i] = b; |
| Atl_Replay\frmMain.cs | 241 | public byte[] pclData = new byte[16]; // ����ʵ�����ݿ�����Ҫ�������� |
| Atl_Replay\frmMain.cs | 261 | return ParsePLCData(pclData); |
| Atl_Replay\frmMain.cs | 279 | public static string ParsePLCData(byte[] data) |
| Atl_Replay\frmMain.cs | 287 | int containerHeight = data[1] + (data[0] << 8); |
| Atl_Replay\frmMain.cs | 291 | sb.AppendLine($"��װ��߶� = {containerHeight} mm"); |
| Atl_Replay\frmMain.cs | 297 | int trolleyCounter = data[5] + (data[4] << 8); // С�������� |
| Atl_Replay\frmMain.cs | 298 | int hoistCounter = data[7] + (data[6] << 8);  // ��˿�������� |
| Atl_Replay\frmMain.cs | 300 | sb.AppendLine($"С��������ֵ = {trolleyCounter}"); |
| Atl_Replay\frmMain.cs | 301 | sb.AppendLine($"��˿��������ֵ = {hoistCounter}"); |
| Atl_Replay\frmMain.cs | 412 | Math.Max(1, pictureBox.Height), |
| Atl_Replay\frmMain.cs | 439 | float scaleY = drawingSurface.Height / yRange; |
| Atl_Replay\frmMain.cs | 454 | axisLayer = new Bitmap(drawingSurface.Width, drawingSurface.Height); |
| Atl_Replay\frmMain.cs | 508 | transformMatrix.Translate(drawingSurface.Width, drawingSurface.Height, MatrixOrder.Append); |
| Atl_Replay\frmMain.cs | 512 | transformMatrix.Translate(0, drawingSurface.Height, MatrixOrder.Append); |
| Atl_Replay\frmMain.cs | 551 | if (xAxisY >= 0 && xAxisY <= drawingSurface.Height) |
| Atl_Replay\frmMain.cs | 558 | g.DrawLine(AxisPen, yAxisX, 0, yAxisX, drawingSurface.Height); |
| Atl_Replay\frmMain.cs | 590 | if (xAxisY >= 0 && xAxisY <= drawingSurface.Height) |
| Atl_Replay\frmMain.cs | 615 | screenY - labelSize.Height / 2); |

## Safe Help Probes

| Command | Status | Stdout | Stderr |
| --- | --- | --- | --- |
| <REPO_ROOT>\Atl_Replay\bin\Debug\net8.0-windows\Atl_Replay.exe --help | timeout |  |  |
| <REPO_ROOT>\Atl_Replay\bin\Debug\net8.0-windows\Atl_Replay.exe -h | timeout |  |  |
| <REPO_ROOT>\Atl_Replay\bin\Debug\net8.0-windows\Atl_Replay.exe /? | timeout |  |  |

## Interpretation

- The visible C# source labels bytes 0-1 as container height.
- The same source labels bytes 4-5 as trolley counter and bytes 6-7 as hoist counter.
- This audit does not modify Atl_Replay files or raw ATL data.
- Dynamic counter candidates require manual or vendor validation before being treated as millimeter height.
