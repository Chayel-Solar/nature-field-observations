import tempfile
from pathlib import Path
import unittest
from storage import save_session, sync_records, annotate, rows, export_csv, enrich_session
from fetch_observations import fetch, parse_observation
from fetch_weather import weather
from fetch_infrastructure import infrastructure, segment_distance

class CoreTests(unittest.TestCase):
    def test_pagination(self):
        calls=[]
        def fake(url,p):
            calls.append(dict(p))
            return {"results":[{"id":i} for i in range(1,201)] if len(calls)==1 else [{"id":201}]}
        self.assertEqual(len(fetch("tester","2026-12-11","2026-12-21",True,get=fake,pause=lambda _:None)),201)
        self.assertEqual(calls[1]["id_above"],200)
        self.assertEqual(calls[0]["iconic_taxa"],"Aves")
    def test_privacy_and_parsing(self):
        obs={"id":1,"obscured":True,"geojson":{"coordinates":[24,59]},"photos":[{"url":"https://example.org/photo.jpg"}]}
        self.assertIsNone(parse_observation(obs)["latitude"])
        obs["obscured"]=False
        self.assertEqual(parse_observation(obs)["longitude"],24)
    def test_storage_sync_preserves_manual(self):
        with tempfile.TemporaryDirectory() as temp:
            db=Path(temp)/"test.db"
            sid=save_session(dict(site="Test forest",start_time="2026-12-14T10:00:00+02:00",duration_min=10,birds_total=0),path=db)
            self.assertEqual(rows("sessions",db)[0]["birds_total"],0)
            sync_records([{"observation_id":3,"scientific_name":"Unknown"}],db)
            annotate(3,dict(session_id=sid,individual_count=2,identification_confidence="High",field_notes="Mock note"),db)
            sync_records([{"observation_id":3,"scientific_name":"Parus major"}],db)
            v=rows("observations",db)[0]
            self.assertEqual(v["field_notes"],"Mock note");self.assertEqual(v["scientific_name"],"Parus major")
            enrich_session(sid,{"weather_code":3},db)
            enrich_session(sid,{"mapped_road_distance_m":55},db)
            self.assertEqual(rows("sessions",db)[0]["weather_code"],3)
            self.assertIn("Mock note",export_csv("observations",db))
    def test_weather_timezone(self):
        def fake(url,p):
            self.assertEqual(p["start_date"],"2026-12-13")
            return {"hourly":{"time":["2026-12-13T23:00"],"temperature_2m":[-3],"weather_code":[71]}}
        self.assertEqual(weather(59,24,"2026-12-14T01:10:00+02:00",get=fake)["modeled_temperature_c"],-3)
    def test_distance(self):
        a={"lat":59.001,"lon":23.999};b={"lat":59.001,"lon":24.001}
        self.assertAlmostEqual(segment_distance(59,24,a,b),111.32,places=1)
        def fake(url,p):
            return {"elements":[{"tags":{"highway":"residential"},"geometry":[a,b]}]}
        r=infrastructure(59,24,get=fake)
        self.assertAlmostEqual(r["mapped_road_distance_m"],111.3,places=1)
        self.assertIsNone(r["mapped_trail_distance_m"])

if __name__=="__main__": unittest.main()
