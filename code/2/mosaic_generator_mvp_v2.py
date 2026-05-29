from __future__ import annotations

"""
Mosaic generator MVP

Inputs:
- source image: jpg / jpeg / png / bmp / tif / tiff / webp
- palette: CSV with color data sampled from Winckelmans plain-colour palette image
- input_info.txt with settings

Suggested input_info.txt:
    grout_mm=2
    grout_color=0,0,0
    tile_sizes_mm=10x10,15x15
    output_width_mm=300
    color_metric=rgb
    sampling_mode=average
    lab_weights=1.0,1.0,1.0
    rgb_weights=1.0,1.0,1.0
    dithering=off

Command line examples:
    python mosaic_generator_mvp.py --image input.jpg --palette palette_winckelmans.csv --info input_info.txt --out out
    python mosaic_generator_mvp.py --image input.jpg --palette palette_winckelmans.csv --info input_info.txt --out out --color-metric lab
    python mosaic_generator_mvp.py --image input.jpg --palette palette_winckelmans.csv --info input_info.txt --out out --all

Current behaviour:
1. Load source image
2. Center-crop it to the target output aspect derived from tile layout
3. Build a square tile grid
4. Sample image colour per tile area
5. Snap sampled colour to nearest palette colour
6. Optionally apply Floyd-Steinberg dithering on the tile grid
7. Render preview PNG with grout colour
8. Export simple CSV map with x_mm,y_mm,color_index,color_name
9. Export legend.csv with counts per palette colour

Notes:
- MVP uses square tiles only.
- If multiple tile sizes are present in input_info.txt, MVP currently uses the first size only.
- Palette values are approximate RGB values sampled from the Winckelmans plain-colour palette image.
"""

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Dict, List, Tuple
import argparse
import csv
import math
from collections import Counter
import textwrap

from PIL import Image, ImageDraw


@dataclass
class Config:
    grout_mm: float
    grout_color: Tuple[int, int, int]
    tile_sizes_mm: List[int]
    output_width_mm: float
    color_metric: str
    sampling_mode: str
    dithering: str
    rgb_weights: Tuple[float, float, float]
    lab_weights: Tuple[float, float, float]


@dataclass
class PaletteColor:
    index: int
    name: str
    code: str
    rgb: Tuple[int, int, int]


@dataclass
class Tile:
    x_mm: float
    y_mm: float
    size_mm: float
    color_index: int
    color_name: str
    code: str
    rgb: Tuple[int, int, int]


@dataclass
class TileSample:
    row: int
    col: int
    x_mm: float
    y_mm: float
    size_mm: float
    sampled_rgb: Tuple[float, float, float]


def parse_rgb_triplet(value: str) -> Tuple[int, int, int]:
    parts = [p.strip() for p in value.split(",")]
    if len(parts) != 3:
        raise ValueError(f"Invalid RGB triplet: {value}")
    rgb = tuple(int(p) for p in parts)
    if any(c < 0 or c > 255 for c in rgb):
        raise ValueError(f"RGB values must be 0..255: {value}")
    return rgb  # type: ignore[return-value]


def parse_float_triplet(value: str) -> Tuple[float, float, float]:
    parts = [p.strip() for p in value.split(",")]
    if len(parts) != 3:
        raise ValueError(f"Invalid float triplet: {value}")
    vals = tuple(float(p) for p in parts)
    if any(v <= 0 for v in vals):
        raise ValueError(f"Weights must be > 0: {value}")
    return vals  # type: ignore[return-value]


