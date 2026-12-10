"""Synchronize public iNaturalist observations without touching manual fields."""
import argparse
import json
import time
from datetime import date
from http_client import get_json
from storage import sync_records

API = "https://api.inaturalist.org/v1/observations"

def parse_observation(obs):
    taxon = obs.get("taxon") or {}
    coords = (obs.get("geojson") or {}).get("coordinates") or [None,None]
    privacy = obs.get("geoprivacy") or obs.get("taxon_geoprivacy") or "open"
    # Never present masked locations as true coordinates.
    if privacy != "open" or obs.get("obscured"):
        coords=[None,None]
    return dict(observation_id=obs["id"], username=(obs.get("user") or {}).get("login"),
        observed_on=obs.get("observed_on"),observed_at=obs.get("time_observed_at"),
        longitude=coords[0],latitude=coords[1],positional_accuracy_m=obs.get("positional_accuracy"),
        geoprivacy=privacy,scientific_name=taxon.get("name"),common_name=taxon.get("preferred_common_name"),
        taxon_group=taxon.get("iconic_taxon_name"),quality_grade=obs.get("quality_grade"),
        photo_urls=json.dumps([p["url"] for p in obs.get("photos",[]) if p.get("url")]),
        source_url=f"https://www.inaturalist.org/observations/{obs['id']}",api_description=obs.get("description"))

def fetch(username, start=None, end=None, birds_only=False, get=get_json, pause=time.sleep):
    if not username.strip(): raise ValueError("Enter your iNaturalist username.")
    if start and end and date.fromisoformat(start)>date.fromisoformat(end):
        raise ValueError("Start date must precede end date.")
    params={"user_login":username.strip(),"per_page":200,"order_by":"id","order":"asc"}
    if start: params["d1"]=start
    if end: params["d2"]=end
    if birds_only: params["iconic_taxa"]="Aves"
    results=[]
    while True:
        batch=get(API,params)["results"]
        if not batch: break
        last=max(o["id"] for o in batch)
        if last<=params.get("id_above",0): raise RuntimeError("Pagination did not advance")
        results.extend(parse_observation(o) for o in batch)
        if len(batch)<200: break
        params["id_above"]=last
        pause(1)
    return results

def sync(username, start=None, end=None, birds_only=False, path=None):
    records=fetch(username,start,end,birds_only)
    sync_records(records,path)
    return len(records)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("username"); p.add_argument("--start"); p.add_argument("--end"); p.add_argument("--birds-only",action="store_true")
    a=p.parse_args()
    print(f"Synced {sync(a.username,a.start,a.end,a.birds_only)} observations.")
