#!/usr/bin/env python3
"""Compare peak three-month El Niño maps on a shared OISST color scale."""

import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
import matplotlib.patheffects as path_effects
import numpy as np
import pandas as pd
import xarray as xr

from enso_forecast import data


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "el_nino_peak_comparison.png"
ARCHIVE = "Datasets/noaa.oisst.v2.highres"
MONTHLY = f"https://psl.noaa.gov/thredds/ncss/grid/{ARCHIVE}/sst.mon.mean.nc"
CLIMATE = f"https://downloads.psl.noaa.gov/{ARCHIVE}/sst.mon.ltm.1991-2020.nc"
HISTORICAL = (1982, 1997, 2015, 2023)
CURRENT = 2026
PACIFIC_BOUNDS = (120, 290, -28, 28)
MOBILE_BOUNDS = (160, 295, -37, 28)
NINO34_BOUNDS = (190, 240, -5, 5)
NINO12_BOUNDS = (270, 280, -10, 0)

INK = "#142638"
MUTED = "#40546a"
ACCENT = "#a33622"
LAND = "#dce2e7"
BACKGROUND = "#f8fafb"
SST_COLORS = LinearSegmentedColormap.from_list(
    "anomaly", [((value + 4) / 12, color) for value, color in [
        (-4, "#244481"), (-2.5, "#6299c5"), (-1, "#bdd9ea"), (0, "#f7f5ed"),
        (1, "#f8d99a"), (2, "#efa364"), (3, "#e6763d"), (4, "#cf482f"),
        (5.5, "#a8272e"), (8, "#4b1433"),
    ]])
SST_NORM = Normalize(-4, 8)
SST_TICKS = [-4, -2, 0, 2, 4, 6, 8]

