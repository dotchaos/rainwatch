"""Rainwatch."""

# Calculation version recorded with every archived forecast (v0.28). Raise it with any change that could alter
# what a forecast computes from the same inputs; evidence-only additions keep the version of the rules they record.
# 0.29 (Nov 30, native-resolution correction): ensemble statistics over common native intervals (rainwatch/native.py).
# Archived hourly "p"/"pa" are interval-average-rate shares since 0.29 (hourly spread values before); the interval
# occurrence probability is archived separately ("intervals"). Records of 0.28 and 0.29 are not comparable hour by hour.
CALC_VERSION = "0.29"
