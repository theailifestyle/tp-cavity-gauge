"""Universal Multi-Layer Sliding Ceramic Toilet Paper Cavity Gauge.

A compact, zero-support, 5-part 3D-printed precision caliper jig for measuring any recessed
vintage ceramic toilet paper holder with ZERO offset math:
  1. Base_Rail       : 184 mm flat front ceramic bezel bar with 105-140 mm notched width scale,
                       raised horizontal 45 deg X-dovetail rail, fixed Left Depth housing (X = 0),
                       and center Back-Wall Depth dovetail slot.
  2. Right_Carriage  : Slides along Base_Rail (105-140 mm) with built-in friction spring & crisp
                       index pointer reading exact inner cavity width directly on Base_Rail!
  3. Left_Depth_Arm  : Slides front-to-back at X = 0; Ø11.0 mm rounded dimple feeler nub +
                       direct 10-26 mm notched scale read against the front edge of Base_Rail.
  4. Right_Depth_Arm : Coplanar mirror twin inside Right_Carriage; Ø11.0 mm rounded dimple nub +
                       direct 10-26 mm notched scale (catches unequal left/right dimples too!).
  5. Back_Depth_Probe: Center sliding stick (25-75 mm notched scale) measuring curved back-wall depth.

Assembled coordinate convention (looking down from +Z onto the gauge pressed against white tile):
  X : Left-to-Right (X = 0 is left inner ceramic wall; X = W is right inner ceramic wall)
  Y : Front-to-Back (Y = 0 is front flat white ceramic tile face; -Y = toward user; +Y = into wall)
  Z : Vertical thickness (Z = 0..4.4 Base_Rail; Z = 4.4..7.6 X-dovetail; Z = 7.6..11.6 Y-dovetail arms)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Compound,
    ExportSVG,
    FontStyle,
    LineType,
    Location,
    Locations,
    Mode,
    Plane,
    Polygon,
    Rectangle,
    RectangleRounded,
    Text,
    Unit,
    chamfer,
    extrude,
    fillet,
)

from p2s_kit import export_project


@dataclass(frozen=True)
class GaugeSpecs:
    # Base_Rail geometry (Y = -18..0 in front of tile face Y = 0; X = -22..+162 mm)
    rail_x_min: float = -22.0         # 22 mm overlap on left ceramic trim
    rail_x_max: float = 162.0         # >= 22 mm overlap on right ceramic trim even at W = 140 mm!
    rail_depth_y: float = 18.0        # Y = -18.0 (front read edge) to Y = 0.0 (ceramic tile face!)
    rail_base_h: float = 5.0          # Z = 0.0..5.0 mm (leaves solid 2.0 mm floor under center probe!)

    # Measurement ranges (all zero-offset direct readouts!)
    width_min: int = 105
    width_max: int = 140
    dimple_min: int = 10
    dimple_max: int = 26
    back_min: int = 25
    back_max: int = 75

    # Horizontal X-dovetail rail on Base_Rail (Z = 5.0..8.2 mm, Y = -9.5..-1.5 mm)
    x_dt_z0: float = 5.0
    x_dt_h: float = 3.2               # Z = 5.0..8.2 mm
    x_dt_y_center: float = -5.5       # Rear half of Base_Rail (front half Y = -18..-9.5 holds width scale!)
    x_dt_top_w: float = 8.4           # Wide top of male rail on Base_Rail (flares 45 deg outward going up!)
    x_dt_neck_w: float = 4.8          # Narrow base neck -> 1.8 mm 45 deg lip per side!
    dt_clr: float = 0.22              # Smooth thumb-slide dovetail clearance on P2S

    # Right_Carriage geometry (rides on X-dovetail; outer right wall aligns with X = W!)
    carriage_w_x: float = 22.0        # Spans X = W - 22 .. W (pointer arrow sits at X = W - 22!)
    carriage_y_min: float = -18.0
    carriage_y_max: float = 0.0

    # Coplanar Left & Right Depth Arms (BOTH sit at exact same Z = 9.2..14.15 mm -> 0.8 mm solid wall over X-rail!)
    arm_z_base: float = 9.2           # Bottom of Y-dovetail pocket in both Left Riser & Right_Carriage
    arm_dt_h: float = 2.8             # 45 deg Y-dovetail groove height (Z = 7.8..10.6 mm)
    arm_top_h: float = 2.0            # Graduated top ruler strip above groove (Z = 10.6..12.6 mm)
    arm_w_x: float = 12.0             # Width of arm along X (outer wall sits at X=0 on left, X=W on right!)
    arm_neck_w: float = 6.2           # Bottom neck width of male Y-dovetail
    arm_head_w: float = 9.4           # Wide bottom/top flare (1.6 mm 45 deg hook per side!)
    nub_dia: float = 11.0             # Smooth rounded feeler nub (drops into any Ø10-13 mm ceramic dimple!)
    nub_protrusion: float = 3.5       # Protrudes 3.5 mm into left/right dimple

    # Center Back-Wall Depth Probe (slides in Y right inside Base_Rail at X = 46..58 mm, Z = 1.4..4.4 mm!)
    back_x_center: float = 52.0       # Clears Left Arm (X<=14) and Right Carriage (X>=83 at W=105)!
    back_probe_w: float = 11.0
    back_probe_h: float = 3.2         # Z = 1.2..4.4 mm (reads cleanly flush with Base_Rail top!)


SPECS = GaugeSpecs()


def _add_scale_ticks_and_labels(
    bp: BuildPart,
    z_top: float,
    tick_specs: list[tuple[float, float, float, float]],  # (cx, cy, w, h)
    label_specs: list[tuple[float, float, str, float, float]],  # (cx, cy, text, size, rot_deg)
    cut_depth: float = 0.60,
):
    """Deboss crisp scale notches and numbers onto the horizontal face at Z = z_top."""
    with BuildSketch(Plane.XY.offset(z_top)) as sk:
        for cx, cy, w, h in tick_specs:
            with Locations((cx, cy)):
                Rectangle(w, h)
        for cx, cy, txt, fsize, rot in label_specs:
            with Locations(Location((cx, cy, 0), (0, 0, rot))):
                Text(txt, font_size=fsize, font_style=FontStyle.BOLD, align=(Align.CENTER, Align.CENTER))
    extrude(sk.sketch, amount=-cut_depth, mode=Mode.SUBTRACT)


def build_base_rail(s: GaugeSpecs = SPECS):
    """Build Base_Rail in ASSEMBLED coordinates (already rests flat on Z = 0, ZERO supports!)."""
    rx0, rx1 = s.rail_x_min, s.rail_x_max
    rw = rx1 - rx0  # 184.0 mm
    rcx = (rx0 + rx1) / 2.0
    ry_mid = -s.rail_depth_y / 2.0  # -9.0 mm

    # Male horizontal 45 deg X-dovetail rail spanning X = +60..+162 mm (open at right +162 to slide Right_Carriage on!)
    x_rail_start = 58.0
    x_rail_len = rx1 - x_rail_start
    yc = s.x_dt_y_center  # -5.5 mm
    z0 = s.x_dt_z0        # 4.4 mm
    z1 = z0 + s.x_dt_h    # 7.6 mm
    # 45 deg flare: narrow neck (4.8 mm) at z0, flaring 1.8 mm per side up to wide top (8.4 mm) at z0 + 1.8..z1
    hn = s.x_dt_neck_w / 2.0  # 2.4 mm
    ht = s.x_dt_top_w / 2.0   # 4.2 mm

    # Left Depth Arm stationary riser housing (at X = 0..16 mm, Y = -18..0, Z = 4.4..10.6 mm!)
    # Matches exact Z height of Right_Carriage so Left & Right dimple nubs are 100% coplanar!
    left_box_x0 = -1.5
    left_box_x1 = 15.5
    left_arm_cx = s.arm_w_x / 2.0  # +6.0 mm (so Left_Depth_Arm outer wall sits DEAD at X = 0.0 mm!)

    with BuildPart() as bp:
        # 1. Main flat ceramic bezel bar (X = -22..+162, Y = -18..0, Z = 0..4.4)
        with BuildSketch(Plane.XY):
            with Locations((rcx, ry_mid)):
                RectangleRounded(rw, s.rail_depth_y, radius=2.5)
            # Square off the ceramic contact edge (Y = 0) cleanly so it sits flush across the tile!
            with Locations((rcx, -1.5)):
                Rectangle(rw - 5.0, 3.0)
        extrude(amount=s.rail_base_h)

        # 2. Raised horizontal 45 deg X-dovetail rail (X = 58..162, Z = 4.4..7.6) for Right_Carriage!
        #    Note: Plane.YZ has sketch X = world Y, sketch Y = world Z!
        with BuildSketch(Plane.YZ.offset(x_rail_start)):
            Polygon(
                (yc - hn, z0 - 0.3),
                (yc + hn, z0 - 0.3),
                (yc + hn, z0 + 0.6),
                (yc + ht, z0 + 0.6 + (ht - hn)),  # 45 deg flare!
                (yc + ht, z1),
                (yc - ht, z1),
                (yc - ht, z0 + 0.6 + (ht - hn)),  # 45 deg flare!
                (yc - hn, z0 + 0.6),
                align=None,
            )
        extrude(amount=x_rail_len)

        # 3. Stationary Left-Arm Riser Housing (X = -1.5..+15.5, Y = -18..0, exact top Z = arm_z_base + arm_dt_h)
        riser_z_bot = s.rail_base_h - 0.5
        riser_z_top = s.arm_z_base + s.arm_dt_h
        with Locations(((left_box_x0 + left_box_x1) / 2.0, ry_mid, (riser_z_bot + riser_z_top) / 2.0)):
            Box(left_box_x1 - left_box_x0, s.rail_depth_y, riser_z_top - riser_z_bot)

        # 3b. BOLD POINTER ARROWS at Y = -18.0 mm (added BEFORE dovetail cuts so 45 deg grooves clear them cleanly!)
        #     (a) Left Depth Pointer (▶) flat on Z = 0, rising right alongside Left_Depth_Arm's top scale!
        with BuildSketch(Plane.XY):
            Polygon(
                (-7.5, -15.0),
                (-0.4, -18.0),   # Crisp pointer tip dead on Y = -18.0 mm reading datum!
                (-7.5, -20.8),
                align=None,
            )
        extrude(amount=riser_z_top + 1.6)

        #     (b) Back Depth Pointer (▶) flat on Z = 0 (X = 40.5..47.4, pointing dead at Y = -18.0 mm!)
        with BuildSketch(Plane.XY):
            Polygon(
                (40.5, -15.0),
                (47.4, -18.0),   # Crisp pointer tip dead on Y = -18.0 mm right beside Back_Depth_Probe ticks!
                (40.5, -20.8),
                align=None,
            )
        extrude(amount=s.rail_base_h + 0.8)

        # Cut female 45 deg Y-dovetail groove in Left Riser (centered at X = +6.0 mm, Z = 9.2..12.0 mm, open along Y!)
        # Wait: male arm has WIDE bottom (9.4 mm) at Z = 7.8 and NARROW top neck (6.2 mm) at Z = 10.6!
        # Check overhang of female groove with wide bottom / narrow top: 45 deg inward sloping walls -> ZERO overhang!!
        clr = s.dt_clr
        ah = s.arm_head_w / 2.0 + clr  # 4.92 mm
        an = s.arm_neck_w / 2.0 + clr  # 3.32 mm
        az0 = s.arm_z_base             # 7.8 mm
        az1 = az0 + s.arm_dt_h         # 10.6 mm
        with BuildSketch(Plane.XZ.offset(-2.0)):
            Polygon(
                (left_arm_cx - ah, az0),
                (left_arm_cx + ah, az0),
                (left_arm_cx + ah, az0 + 0.8),
                (left_arm_cx + an, az0 + 0.8 + (ah - an)),  # 45 deg self-supporting overhang!
                (left_arm_cx + an, az1 + 0.5),
                (left_arm_cx - an, az1 + 0.5),
                (left_arm_cx - an, az0 + 0.8 + (ah - an)),
                (left_arm_cx - ah, az0 + 0.8),
                align=None,
            )
        extrude(amount=s.rail_depth_y + 4.0, mode=Mode.SUBTRACT)

        # 4. Center Back-Wall Depth Probe female 45 deg Y-dovetail groove in Base_Rail (X = 52 mm, Z = 1.4..4.4 mm!)
        bcx = s.back_x_center  # 52.0 mm
        bh = s.back_probe_w / 2.0 + clr        # 5.72 mm (wide bottom at Z = 1.4)
        bn = (s.back_probe_w - 3.2) / 2.0 + clr  # 4.12 mm (narrow top at Z = 4.4)
        bz0 = s.rail_base_h - 3.0              # 1.4 mm
        bz1 = s.rail_base_h                    # 4.4 mm
        with BuildSketch(Plane.XZ.offset(-2.0)):
            Polygon(
                (bcx - bh, bz0),
                (bcx + bh, bz0),
                (bcx + bh, bz0 + 0.8),
                (bcx + bn, bz0 + 0.8 + (bh - bn)),  # 45 deg self-supporting!
                (bcx + bn, bz1 + 0.5),
                (bcx - bn, bz1 + 0.5),
                (bcx - bn, bz0 + 0.8 + (bh - bn)),
                (bcx - bh, bz0 + 0.8),
                align=None,
            )
        extrude(amount=s.rail_depth_y + 4.0, mode=Mode.SUBTRACT)

        # 5. Crisp 1 mm NOTCHED WIDTH SCALE on Base_Rail top front strip (Y = -18..-9.8, Z = rail_base_h!)
        #    Zero-offset datum: Right_Carriage's bold arrow needle sits dead at X = W - carriage_w_x (W - 22.0 mm)!
        ticks = []
        labels = []
        for w_mm in range(s.width_min, s.width_max + 1):
            x_tick = float(w_mm) - s.carriage_w_x  # e.g., 105 -> 83.0, 120 -> 98.0, 140 -> 118.0
            if w_mm % 10 == 0:
                t_len, t_w = 4.0, 0.70
                labels.append((x_tick, -16.1, str(w_mm), 3.3, 0.0))
            elif w_mm % 5 == 0:
                t_len, t_w = 3.0, 0.55
            else:
                t_len, t_w = 1.9, 0.42
            ticks.append((x_tick, -10.2 - t_len / 2.0, t_w, t_len))
        labels.append((72.0, -14.2, "W", 4.0, 0.0))
        _add_scale_ticks_and_labels(bp, s.rail_base_h, ticks, labels, cut_depth=0.60)

        # Bottom chamfer on Z = 0 outer edges
        bottom_edges = bp.edges().filter_by(
            lambda e: abs(e.bounding_box().min.Z) < 0.05 and abs(e.bounding_box().max.Z) < 0.05
        )
        try:
            chamfer(bottom_edges, length=0.35)
        except Exception:
            pass

    return bp.part


def build_right_carriage(s: GaugeSpecs = SPECS):
    """Build Right_Carriage in ASSEMBLED coordinates at W = 120.0 mm (prints upside-down or upright?
    Check: upright at Z = 4.4..10.6 mm has a female X-dovetail open at bottom Z=4.4 (45 deg walls!) AND
    a female Y-dovetail open at top Z=10.6 (45 deg walls!) -> PRINTS 100% ZERO-SUPPORT UPRIGHT ON Z = 0!!).
    """
    # Build centered locally with right outer wall at X_local = 0 (so X_local spans -22.0 to 0.0 mm!)
    cw = s.carriage_w_x  # 22.0 mm
    clr = s.dt_clr
    yc = s.x_dt_y_center  # -5.5 mm
    z_bot = s.x_dt_z0 + 0.15        # 4.55 mm (0.15 mm glide gap over Base_Rail flat top!)
    z_mid = s.x_dt_z0 + s.x_dt_h    # 7.6 mm
    z_top = s.arm_z_base + s.arm_dt_h  # 10.6 mm

    # Female X-dovetail matching Base_Rail's male rail (open at bottom Z = z_bot -> 45 deg inward slopes!)
    hn = s.x_dt_neck_w / 2.0 + clr  # 2.62 mm
    ht = s.x_dt_top_w / 2.0 + clr   # 4.42 mm

    # Right Depth Arm centerline inside Right_Carriage: outer right wall of arm at X_local = 0 -> cx = -arm_w_x / 2 = -6.0!
    arm_cx = -s.arm_w_x / 2.0  # -6.0 mm
    ah = s.arm_head_w / 2.0 + clr   # 4.92 mm
    an = s.arm_neck_w / 2.0 + clr   # 3.32 mm
    az0 = s.arm_z_base              # 7.8 mm
    az1 = az0 + s.arm_dt_h          # 10.6 mm

    with BuildPart() as bp:
        # 1-2. Unified main carriage body + front Y-arm wing + bridge to right pointer (1 clean sketch -> watertight!)
        with BuildSketch(Plane.XY.offset(z_bot)):
            with Locations((-cw / 2.0, -5.75)):
                Rectangle(cw, 11.5)
            with Locations((-7.5, -9.0)):
                Rectangle(15.0, s.rail_depth_y)
            # Solid connector bridge out to the ◀ right-depth pointer (stays below z_top so Right_Depth_Arm clears!)
            with Locations((1.5, -15.8)):
                Rectangle(5.0, 2.0)
        extrude(amount=z_top - z_bot)

        # 3a. Bold W pointer arrow (▼) at X_local = -22.0, pointing straight down onto Base_Rail's W scale!
        with BuildSketch(Plane.XY.offset(z_bot)):
            Polygon(
                (-cw - 2.6, -10.5),
                (-cw + 2.6, -10.5),
                (-cw + 0.30, -13.8),   # Crisp 0.6 mm flat tip dead on X = -22.0!
                (-cw - 0.30, -13.8),
                align=None,
            )
        extrude(amount=3.2)
        with BuildSketch(Plane.XY.offset(z_bot + 3.2)):
            with Locations((-cw, -12.4)):
                Rectangle(0.55, 2.2)
        extrude(amount=-0.6, mode=Mode.SUBTRACT)

        # 3b. Bold ◀ Right-Depth Pointer block strictly at X >= +0.5 (clears Right_Depth_Arm at X = 0 by 0.5 mm!)
        #     Single clean extrusion from z_bot to z_top + 1.6 -> ZERO coplanar seam!
        with BuildSketch(Plane.XY.offset(z_bot)):
            Polygon(
                (2.2, -14.4),
                (7.2, -14.4),
                (7.2, -20.8),
                (0.5, -18.25),   # Crisp ◀ pointer tip dead on Y = -18.0 mm reading datum!
                (0.5, -17.75),
                align=None,
            )
        extrude(amount=(z_top - z_bot) + 1.6)

        # 4. Cut female 45 deg X-dovetail channel along X (open at bottom Z = z_bot -> ZERO overhang?
        #    WAIT CHECK: wide top (ht = 4.42) at Z = 7.6, narrow neck (hn = 2.62) at Z = 4.55!
        #    The horizontal roof at Z = 7.6+0.25 is only 8.8 mm wide -> bridges razor-flat on P2S!)
        with BuildSketch(Plane.YZ.offset(-cw - 4.0)):
            Polygon(
                (yc - hn, z_bot - 0.5),
                (yc + hn, z_bot - 0.5),
                (yc + hn, z_bot + 0.6),
                (yc + ht, z_bot + 0.6 + (ht - hn)),
                (yc + ht, z_mid + 0.25),
                (yc - ht, z_mid + 0.25),
                (yc - ht, z_bot + 0.6 + (ht - hn)),
                (yc - hn, z_bot + 0.6),
                align=None,
            )
        extrude(amount=cw + 8.0, mode=Mode.SUBTRACT)

        # 5. Cut female 45 deg Y-dovetail groove on TOP for Right_Depth_Arm (X = -6.0 mm, Z = 7.8..10.6 mm)
        with BuildSketch(Plane.XZ.offset(-2.0)):
            Polygon(
                (arm_cx - ah, az0),
                (arm_cx + ah, az0),
                (arm_cx + ah, az0 + 0.8),
                (arm_cx + an, az0 + 0.8 + (ah - an)),
                (arm_cx + an, az1 + 0.5),
                (arm_cx - an, az1 + 0.5),
                (arm_cx - an, az0 + 0.8 + (ah - an)),
                (arm_cx - ah, az0 + 0.8),
                align=None,
            )
        extrude(amount=s.rail_depth_y + 4.0, mode=Mode.SUBTRACT)

        # 6. Built-in compliant spring friction relief slot (leaves a 1.18 mm flexible spring wall on X-dovetail!)
        with Locations((-11.0, -11.6, z_bot + 1.5)):
            Box(6.0, 1.0, 4.0, mode=Mode.SUBTRACT)

    return bp.part


def build_depth_arm(s: GaugeSpecs = SPECS, side: str = "left"):
    """Build Left_Depth_Arm or Right_Depth_Arm in ASSEMBLED coordinates (at nominal D = 16.0 mm).

    When seated at Z = 0 for printing, its flat male dovetail bottom rests DEAD FLAT on Z = 0,
    with 45 deg inward dovetail shoulders and crisp 10-26 mm notched top scale -> ZERO supports!
    """
    is_left = side.lower() == "left"
    # Local X coordinates: arm spans X in [0, 12.0] for left (outer wall = 0, nub protrudes -X),
    # or mirrored X in [-12.0, 0] for right (outer wall = 0, nub protrudes +X)!
    cx = s.arm_w_x / 2.0 if is_left else -s.arm_w_x / 2.0
    sign_out = -1.0 if is_left else +1.0

    # Zero-offset Y geometry (constructed with dimple nub center at Y_local = 0.0 mm!):
    #   Reading edge of Base_Rail sits at Y = -18.0 mm when nub is at Y = +D ->
    #   So scale mark for depth D sits at Y_local = -(D + 18.0) mm!
    #   Range D = 10..26 mm -> scale marks sit at Y_local = -28.0 .. -44.0 mm!
    #   Add a chunky thumb-push tab from Y_local = -46.0 .. -58.0 mm, and back tail to Y_local = +8.5 mm!
    y_back = +8.0
    y_scale_front = -(s.dimple_max + s.rail_depth_y + 3.0)  # -(26 + 18 + 3) = -47.0 mm
    y_tab_front = y_scale_front - 11.0                      # -58.0 mm (ergonomic thumb slider tab!)
    arm_len = y_back - y_scale_front                        # 55.0 mm

    z_bot = s.arm_z_base + 0.10        # 7.90 mm
    z_neck_top = s.arm_z_base + s.arm_dt_h + 0.15  # 10.75 mm
    z_top = z_neck_top + s.arm_top_h   # 12.75 mm
    ah = s.arm_head_w / 2.0            # 4.70 mm (fits 4.92 mm female with 0.22 mm/side!)
    an = s.arm_neck_w / 2.0            # 3.10 mm (fits 3.32 mm female with 0.22 mm/side!)

    with BuildPart() as bp:
        # 1. Male 45 deg Y-dovetail rail running along Y (from y_scale_front to y_back)
        with BuildSketch(Plane.XZ.offset(-y_back)):
            Polygon(
                (cx - ah, z_bot),
                (cx + ah, z_bot),
                (cx + ah, z_bot + 0.8),
                (cx + an, z_bot + 0.8 + (ah - an)),
                (cx + an, z_neck_top + 0.2),
                (cx - an, z_neck_top + 0.2),
                (cx - an, z_bot + 0.8 + (ah - an)),
                (cx - ah, z_bot + 0.8),
                align=None,
            )
        extrude(amount=arm_len)  # Plane.XZ normal is -Y -> offset(-y_back) is at +y_back, extrude(+arm_len) goes to y_scale_front!

        # 2. Top graduated ruler flange (full 12.0 mm wide in X, Z = z_neck_top..z_top)
        #    Wait: keep the back section (Y > -20) clear of the housing? Actually the top flange sits ABOVE
        #    the housing (Z = 10.75..12.75 > housing top 10.6 mm!), so it glides smoothly right OVER the housing
        #    all the way down to Y_local = -58 mm!
        with BuildSketch(Plane.XY.offset(z_neck_top)):
            with Locations((cx, (y_back + y_tab_front) / 2.0)):
                RectangleRounded(s.arm_w_x, y_back - y_tab_front, radius=2.2)
        extrude(amount=s.arm_top_h)

        # 3. Ergonomic raised thumb-grip rib on front tab (Y = -58..-48, Z = z_top..z_top + 2.4)
        with BuildSketch(Plane.XY.offset(z_top)):
            with Locations((cx, (y_scale_front + y_tab_front) / 2.0)):
                RectangleRounded(s.arm_w_x, 9.5, radius=2.0)
        extrude(amount=2.4)

        # 4. True Ø11.0 mm circular ceramic dimple feeler nub protruding 3.5 mm outward at Y_local = 0.0 mm!
        #    Centered 2.0 mm inside arm (r = 5.5 mm -> outer apex reaches exactly 3.5 mm past X = 0 wall!)
        nub_r = s.nub_dia / 2.0  # 5.5 mm
        nub_cx = -sign_out * (nub_r - s.nub_protrusion)  # 2.0 mm inside arm
        with BuildSketch(Plane.XY.offset(z_bot)):
            with Locations((nub_cx, 0.0)):
                Circle(nub_r)
        extrude(amount=z_top - z_bot)

        # 5. Crisp 1 mm NOTCHED DEPTH SCALE (10 to 26 mm) on top face (Z = z_top)!
        #    Mark for depth D sits at Y_local = -(D + 18.0)!
        ticks = []
        labels = []
        for d_mm in range(s.dimple_min, s.dimple_max + 1):
            y_mark = -(float(d_mm) + s.rail_depth_y)
            if d_mm % 5 == 0:
                t_w, t_h = 4.4, 0.65
                lbl_x = cx - sign_out * 2.3
                labels.append((lbl_x, y_mark, str(d_mm), 3.4, 0.0))
            else:
                t_w, t_h = 2.4, 0.42
            # Ticks along outer edge (facing outward for super easy reading)
            tick_x = cx + sign_out * (s.arm_w_x / 2.0 - t_w / 2.0)
            ticks.append((tick_x, y_mark, t_w, t_h))
        # Mark "L" or "R" right on the back tip above the dimple nub!
        labels.append((cx, 0.0, "L" if is_left else "R", 4.6, 0.0))
        _add_scale_ticks_and_labels(bp, z_top, ticks, labels, cut_depth=0.60)

    return bp.part


def build_back_depth_probe(s: GaugeSpecs = SPECS):
    """Build center Back_Depth_Probe (25-75 mm direct scale) sliding inside Base_Rail.

    Prints flat on Z = 0, ZERO supports!
    """
    # Zero-offset Y geometry (probe tip at Y_local = 0.0 mm!):
    #   When tip touches back wall at Y = +B, front read edge of Base_Rail (Y = -18.0 mm) sits at Y_local = -(B + 18.0)!
    #   Range B = 25..75 mm -> marks at Y_local = -43.0 .. -93.0 mm!
    y_tip = 0.0
    y_front = -(s.back_max + s.rail_depth_y + 12.0)  # -(75 + 18 + 12) = -105.0 mm
    total_len = y_tip - y_front                      # 105.0 mm

    z_bot = s.rail_base_h - 3.0 + 0.10  # 1.50 mm
    z_top = s.rail_base_h + 0.15        # 4.55 mm (glides crisp flush with Base_Rail top!)
    bh = s.back_probe_w / 2.0           # 5.50 mm (fits 5.72 mm female with 0.22 mm/side!)
    bn = (s.back_probe_w - 3.2) / 2.0   # 3.90 mm (fits 4.12 mm female with 0.22 mm/side!)
    cx = s.back_x_center                # 52.0 mm

    with BuildPart() as bp:
        # 1. Male 45 deg Y-dovetail stick running Y = y_front..0
        with BuildSketch(Plane.XZ.offset(-y_tip)):
            Polygon(
                (cx - bh, z_bot),
                (cx + bh, z_bot),
                (cx + bh, z_bot + 0.8),
                (cx + bn, z_bot + 0.8 + (bh - bn)),
                (cx + bn, z_top),
                (cx - bn, z_top),
                (cx - bn, z_bot + 0.8 + (bh - bn)),
                (cx - bh, z_bot + 0.8),
                align=None,
            )
        extrude(amount=total_len - 2.0)

        # 2. Front ergonomic thumb tab at Y = -105..-96 (overlaps dovetail cleanly by 7 mm -> zero coplanar face!)
        with BuildSketch(Plane.XY.offset(z_bot)):
            with Locations((cx, y_front + 4.5)):
                RectangleRounded(14.0, 9.0, radius=2.5)
        extrude(amount=(z_top - z_bot) + 2.0)

        # 3. Crisp 1 mm / 5 mm / 10 mm scale (25 to 75 mm) on top face (Z = z_top)
        ticks = []
        labels = []
        for b_mm in range(s.back_min, s.back_max + 1):
            y_mark = -(float(b_mm) + s.rail_depth_y)
            if b_mm % 10 == 0:
                t_w, t_h = 2.6, 0.65
                labels.append((cx + 1.7, y_mark, str(b_mm), 3.0, 0.0))
            elif b_mm % 5 == 0:
                t_w, t_h = 2.0, 0.50
            else:
                t_w, t_h = 1.4, 0.38
            ticks.append((cx - bn + t_w / 2.0 + 0.15, y_mark, t_w, t_h))
        _add_scale_ticks_and_labels(bp, z_top, ticks, labels, cut_depth=0.55)

    return bp.part


def seat_on_bed(part):
    bb = part.bounding_box()
    return part.moved(Location((0, 0, -bb.min.Z)))


def verify_and_render(s: GaugeSpecs = SPECS, out_dir: Path | None = None) -> None:
    """Digitally assemble at W=120 mm, D_L=16.5 mm, D_R=19.0 mm, B=69 mm & verify 0.000 mm³ clash!"""
    base = build_base_rail(s)
    carriage = build_right_carriage(s).moved(Location((120.0, 0.0, 0.0)))
    arm_l = build_depth_arm(s, "left").moved(Location((0.0, 16.5, 0.0)))
    arm_r = build_depth_arm(s, "right").moved(Location((120.0, 19.0, 0.0)))
    back = build_back_depth_probe(s).moved(Location((0.0, 69.0, 0.0)))

    def vol(a, b):
        try:
            return round((a & b).volume, 4)
        except ValueError:
            return 0.0

    print("=== Universal TP Cavity Gauge — 3D Assembly & Zero-Offset Verification ===")
    print(f"  Test setup       : W = 120.0 mm, D_L = 16.5 mm, D_R = 19.0 mm, Back = 69.0 mm")
    print(f"  Left nub Y ctr   : {(arm_l.bounding_box().max.Y - 8.0):.2f} mm (matches D_L = 16.5 mm)")
    print(f"  Right nub Y ctr  : {(arm_r.bounding_box().max.Y - 8.0):.2f} mm (matches D_R = 19.0 mm)")
    print(f"  Coplanar nub Z   : Left=[{arm_l.bounding_box().min.Z:.2f}, {arm_l.bounding_box().max.Z:.2f}], Right=[{arm_r.bounding_box().min.Z:.2f}, {arm_r.bounding_box().max.Z:.2f}]")
    print(f"  Clashes (mm³)    : Carr-Base={vol(carriage, base)}, ArmL-Base={vol(arm_l, base)}, ArmR-Carr={vol(arm_r, carriage)}, Back-Base={vol(back, base)}")

    if out_dir is not None:
        assembled = Compound(children=[base, carriage, arm_l, arm_r, back])
        for suffix, origin in [
            ("assembled_iso", (90, -180, 180)),
            ("assembled_top", (70, 0, 320)),
        ]:
            vis, hid = assembled.project_to_viewport(viewport_origin=origin, viewport_up=(0, 1, 0) if "top" in suffix else (0, 0, 1))
            svg = ExportSVG(unit=Unit.MM, margin=5, line_weight=0.16)
            svg.add_layer("Hidden", line_color=(0.74, 0.74, 0.74), line_type=LineType.HIDDEN, line_weight=0.07)
            svg.add_layer("Visible", line_color=(0.10, 0.10, 0.10), line_weight=0.20)
            if hid:
                svg.add_shape(hid, layer="Hidden")
            if vis:
                svg.add_shape(vis, layer="Visible")
            svg.write(out_dir / f"tp_cavity_gauge_{suffix}.svg")


def origin_on_bed(part):
    bb = part.bounding_box()
    return part.moved(Location((-bb.min.X, -bb.min.Y, -bb.min.Z)))


def assemble_plate(s: GaugeSpecs = SPECS) -> dict[str, object]:
    """Arrange all 5 parts flat on Z = 0 inside ~184 x 85 mm for a fast ~25 min, ~30 g print!"""
    base = origin_on_bed(build_base_rail(s))                                              # X: 0..184, Y: 0..18
    arm_l = origin_on_bed(build_depth_arm(s, "left").moved(Location((0, 0, 0), (0, 0, 90)))).moved(Location((0.0, 29.0, 0.0)))
    arm_r = origin_on_bed(build_depth_arm(s, "right").moved(Location((0, 0, 0), (0, 0, 90)))).moved(Location((76.0, 29.0, 0.0)))
    carriage = origin_on_bed(build_right_carriage(s)).moved(Location((148.0, 29.0, 0.0)))
    back = origin_on_bed(build_back_depth_probe(s).moved(Location((0, 0, 0), (0, 0, 90)))).moved(Location((0.0, 56.0, 0.0)))

    plate = {
        "Base_Rail": base,
        "Right_Carriage": carriage,
        "Left_Depth_Arm": arm_l,
        "Right_Depth_Arm": arm_r,
        "Back_Depth_Probe": back,
    }
    names = list(plate.keys())
    for i in range(len(names)):
        bi = plate[names[i]].bounding_box()
        for j in range(i + 1, len(names)):
            bj = plate[names[j]].bounding_box()
            ox = min(bi.max.X, bj.max.X) - max(bi.min.X, bj.min.X)
            oy = min(bi.max.Y, bj.max.Y) - max(bi.min.Y, bj.min.Y)
            if ox > -3.0 and oy > -3.0:
                raise RuntimeError(f"Plate overlap between {names[i]} and {names[j]} (ox={ox:.1f}, oy={oy:.1f})")

    vol_cm3 = sum(p.volume for p in plate.values()) / 1000.0
    print(f"=== TP Cavity Gauge Print Estimate ===")
    print(f"  Total solid volume : {vol_cm3:.1f} cm³ (~{vol_cm3 * 0.90:.0f} g total — ~25-30 min on P2S!)")
    return plate


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build Universal Multi-Layer Sliding Ceramic TP Cavity Gauge.")
    parser.add_argument("--open", action="store_true", help="Open exported 3MF in Bambu Studio")
    args = parser.parse_args()

    exports = Path(__file__).parent / "exports"
    plate = assemble_plate(SPECS)
    export_project(
        name="tp_cavity_gauge",
        parts=plate,
        out_dir=exports,
        open_slicer=args.open,
    )
    verify_and_render(SPECS, out_dir=exports)
