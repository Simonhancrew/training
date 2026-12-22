"""Read detailed food logs into a private date-range cache."""
import argparse
import datetime as dt

from xunji_api import ROOT, _post, save_json


def fetch_nutrition(start: str, end: str) -> dict:
    if dt.date.fromisoformat(start) > dt.date.fromisoformat(end):
        raise ValueError("start after end")
    body = _post("food/query", {"start_date": start, "end_date": end, "include_detail": True})
    res = body["res"]
    if res.get("truncated") or not isinstance(res.get("days"), (list, dict)):
        raise RuntimeError("Incomplete food log, try a shorter range")
    return body


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=dt.date.fromisoformat)
    parser.add_argument("end", nargs="?", type=dt.date.fromisoformat)
    args = parser.parse_args()
    start, end = str(args.start), str(args.end or args.start)
    result = fetch_nutrition(start, end)
    dest = ROOT / "report" / "_generated" / "nutrition" / f"{start}_{end}.json"
    save_json(dest, result)
    print(len(result["res"]["days"]), "days ->", dest)
