# SST Anomaly Timelapse

Timelapse video of global Sea Surface Temperature (SST) anomalies using daily 5km imagery from [NOAA Coral Reef Watch](https://coralreefwatch.noaa.gov/) (v3.1), covering 2025–2026.

![NOAA CRW SSTA sample](https://www.ncei.noaa.gov/data/oceans/crw/5km/v3.1/image_browse/daily/ssta/png/2025/ct5km_ssta_v3.1_global_20250101.png)

## Quick Start

```bash
# 1. Download daily SSTA images (~515 MB)
bash download_ssta.sh

# 2. Generate the timelapse video
python3 create_ssta_video.py
```

The output video is saved as `ssta_anomaly_2025_2026.mp4`.

## Latest data refresh

Refreshed on **14 December 2026**.

- Added 25 days of daily SSTA images and NetCDF data. Both datasets cover **1 January 2025–13 December 2026**, with 712 consecutive dates. NCEI supplied the new files through 12 December and the NOAA STAR mirror supplied 13 December.
- `data/raw/latest` points to `data/raw/20261214/`. All eight files passed size, SHA-256 and parser checks. Monthly OISST and trade winds extend through November, weekly OISST through 9 December, and ONI and RONI through September–November. The latest warm water volume data cover October.
- Regenerated the daily and monthly CSVs, `ssta_analysis.png` and the 712-frame timelapse locally. Git ignores downloads and generated outputs.
- The latest observations are summarized in [the El Niño report](el_nino_2026_report.md). The forecast uses its original October initialization.

To refresh the quantitative data and ENSO snapshot as well as the images:

```bash
bash download_ssta_nc.sh
bash fetch_enso_indices.sh
.venv/bin/python analyze_ssta.py
```

If recent days are missing from NCEI, rerun the downloaders against the STAR mirror:

```bash
BASE_URL=https://www.star.nesdis.noaa.gov/pub/socd/mecb/crw/data/5km/v3.1_op/image_browse/daily/ssta/png bash download_ssta.sh
BASE_URL=https://www.star.nesdis.noaa.gov/pub/socd/mecb/crw/data/5km/v3.1_op/nc/v1.0/daily/ssta bash download_ssta_nc.sh
```

## Compare El Niño peaks

The [peak comparison](el_nino_2026_report.md#peak-maps-across-five-el-niños) maps four historical events and the 2026–27 peak so far on one NOAA OISST scale. Regenerate the figure from the latest downloaded ENSO index snapshot with the comparison script.

```bash
.venv/bin/python compare_el_nino_peaks.py
```

Pass `--snapshot 20261214` to reproduce the December edition or `--lang es` to generate the [Spanish figure](el_nino_peak_comparison_es.png). The script caches the NOAA PSL gridded inputs under `data/oisst_peak_comparison/`.

Generate the [Spanish ranking for phones](el_nino_peak_ranking_es.png) with one map per row, ordered by the Niño 3.4 anomaly.

```bash
.venv/bin/python compare_el_nino_peaks.py --layout mobile --lang es
```

Use `--layout regions --lang es` to [compare three box placements](el_nino_region_comparison_es.png) for the current event.

For the [Niño 1+2 ranking](el_nino_peak_ranking_nino12_es.png), the script selects each event’s warmest three-month period in the coastal region, using a search window from January of the starting year through the following August.

```bash
.venv/bin/python compare_el_nino_peaks.py --layout mobile --region 1+2 --lang es
```

## Scripts

| Script | Description |
|--------|-------------|
| `download_ssta.sh` | Downloads daily SSTA PNG images from NOAA for 2025 (full year) and 2026 (up to today). Uses 10 parallel connections and skips already-downloaded files, so re-running it fetches only new data. |
| `create_ssta_video.py` | Assembles all downloaded images into an MPEG-4 MP4 timelapse at 15 fps. |
| `download_ssta_nc.sh` | Downloads daily gridded SSTA NetCDF data, skipping existing files. |
| `analyze_ssta.py` | Computes daily and monthly statistics and regional anomalies; exports CSVs and a plot. |
| `fetch_enso_indices.sh` | Downloads an immutable dated ENSO index snapshot with source metadata and checksums. |

## Requirements

- **bash**, **curl** (macOS/Linux)
- **Python 3** with `opencv-python` (`pip install opencv-python`)
- For quantitative analysis: `xarray netCDF4 numpy pandas matplotlib`.
- **ffmpeg** (optional, used for H.264 re-encoding)

## Data Source

- **Dataset:** NOAA Coral Reef Watch Daily Global 5km SST Anomaly (v3.1)
- **URL:** https://www.ncei.noaa.gov/data/oceans/crw/5km/v3.1/image_browse/daily/ssta/png/
- **Resolution:** 5 km
- **Coverage:** Global, daily

Images and generated videos are excluded from the repo via `.gitignore` since they can be reproduced with the download script.

## License

[MIT](LICENSE)
