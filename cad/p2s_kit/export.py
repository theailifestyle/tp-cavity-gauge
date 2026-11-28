"""Export, validation, preview, and Bambu Studio integration for Bambu Lab P2S + AMS 2 Pro."""

from __future__ import annotations

import copy
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence

from build123d import (
    Color,
    Compound,
    ExportSVG,
    LineType,
    Mesher,
    Shape,
    Unit,
    export_step,
    export_stl,
)

from p2s_kit.specs import P2S, PrinterSpecs


@dataclass
class BuildCheckResult:
    """Summary of build-volume and print-bed seating checks."""

    fits_build_volume: bool
    on_bed_z0: bool
    size_xyz: tuple[float, float, float]
    min_xyz: tuple[float, float, float]
    max_xyz: tuple[float, float, float]
    warnings: list[str]


PartInput = (
    Shape
    | Sequence[Shape]
    | Mapping[str, Shape | tuple[Shape, str | Color | tuple[float, float, float]]]
)


def _normalize_parts(name: str, parts: PartInput) -> list[Shape]:
    """Convert single Shape, list of Shapes, or AMS named-part dict into labeled Shapes."""
    normalized: list[Shape] = []
    if isinstance(parts, Mapping):
        for label, item in parts.items():
            if isinstance(item, tuple) and len(item) == 2:
                shape, color_spec = item
                part_copy = copy.deepcopy(shape)
                part_copy.label = str(label)
                part_copy.color = (
                    color_spec if isinstance(color_spec, Color) else Color(color_spec)
                )
            else:
                part_copy = copy.deepcopy(item)  # type: ignore[arg-type]
                part_copy.label = str(label)
            normalized.append(part_copy)
    elif isinstance(parts, Shape):
        part_copy = copy.deepcopy(parts)
        if not part_copy.label:
            part_copy.label = name
        normalized.append(part_copy)
    else:
        for idx, shape in enumerate(parts, start=1):
            part_copy = copy.deepcopy(shape)
            if not part_copy.label:
                part_copy.label = f"{name}_part_{idx}"
            normalized.append(part_copy)
    return normalized


def check_build_volume(
    parts: PartInput,
    specs: PrinterSpecs = P2S,
    z_tolerance: float = 1e-3,
) -> BuildCheckResult:
    """Validate part dimensions against the Bambu Lab P2S 256x256x256 mm build volume."""
    shapes = _normalize_parts("model", parts)
    assembly = Compound(children=shapes) if len(shapes) > 1 else shapes[0]
    bb = assembly.bounding_box()

    sx, sy, sz = round(bb.size.X, 3), round(bb.size.Y, 3), round(bb.size.Z, 3)
    min_xyz = (round(bb.min.X, 3), round(bb.min.Y, 3), round(bb.min.Z, 3))
    max_xyz = (round(bb.max.X, 3), round(bb.max.Y, 3), round(bb.max.Z, 3))

    warnings: list[str] = []
    fits = (sx <= specs.build_x) and (sy <= specs.build_y) and (sz <= specs.build_z)
    if not fits:
        warnings.append(
            f"EXCEEDS {specs.name} build volume! "
            f"Model is {sx} x {sy} x {sz} mm (limit {specs.build_x} x {specs.build_y} x {specs.build_z} mm)."
        )
    elif sx > specs.build_x - 10 or sy > specs.build_y - 10:
        warnings.append(
            f"Near XY limit ({sx} x {sy} mm): verify prime tower / calibration line clearance in Bambu Studio."
        )

    on_bed = abs(bb.min.Z) <= z_tolerance
    if not on_bed:
        warnings.append(
            f"Bottom of model is at Z = {min_xyz[2]} mm (not resting on Z = 0 build plate)."
        )

    return BuildCheckResult(
        fits_build_volume=fits,
        on_bed_z0=on_bed,
        size_xyz=(sx, sy, sz),
        min_xyz=min_xyz,
        max_xyz=max_xyz,
        warnings=warnings,
    )


