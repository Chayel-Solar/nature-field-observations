"""EcoTrack Estonia: local field notebook and iNaturalist synchronization."""
import json
import os
import hashlib
from pathlib import Path
from functools import partial
from datetime import datetime, date, time
from zoneinfo import ZoneInfo
import pandas as pd
import streamlit as st
from storage import DB, rows, save_session, annotate, export_csv, enrich_session
from fetch_observations import sync
from fetch_weather import weather
from fetch_infrastructure import infrastructure

st.set_page_config(page_title="EcoTrack Estonia",page_icon="🌿",layout="centered")

if os.environ.get("ECOTRACK_LOCAL") == "1":
    db_path = DB
else:
    if not getattr(st.user, "is_logged_in", False):
        st.title("EcoTrack Estonia")
        st.write("Sign in to your private research workspace.")
        if st.button("Sign in with Google"):
            st.login()
        st.stop()

    identity = st.user.to_dict()
    subject = identity.get("sub")
    issuer = identity.get("iss")

    if not subject or not issuer:
        st.error("Could not verify your account.")
        st.stop()

    account_id = hashlib.sha256(
        json.dumps([issuer, subject]).encode()
    ).hexdigest()

    db_path = Path("data/users") / (account_id + ".sqlite3")

    st.sidebar.caption(
        "Signed in as " + str(identity.get("email", "researcher"))
    )

    if st.sidebar.button("Sign out"):
        st.logout()

rows = partial(rows, path=db_path)
save_session = partial(save_session, path=db_path)
annotate = partial(annotate, path=db_path)
export_csv = partial(export_csv, path=db_path)
enrich_session = partial(enrich_session, path=db_path)
sync = partial(sync, path=db_path)

st.title("🌿 EcoTrack Estonia")
st.caption("The Unseen Forest · Biodiversity, accessibility & citizen science")
st.info("Save a session even when you see no birds. Sync iNaturalist later, then link individual records.")
tabs=st.tabs(["Field sessions","iNaturalist","Link & annotate","Enrich & export"])

def optional_float(value):
    return float(value.strip()) if value.strip() else None

def optional_int(value):
    return int(value.strip()) if value.strip() else None

def choice(label, options, old):
    choices=["Not recorded"]+options
    return st.selectbox(label,choices,index=choices.index(old) if old in choices else 0)

def previous(record,key):
    value=record.get(key)
    return "" if value is None else str(value)

with tabs[0]:
    sessions=rows("sessions")
    by_id={r["session_id"]:r for r in sessions}
    session_labels={f"{r['site']} · {r['start_time']} · {sid}":sid for sid,r in by_id.items()}
    selection=session_labels.get(st.selectbox("Create or edit a field session",["New session"]+list(session_labels)), "New session")
    old=by_id.get(selection,{})
    now=datetime.now(ZoneInfo("Europe/Tallinn"))
    prior=datetime.fromisoformat(old["start_time"]) if old else now
    with st.form("session_"+selection):
        site=st.text_input("Site / location name",old.get("site",""))
        col1,col2=st.columns(2)
        day=col1.date_input("Date (Estonia)",prior.date())
        clock=col2.time_input("Start time (Estonia)",prior.time().replace(tzinfo=None))
        duration=st.number_input("Duration, minutes",min_value=1.0,value=float(old.get("duration_min",10)),step=1.0)
        col1,col2=st.columns(2)
        lat=col1.text_input("Latitude (decimal degrees; optional)",previous(old,"latitude"))
        lon=col2.text_input("Longitude (decimal degrees; optional)",previous(old,"longitude"))
        habitat=choice("Habitat",["Forest","Wetland","Urban park","Residential","Open grassland","Coast","Other"],old.get("habitat"))
        temp=st.text_input("Measured temperature °C (blank if unknown)",previous(old,"temperature_c"))
        conditions=choice("Weather",["Clear","Cloudy","Rain","Snow","Fog","Mixed"],old.get("weather"))
        snow=st.text_input("Snow coverage % (0–100; blank if unknown)",previous(old,"snow_pct"))
        rd=st.text_input("Estimated road distance, m (optional)",previous(old,"road_distance_m"))
        tr=st.text_input("Estimated trail distance, m (optional)",previous(old,"trail_distance_m"))
        people=st.text_input("People passing during session (0 is valid)",previous(old,"people_passing"))
        birds=st.text_input("Total birds detected during session (0 is valid)",previous(old,"birds_total"))
        sign=choice("Environmental signage",["Present","Absent"],old.get("signage"))
        options=["Marked trail","Paved path","Boardwalk","QR / digital guide","Bird feeder","Waste bin","Parking","Conservation sign","None observed"]
        infra=st.multiselect("Infrastructure (leave empty if not assessed)",options,default=json.loads(old.get("infrastructure") or "[]"))
        notes=st.text_area("Field notes (include effort, visibility, unfamiliar bird groups)",old.get("notes") or "")
        submit=st.form_submit_button("Save field session",type="primary")
    if submit:
        try:
            la,lo=optional_float(lat),optional_float(lon)
            if not site.strip(): raise ValueError("Enter a site name.")
            if (la is None)!=(lo is None) or (la is not None and not(-90<=la<=90 and -180<=lo<=180)):
                raise ValueError("Supply both valid coordinates or neither.")
            sn=optional_float(snow)
            if sn is not None and not 0<=sn<=100: raise ValueError("Snow must be 0–100.")
            p,b=optional_int(people),optional_int(birds)
            road,trail=optional_float(rd),optional_float(tr)
            if any(x is not None and x<0 for x in (p,b,road,trail)): raise ValueError("Counts/distances cannot be negative.")
            if "None observed" in infra and len(infra)>1: raise ValueError("Choose none or specific infrastructure.")
            rec=dict(site=site.strip(),start_time=datetime.combine(day,clock,ZoneInfo("Europe/Tallinn")).isoformat(),
                duration_min=duration,latitude=la,longitude=lo,habitat=None if habitat=="Not recorded" else habitat,
                temperature_c=optional_float(temp),weather=None if conditions=="Not recorded" else conditions,
                snow_pct=sn,road_distance_m=road,trail_distance_m=trail,people_passing=p,birds_total=b,
                signage=None if sign=="Not recorded" else sign,infrastructure=json.dumps(infra) if infra else None,notes=notes)
            sid=save_session(rec,None if selection=="New session" else selection)
            st.success(f"Saved session {sid}.")
        except Exception as e: st.error(f"Not saved: {e}")
    current=rows("sessions")
    st.caption(f"{len(current)} saved sessions")
    if current: st.dataframe(pd.DataFrame(current)[["session_id","site","start_time","birds_total","people_passing"]],hide_index=True)

