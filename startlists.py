import json
import api_structures
from api import fetch_results, fetch_competitions, fetch_events
from util import (
    is_relay,
    is_pursuit,
    get_season_id,
    competition_type_from_race_id,
    logger,
    FLAGS,
)
import datetime as dt
from pathlib import Path


def update_startlists(competitions: list[api_structures.Competition] | None):
    season_id = get_season_id()
    start_list_path = Path(f"json/startlists_{season_id}.json")
    if not start_list_path.exists():
        f = open(start_list_path, "x")
        f.write("{}")
        f.close()

    start_lists = {
        key: val
        for key, val in json.loads(open(start_list_path, "rt").read()).items()
        if "IsResult" in val and val["IsResult"]
    }
    known_race_results = {r["RaceId"] for r in start_lists.values()}
    _sorted = sorted(
        [dt.date.fromisoformat(date) for date in [k.split(" ")[0] for k in start_lists]]
    )
    last_known_date: dt.datetime = _sorted[-1] if _sorted else None

    if competitions is None:
        competitions = []
        for ev in fetch_events(season_id, 1):
            if last_known_date is not None and (
                ev.end_date.date() < last_known_date
                or ev.start_date.date() > (dt.date.today() + dt.timedelta(days=10))
            ):
                # skip events which have published all results
                # or are scheduled too far in the future
                continue
            competitions += [
                c
                for c in fetch_competitions(ev.event_id)
                if c.race_id not in known_race_results
            ]

    for competition in [c for c in competitions if c.race_id not in known_race_results]:
        result = fetch_results(competition.race_id)
        if not result.is_start_list and not result.is_result:
            continue
        start_list = dict()
        for res in result.results:
            try:
                flag = FLAGS[res.nat]
            except:
                flag = "?"
            if is_relay(competition.race_id):
                if not res.is_team:
                    if res.bib not in start_list:
                        start_list[res.bib] = {
                            "Nat": res.nat,
                            "Flag": flag,
                            "Legs": dict(),
                        }
                    start_list[res.bib]["Legs"].update(
                        {
                            res.leg: {
                                "Name": res.name,
                                "FamilyName": res.family_name,
                                "GivenName": res.given_name,
                                "IBUId": res.ibu_id,
                            }
                        }
                    )
            else:
                start_list[res.bib] = {
                    "IBUId": res.ibu_id,
                    "Name": res.name,
                    "ShortName": res.short_name,
                    "Nat": res.nat,
                    "Flag": flag,
                    "FamilyName": res.family_name,
                    "GivenName": res.given_name,
                }
                if is_pursuit(competition.race_id):
                    start_list[res.bib].update({
                        "StartTime": res.start_info,
                        "StartDistance": res.pursuit_start_distance,
                        "StartLane": res.start_lane,
                        "StartOrder": res.start_order,
                        "StartRow": res.start_row,
                    })

        start_lists.update(
            {
                str(competition.start_time)[:16]: {
                    "Details": competition_type_from_race_id(competition.race_id),
                    "StartList": start_list,
                    "RaceId": result.race_id,
                    "Relay": is_relay(result.race_id),
                    "IsResult": result.is_result,
                }
            }
        )

    open("json/startlists.json", "wt").write(json.dumps(start_lists))


if __name__ == "__main__":
    try:
        update_startlists(None)
        print(
            "Updated startlists at {}.".format(
                dt.datetime.now().isoformat(timespec="seconds")
            )
        )
    except Exception as e:
        print(e)
