"""Model-derived historical weather at the nearest session hour (not on-site measurement)."""
from datetime import datetime, timezone, timedelta
from http_client import get_json

def weather(latitude, longitude, start_time, get=get_json):
    dt=datetime.fromisoformat(start_time)
    if dt.tzinfo is None: raise ValueError("Session time needs a UTC offset.")
    utc=dt.astimezone(timezone.utc)
    hour=(utc+timedelta(minutes=30)).replace(minute=0,second=0,microsecond=0)
    day=hour.date().isoformat()
    url="https://archive-api.open-meteo.com/v1/archive"
    data=get(url,{"latitude":latitude,"longitude":longitude,"start_date":day,"end_date":day,
                  "hourly":"temperature_2m,weather_code","timezone":"UTC","temperature_unit":"celsius"})
    h=data["hourly"]
    i=h["time"].index(hour.strftime("%Y-%m-%dT%H:00"))
    return dict(modeled_temperature_c=h["temperature_2m"][i],weather_code=h["weather_code"][i],
                weather_hour_utc=hour.isoformat(),weather_source="Open-Meteo historical weather API")
