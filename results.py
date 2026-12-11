import api_structures
from api import fetch_results, fetch_competitions, fetch_events
from util import is_relay, get_season_id, FLAGS


def update_results(competitions: list[api_structures.Competition] | None):
    if competitions is None:
        competitions = []
        for ev in fetch_events(get_season_id()):
            competitions += fetch_competitions(ev)
    for competition in competitions:
        result = fetch_results(competition.race_id)
        if not result.is_start_list or result.is_result:
            continue
        start_list = {}
        if is_relay(result.race_id):
            for res in result.results:
                try:
                    flag = FLAGS[res.nat]
                except:
                    flag = '?'
                if not res.is_team:
                    if res.start_order not in start_list:
                        start_list[res.start_order] = {
                            "Nat": res.nat,
                            "Flag": flag,
                            "Bib": res.bib,
                            "Legs": dict(),
                            # "Legs": {
                                # res.leg: {
                                    # "Name": res.name,
                                    # "FamilyName": res.family_name,
                                    # "GivenName": res.given_name,
                                    # "IBUId": res.ibu_id,
                                # }
                            # },
                        }
                    # else:
                    start_list[res.start_order]["Legs"].update(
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
            for res in result.results:
                try:
                    flag = FLAGS[res.nat]
                except:
                    flag = '?'
                start_list[res.start_order] = {
                    "IBUId": res.ibu_id,
                    "Name": res.name,
                    "ShortName": res.short_name,
                    "Nat": res.nat,
                    "Flag": flag,
                    "FamilyName": res.family_name,
                    "GivenName": res.given_name,
                    "Bib": res.bib,
                }

        comp_start_list = {
            str(competition.start_time): {
                "StartList": start_list,
                "RaceId": result.race_id,
                "Relay": is_relay(result.race_id),
            }
        }
        print(comp_start_list)
        
        

