"""Export the relational field data. Zero-sighting sessions remain in sessions.csv."""
import argparse
from pathlib import Path
from storage import export_csv

def export(directory="data/exports"):
    out=Path(directory); out.mkdir(parents=True,exist_ok=True)
    for table in ("sessions","observations"):
        (out/f"{table}.csv").write_text(export_csv(table),encoding="utf-8")
    return out

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",default="data/exports")
    print(export(parser.parse_args().output))