def export_svg_preview(shape: Shape, svg_path: Path) -> Path:
    """Export an isometric wireframe/hidden-line SVG preview of the part or assembly."""
    visible, hidden = shape.project_to_viewport(
        viewport_origin=(180, -220, 160),
        viewport_up=(0, 0, 1),
    )
    exporter = ExportSVG(unit=Unit.MM, margin=4, line_weight=0.18)
    exporter.add_layer("Hidden", line_color=(0.65, 0.65, 0.65), line_type=LineType.HIDDEN, line_weight=0.09)
    exporter.add_layer("Visible", line_color=(0.10, 0.10, 0.10), line_weight=0.22)
    if hidden:
        exporter.add_shape(hidden, layer="Hidden")
    if visible:
        exporter.add_shape(visible, layer="Visible")
    exporter.write(svg_path)
    return svg_path


def open_in_bambu_studio(file_path: Path | str) -> None:
    """Launch BambuStudio.app with the exported 3MF or STEP file."""
    target = Path(file_path).resolve()
    subprocess.run(["open", "-a", "BambuStudio", str(target)], check=True)


def export_project(
    name: str,
    parts: PartInput,
    out_dir: Path | str,
    formats: Sequence[str] = ("3mf", "step", "stl", "svg"),
    open_slicer: bool = False,
) -> dict[str, Path]:
    """Validate and export a single-part or AMS multi-part design for Bambu Studio.

    Args:
        name: Base filename (e.g. "cable_clip").
        parts: A single `Part`/`Shape`, a list of `Shape`s, or a dict mapping
               AMS sub-part names to `Shape` or `(Shape, Color)` tuples:
               `{"Body": (body, "#222222"), "Accent_Inlay": (inlay, "#00AE42")}`.
        out_dir: Output directory (typically `Path(__file__).parent / "exports"`).
        formats: Any subset of `("3mf", "step", "stl", "svg")`.
        open_slicer: If True, opens the exported `.3mf` (or `.step`) in Bambu Studio.
    """
    export_dir = Path(out_dir)
    export_dir.mkdir(parents=True, exist_ok=True)

    shapes = _normalize_parts(name, parts)
    is_multipart = len(shapes) > 1
    assembly = Compound(label=name, children=shapes) if is_multipart else shapes[0]

    check = check_build_volume(shapes)
    sx, sy, sz = check.size_xyz
    print(f"=== {name} ({'AMS Multi-Part: ' + str(len(shapes)) + ' bodies' if is_multipart else 'Single Body'}) ===")
    print(f"  Bounding Box : {sx:.2f} x {sy:.2f} x {sz:.2f} mm")
    print(f"  Z Range      : {check.min_xyz[2]:.2f} to {check.max_xyz[2]:.2f} mm")
    if is_multipart:
        for s in shapes:
            sbb = s.bounding_box()
            print(f"    - {s.label}: {sbb.size.X:.2f} x {sbb.size.Y:.2f} x {sbb.size.Z:.2f} mm")
    for warning in check.warnings:
        print(f"  [WARN] {warning}")
    if not check.fits_build_volume:
        raise ValueError(f"{name} exceeds {P2S.name} build volume!")

    written: dict[str, Path] = {}
    fmt_set = {f.lower().lstrip(".") for f in formats}

    if "3mf" in fmt_set:
        path_3mf = export_dir / f"{name}.3mf"
        mesher = Mesher(unit=Unit.MM)
        for s in shapes:
            mesher.add_shape(s, part_number=s.label)
        mesher.write(path_3mf)
        written["3mf"] = path_3mf
        print(f"  [OK] 3MF  -> {path_3mf}")

    if "step" in fmt_set:
        path_step = export_dir / f"{name}.step"
        export_step(assembly, path_step)
        written["step"] = path_step
        print(f"  [OK] STEP -> {path_step}")

    if "stl" in fmt_set:
        path_stl = export_dir / f"{name}.stl"
        export_stl(assembly, path_stl)
        written["stl"] = path_stl
        print(f"  [OK] STL  -> {path_stl}")

    if "svg" in fmt_set:
        path_svg = export_dir / f"{name}_preview.svg"
        export_svg_preview(assembly, path_svg)
        written["svg"] = path_svg
        print(f"  [OK] SVG  -> {path_svg}")

    if open_slicer:
        preferred = written.get("3mf") or written.get("step") or written.get("stl")
        if preferred:
            print(f"  [OPEN] Launching BambuStudio with {preferred.name}...")
            open_in_bambu_studio(preferred)

    return written
