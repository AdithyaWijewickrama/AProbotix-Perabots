"""
claw_geometry.py - GuardianBot v4.3 geared claw + SG90 lift: every dimension in one place (mm, robot frame:
origin on the floor under the axle centre, +x forward, +y left, +z up). "Down" = claw at its lowest (lift 0),
jaws closed on a 50 mm piece (jaw angle 0).

v4.3b: NO 3-D PRINTING. Every made part is 3 mm acrylic, laser cut together with the decks
(make_claw_parts.py -> ../acrylic/claw_parts_3mm.dxf), plus bought standoffs, screws, 2 steel rods and a rubber strip.

Layout (all inside the 150 mm body, the piece stays in the rear pocket):
  * two jaws, each on a 12-tooth module-1 gear, pivots on vertical axes at (-1.5, +-6): the gears mesh, so the jaws
    move as a mirror pair. A jaw = two stacked 3 mm "arm" plates (gear + arm, glued = 6 mm) + one vertical 3 mm fin
    plate glued into a slot in the arm. The left arm is screwed to the GRIP SG90 horn (servo hangs under the carrier,
    shaft up). The right arm turns on an M3 screw on an M3 x 10 standoff.
  * the fins close on the piece sides at y +-25 through 1.5 mm rubber pads; open = 15 deg each.
  * the carrier = two 3 mm plates 11 mm apart on 4 M3 standoffs (the two plates are the long "bushing" on the rods,
    their rear edges are the piece stop) + two small L-plates = the lift ledge. It slides on two 3 mm steel rods at
    (14, +-18.5), glued into the base deck and held at the top by the bridge plate.
  * the LIFT SG90 sits in a holder plate slotted into the base deck; its horn carries a pin (M2 screw + 3 mm tube)
    that pushes up under the ledge (gravity brings the carrier down). Lift = 15 mm.
"""
import math

# v4.5d: the whole claw + lift moved back 4 mm (DX) to make room for the floor TCS3200 plugs in front of the carrier
# (the piece now sits 4 mm further out of the 150 mm circle). Every x below is the v4.3 value + DX, except the
# lift-holder tab, which stays in its v4.3 base slot (13.4..20) clear of the N20 bracket slot.
DX = -4.0
# v4.6: the hand-drawn rear pocket ends at x -21.2 (13 mm shallower), so everything that holds the piece (stop, gears,
#       jaws, grip servo) moves a further PX back; the rods, lift servo, holder and ledge stay. The carrier plates get
#       9 mm longer to reach back to the new stop. Piece front face 1.3 mm behind the pocket edge.
PX = -9.0

# ---------------------------------------------------------------- material, piece and lift
T = 3.0                           # acrylic sheet (same as the decks)
PIECE = 50.0
STOP_X = -9.5 + DX + PX                    # piece front face against the rear edges of the carrier plates
PIECE_X = (STOP_X - PIECE, STOP_X)
LIFT = 15.0
CLEAR_UNDER_DECK = 67.0           # keep moving parts below this (PCB / perfboard underside is at 70, solder joints)

# ---------------------------------------------------------------- SG90 (TowerPro 9 g)
SG90_L, SG90_W, SG90_H = 22.8, 12.2, 22.7      # case: length (along the tabs), width, height (along the shaft)
SG90_TAB_L, SG90_TAB_T, SG90_TAB_Z = 32.2, 2.5, 15.9   # tabs: overall length, thickness, tab top above case bottom
SG90_TAB_PITCH = 27.8                          # tab hole spacing
SG90_SHAFT_END = 5.9                           # shaft centre from the near end of the case
SG90_SPLINE = 4.0                              # spline top above the case top
SG90_HORN_T = 1.6                              # horn thickness

# ---------------------------------------------------------------- gears and jaws
GEAR_M, GEAR_Z = 1.0, 12
GEAR_PR = GEAR_M * GEAR_Z / 2                  # pitch radius 6 -> pivots 12 mm apart
GEAR_OR = GEAR_PR + GEAR_M
PIVOT_X = -1.5 + DX + PX                                # gear rim 1 mm in front of the piece, grip servo tab 0.9 mm from the LiPo
PIVOTS = {"left": (PIVOT_X, GEAR_PR), "right": (PIVOT_X, -GEAR_PR)}

PLATE_Z0 = 32.5                                # upper carrier plate underside = grip SG90 tab top
PLATE_T = T
GEAR_Z0 = PLATE_Z0 + (SG90_H - SG90_TAB_Z) + SG90_SPLINE + SG90_HORN_T + 0.3   # 45.2: arm sits on the horn
GEAR_T = 2 * T                                 # two arm plates glued
GEAR_Z1 = GEAR_Z0 + GEAR_T

