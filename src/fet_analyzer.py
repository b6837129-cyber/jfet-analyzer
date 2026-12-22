"""General N-channel FET DC Q-point analyzer for the Lab 06 cases.

Units at public API:
- voltages: V
- resistances: kOhm
- current parameters: mA
- K: mA/V^2
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional


class ValidationError(ValueError):
    pass


@dataclass(frozen=True)
class Point:
    vgs_v: float
    id_ma: float


@dataclass
class QPointResult:
    device: str
    bias: str
    vdd_v: float
    rd_kohm: float
    rs_kohm: float
    vg_v: Optional[float]
    vgs_v: Optional[float]
    id_ma: Optional[float]
    vs_v: Optional[float]
    vd_v: Optional[float]
    vds_v: Optional[float]
    status: str
    message: str
    equations: List[str] = field(default_factory=list)
    transfer_curve: List[Point] = field(default_factory=list)
    bias_points: List[Point] = field(default_factory=list)
    drain_load_points: List[Point] = field(default_factory=list)


VALID_DEVICES = {"JFET", "dMOSFET", "eMOSFET"}
VALID_BIAS = {"fixed", "self", "divider", "feedback"}


def _check_common(vdd_v: float, rd_kohm: float, rs_kohm: float) -> None:
    if vdd_v <= 0:
        raise ValidationError("VDD must be > 0 V.")
    if rd_kohm < 0:
        raise ValidationError("RD must be >= 0 kOhm.")
    if rs_kohm < 0:
        raise ValidationError("RS must be >= 0 kOhm.")


def shockley_id_ma(vgs_v: float, idss_ma: float, vp_v: float, allow_positive: bool = False) -> float:
    if idss_ma <= 0:
        raise ValidationError("IDSS must be > 0 mA.")
    if vp_v >= 0:
        raise ValidationError("VP must be < 0 V for N-channel JFET/d-MOSFET.")
    if vgs_v > 0 and not allow_positive:
        raise ValidationError("VGS > 0 V is outside this JFET lab model.")
    if vgs_v <= vp_v:
        return 0.0
    ratio = 1.0 - vgs_v / vp_v
    return max(0.0, idss_ma * ratio * ratio)


def mos_id_ma(vgs_v: float, vt_v: float, k_ma_v2: float) -> float:
    if k_ma_v2 <= 0:
        raise ValidationError("K must be > 0 mA/V^2.")
    if vgs_v <= vt_v:
        return 0.0
    return k_ma_v2 * (vgs_v - vt_v) ** 2


def _biased_id_ma(vgs_v: float, device: str, bias: str, vdd_v: float,
                  rd_kohm: float, rs_kohm: float, vg_v: float,
                  idss_ma: float = 8.0, vp_v: float = -4.0,
                  vt_v: float = 2.0, k_ma_v2: float = 1.0) -> float:
    if bias == "fixed":
        return 0.0 if False else vg_v
    if bias == "self":
        if rs_kohm <= 0:
            raise ValidationError("RS must be > 0 kOhm for self-bias.")
        return -vgs_v / rs_kohm
    if bias == "divider":
        if rs_kohm == 0:
            return 0.0 if False else vg_v
        return (vg_v - vgs_v) / rs_kohm
    if bias == "feedback":
        if rd_kohm <= 0:
            raise ValidationError("RD must be > 0 kOhm for drain-to-gate feedback.")
        return (vdd_v - vgs_v) / rd_kohm
    raise ValidationError("Unsupported bias method.")


def _bisect(residual, low: float, high: float, tol: float = 1e-9, max_iter: int = 300) -> Optional[float]:
    f_low = residual(low)
    f_high = residual(high)
    if abs(f_low) <= tol:
        return low
    if abs(f_high) <= tol:
        return high
    if f_low * f_high > 0:
        return None
    for _ in range(max_iter):
        mid = (low + high) / 2.0
        f_mid = residual(mid)
        if abs(f_mid) <= tol or (high - low) / 2.0 <= tol:
            return mid
        if f_low * f_mid < 0:
            high = mid
            f_high = f_mid
        else:
            low = mid
            f_low = f_mid
    return (low + high) / 2.0


def analyze_fet(device: str, bias: str, vdd_v: float, rd_kohm: float, rs_kohm: float,
                idss_ma: Optional[float] = None, vp_v: Optional[float] = None,
                vt_v: Optional[float] = None, k_ma_v2: Optional[float] = None,
                vg_v: Optional[float] = None, r1_kohm: Optional[float] = None,
                r2_kohm: Optional[float] = None) -> QPointResult:
    device = device.strip()
    bias = bias.strip()
    if device not in VALID_DEVICES:
        raise ValidationError("Device must be JFET, dMOSFET, or eMOSFET.")
    if bias not in VALID_BIAS:
        raise ValidationError("Unsupported bias method.")

    allowed = {
        "JFET": {"fixed", "self", "divider"},
        "dMOSFET": {"fixed", "self", "divider"},
        "eMOSFET": {"fixed", "divider", "feedback"},
    }
    if bias not in allowed[device]:
        raise ValidationError(f"{bias} bias is not a required/typical case for {device}.")

    _check_common(vdd_v, rd_kohm, rs_kohm)

    if bias == "fixed":
        if vg_v is None:
            raise ValidationError("Gate voltage VG is required for fixed bias.")
        vg = vg_v
    elif bias == "divider":
        if r1_kohm is None or r2_kohm is None:
            raise ValidationError("R1 and R2 are required for voltage-divider bias.")
        if r1_kohm <= 0 or r2_kohm <= 0:
            raise ValidationError("R1 and R2 must be > 0 kOhm.")
        vg = vdd_v * r2_kohm / (r1_kohm + r2_kohm)
    elif bias == "self":
        vg = 0.0
        if rs_kohm <= 0:
            raise ValidationError("RS must be > 0 kOhm for self-bias.")
    else:  # feedback
        vg = None

    equations: List[str] = []

    if device in {"JFET", "dMOSFET"}:
        if idss_ma is None or vp_v is None:
            raise ValidationError("IDSS and VP are required for JFET/d-MOSFET.")
        if idss_ma <= 0:
            raise ValidationError("IDSS must be > 0 mA.")
        if vp_v >= 0:
            raise ValidationError("VP must be < 0 V for N-channel JFET/d-MOSFET.")
        allow_positive = device == "dMOSFET"

        if bias == "fixed":
            vgs = vg
            if vgs < vp_v:
                id_ma = 0.0
                status = "CUTOFF"
                message = "VGS is below VP, so the transfer model reports cutoff."
            elif vgs > 0 and not allow_positive:
                raise ValidationError("JFET fixed-bias VGS must be <= 0 V.")
            else:
                id_ma = shockley_id_ma(vgs, idss_ma, vp_v, allow_positive)
                status = "MODEL_VALID"
                message = "Fixed-bias value is substituted directly into the Shockley model."
        elif bias == "feedback":
            raise ValidationError("Feedback bias is not a typical case for JFET/d-MOSFET.")
        else:
            if bias == "divider" and rs_kohm == 0:
                vgs = vg
                id_ma = shockley_id_ma(vgs, idss_ma, vp_v, allow_positive)
            else:
                if bias == "self":
                    low, high = vp_v, 0.0
                    f_bias = lambda x: -x / rs_kohm
                    equations.append("VGS = -ID*RS")
                else:
                    low = vp_v
                    high = max(0.0, vg) if allow_positive else 0.0
                    f_bias = lambda x: (vg - x) / rs_kohm
                    equations.append("VG = VDD*R2/(R1+R2); VGS = VG-ID*RS")

                def residual(vgs: float) -> float:
                    device_id = shockley_id_ma(vgs, idss_ma, vp_v, allow_positive)
                    return device_id - f_bias(vgs)

                vgs = _bisect(residual, low, high)
                if vgs is None:
                    id_ma = None
                    status = "NO_PHYSICAL_ROOT"
                    message = "No physical intersection was found within the supported VGS range."
                else:
                    id_ma = (shockley_id_ma(vgs, idss_ma, vp_v, allow_positive) + f_bias(vgs)) / 2.0
                    status = "MODEL_VALID"
                    message = "Transfer curve intersects the bias relation at the physical root."

        if id_ma is not None:
            vs = id_ma * rs_kohm
            vd = vdd_v - id_ma * rd_kohm
            vds = vd - vs
            vg_node = vg if bias != "feedback" else vd
            if status != "CUTOFF":
                saturation_limit = vgs - vp_v
                if vds < saturation_limit:
                    status = "WARNING_NOT_SATURATION"
                    message = "Shockley/saturation assumption may be invalid because VDS < VGS-VP."
                elif vds < 0:
                    status = "WARNING_NOT_SATURATION"
                    message = "Computed VDS is negative; the circuit/model point is not physically valid."
            equations.insert(0, "ID = IDSS*(1-VGS/VP)^2")
        else:
            vs = vd = vds = vg_node = None

        if status == "CUTOFF":
            vs = id_ma * rs_kohm
            vd = vdd_v - id_ma * rd_kohm
            vds = vd - vs
            vg_node = vg

        transfer = _generate_shockley_curve(idss_ma, vp_v, allow_positive)
        bias_points = _generate_bias_curve(vgs if vgs is not None else 0.0, bias, vg if vg is not None else 0.0,
                                           vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
        drain_load = _generate_drain_load(vdd_v, rd_kohm, rs_kohm)

        return QPointResult(device, bias, vdd_v, rd_kohm, rs_kohm, vg_node,
                            vgs if 'vgs' in locals() else None, id_ma, vs, vd, vds,
                            status, message, equations, transfer, bias_points, drain_load)

    # Enhancement MOSFET
    if vt_v is None or k_ma_v2 is None:
        raise ValidationError("VT and K are required for e-MOSFET.")
    if k_ma_v2 <= 0:
        raise ValidationError("K must be > 0 mA/V^2.")

    if bias == "feedback":
        low = vt_v
        high = vdd_v

        def residual(vgs: float) -> float:
            if rd_kohm <= 0:
                return 0.0
            id_device = mos_id_ma(vgs, vt_v, k_ma_v2)
            id_line = (vdd_v - vgs) / rd_kohm
            return id_device - id_line

        if rd_kohm <= 0:
            raise ValidationError("RD must be > 0 kOhm for drain-to-gate feedback.")
        vgs = _bisect(residual, low, high)
        if vgs is None:
            id_ma = None
            status = "NO_PHYSICAL_ROOT"
            message = "No physical enhancement-MOSFET feedback root was found."
        else:
            id_line = (vdd_v - vgs) / rd_kohm
            id_ma = (mos_id_ma(vgs, vt_v, k_ma_v2) + id_line) / 2.0
            vg_node = vgs
            status = "MODEL_VALID"
            message = "Feedback relation VG=VD intersects the square-law transfer curve."
        equations = ["ID = K*(VGS-VT)^2", "VG=VD=VDD-ID*RD", "VGS=VG-ID*RS"]
    elif bias == "fixed":
        vgs = vg
        vg_node = vg
        if vgs <= vt_v:
            id_ma = 0.0
            status = "CUTOFF"
            message = "VGS <= VT; the enhancement MOSFET is in cutoff."
        else:
            id_ma = mos_id_ma(vgs, vt_v, k_ma_v2)
            status = "MODEL_VALID"
            message = "Fixed gate bias opens the enhancement MOSFET above VT."
        equations = ["ID = K*(VGS-VT)^2", "VGS = VG"]
    else:  # divider
        if rs_kohm == 0:
            vgs = vg
            vg_node = vg
            if vgs <= vt_v:
                id_ma = 0.0
                status = "CUTOFF"
                message = "VGS <= VT; the enhancement MOSFET is in cutoff."
            else:
                id_ma = mos_id_ma(vgs, vt_v, k_ma_v2)
                status = "MODEL_VALID"
                message = "Divider gate voltage and source voltage determine VGS."
        else:
            low = vt_v
            high = max(vg, vt_v)

            def residual(vgs: float) -> float:
                id_device = mos_id_ma(vgs, vt_v, k_ma_v2)
                id_line = (vg - vgs) / rs_kohm
                return id_device - id_line

            vgs = _bisect(residual, low, high)
            if vgs is None:
                id_ma = None
                status = "NO_PHYSICAL_ROOT"
                message = "No enhancement-MOSFET divider root was found within VGS range."
            else:
                id_line = (vg - vgs) / rs_kohm
                id_ma = (mos_id_ma(vgs, vt_v, k_ma_v2) + id_line) / 2.0
                vg_node = vg
                status = "MODEL_VALID"
                message = "Divider and source-resistor bias intersect the square-law curve."
        equations = ["ID = K*(VGS-VT)^2", "VG=VDD*R2/(R1+R2)", "VGS=VG-ID*RS"]

    if id_ma is None:
        vs = vd = vds = vg_node = None
    else:
        vs = id_ma * rs_kohm
        vd = vdd_v - id_ma * rd_kohm
        vds = vd - vs
        if bias != "feedback":
            vg_node = vg
        else:
            vg_node = vd

        if status not in {"CUTOFF", "NO_PHYSICAL_ROOT"}:
            saturation_limit = vgs - vt_v
            if vgs <= vt_v:
                status = "CUTOFF"
                message = "VGS <= VT; cutoff is reported instead of a conducting point."
            elif vds < saturation_limit:
                status = "WARNING_NOT_SATURATION"
                message = "Square-law/saturation assumption may be invalid because VDS < VGS-VT."
            elif vds < 0:
                status = "WARNING_NOT_SATURATION"
                message = "Computed VDS is negative; the circuit/model point is not physically valid."

    transfer = _generate_mos_curve(vt_v, k_ma_v2, max(vdd_v, vg if vg is not None else 0.0, vgs if vgs is not None else 0.0))
    bias_points = _generate_mos_bias_curve(bias, vg if vg is not None else vg_node or 0.0,
                                           vdd_v, rd_kohm, rs_kohm,
                                           vt_v, k_ma_v2)
    drain_load = _generate_drain_load(vdd_v, rd_kohm, rs_kohm)

    return QPointResult(device, bias, vdd_v, rd_kohm, rs_kohm, vg_node,
                        vgs if 'vgs' in locals() else None, id_ma, vs, vd, vds,
                        status, message, equations, transfer, bias_points, drain_load)


def _generate_shockley_curve(idss_ma: float, vp_v: float, allow_positive: bool) -> List[Point]:
    high = 2.0 if allow_positive else 0.0
    low = vp_v
    if allow_positive:
        # Use a useful 2-V positive range even if not enough for a particular fixed bias.
        high = max(high, 1.0)
    curve = []
    for i in range(101):
        vgs = low + (high - low) * i / 100.0
        curve.append(Point(vgs, shockley_id_ma(vgs, idss_ma, vp_v, allow_positive)))
    return curve


def _generate_mos_curve(vt_v: float, k_ma_v2: float, high_hint: float) -> List[Point]:
    high = max(vt_v + 1.0, high_hint, 6.0)
    curve = []
    for i in range(101):
        vgs = (0.0 + (high - 0.0) * i / 100.0)
        curve.append(Point(vgs, mos_id_ma(vgs, vt_v, k_ma_v2)))
    return curve


def _generate_bias_curve(vgs_hint: float, bias: str, vg: float, vdd_v: float,
                         rd_kohm: float, rs_kohm: float,
                         idss_ma: float, vp_v: float) -> List[Point]:
    if bias == "fixed":
        low = vp_v
        high = 0.0
        return [Point(low, 0.0), Point(vg, 0.0), Point(vg, idss_ma), Point(high, 0.0)]
    points = []
    low = vp_v
    high = vg if vg >= vp_v else 0.0
    for i in range(101):
        vgs = low + (high - low) * i / 100.0
        if bias == "self":
            id_ma = -vgs / rs_kohm if rs_kohm > 0 else 0.0
        elif bias == "divider":
            id_ma = (vg - vgs) / rs_kohm if rs_kohm > 0 else 0.0
        else:
            id_ma = 0.0
        if id_ma >= 0:
            points.append(Point(vgs, id_ma))
    return points


def _generate_mos_bias_curve(bias: str, vg: float, vdd_v: float,
                             rd_kohm: float, rs_kohm: float,
                             vt_v: float, k_ma_v2: float) -> List[Point]:
    high = max(vdd_v, vg + 1.0, vt_v + 4.0)
    points = []
    for i in range(101):
        vgs = vt_v - 1.0 + (high - (vt_v - 1.0)) * i / 100.0
        if bias == "fixed":
            id_ma = 0.0 if i != 50 else 0.0
            if abs(vgs - vg) < 0.01:
                points.append(Point(vgs, mos_id_ma(vgs, vt_v, k_ma_v2)))
        elif bias == "divider":
            id_ma = (vg - vgs) / rs_kohm if rs_kohm > 0 else 0.0
            if id_ma >= 0:
                points.append(Point(vgs, id_ma))
        else:
            id_ma = (vdd_v - vgs) / rd_kohm if rd_kohm > 0 else 0.0
            if id_ma >= 0:
                points.append(Point(vgs, id_ma))
    if bias == "fixed":
        return [Point(vg, 0.0), Point(vg, k_ma_v2 * max(vg - vt_v, 0.0) ** 2)]
    return points


def _generate_drain_load(vdd_v: float, rd_kohm: float, rs_kohm: float) -> List[Point]:
    points = []
    total_kohm = rd_kohm + rs_kohm
    if total_kohm > 0:
        id_sat_ma = vdd_v / total_kohm
    else:
        id_sat_ma = 0.0
    for i in range(101):
        vds = vdd_v * i / 100.0
        id_ma = id_sat_ma * (1.0 - vds / vdd_v) if vds <= vdd_v else 0.0
        points.append(Point(vds, id_ma))
    return points