with tabs[1]:
    st.subheader("Import your public observations")
    st.caption("Use the exact iNaturalist account username. Date filters apply to observation date. Private or obscured coordinates are not imported.")
    with st.form("sync"):
        user=st.text_input("iNaturalist username")
        first=st.date_input("From",date(2026,12,11),key="from")
        last=st.date_input("Through",date(2026,12,21),key="through")
        birds_only=st.checkbox("Birds only",value=True)
        go=st.form_submit_button("Synchronize observations")
    if go:
        try:
            with st.spinner("Retrieving observations…"):
                n=sync(user,first.isoformat(),last.isoformat(),birds_only)
            st.success(f"Synced {n} records. Existing manual annotations were preserved.")
        except Exception as e: st.error(f"Sync failed; existing records are safe. {e}")
    obs=rows("observations")
    if obs: st.dataframe(pd.DataFrame(obs)[["observation_id","observed_on","common_name","scientific_name","quality_grade","session_id"]],hide_index=True)

with tabs[2]:
    obs=rows("observations"); sessions=rows("sessions")
    if not obs: st.caption("Synchronize your iNaturalist account first.")
    else:
        lookup={f"{o['observed_on']} · {o['common_name'] or o['scientific_name'] or 'Unknown'} · {o['observation_id']}":o for o in obs}
        o=lookup[st.selectbox("Observation",list(lookup))]
        oid=o["observation_id"]
        st.markdown(f"[Open original observation]({o['source_url']})")
        photos=json.loads(o["photo_urls"] or "[]")
        if photos: st.image(photos[0],width=180)
        session_lookup={r["session_id"]:r for r in sessions}
        options={"Unlinked":None,**{f"{r['site']} · {r['start_time']} · {sid}":sid for sid,r in session_lookup.items()}}
        with st.form(f"annotate_{oid}"):
            labels=list(options)
            prior_label=next((label for label,sid in options.items() if sid==o["session_id"]), "Unlinked")
            sid=options[st.selectbox("Link to a field session",labels,index=labels.index(prior_label))]
            count=st.text_input("Individuals in this observation (blank if unknown)",previous(o,"individual_count"))
            confidence=choice("Your identification confidence",["Low","Medium","High"],o["identification_confidence"])
            notes=st.text_area("Observation-specific notes",o["field_notes"] or "")
            submit=st.form_submit_button("Save annotation")
        if submit:
            try:
                n=optional_int(count)
                if n is not None and n<1: raise ValueError("Enter a positive individual count or leave blank.")
                annotate(int(oid),dict(session_id=sid,individual_count=n,identification_confidence=None if confidence=="Not recorded" else confidence,field_notes=notes))
                st.success("Annotation saved.")
            except Exception as e: st.error(str(e))

with tabs[3]:
    st.subheader("Optional geographic and weather enrichment")
    sessions=rows("sessions")
    lookup={r["session_id"]:r for r in sessions if r["latitude"] is not None and r["longitude"] is not None}
    if lookup:
        choices={f"{r['site']} · {r['start_time']} · {sid}":sid for sid,r in lookup.items()}
        sid=choices[st.selectbox("Session to enrich",list(choices))]
        s=lookup[sid]
        if st.button("Retrieve historical weather"):
            try:
                enrich_session(sid,weather(s["latitude"],s["longitude"],s["start_time"]))
                st.success("Modeled weather saved separately from your field notes.")
            except Exception as e: st.warning(f"Weather unavailable (archive may lag): {e}")
        if st.button("Calculate mapped road / trail distances"):
            try:
                enrich_session(sid,infrastructure(s["latitude"],s["longitude"]))
                st.success("Mapped distances saved. Blank means no eligible geometry found within 2 km, not zero.")
            except Exception as e: st.warning(f"Mapping request failed: {e}")
        st.caption("Sources: Open-Meteo; © OpenStreetMap contributors. Historical weather estimates are not direct measurements; paths may be incomplete.")
    else: st.caption("Save a session with coordinates first.")
    st.subheader("Back up your research")
    for table in ("sessions","observations"):
        st.download_button(f"Download {table}.csv",export_csv(table),f"{table}.csv","text/csv",key=f"download_{table}")
    st.caption("Keep both CSVs and the local SQLite database private. They may contain sensitive locations and usernames.")
