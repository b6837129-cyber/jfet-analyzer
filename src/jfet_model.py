"""JFET transfer characteristic model (N-channel, Shockley equation).

Units convention:
- IDSS provided in mA at API boundary, converted to A internally when needed.
- VP in volts (negative for N-channel in this lab convention).
- VGS in volts.
- Returned currents can be in A internally; CLI formats to mA.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple


class ValidationError(ValueError):
    """Raised when inputs are outside the supported model/physical range."""


@dataclass(frozen=True)
class TransferPoint:
    vgs_v: float
    id_a: float

    @property
    def id_ma(self) -> float:
        return self.id_a * 1000.0


def validate_jfet_params(idss_ma: float, vp_v: float) -> None:
    if idss_ma <= 0:
        raise ValidationError("IDSS must be > 0 mA.")
    if vp_v >= 0:
        raise ValidationError("VP must be < 0 V for N-channel JFET in this lab convention.")


def shockley_id_a(vgs_v: float, idss_ma: float, vp_v: float) -> float:
    """Compute drain current (A) using Shockley equation with range checks.

    Rules:
    - VP <= VGS <= 0: ID = IDSS * (1 - VGS/VP)^2
    - VGS <= VP: cutoff, ID = 0
    - VGS > 0: invalid for this lab scope
    """
    validate_jfet_params(idss_ma, vp_v)
    if vgs_v > 0:
        raise ValidationError("VGS > 0 V is outside this lab scope (do not apply Shockley here).")
    if vgs_v <= vp_v:
        return 0.0

    idss_a = idss_ma / 1000.0
    ratio = 1.0 - (vgs_v / vp_v)
    id_a = idss_a * (ratio ** 2)
    # Numerical guard
    if id_a < 0:
        id_a = 0.0
    return id_a


def generate_transfer_curve(idss_ma: float, vp_v: float, points: int = 100) -> List[TransferPoint]:
    """Generate transfer curve points from VP to 0 V (inclusive)."""
    validate_jfet_params(idss_ma, vp_v)
    if points < 2:
        raise ValidationError("points must be >= 2.")

    curve: List[TransferPoint] = []
    step = (0.0 - vp_v) / (points - 1)  # vp_v is negative
    for i in range(points):
        vgs = vp_v + i * step
        # clamp last point to exactly 0.0 to avoid float drift
        if i == points - 1:
            vgs = 0.0
        id_a = shockley_id_a(vgs, idss_ma, vp_v)
        curve.append(TransferPoint(vgs_v=vgs, id_a=id_a))
    return curve