def parse_input_info(path: Path) -> Config:
    values = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ValueError(f"Invalid input_info line: {line}")
        key, value = [x.strip() for x in line.split("=", 1)]
        values[key.lower()] = value

    grout_mm = float(values["grout_mm"])
    grout_color = parse_rgb_triplet(values.get("grout_color", "0,0,0"))
    output_width_mm = float(values["output_width_mm"])
    color_metric = values.get("color_metric", "rgb").strip().lower()
    sampling_mode = values.get("sampling_mode", "average").strip().lower()
    dithering = values.get("dithering", "off").strip().lower()
    rgb_weights = parse_float_triplet(values.get("rgb_weights", "1.0,1.0,1.0"))
    lab_weights = parse_float_triplet(values.get("lab_weights", "1.0,1.0,1.0"))

    if color_metric not in {"rgb", "lab"}:
        raise ValueError("color_metric must be rgb or lab")
    if sampling_mode not in {"average", "median"}:
        raise ValueError("sampling_mode must be average or median")
    if dithering not in {"off", "fs"}:
        raise ValueError("dithering must be off or fs")

    raw_sizes = values["tile_sizes_mm"].replace(" ", "").replace("*", "x")
    sizes = []
    for chunk in raw_sizes.split(","):
        left, right = chunk.lower().split("x")
        if left != right:
            raise ValueError("MVP supports square tiles only, e.g. 10x10")
        sizes.append(int(left))

    sizes = sorted(set(sizes), reverse=True)
    if not sizes:
        raise ValueError("No tile sizes found")

    return Config(
        grout_mm=grout_mm,
        grout_color=grout_color,
        tile_sizes_mm=sizes,
        output_width_mm=output_width_mm,
        color_metric=color_metric,
        sampling_mode=sampling_mode,
        dithering=dithering,
        rgb_weights=rgb_weights,
        lab_weights=lab_weights,
    )


def load_palette_csv(path: Path) -> List[PaletteColor]:
    colors: List[PaletteColor] = []
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"index", "name", "code", "r", "g", "b"}
        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError("Palette CSV must have columns: index,name,code,r,g,b")
        for row in reader:
            colors.append(
                PaletteColor(
                    index=int(row["index"]),
                    name=row["name"].strip(),
                    code=row["code"].strip(),
                    rgb=(int(row["r"]), int(row["g"]), int(row["b"])),
                )
            )
    if not colors:
        raise ValueError("Palette is empty")
    return colors


def srgb_to_linear(c: float) -> float:
    c = c / 255.0
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def rgb_to_xyz(rgb: Tuple[float, float, float]) -> Tuple[float, float, float]:
    r, g, b = [srgb_to_linear(v) for v in rgb]
    x = r * 0.4124564 + g * 0.3575761 + b * 0.1804375
    y = r * 0.2126729 + g * 0.7151522 + b * 0.0721750
    z = r * 0.0193339 + g * 0.1191920 + b * 0.9503041
    return x, y, z


def f_lab(t: float) -> float:
    delta = 6 / 29
    if t > delta ** 3:
        return t ** (1 / 3)
    return t / (3 * delta ** 2) + 4 / 29


def rgb_to_lab(rgb: Tuple[float, float, float]) -> Tuple[float, float, float]:
    x, y, z = rgb_to_xyz(rgb)
    xr = x / 0.95047
    yr = y / 1.00000
    zr = z / 1.08883
    fx = f_lab(xr)
    fy = f_lab(yr)
    fz = f_lab(zr)
    l = 116 * fy - 16
    a = 500 * (fx - fy)
    b = 200 * (fy - fz)
    return l, a, b