SPANISH_MONTHS = (
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
    "septiembre", "octubre", "noviembre", "diciembre",
)
COPY = {
    "en": {
        "title": "El Niño peaks across the Pacific",
        "summary": "{current} so far  ·  {gap} in Niño 3.4 versus the {earlier} peak",
        "period": "Warmest completed three-month period for each event",
        "current": "{event} so far",
        "difference": "Difference",
        "difference_period": "{current} minus {earlier}",
        "anomaly_scale": "Sea surface temperature anomaly (°C) · same scale on all five peak maps",
        "difference_scale": "Difference (°C) · blue where {current} was cooler",
        "region_note": "Numbers are area-weighted means of the maps within the dashed Niño 3.4 box "
                       "(5°S–5°N, 170°W–120°W).",
        "source_note": "NOAA PSL OISST v2.1, 0.25° grid, relative to 1991–2020 monthly normals. "
                       "Peak windows from NOAA CPC OISST through {cutoff} (snapshot {snapshot}).",
        "mobile_title": "El Niño peaks\nacross the Pacific",
        "mobile_order": "Ranked by {region} anomaly",
        "mobile_scale": "Sea surface temperature anomaly (°C)",
        "mobile_notes": "Numbers are area-weighted Niño 3.4 means.\n"
                        "Dashed box: 5°S–5°N, 170°W–120°W.\n"
                        "NOAA PSL OISST v2.1 · 1991–2020 monthly normals.\n"
                        "Peaks from NOAA CPC OISST through {cutoff}.",
        "coastal_title": "El Niño peaks\noff Ecuador and Peru",
        "coastal_notes": "Area-weighted Niño 1+2 means (10°S–0°, 90°W–80°W).\n"
                         "Search window: January through the following August.\n"
                         "NOAA PSL OISST v2.1 · 1991–2020 monthly normals.\n"
                         "Observations through {cutoff}.",
        "regions_title": "El Niño {event}\nWest to east",
        "regions_subtitle": "Same months, three areas",
        "regions_east_box": "Same box, farther east",
        "regions_note": "The middle map shows the warmest 50° × 10° box\n"
                        "from shifts of 1° eastward, as far as 80°W.\n"
                        "Niño 1+2 is a smaller area off Ecuador and Peru.\n"
                        "Ocean averages are weighted by area.\n"
                        "NOAA PSL OISST v2.1 · 1991–2020 monthly normals.",
        "west": "W",
    },
    "es": {
        "title": "Picos de El Niño en el Pacífico",
        "summary": "{current} hasta ahora  ·  {gap} en Niño 3.4 respecto al pico de {earlier}",
        "period": "Los tres meses consecutivos más cálidos de cada episodio",
        "current": "{event} en curso",
        "difference": "Diferencia",
        "difference_period": "{current} menos {earlier}",
        "anomaly_scale": "Anomalía de la temperatura superficial del mar (°C) · escala común",
        "difference_scale": "Diferencia (°C) · azul donde la anomalía de {current} fue menor",
        "region_note": "Las cifras son promedios ponderados por superficie en la región Niño 3.4 "
                       "(recuadro discontinuo, 5°S–5°N y 170°O–120°O).",
        "source_note": "NOAA PSL OISST v2.1, cuadrícula de 0,25° y normales mensuales de 1991–2020. "
                       "Picos según NOAA CPC OISST hasta {cutoff} (archivo {snapshot}).",
        "mobile_title": "Peaks de El Niño\nen el Pacífico",
        "mobile_order": "De mayor a menor en {region}",
        "mobile_scale": "Anomalía de la temperatura superficial del mar (°C)",
        "mobile_notes": "Promedios de Niño 3.4 ponderados por superficie.\n"
                        "Recuadro discontinuo de 5°S a 5°N y de 170°O a 120°O.\n"
                        "NOAA PSL OISST v2.1 · Normales mensuales de 1991–2020.\n"
                        "Peaks según NOAA CPC OISST hasta {cutoff}.",
        "coastal_title": "Peaks de El Niño\nfrente a Ecuador y Perú",
        "coastal_notes": "Promedios de Niño 1+2 (10°S–0°, 90°O–80°O).\n"
                         "Búsqueda de enero a agosto del año siguiente.\n"
                         "NOAA PSL OISST v2.1 · Normales mensuales de 1991–2020.\n"
                         "Observaciones hasta {cutoff}.",
        "regions_title": "El Niño {event}\nDe oeste a este",
        "regions_subtitle": "Mismos meses, tres zonas",
        "regions_east_box": "Recuadro al este",
        "regions_note": "El panel central muestra el promedio más alto al mover\n"
                        "el recuadro de 50° × 10° hacia el este en pasos de 1°.\n"
                        "Niño 1+2 es una zona más pequeña frente a Ecuador y Perú.\n"
                        "Promedios marinos ponderados por superficie.\n"
                        "NOAA PSL OISST v2.1 · Normales mensuales de 1991–2020.",
        "west": "O",
    },
}


def warmest_quarter(monthly, year):
    rolling = monthly.rolling(3, center=True).mean().dropna()
    if rolling.empty:
        raise ValueError(f"No complete three-month period for {event_label(year)}")
    center = rolling.idxmax()
    return pd.period_range(center - 1, center + 1, freq="M"), rolling.loc[center]


def event_peaks(monthly):
    """Find each event's warmest full three-month window within June–May."""
    peaks = {}
    for year in (*HISTORICAL, CURRENT):
        event = monthly.reindex(pd.period_range(f"{year}-06", f"{year + 1}-05", freq="M"))
        peaks[year] = warmest_quarter(event, year)
    return peaks


