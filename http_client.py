"""Small dependency-free HTTP client."""
import json
from urllib.parse import urlencode
from urllib.request import Request, urlopen

def get_json(url, params=None):
    query = "?" + urlencode(params) if params else ""
    request = Request(url+query, headers={"User-Agent":"EcoTrackEstonia/1.0 (academic field research)"})
    with urlopen(request, timeout=60) as response:
        return json.load(response)