def nearest_palette_color(rgb: Tuple[float, float, float], palette: List[PaletteColor], config: Config) -> PaletteColor:
    if config.color_metric == "rgb":
        wr, wg, wb = config.rgb_weights

        def dist2_rgb(a: Tuple[float, float, float], b: Tuple[int, int, int]) -> float:
            return (a[0] - b[0]) ** 2 * wr + (a[1] - b[1]) ** 2 * wg + (a[2] - b[2]) ** 2 * wb

        return min(palette, key=lambda p: dist2_rgb(rgb, p.rgb))

    lab = rgb_to_lab(rgb)
    wl, wa, wb = config.lab_weights

    def dist2_lab(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> float:
        return (a[0] - b[0]) ** 2 * wl + (a[1] - b[1]) ** 2 * wa + (a[2] - b[2]) ** 2 * wb

    return min(palette, key=lambda p: dist2_lab(lab, rgb_to_lab(p.rgb)))


def sample_region_color(img: Image.Image, box_px: Tuple[int, int, int, int], sampling_mode: str) -> Tuple[float, float, float]:
    region = img.crop(box_px).convert("RGB")
    data = list(region.getdata())
    if not data:
        return (255.0, 255.0, 255.0)

    if sampling_mode == "average":
        r = sum(p[0] for p in data) / len(data)
        g = sum(p[1] for p in data) / len(data)
        b = sum(p[2] for p in data) / len(data)
        return (r, g, b)

    rs = sorted(p[0] for p in data)
    gs = sorted(p[1] for p in data)
    bs = sorted(p[2] for p in data)
    mid = len(data) // 2
    return (float(rs[mid]), float(gs[mid]), float(bs[mid]))


def center_crop_to_ratio(img: Image.Image, target_ratio: float) -> Image.Image:
    width, height = img.size
    current_ratio = width / height
    if abs(current_ratio - target_ratio) < 1e-9:
        return img

    if current_ratio > target_ratio:
        new_width = int(round(height * target_ratio))
        left = (width - new_width) // 2
        return img.crop((left, 0, left + new_width, height))

    new_height = int(round(width / target_ratio))
    top = (height - new_height) // 2
    return img.crop((0, top, width, top + new_height))


def compute_layout(output_width_mm: float, output_height_mm: float, tile_mm: float, grout_mm: float) -> Tuple[int, int, float, float]:
    step_mm = tile_mm + grout_mm
    cols = max(1, int((output_width_mm + grout_mm) // step_mm))
    rows = max(1, int((output_height_mm + grout_mm) // step_mm))
    used_width_mm = cols * tile_mm + max(0, cols - 1) * grout_mm
    used_height_mm = rows * tile_mm + max(0, rows - 1) * grout_mm
    return cols, rows, used_width_mm, used_height_mm


def build_tile_samples(
    img: Image.Image,
    config: Config,
) -> Tuple[List[TileSample], float, int, int, float, float]:
    source_width_px, source_height_px = img.size
    raw_output_height_mm = config.output_width_mm * source_height_px / source_width_px

    tile_mm = config.tile_sizes_mm[0]
    cols, rows, used_width_mm, used_height_mm = compute_layout(
        config.output_width_mm, raw_output_height_mm, tile_mm, config.grout_mm
    )
    target_ratio = used_width_mm / used_height_mm
    cropped = center_crop_to_ratio(img, target_ratio)
    width_px, height_px = cropped.size

    scale_x = width_px / used_width_mm
    scale_y = height_px / used_height_mm

    samples: List[TileSample] = []
    step_mm = tile_mm + config.grout_mm
    for row in range(rows):
        for col in range(cols):
            x_mm = col * step_mm
            y_mm = row * step_mm
            x2_mm = x_mm + tile_mm
            y2_mm = y_mm + tile_mm

            x1_px = max(0, int(round(x_mm * scale_x)))
            y1_px = max(0, int(round(y_mm * scale_y)))
            x2_px = min(width_px, int(round(x2_mm * scale_x)))
            y2_px = min(height_px, int(round(y2_mm * scale_y)))

            if x2_px <= x1_px or y2_px <= y1_px:
                continue

            sampled_rgb = sample_region_color(cropped, (x1_px, y1_px, x2_px, y2_px), config.sampling_mode)
            samples.append(
                TileSample(
                    row=row,
                    col=col,
                    x_mm=x_mm,
                    y_mm=y_mm,
                    size_mm=tile_mm,
                    sampled_rgb=sampled_rgb,
                )
            )

    return samples, used_height_mm, cols, rows, used_width_mm, used_height_mm


def quantize_samples(samples: List[TileSample], palette: List[PaletteColor], config: Config, cols: int, rows: int) -> List[Tile]:
    if config.dithering == "off":
        return [
            Tile(
                x_mm=s.x_mm,
                y_mm=s.y_mm,
                size_mm=s.size_mm,
                color_index=(chosen := nearest_palette_color(s.sampled_rgb, palette, config)).index,
                color_name=chosen.name,
                code=chosen.code,
                rgb=chosen.rgb,
            )
            for s in samples
        ]

    grid: Dict[Tuple[int, int], TileSample] = {(s.row, s.col): s for s in samples}
    errors: Dict[Tuple[int, int], List[float]] = {(s.row, s.col): [0.0, 0.0, 0.0] for s in samples}
    result: List[Tile] = []

    for row in range(rows):
        for col in range(cols):
            key = (row, col)
            if key not in grid:
                continue
            s = grid[key]
            err = errors[key]
            adjusted = (
                min(255.0, max(0.0, s.sampled_rgb[0] + err[0])),
                min(255.0, max(0.0, s.sampled_rgb[1] + err[1])),
                min(255.0, max(0.0, s.sampled_rgb[2] + err[2])),
            )
            chosen = nearest_palette_color(adjusted, palette, config)
            result.append(
                Tile(
                    x_mm=s.x_mm,
                    y_mm=s.y_mm,
                    size_mm=s.size_mm,
                    color_index=chosen.index,
                    color_name=chosen.name,
                    code=chosen.code,
                    rgb=chosen.rgb,
                )
            )
            qerr = [adjusted[i] - chosen.rgb[i] for i in range(3)]
            for dr, dc, factor in ((0, 1, 7 / 16), (1, -1, 3 / 16), (1, 0, 5 / 16), (1, 1, 1 / 16)):
                nk = (row + dr, col + dc)
                if nk in errors:
                    for i in range(3):
                        errors[nk][i] += qerr[i] * factor

    return result


def render_preview(
    tiles: List[Tile],
    output_width_mm: float,
    output_height_mm: float,
    grout_color: Tuple[int, int, int],
    path: Path,
    px_per_mm: int = 4,
) -> None:
    canvas_w = max(1, int(math.ceil(output_width_mm * px_per_mm)))
    canvas_h = max(1, int(math.ceil(output_height_mm * px_per_mm)))
    img = Image.new("RGB", (canvas_w, canvas_h), grout_color)
    draw = ImageDraw.Draw(img)

    for tile in tiles:
        x1 = int(round(tile.x_mm * px_per_mm))
        y1 = int(round(tile.y_mm * px_per_mm))
        x2 = int(round((tile.x_mm + tile.size_mm) * px_per_mm))
        y2 = int(round((tile.y_mm + tile.size_mm) * px_per_mm))
        draw.rectangle([x1, y1, x2, y2], fill=tile.rgb)

    img.save(path)


def export_tile_map_csv(tiles: List[Tile], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["tile_id", "x_mm", "y_mm", "size_mm", "color_index", "color_name", "code"])
        for i, t in enumerate(tiles, start=1):
            writer.writerow([i, t.x_mm, t.y_mm, t.size_mm, t.color_index, t.color_name, t.code])


def export_legend_csv(tiles: List[Tile], palette: List[PaletteColor], path: Path) -> None:
    counts = Counter(t.color_index for t in tiles)
    palette_by_index = {p.index: p for p in palette}
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["color_index", "color_name", "code", "count", "r", "g", "b"])
        for idx in sorted(palette_by_index):
            p = palette_by_index[idx]
            writer.writerow([idx, p.name, p.code, counts.get(idx, 0), *p.rgb])


def build_variant_name(config: Config) -> str:
    rgbw = "-".join(f"{v:g}" for v in config.rgb_weights)
    labw = "-".join(f"{v:g}" for v in config.lab_weights)
    return f"metric_{config.color_metric}__sample_{config.sampling_mode}__dither_{config.dithering}__rgbw_{rgbw}__labw_{labw}"


def create_variant_contact_pdf(variant_dirs: List[Path], pdf_path: Path, title: str = "Mosaic variants") -> None:
    thumbs = []
    page_w, page_h = 2480, 3508
    margin = 120
    cols = 2
    rows = 2
    cell_w = (page_w - margin * 2) // cols
    cell_h = (page_h - margin * 2) // rows
    thumb_w = cell_w - 80
    thumb_h = cell_h - 180

    for variant_dir in variant_dirs:
        preview_path = variant_dir / "preview.png"
        if not preview_path.exists():
            continue
        thumbs.append((variant_dir.name, preview_path))

    if not thumbs:
        return

    pages = []
    font = None
    for start in range(0, len(thumbs), cols * rows):
        batch = thumbs[start:start + cols * rows]
        page = Image.new("RGB", (page_w, page_h), (255, 255, 255))
        draw = ImageDraw.Draw(page)
        draw.text((margin, 40), title, fill=(0, 0, 0), font=font)

        for idx, (name, preview_path) in enumerate(batch):
            r = idx // cols
            c = idx % cols
            x0 = margin + c * cell_w
            y0 = margin + r * cell_h + 60

            img = Image.open(preview_path).convert("RGB")
            img.thumbnail((thumb_w, thumb_h))
            px = x0 + (thumb_w - img.width) // 2
            py = y0 + 40
            page.paste(img, (px, py))
            draw.rectangle([x0 + 10, y0 + 30, x0 + thumb_w + 10, y0 + thumb_h + 50], outline=(180, 180, 180), width=2)

            wrapped = textwrap.wrap(name, width=36)
            text_y = y0 + thumb_h + 70
            for line in wrapped[:4]:
                draw.text((x0 + 10, text_y), line, fill=(0, 0, 0), font=font)
                text_y += 28

        pages.append(page)

    first, *rest = pages
    first.save(pdf_path, save_all=True, append_images=rest, resolution=200.0)


def export_run_outputs(
    tiles: List[Tile],
    palette: List[PaletteColor],
    config: Config,
    out_dir: Path,
    used_width_mm: float,
    used_height_mm: float,
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    render_preview(
        tiles,
        output_width_mm=used_width_mm,
        output_height_mm=used_height_mm,
        grout_color=config.grout_color,
        path=out_dir / "preview.png",
    )
    export_tile_map_csv(tiles, out_dir / "tile_map.csv")
    export_legend_csv(tiles, palette, out_dir / "legend.csv")


def run_single(source_image: Path, palette_csv: Path, info_txt: Path, out_dir: Path, color_metric_override: str | None = None) -> None:
    config = parse_input_info(info_txt)
    if color_metric_override is not None:
        config.color_metric = color_metric_override
    palette = load_palette_csv(palette_csv)
    img = Image.open(source_image).convert("RGB")

    samples, output_height_mm, cols, rows, used_width_mm, used_height_mm = build_tile_samples(img, config)
    tiles = quantize_samples(samples, palette, config, cols, rows)
    export_run_outputs(tiles, palette, config, out_dir, used_width_mm, used_height_mm)

    print(f"Variant: {build_variant_name(config)}")
    print(f"Tiles: {len(tiles)}")
    print(f"Grid: {cols} x {rows}")
    print(f"Output size used: {used_width_mm:.2f} x {used_height_mm:.2f} mm")
    print(f"Preview: {out_dir / 'preview.png'}")
    print(f"Map: {out_dir / 'tile_map.csv'}")
    print(f"Legend: {out_dir / 'legend.csv'}")


def run_all(source_image: Path, palette_csv: Path, info_txt: Path, out_dir: Path, make_pdf: bool = True) -> None:
    base_config = parse_input_info(info_txt)
    palette = load_palette_csv(palette_csv)
    img = Image.open(source_image).convert("RGB")
    samples, _, cols, rows, used_width_mm, used_height_mm = build_tile_samples(img, base_config)

    variants: List[Config] = []
    rgb_weight_sets = [
        (1.0, 1.0, 1.0),
        (1.5, 1.0, 1.0),
        (1.0, 1.5, 1.0),
        (1.0, 1.0, 1.5),
    ]
    lab_weight_sets = [
        (1.0, 1.0, 1.0),
        (2.0, 1.0, 1.0),
        (3.0, 1.0, 1.0),
        (1.0, 1.5, 1.5),
    ]

    for sampling_mode in ["average", "median"]:
        for dithering in ["off", "fs"]:
            for rgb_weights in rgb_weight_sets:
                variants.append(
                    replace(
                        base_config,
                        color_metric="rgb",
                        sampling_mode=sampling_mode,
                        dithering=dithering,
                        rgb_weights=rgb_weights,
                    )
                )
            for lab_weights in lab_weight_sets:
                variants.append(
                    replace(
                        base_config,
                        color_metric="lab",
                        sampling_mode=sampling_mode,
                        dithering=dithering,
                        lab_weights=lab_weights,
                    )
                )

    summary_rows = []
    variant_dirs: List[Path] = []
    out_dir.mkdir(parents=True, exist_ok=True)

    for idx, config in enumerate(variants, start=1):
        variant_name = build_variant_name(config)
        variant_dir = out_dir / variant_name
        tiles = quantize_samples(samples, palette, config, cols, rows)
        export_run_outputs(tiles, palette, config, variant_dir, used_width_mm, used_height_mm)
        variant_dirs.append(variant_dir)
        summary_rows.append([
            idx,
            variant_name,
            config.color_metric,
            config.sampling_mode,
            config.dithering,
            "|".join(f"{v:g}" for v in config.rgb_weights),
            "|".join(f"{v:g}" for v in config.lab_weights),
            len(tiles),
            str(variant_dir / "preview.png"),
        ])
        print(f"[{idx}/{len(variants)}] {variant_name}")

    with (out_dir / "variants_summary.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            "variant_no",
            "variant_name",
            "color_metric",
            "sampling_mode",
            "dithering",
            "rgb_weights",
            "lab_weights",
            "tile_count",
            "preview_path",
        ])
        writer.writerows(summary_rows)

    if make_pdf:
        pdf_path = out_dir / "variants_contact_sheet.pdf"
        create_variant_contact_pdf(variant_dirs, pdf_path, title=f"Mosaic variants ({len(variant_dirs)})")
        print(f"PDF: {pdf_path}")

    print(f"Done. Variants: {len(variants)}")
    print(f"Summary: {out_dir / 'variants_summary.csv'}")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a square-tile mosaic preview from an image.")
    parser.add_argument("--image", type=Path, default=Path("input.jpg"), help="Source image path")
    parser.add_argument("--palette", type=Path, default=Path("palette_winckelmans.csv"), help="Palette CSV path")
    parser.add_argument("--info", type=Path, default=Path("input_info.txt"), help="Input settings file")
    parser.add_argument("--out", type=Path, default=Path("out"), help="Output directory")
    parser.add_argument("--color-metric", choices=["rgb", "lab"], default=None, help="Override color metric from input_info.txt")
    parser.add_argument("--all", action="store_true", help="Generate multiple comparison variants in one run")
    parser.add_argument("--no-pdf", action="store_true", help="Do not create a summary PDF in --all mode")
    return parser


if __name__ == "__main__":
    args = build_arg_parser().parse_args()
    if args.all:
        run_all(
            source_image=args.image,
            palette_csv=args.palette,
            info_txt=args.info,
            out_dir=args.out,
            make_pdf=not args.no_pdf,
        )
    else:
        run_single(
            source_image=args.image,
            palette_csv=args.palette,
            info_txt=args.info,
            out_dir=args.out,
            color_metric_override=args.color_metric,
        )
