"""Approximate distance to mapped road/trail line segments within a bounded search."""
from datetime import datetime, timezone
from math import cos, radians, hypot
from http_client import get_json

ROADS={"motorway","trunk","primary","secondary","tertiary","unclassified","residential","service","living_street","motorway_link","trunk_link","primary_link","secondary_link","tertiary_link"}
TRAILS={"path","footway","track","bridleway","steps","cycleway","pedestrian"}

def segment_distance(lat, lon, a, b):
    # Local equirectangular approximation suitable for the 2 km search.
    sx=111320*cos(radians(lat)); sy=111320
    x,y=(a["lon"]-lon)*sx,(a["lat"]-lat)*sy
    u,v=(b["lon"]-lon)*sx-x,(b["lat"]-lat)*sy-y
    t=max(0,min(1,-(x*u+y*v)/(u*u+v*v))) if u*u+v*v else 0
    return hypot(x+t*u,y+t*v)

def infrastructure(lat, lon, radius=2000, get=get_json):
    if not (-90<=lat<=90 and -180<=lon<=180 and 0<radius<=5000):
        raise ValueError("Invalid coordinates or radius")
    query=f'[out:json][timeout:45];way["highway"](around:{int(radius)},{float(lat)},{float(lon)});out geom;'
    data=get("https://overpass-api.de/api/interpreter",{"data":query})
    if data.get("remark"): raise RuntimeError(data["remark"])
    distances={"road":[],"trail":[]}
    for way in data["elements"]:
        kind=(way.get("tags") or {}).get("highway")
        key="road" if kind in ROADS else "trail" if kind in TRAILS else None
        if key:
            geom=way.get("geometry",[])
            distances[key].extend(segment_distance(lat,lon,a,b) for a,b in zip(geom,geom[1:]) if a and b)
    def minimum(key):
        d=min(distances[key],default=float("inf"))
        return round(d,1) if d<=radius else None
    return dict(mapped_road_distance_m=minimum("road"),mapped_trail_distance_m=minimum("trail"),
        search_radius_m=radius,map_source="© OpenStreetMap contributors via Overpass",
        map_checked_utc=datetime.now(timezone.utc).isoformat())
