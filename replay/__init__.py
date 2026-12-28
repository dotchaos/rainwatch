"""Replay gate for the radar nowcast (five-minute awareness, step 1).

Runs the production nowcast (`rainwatch.nowcast.steps`) through archived storms one 5-minute radar frame at a time,
carrying state between frames as the live system will, and scores it against MRMS at the block (checked against the
SF Mint gauge's hourly totals). Every later step must pass it before merge.

Not imported by production. Modules: storms (which storms, which role), cache (radar frames and steering, built once
in Actions), gate (the replay), score (the numbers), scenarios (Dec 26 and Nov 18 regression sequences).
"""
