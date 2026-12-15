"""N-channel JFET self-bias DC solver.

Circuit assumptions (lab scope):
- VG ~ 0 V (gate grounded through RG, IG ~ 0)
- VS = ID * RS
- VGS = VG - VS = -ID * RS
- VD = VDD - ID * RD
- VDS = VD - VS = VDD - ID * (RD + RS)

Uses Shockley transfer relation for JFET current in saturation region assumption:
  ID = IDSS * (1 - VGS/VP)^2 for VP <= VGS <= 0
Solve f(VGS) = ID_shockley(VGS) - (-VGS/RS) = 0.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

try:  # package import (tests, imports from repo root)
    from .jfet_model import ValidationError, shockley_id_a, validate_jfet_params
except ImportError:  # direct execution: python src/main.py
    from jfet_model import ValidationError, shockley_id_a, validate_jfet_params


@dataclass(frozen=True)
class SelfBiasResult:
    vdd_v: float
    rd_ohm: float
    rs_ohm: float
    idss_ma: float
    vp_v: float
    vgs_v: float
    id_a: float
    vds_v: float
    status: str
    message: str

    @property
    def id_ma(self) -> float:
        return self.id_a * 1000.0


def _validate_self_bias_inputs(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> None:
    validate_jfet_params(idss_ma, vp_v)
    if vdd_v <= 0:
        raise ValidationError("VDD must be > 0 V.")
    if rd_kohm < 0:
        raise ValidationError("RD must be >= 0 kOhm.")
    if rs_kohm <= 0:
        raise ValidationError("RS must be > 0 kOhm for self-bias.")


def _f_vgs(vgs_v: float, idss_ma: float, vp_v: float, rs_ohm: float) -> float:
    """Residual: ID_shockley(VGS) - ID_from_bias_line(VGS)."""
    id_shockley = shockley_id_a(vgs_v, idss_ma, vp_v)
    id_line = -vgs_v / rs_ohm  # from VGS = -ID*RS
    return id_shockley - id_line


def solve_self_bias(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
    tol_v: float = 1e-9,
    max_iter: int = 200,
) -> SelfBiasResult:
    """Solve self-bias Q-point using bisection in [VP, 0]."""
    _validate_self_bias_inputs(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)

    rd_ohm = rd_kohm * 1000.0
    rs_ohm = rs_kohm * 1000.0

    low = vp_v
    high = 0.0
    f_low = _f_vgs(low, idss_ma, vp_v, rs_ohm)
    f_high = _f_vgs(high, idss_ma, vp_v, rs_ohm)

    root: Optional[float] = None

    # Check endpoints / sign change
    if abs(f_low) <= tol_v:
        root = low
    elif abs(f_high) <= tol_v:
        root = high
    elif f_low * f_high > 0:
        # No sign change in physical interval; try to report diagnostic.
        vgs_diag = 0.0
        id_a = shockley_id_a(vgs_diag, idss_ma, vp_v)
        vds = vdd_v - id_a * (rd_ohm + rs_ohm)
        return SelfBiasResult(
            vdd_v=vdd_v,
            rd_ohm=rd_ohm,
            rs_ohm=rs_ohm,
            idss_ma=idss_ma,
            vp_v=vp_v,
            vgs_v=vgs_diag,
            id_a=id_a,
            vds_v=vds,
            status="NO_PHYSICAL_ROOT",
            message=(
                "No valid self-bias root found in VP <= VGS <= 0. "
                "Check component values/model assumptions."
            ),
        )
    else:
        for _ in range(max_iter):
            mid = (low + high) / 2.0
            f_mid = _f_vgs(mid, idss_ma, vp_v, rs_ohm)
            if abs(f_mid) <= tol_v or (high - low) / 2.0 <= tol_v:
                root = mid
                break
            if f_low * f_mid < 0:
                high = mid
                f_high = f_mid
            else:
                low = mid
                f_low = f_mid
        if root is None:
            root = (low + high) / 2.0

    id_a = shockley_id_a(root, idss_ma, vp_v)
    # Also consistent with bias line: id_line = -root/rs_ohm. Use average for tiny numerical mismatch.
    id_line = -root / rs_ohm
    id_a = (id_a + id_line) / 2.0

    vds_v = vdd_v - id_a * (rd_ohm + rs_ohm)
    vgs_v = -id_a * rs_ohm

    # Saturation condition (N-channel JFET, Shockley model assumption): VDS >= VGS - VP
    saturation_limit = vgs_v - vp_v
    if vds_v >= saturation_limit:
        status = "VALID_SATURATION"
        message = "Q-point satisfies VDS >= VGS - VP (saturation assumption)."
    else:
        status = "WARNING_NOT_SATURATION"
        message = (
            "Shockley/saturation assumption may be invalid because VDS < VGS - VP. "
            "Result is not a reliable saturation Q-point."
        )

    # Additional sanity warnings
    if vds_v < 0:
        status = "WARNING_NOT_SATURATION"
        message = (
            "Computed VDS is negative; circuit/model parameters are not physically valid "
            "for this operating point."
        )

    return SelfBiasResult(
        vdd_v=vdd_v,
        rd_ohm=rd_ohm,
        rs_ohm=rs_ohm,
        idss_ma=idss_ma,
        vp_v=vp_v,
        vgs_v=vgs_v,
        id_a=id_a,
        vds_v=vds_v,
        status=status,
        message=message,
    )
