import json
import api_structures
from api import fetch_results, fetch_competitions, fetch_events
from util import is_relay, get_season_id, competition_type_from_race_id, logger, FLAGS


def update_results(competitions: list[api_structures.Competition] | None):
    if competitions is None:
        competitions = []
        for ev in fetch_events(get_season_id(), 1):
            competitions += fetch_competitions(ev.event_id)
    start_lists = dict()
    for competition in competitions:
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

        start_lists.update(
            {
                str(competition.start_time).split("+")[0][:-3]
                + "; "
                + competition_type_from_race_id(competition.race_id): {
                    "StartList": start_list,
                    "RaceId": result.race_id,
                    "Relay": is_relay(result.race_id),
                }
            }
        )

    open("json/startlists.json", "wt").write(json.dumps(start_lists))



if __name__ == "__main__":
    try:
        update_results(None)
    except Exception as e:
        logger.error(e)
