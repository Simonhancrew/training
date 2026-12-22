"""Read all pages of body measurements into a private date-range cache."""
import argparse
import datetime as dt

from xunji_api import ROOT, _post, save_json


def fetch_body(start: str, end: str, types=None) -> dict:
    if dt.date.fromisoformat(start) > dt.date.fromisoformat(end):
        raise ValueError("start after end")
    query = {"start_date": start, "end_date": end, "limit": 100, "offset": 0}
    if types:
        query["types"] = list(types)
    pages = []
    while True:
        res = _post("body/query", query)["res"]
        rows = res["records"]
        if not isinstance(rows, list) or (pages and pages[-1]["records"] == rows):
            raise RuntimeError("Invalid or repeated body page")
        pages.append(res)
        if not res.get("truncated"):
            break
        if not rows:
            raise RuntimeError("Body pagination stopped before completion")
        query["offset"] += len(rows)
    return {"pages": pages}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=dt.date.fromisoformat)
    parser.add_argument("end", nargs="?", type=dt.date.fromisoformat)
    args = parser.parse_args()
    start, end = str(args.start), str(args.end or args.start)
    result = fetch_body(start, end)
    dest = ROOT / "report" / "_generated" / "body" / f"{start}_{end}.json"
    save_json(dest, result)
    print(sum(len(p["records"]) for p in result["pages"]), "measurements ->", dest)
