"""Bambu Lab P2S + AMS 2 Pro hardware specifications, tolerances, and fastener tables."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PrinterSpecs:
    """Bambu Lab P2S + AMS 2 Pro reference constants (all dimensions in mm)."""

    name: str = "Bambu Lab P2S (with AMS 2 Pro)"
    build_x: float = 256.0
    build_y: float = 256.0
    build_z: float = 256.0

    # Standard 0.4 mm hardened-steel quick-swap nozzle
    nozzle_dia: float = 0.4
    line_width_default: float = 0.42
    line_width_outer: float = 0.42
    line_width_inner: float = 0.45

    # Standard Bambu Studio layer heights for 0.4 mm nozzle
    layer_ultra_fine: float = 0.08
    layer_fine: float = 0.12
    layer_optimal: float = 0.16
    layer_standard: float = 0.20
    layer_draft: float = 0.28

    # AMS 2 Pro multi-color flush inlay depth recommendations
    ams_bottom_inlay_layers: int = 2  # 0.40 mm at 0.20 mm layer height for crisp bottom text/logos
    ams_side_inlay_depth: float = 0.84  # ~2 outer walls deep

    def wall_thickness(self, perimeters: int = 3) -> float:
        """Recommended wall thickness for an exact number of slicer perimeters (no gap fill)."""
        if perimeters < 1:
            raise ValueError("perimeters must be >= 1")
        if perimeters == 1:
            return self.line_width_outer
        # Arachne / classic outer + (n-1) inner walls approximation used by Bambu Studio
        return round(self.line_width_outer * perimeters, 2)


P2S = PrinterSpecs()


class Fit:
    """Radial / per-side clearance offsets (mm) tuned for Bambu Lab CoreXY accuracy.

    Note: For circular holes/shafts, add `2 * Fit.<LEVEL>` to the nominal shaft diameter,
    or use `hole_diameter(nominal, fit=Fit.SLIDING)`.
    """

    AMS_CO_PRINT = 0.00  # Zero gap for multi-color/multi-material solids printed together via AMS
    PRESS = 0.05         # Tight interference / light mallet press-fit (per side)
    SNUG = 0.10          # Friction / snap-fit / stationary plug (per side)
    SLIDING = 0.18       # Smooth slip fit, lid, drawer, or print-in-place hinge (per side)
    LOOSE = 0.28         # Easy drop-in clearance (per side)


@dataclass(frozen=True)
class MetricFastener:
    """Metric screw & brass heat-set insert dimensions (mm)."""

    nominal: float
    tap_hole: float          # Direct plastic self-threading pilot hole
    clearance_close: float   # Close through-hole
    clearance_free: float    # Standard through-hole
    socket_head_dia: float   # DIN 912 / ISO 4762 cap head diameter (with clearance)
    socket_head_depth: float # Cap head counterbore depth
    hex_nut_flats: float     # Wrench size across flats (with snug trap clearance)
    hex_nut_thickness: float # Standard hex nut height
    heatset_bore: float      # Standard CNC Kitchen / Voron brass heat-set insert bore
    heatset_depth: float     # Recommended pocket depth for standard insert


METRIC: dict[str, MetricFastener] = {
    "M2": MetricFastener(2.0, 1.75, 2.25, 2.40, 4.1, 2.1, 4.15, 1.6, 3.2, 4.0),
    "M2.5": MetricFastener(2.5, 2.20, 2.75, 2.90, 4.8, 2.6, 5.15, 2.0, 4.0, 4.5),
    "M3": MetricFastener(3.0, 2.70, 3.25, 3.40, 5.8, 3.1, 5.65, 2.4, 4.0, 5.0),
    "M4": MetricFastener(4.0, 3.60, 4.30, 4.50, 7.4, 4.1, 7.15, 3.2, 5.6, 6.5),
    "M5": MetricFastener(5.0, 4.50, 5.30, 5.50, 8.9, 5.1, 8.15, 4.0, 6.4, 7.5),
    "M6": MetricFastener(6.0, 5.40, 6.40, 6.60, 10.5, 6.1, 10.20, 5.0, 8.0, 9.0),
}


def hole_diameter(nominal_mm: float, fit: float = Fit.SNUG) -> float:
    """Return compensated hole diameter for a given shaft/pin size and per-side Fit."""
    return round(nominal_mm + 2.0 * fit, 3)
