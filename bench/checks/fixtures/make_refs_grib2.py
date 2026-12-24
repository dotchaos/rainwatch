"""Regenerate the REFS GRIB2 fixtures (run by hand; needs `pip install eccodes`). Not a check.

    python bench/checks/fixtures/make_refs_grib2.py

REFS eas / ffri / prob carry APCP exceedance probabilities as GRIB2 product template 4.9 (probability forecast over a
time interval). At f24 and f48 their 24-h window is coded in DAYS (indicatorOfUnitOfTimeRange = day), which the
NOMADS inventory writes as "0-1 day acc fcst" / "1-2 day acc fcst"; their shorter windows are coded in hours. These
fixtures reproduce that coding (template, units, start and length of the window, threshold) on a small grid around
the block, so the collector is tested against the same encoding as the live files. The inventory lines the checks
pair them with are copied verbatim from the files rejected on NOMADS (bench-data run logs, Dec 23-24 2026).
"""
from pathlib import Path

import eccodes as ec
import numpy as np

HERE = Path(__file__).parent


def message(unit: int, start: int, length: int, lower_mm: float, seed: int) -> bytes:
    """unit: 1 = hour, 2 = day (GRIB2 code table 4.4). Probability of APCP > lower_mm over [start, start+length)."""
    h = ec.codes_grib_new_from_samples("GRIB2")
    for k, v in [("centre", 7), ("dataDate", 20261223), ("dataTime", 0),
                 ("gridType", "regular_ll"), ("Ni", 11), ("Nj", 11),
                 ("latitudeOfFirstGridPointInDegrees", 37.91), ("longitudeOfFirstGridPointInDegrees", 237.435),
                 ("latitudeOfLastGridPointInDegrees", 37.61), ("longitudeOfLastGridPointInDegrees", 237.735),
                 ("iDirectionIncrementInDegrees", 0.03), ("jDirectionIncrementInDegrees", 0.03),
                 ("productDefinitionTemplateNumber", 9), ("discipline", 0), ("parameterCategory", 1), ("parameterNumber", 8),
                 ("typeOfStatisticalProcessing", 1), ("probabilityType", 1),
                 ("scaleFactorOfLowerLimit", 3), ("scaledValueOfLowerLimit", round(lower_mm * 1000)),
                 ("indicatorOfUnitOfTimeRange", unit), ("forecastTime", start),
                 ("indicatorOfUnitForTimeRange", unit), ("lengthOfTimeRange", length)]:
        ec.codes_set(h, k, v)
    vals = np.random.default_rng(seed).integers(0, 101, 121).astype(float)    # percent, like REFS
    ec.codes_set_values(h, vals)
    b = ec.codes_get_message(h)
    ec.codes_release(h)
    return b


if __name__ == "__main__":
    (HERE / "refs_day_0_1.grb").write_bytes(message(2, 0, 1, 2.54, 1))       # eas f24: 0-1 day acc, > 2.54 mm
    (HERE / "refs_day_1_2.grb").write_bytes(message(2, 1, 1, 12.7, 2))       # prob f48: 1-2 day acc, > 12.7 mm
    (HERE / "refs_hour_23_24.grb").write_bytes(message(1, 23, 1, 0.254, 3))  # eas f24: 23-24 hour acc, > 0.254 mm
    (HERE / "refs_hour_47_48.grb").write_bytes(message(1, 47, 1, 0.254, 4))  # prob f48: 47-48 hour acc, > 0.254 mm