def download(url, path):
    if path.exists():
        return
    print(f"Downloading {path.name}", flush=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as tmp:
        partial = Path(tmp) / path.name
        subprocess.run(
            ["curl", "--fail", "--silent", "--show-error", "--location", "--retry", "2",
             "--connect-timeout", "15", "--max-time", "90", "--output", str(partial), url],
            check=True,
        )
        with xr.open_dataset(partial, decode_times=False) as dataset:
            if "sst" not in dataset:
                raise ValueError(f"No SST field in {url}")
        partial.replace(path)


def pacific(sst, bounds=PACIFIC_BOUNDS):
    west, east, south, north = bounds
    return (sst.assign_coords(lon=sst.lon % 360).sortby("lon").sortby("lat")
            .sel(lon=slice(west, east), lat=slice(south, north)))


def monthly_anomalies(months, climatology, cache, bounds=PACIFIC_BOUNDS):
    west, east, south, north = bounds
    query = urlencode({
        "var": "sst", "west": west, "east": east, "south": south, "north": north,
        "time_start": f"{months[0]}-01T00:00:00Z", "time_end": f"{months[-1]}-01T00:00:00Z",
        "accept": "netcdf4-classic",
    })
    extent = "" if bounds == PACIFIC_BOUNDS else f"_{west}_{east}_{south}_{north}"
    path = cache / f"sst_{months[0]}_{months[-1]}{extent}.nc"
    download(f"{MONTHLY}?{query}", path)
    with xr.open_dataset(path) as dataset:
        sst = pacific(dataset.sst, bounds).load()
    if not pd.DatetimeIndex(sst.time.values).to_period("M").equals(months):
        raise ValueError(f"Unexpected months in {path}")
    month_index = xr.DataArray(months.month.to_numpy(), dims="time", coords={"time": sst.time})
    baseline = climatology.sel(month=month_index)
    sst, baseline = xr.align(sst, baseline, join="exact")
    return sst - baseline


def peak_map(months, climatology, cache, bounds=PACIFIC_BOUNDS):
    return monthly_anomalies(months, climatology, cache, bounds).mean("time", skipna=False)


def coastal_peaks(climatology, cache, cutoff):
    """Find Niño 1+2 peaks using the same OISST grid as the maps."""
    normal = pacific(climatology, NINO12_BOUNDS)
    peaks = {}
    for year in (*HISTORICAL, CURRENT):
        end = min(cutoff, pd.Period(f"{year + 1}-08", freq="M"))
        months = pd.period_range(f"{year}-01", end, freq="M")
        if len(months) < 3:
            raise ValueError(f"No complete three-month period for {event_label(year)}")
        anom = monthly_anomalies(months, normal, cache, NINO12_BOUNDS)
        means = anom.weighted(np.cos(np.deg2rad(anom.lat))).mean(("lat", "lon"))
        peaks[year] = warmest_quarter(pd.Series(means.values, index=months), year)
    return peaks


def month_year(month, language):
    if language == "es":
        return f"{SPANISH_MONTHS[month.month - 1]} de {month.year}"
    return month.strftime("%B %Y")


def period_label(months, language):
    start, _, end = months
    if language == "es":
        first = SPANISH_MONTHS[start.month - 1] if start.year == end.year else month_year(start, language)
        return f"{first} a {month_year(end, language)}"
    if start.year == end.year:
        return f"{start.strftime('%b')}–{end.strftime('%b %Y')}"
    return f"{start.strftime('%b %Y')}–{end.strftime('%b %Y')}"


def event_label(year):
    return f"{year}–{(year + 1) % 100:02d}"


def regional_mean(field, bounds):
    west, east, south, north = bounds
    region = field.sel(lat=slice(south, north), lon=slice(west, east))
    return float(region.weighted(np.cos(np.deg2rad(region.lat))).mean())


def nino34_mean(field):
    return regional_mean(field, NINO34_BOUNDS)


def warmest_eastward_box(field):
    """Move the Niño 3.4 box east in one-degree steps, up to 80°W."""
    west, east, south, north = NINO34_BOUNDS
    width = east - west
    candidates = ((lon, lon + width, south, north) for lon in range(west, 280 - width + 1))
    return max(candidates, key=lambda bounds: regional_mean(field, bounds))


def temperature_label(value, language):
    label = f"{value:+.2f} °C"
    return label.replace(".", ",") if language == "es" else label


def draw_map(ax, field, cmap, norm, title, subtitle, value, west, accent=INK, font_scale=1,
             bounds=PACIFIC_BOUNDS, region=NINO34_BOUNDS):
    image = ax.pcolormesh(field.lon, field.lat, field, cmap=cmap, norm=norm,
                          shading="nearest", rasterized=True)
    ax.contour(field.lon, field.lat, np.isfinite(field), levels=[0.5],
               colors="#79899a", linewidths=0.55)
    ax.axhline(0, color=INK, lw=0.45, alpha=0.35)
    box_west, box_east, box_south, box_north = region
    box = Rectangle((box_west, box_south), box_east - box_west, box_north - box_south, fill=False,
                    edgecolor=INK, linewidth=1.05, linestyle=(0, (3, 2)))
    box.set_path_effects([path_effects.Stroke(linewidth=2.5, foreground="white"),
                          path_effects.Normal()])
    ax.add_patch(box)
    lon_min, lon_max, lat_min, lat_max = bounds
    if bounds == MOBILE_BOUNDS:
        xticks = [160, 190, 220, 250, 280, 295]
        yticks = [-35, -20, 0, 20]
        title_y, subtitle_y = 1.12, 1.034
    else:
        xticks = [120, 160, 200, 240, 280]
        yticks = [-20, 0, 20]
        title_y, subtitle_y = 1.16, 1.045
    ax.set(xlim=(lon_min, lon_max), ylim=(lat_min, lat_max), facecolor=LAND,
           xticks=xticks, yticks=yticks,
           xticklabels=[f"{lon}°E" if lon < 180 else f"{360 - lon}°{west}" for lon in xticks],
           yticklabels=[f"{-lat}°S" if lat < 0 else f"{lat}°N" if lat > 0 else "0°" for lat in yticks])
    ax.tick_params(length=0, pad=4, labelsize=8.5 * font_scale, colors=MUTED)
    for spine in ax.spines.values():
        spine.set_color("#b9c5d0")
        spine.set_linewidth(0.6)
    ax.text(0, title_y, title, transform=ax.transAxes, fontsize=19 * font_scale, color=accent,
            fontweight="bold", va="bottom")
    ax.text(0, subtitle_y, subtitle, transform=ax.transAxes, fontsize=10.5 * font_scale, color=MUTED,
            va="bottom")
    ax.text(1, title_y, value, transform=ax.transAxes, fontsize=20 * font_scale,
            color=accent, fontweight="bold", ha="right", va="bottom")
    return image


def draw_event(ax, year, field, months, mean, language, font_scale=1, bounds=PACIFIC_BOUNDS,
               region=NINO34_BOUNDS):
    copy = COPY[language]
    label = event_label(year)
    if year == CURRENT:
        label = copy["current"].format(event=label)
    return draw_map(ax, field, SST_COLORS, SST_NORM, label, period_label(months, language),
                    temperature_label(mean, language), copy["west"],
                    ACCENT if year == CURRENT else INK, font_scale, bounds, region)


def draw_colorbar(fig, image, rect, ticks, label, font_scale=1):
    colorbar = fig.colorbar(image, cax=fig.add_axes(rect), orientation="horizontal", ticks=ticks)
    colorbar.ax.tick_params(labelsize=9 * font_scale, length=2.5, colors=MUTED)
    colorbar.outline.set_visible(False)
    colorbar.set_label(label, fontsize=10 * font_scale, color=INK, loc="left", labelpad=7)


def draw_comparison(peaks, fields, cutoff, snapshot, language="en"):
    copy = COPY[language]
    earlier = max(HISTORICAL, key=lambda year: peaks[year][1])
    difference = fields[CURRENT] - fields[earlier]
    gap = temperature_label(nino34_mean(difference), language)
    events = {"current": event_label(CURRENT), "earlier": event_label(earlier)}
    fig = plt.figure(figsize=(16, 8.25), facecolor=BACKGROUND, layout=None)
    grid = fig.add_gridspec(2, 3, left=.065, right=.97, bottom=.247, top=.724,
                           wspace=.15, hspace=.57)
    fig.text(.065, .929, copy["title"], fontsize=35, color=INK,
             fontweight="bold", va="top")
    fig.text(.065, .854, copy["summary"].format(gap=gap, **events),
             fontsize=19, color=ACCENT, fontweight="bold", va="top")
    fig.text(.065, .817, copy["period"],
             fontsize=12, color=MUTED, va="top")

    diff_colors = LinearSegmentedColormap.from_list(
        "difference", [(0, "#194a92"), (.25, "#639bc7"), (.42, "#bcd8ea"), (.5, "#f7f5ed"),
                       (.58, "#f1bda5"), (.75, "#d96245"), (1, "#7d2028")])
    remaining = [year for year in HISTORICAL if year != earlier]
    order = [CURRENT, earlier, None, *remaining]
    for slot, year in enumerate(order):
        ax = fig.add_subplot(grid[slot // 3, slot % 3])
        if year is None:
            diff_image = draw_map(
                ax, difference, diff_colors, Normalize(-6, 6),
                copy["difference"], copy["difference_period"].format(**events), gap, copy["west"],
            )
        else:
            months, _ = peaks[year]
            field = fields[year]
            sst_image = draw_event(ax, year, field, months, nino34_mean(field), language)

    scales = [
        (sst_image, [.065, .172, .49, .018], SST_TICKS,
         copy["anomaly_scale"]),
        (diff_image, [.68, .172, .29, .018], [-6, -4, -2, 0, 2, 4, 6],
         copy["difference_scale"].format(**events)),
    ]
    for image, rect, ticks, label in scales:
        draw_colorbar(fig, image, rect, ticks, label)

    fig.text(.065, .077, copy["region_note"],
             fontsize=10, color=MUTED)
    fig.text(.065, .05, copy["source_note"].format(cutoff=month_year(cutoff, language), snapshot=snapshot),
             fontsize=10, color=MUTED)
    output = OUTPUT.with_stem(f"{OUTPUT.stem}_es") if language == "es" else OUTPUT
    fig.savefig(output, dpi=180, facecolor=BACKGROUND)
    plt.close(fig)
    return output


def draw_mobile_ranking(peaks, fields, cutoff, language, region=NINO34_BOUNDS):
    copy = COPY[language]
    coastal = region == NINO12_BOUNDS
    region_name = "Niño 1+2" if coastal else "Niño 3.4"
    title = copy["coastal_title"] if coastal else copy["mobile_title"]
    notes = copy["coastal_notes"] if coastal else copy["mobile_notes"]
    means = {year: regional_mean(field, region) for year, field in fields.items()}
    order = sorted(means, key=means.__getitem__, reverse=True)
    left, right = .105, .96
    fig = plt.figure(figsize=(6.4, 23.1), facecolor=BACKGROUND, layout=None)
    grid = fig.add_gridspec(len(order), 1, left=left, right=right, bottom=.075,
                           top=.843, hspace=.435)
    fig.text(left, .980, title, fontsize=27, color=INK,
             fontweight="bold", va="top", linespacing=1.03)
    fig.text(left, .938, copy["mobile_order"].format(region=region_name), fontsize=15, color=ACCENT,
             fontweight="bold", va="top")
    fig.text(left, .924, copy["period"], fontsize=12, color=MUTED, va="top")

    for row, year in enumerate(order):
        months, _ = peaks[year]
        image = draw_event(fig.add_subplot(grid[row]), year, fields[year], months, means[year], language,
                           font_scale=1.16, bounds=MOBILE_BOUNDS, region=region)

    draw_colorbar(fig, image, [left, .900, right - left, .0064], SST_TICKS,
                  copy["mobile_scale"], font_scale=1.17)
    fig.text(left, .055, notes.format(cutoff=month_year(cutoff, language)),
             fontsize=11.5, color=MUTED, va="top", linespacing=1.45)

    region_suffix = "_nino12" if coastal else ""
    language_suffix = "_es" if language == "es" else ""
    output = OUTPUT.with_name(f"el_nino_peak_ranking{region_suffix}{language_suffix}.png")
    fig.savefig(output, dpi=180, facecolor=BACKGROUND)
    plt.close(fig)
    return output


def draw_region_comparison(field, months, language):
    copy = COPY[language]
    west = copy["west"]
    eastern_box = warmest_eastward_box(field)
    left, right = .105, .96
    fig = plt.figure(figsize=(6.4, 15.8), facecolor=BACKGROUND, layout=None)
    grid = fig.add_gridspec(3, 1, left=left, right=right, bottom=.123, top=.77, hspace=.435)
    fig.text(left, .971, copy["regions_title"].format(event=event_label(CURRENT)),
             fontsize=27, color=INK, fontweight="bold", va="top", linespacing=1.03)
    fig.text(left, .909, copy["regions_subtitle"], fontsize=15, color=ACCENT,
             fontweight="bold", va="top")
    fig.text(left, .889, period_label(months, language).capitalize(), fontsize=12, color=MUTED, va="top")

    regions = [
        ("Niño 3.4", NINO34_BOUNDS, INK),
        (copy["regions_east_box"], eastern_box, ACCENT),
        ("Niño 1+2", NINO12_BOUNDS, INK),
    ]
    for row, (name, region, color) in enumerate(regions):
        lon0, lon1, lat0, lat1 = region
        north = f"{lat1}°N" if lat1 else "0°"
        subtitle = f"{-lat0}°S–{north} · {360 - lon0}°{west}–{360 - lon1}°{west}"
        value = temperature_label(regional_mean(field, region), language)
        image = draw_map(fig.add_subplot(grid[row]), field, SST_COLORS, SST_NORM, name, subtitle,
                         value, west, color, font_scale=1.16, bounds=MOBILE_BOUNDS, region=region)

    draw_colorbar(fig, image, [left, .852, right - left, .0095], SST_TICKS,
                  copy["mobile_scale"], font_scale=1.17)
    fig.text(left, .089, copy["regions_note"], fontsize=11.5, color=MUTED,
             va="top", linespacing=1.45)
    suffix = "_es" if language == "es" else ""
    output = OUTPUT.with_name(f"el_nino_region_comparison{suffix}.png")
    fig.savefig(output, dpi=180, facecolor=BACKGROUND)
    plt.close(fig)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", default="latest", help="Dated CPC index snapshot or latest")
    parser.add_argument("--lang", default="en", choices=COPY, help="Language of the figure")
    parser.add_argument("--layout", default="grid", choices=("grid", "mobile", "regions"), help="Figure layout")
    parser.add_argument("--region", default="3.4", choices=("3.4", "1+2"), help="Niño region for the mobile ranking")
    args = parser.parse_args()
    coastal = args.region == "1+2"
    if coastal and args.layout != "mobile":
        parser.error("--region 1+2 requires --layout mobile")
    snapshot = Path(data.snapshot_dir(args.snapshot))
    cache = ROOT / "data" / "oisst_peak_comparison" / snapshot.name
    _, monthly = data.read_sstoi(snapshot / "cpc" / "sstoi.indices")
    cutoff = monthly.last_valid_index()
    bounds = PACIFIC_BOUNDS if args.layout == "grid" else MOBILE_BOUNDS

    climate_path = cache.parent / "sst.mon.ltm.1991-2020.nc"
    download(CLIMATE, climate_path)
    with xr.open_dataset(climate_path, decode_times=False) as dataset:
        climatology = pacific(dataset.sst, bounds).assign_coords(time=np.arange(1, 13)).rename(time="month").load()
    peaks = coastal_peaks(climatology, cache, cutoff) if coastal else event_peaks(monthly)
    if args.layout == "regions":
        months, _ = peaks[CURRENT]
        field = peak_map(months, climatology, cache, bounds)
        output = draw_region_comparison(field, months, args.lang)
    else:
        fields = {year: peak_map(months, climatology, cache, bounds) for year, (months, _) in peaks.items()}
        if args.layout == "mobile":
            region = NINO12_BOUNDS if coastal else NINO34_BOUNDS
            output = draw_mobile_ranking(peaks, fields, cutoff, args.lang, region)
        else:
            output = draw_comparison(peaks, fields, cutoff, snapshot.name, args.lang)
    print(f"Saved {output}")


if __name__ == "__main__":
    main()
