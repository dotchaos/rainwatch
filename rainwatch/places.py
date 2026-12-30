"""Place names for radar features (plan step 4, shadow): towns and landmarks around the Bay Area, so rain can be
placed as "near Half Moon Bay" rather than only "40 km southwest". Coordinates are town centres, rounded; a name is
a description of where rain is, never a forecast for that town.
"""
from __future__ import annotations

import math

KM_PER_DEG = 111.2
NEAR_PLACE_KM = 12.0     # within this of a place's centre, rain is "near" it; beyond, "N km <dir> of" it
LOCAL_KM = 8.0           # rain this close to the block is described by distance and direction only

PLACES: list[tuple[str, float, float]] = [
    ("Half Moon Bay", 37.463, -122.428), ("Pacifica", 37.614, -122.487), ("Daly City", 37.688, -122.470),
    ("South San Francisco", 37.654, -122.408), ("San Bruno", 37.630, -122.411), ("San Mateo", 37.563, -122.326),
    ("Redwood City", 37.485, -122.236), ("Palo Alto", 37.442, -122.143), ("Pescadero", 37.255, -122.383),
    ("San Jose", 37.338, -121.886), ("Los Gatos", 37.227, -121.975), ("Santa Cruz", 36.974, -122.031),
    ("Watsonville", 36.910, -121.757), ("Gilroy", 37.006, -121.568), ("Monterey", 36.600, -121.894),
    ("Fremont", 37.548, -121.989), ("Hayward", 37.669, -122.081), ("San Leandro", 37.725, -122.156),
    ("Alameda", 37.765, -122.242), ("Oakland", 37.804, -122.271), ("Berkeley", 37.872, -122.273),
    ("Richmond", 37.936, -122.348), ("Walnut Creek", 37.910, -122.065), ("Concord", 37.978, -122.031),
    ("Livermore", 37.682, -121.768), ("Antioch", 38.005, -121.806), ("Vallejo", 38.104, -122.257),
    ("Napa", 38.297, -122.286), ("Fairfield", 38.249, -122.040), ("Davis", 38.545, -121.740),
    ("Sacramento", 38.582, -121.494), ("Sausalito", 37.859, -122.485), ("Mill Valley", 37.906, -122.545),
    ("Mount Tamalpais", 37.923, -122.597), ("Stinson Beach", 37.900, -122.644), ("Bolinas", 37.909, -122.686),
    ("San Rafael", 37.974, -122.531), ("Novato", 38.107, -122.570), ("Point Reyes Station", 38.069, -122.806),
    ("Point Reyes", 37.996, -123.022), ("Bodega Bay", 38.333, -123.048), ("Petaluma", 38.232, -122.637),
    ("Santa Rosa", 38.440, -122.714), ("the Farallon Islands", 37.698, -123.003),
]
DIRS = ("north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest")


def offset(lat0: float, lon0: float, lat: float, lon: float) -> tuple[float, str]:
    """Distance (km) and compass direction from (lat0, lon0) to (lat, lon)."""
    dn = (lat - lat0) * KM_PER_DEG
    de = (lon - lon0) * KM_PER_DEG * math.cos(math.radians(lat0))
    ang = (math.degrees(math.atan2(de, dn)) + 360) % 360
    return math.hypot(dn, de), DIRS[int((ang + 22.5) // 45) % 8]


def describe(lat: float, lon: float, home: tuple[float, float]) -> dict:
    """Where a point is, for a person at `home`: km and direction from home, and the nearest place by name.
    `text`: "about 3 km southwest" close to home; "near Half Moon Bay"; or "15 km west of Pacifica"."""
    km, d = offset(home[0], home[1], lat, lon)
    out = {"km": max(1, int(round(km))), "dir": d}
    if km <= LOCAL_KM:
        return {**out, "place": None, "text": f"about {out['km']} km {d}"}
    name, plat, plon = min(PLACES, key=lambda p: offset(lat, lon, p[1], p[2])[0])
    pkm, pdir = offset(plat, plon, lat, lon)
    text = f"near {name}" if pkm <= NEAR_PLACE_KM else f"{int(round(pkm))} km {pdir} of {name}"
    return {**out, "place": name, "placeKm": int(round(pkm)), "text": text}