FIN_X = (-52.0 + DX + PX, -6.0 + DX + PX)                         # fin plate length along the piece side
FIN_LOW_X = -20.0 + DX + PX                             # in front of this the fin starts at z FIN_HIGH_Z0 (clears the N20 clamps when open)
FIN_HIGH_Z0 = 31.0
PAD_T = 1.5                                    # rubber strip (bicycle inner tube / craft foam) on the fin, rear part only
FIN_IN, FIN_T = PIECE / 2, PAD_T + T           # pad face at y +-25, then the 3 mm fin plate
FIN_PLATE_Y = (FIN_IN + PAD_T, FIN_IN + FIN_T) # |y| of the fin plate
FIN_RELIEF = PAD_T                             # in front of the pads the fin stands 1.5 mm back from the piece
PAD_X = (FIN_X[0] + 2.0, FIN_LOW_X - 1.0)
FIN_Z = (17.0, GEAR_Z1)                        # fin height (above the base top, up to the arm top)
ROOT_HUB_R = 4.5                               # arm hub radius around the pivot (on top of the gear teeth)
ROOT_PAD_X = (-14.0 + DX + PX, -6.0 + DX + PX)                    # the arm reaches along the fin here; the fin is glued into a slot in it
ROOT_PAD_OUT = 32.5                            # |y| of the arm pad's outer edge (3 mm of acrylic outside the fin slot)
JAW_OPEN_DEG, JAW_SQUEEZE_DEG = 15.0, 2.0      # each jaw opens 15 deg; closes 2 deg past touch (pad squeeze)

# ---------------------------------------------------------------- grip servo (hangs under the upper plate, shaft up)
# Its REAR mounting tab (the one over the piece) is cut off flush with the case: the front tab (M2 screw + nut)
# and the tight window in the plates hold the servo.
GRIP_SHAFT = PIVOTS["left"]
GRIP_CASE_X = (GRIP_SHAFT[0] - SG90_SHAFT_END, GRIP_SHAFT[0] - SG90_SHAFT_END + SG90_L)   # case along +x
GRIP_CASE_Y = (GRIP_SHAFT[1] - SG90_W / 2, GRIP_SHAFT[1] + SG90_W / 2)
GRIP_CASE_Z = (PLATE_Z0 - SG90_TAB_Z, PLATE_Z0 + SG90_H - SG90_TAB_Z)
GRIP_TAB_HOLE = (GRIP_SHAFT[0] - SG90_SHAFT_END + SG90_L / 2 + SG90_TAB_PITCH / 2, GRIP_SHAFT[1])

# ---------------------------------------------------------------- carrier plates, rods
ROD_D = 3.0
RODS = [(14.0 + DX, 17.8), (14.0 + DX, -17.8)]           # v4.3d: 0.7 mm in (was +-18.5): 3 mm of plate outside the holes
PLATE_X = (STOP_X, 18.7 + DX)                      # both carrier plates; their rear edges are the piece stop
                                               # v4.3d: front edge 18.7 (was 18.0): 3 mm of acrylic in front of the rod holes
PLATE_Y = (-22.5, 22.5)                        # v4.3d: was +-22.0; 0.5 mm from the lift-horn plane (y -23)
TAB_EAR_X1 = GRIP_TAB_HOLE[0] + 1.1 + 3.0      # v4.3d: upper plate ear over the front servo tab, 3 mm past its M2 hole
LOWER_PLATE_Z = (18.5, 18.5 + T)               # lower carrier plate; rests on the stop rings when down
BUSH_OD = 7.0                                  # (clearance check: plate material round each rod)
BUSH_Z = (LOWER_PLATE_Z[0], PLATE_Z0 + PLATE_T)
STANDOFF_L = PLATE_Z0 - LOWER_PLATE_Z[1]       # 11 mm: M3 x 10 hex standoff + one M3 washer
STANDOFFS = [(-5.0 + DX, -16.7), (-5.0 + DX, 16.7), (7.6 + DX, 16.7), (12.0 + DX, -10.0)]
STANDOFF_D = [2.2, 2.2, 2.2, 2.2]              # v4.3d: M2 x 10 standoffs + M2 washer (M3 left < 3 mm of plate)
STANDOFF_HEX = 4.0                              # v4.3d: M2 hex standoff
STOP_FACES = [LOWER_PLATE_Z, (PLATE_Z0, PLATE_Z0 + PLATE_T)]
PIVOT_STANDOFF = GEAR_Z0 - (PLATE_Z0 + PLATE_T)   # 9.7: M3 x 10 standoff under the right arm (it sits 0.3 mm higher)
ROD_Z = (12.5, 69.0 - 3.0)                     # rod 53.5 mm: glued through the base deck (flush underneath) up through the bridge
SOCKET_Z = (15.5, 15.5 + T)                    # acrylic stop ring (OD 9.2, v4.3d) glued round each rod on the base = the down stop

