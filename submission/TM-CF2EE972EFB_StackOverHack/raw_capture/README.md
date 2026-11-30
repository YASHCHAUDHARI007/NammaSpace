# Original capture files

Status: original recordings have not been supplied. No original capture video is included yet.

Copy the original phone files here without trimming, filters, stabilization, speed changes, or transcoding. Keep the original names. Do not place the generated walkthrough here. If the official sample specifies another layout or naming rule, use that rule.

`capture_log.csv` has a proposed header and no data rows. Check its columns against the official raw_capture README before submission. Do not invent capture dates, devices, operators, settings, or checksums.

For each original file, record its name, room/space, operator, device, capture start time with time zone, duration, resolution, frame rate, original-file SHA-256, and notes. Use metadata and the capture operator to confirm facts.

The Floor 1 assets cover Rooms 501, 503, 504, and 505 and the corridor. Room 502 has no independent capture. Include the original phone videos required by the guide. Keep original LiDAR exports as extra evidence if available. Do not substitute keyframes or rendered views for required phone videos.

```bash
ffprobe -v error -show_entries format=duration:stream=width,height,avg_frame_rate -of json ORIGINAL.MP4
shasum -a 256 ORIGINAL.MP4
```

Set the Drive folder and every uploaded file to **Anyone with the link / Viewer**. Check each file from a signed-out browser before submission.