# ---------------------------------------------------------------- lift servo (right side, shaft along +y)
LIFT_SHAFT = (14.6 + DX, 51.9)                     # (x, z) of the lift SG90 shaft
LIFT_HORN_Y = (-25.0, -23.0)                   # horn plane
LIFT_PIN_R, LIFT_PIN_D = 10.0, 3.0             # pin in the horn hole 10 mm from the shaft: M2 screw + 3 mm OD tube
LIFT_PIN_Y = (-23.0, -19.5)
LIFT_THETA = math.degrees(math.asin(LIFT / 2 / LIFT_PIN_R))   # +-48.6 deg: down .. up
LIFT_CASE_X = (LIFT_SHAFT[0] - SG90_W / 2, LIFT_SHAFT[0] + SG90_W / 2)
LIFT_CASE_Z = (LIFT_SHAFT[1] + SG90_SHAFT_END - SG90_L, LIFT_SHAFT[1] + SG90_SHAFT_END)   # case along z, shaft near the top
LIFT_CASE_Y = (LIFT_HORN_Y[0] - SG90_SPLINE + 0.5 - SG90_H, LIFT_HORN_Y[0] - SG90_SPLINE + 0.5)
LIFT_TAB_Y = LIFT_CASE_Y[0] + SG90_TAB_Z       # tab plane
LIFT_TAB_HOLES_Z = ((LIFT_CASE_Z[0] + LIFT_CASE_Z[1]) / 2 - SG90_TAB_PITCH / 2,
                    (LIFT_CASE_Z[0] + LIFT_CASE_Z[1]) / 2 + SG90_TAB_PITCH / 2)
# holder: one vertical 3 mm plate in the tab plane, going round the servo on the -x side (the LiPo is on the +x side)
HOLDER_Y = (LIFT_TAB_Y, LIFT_TAB_Y + T)
HOLDER_X = (10.5 + DX, max(LIFT_CASE_X[1] + 0.2, 20.0))   # v4.5d: reaches x 20 for the tab          # lower part (under the servo)
HOLDER_SPINE_X = (4.0 + DX, LIFT_CASE_X[0] - 0.3)     # spine on the -x side, above the N20 (z 28)
HOLDER_BAR_Z = (29.0, LIFT_CASE_Z[0] - 0.4)      # bar under the servo
HOLDER_TOP_Z = 63.0                              # holder top edge; the bridge sits on it
HOLDER_TOP_X = (HOLDER_SPINE_X[0], 24.5 + DX)
HOLDER_TABS_X = [(13.4, 20.0)]                              # v4.3d: ONE tab into ONE base slot, 3 mm clear of the N20 bracket slot
BRIDGE_Z = (HOLDER_TOP_Z, HOLDER_TOP_Z + T)
HOLDER_TAB_TOP_X = (13.0 + DX, 23.0 + DX)                  # v4.3d: holder top tab into the bridge (was 19..23); it covers the
                                                 # upper SG90 tab hole, so that hole can open into the servo cut-out
BRIDGE_WALL = 3.2                                 # acrylic left round the holder-tab slot in the bridge (>= sheet thickness)

# ledge on the carrier, above the pin: two L-shaped plates (y-z) standing in slots in the upper plate
LEDGE_X = (3.2 + DX, 9.2 + DX)
# v4.3c: the two ledge plates now touch (one 6 mm slot in the upper carrier plate, glue them together); before
# they stood 0.5 mm apart in two slots, leaving a 0.5 mm acrylic strip between the slots that breaks when cut.
LEDGE_PLATES_X = [(3.2 + DX, 3.2 + DX + T), (6.2 + DX, 6.2 + DX + T)]   # v4.3d: 0.3 mm back, 3 mm from the rod hole
LEDGE_Y = (-22.5, -16.0)
LEDGE_POST_Y = (-19.0, -16.0)
LEDGE_Z0 = LIFT_SHAFT[1] - LIFT_PIN_R * math.sin(math.radians(LIFT_THETA)) + LIFT_PIN_D / 2   # underside, down
LEDGE_T = 3.0


def pin_xz(theta_deg):
    """Lift pin centre (x, z); theta from -LIFT_THETA (down) to +LIFT_THETA (up); horn points to -x."""
    t = math.radians(theta_deg)
    return LIFT_SHAFT[0] - LIFT_PIN_R * math.cos(t), LIFT_SHAFT[1] + LIFT_PIN_R * math.sin(t)


def lift_for_theta(theta_deg):
    return pin_xz(theta_deg)[1] - pin_xz(-LIFT_THETA)[1]


def theta_for_lift(h):
    return math.degrees(math.asin((h - LIFT / 2) / LIFT_PIN_R))
