import requests as r
import datetime as dt
import json
import api_structures
from util import get_season_id

API = "https://bw.biathlonresults.com/modules/sportapi/api/"

WC_LEVEL = 1


def _fetch_json(
    endpoint: str,
    headers: dict | None = None,
    parameters: dict | None = None,
):
    _headers = {"Accept": "application/json"}
    _headers.update(headers if headers is not None else dict())
    params = (
        "?" + "&".join([f"{key}={val}" for key, val in parameters.items()])
        if parameters is not None and parameters
        else ""
    )
    response = r.get(
        API + endpoint + params,
        headers=_headers,
    )
    if response.ok:
        return response.json()
    else:
        raise Exception(f"{response.status_code}: {response.text}")


def fetch_seasons() -> api_structures.Season:
    return [api_structures.Season.from_json(s) for s in _fetch_json("seasons")]


def fetch_organizers() -> list[api_structures.Organizer]:
    return [
        api_structures.Organizer.from_json(org) for org in _fetch_json("Organizers")
    ]


def fetch_event_types() -> list[api_structures.EventType]:
    return [api_structures.EventType.from_json(et) for et in _fetch_json("EventTypes")]


def fetch_events(
    season_id: str | None = None,
    level: int | None = None,
) -> list[api_structures.Event]:
    """Fetch events during given season, or if no season is given, the current
    season. Only event with the given level are fetched, if a level is given.
    If a level is not given, events of all levels are fetched.

    Args:
        season_id (str | None, optional): The season ID, e.g. '2627'. Defaults to None.
        level (int | None, optional): The competition level, e.g. 1 for the
        IBU World Cup. Defaults to None.

    Returns:
        list[api_structures.Event]: A list of all events during the given season
        at the given level.
    """
    params = dict()
    if level is not None:
        params.update({"Level": level})
    params.update({"SeasonId": season_id if season_id is not None else get_season_id()})
    return [
        api_structures.Event.from_json(ev)
        for ev in _fetch_json("Events", parameters=params)
    ]


def fetch_competitions(event_id: str) -> list[api_structures.Competition]:
    """Fetch all competitions belonging to an event.

    Args:
        event_id (str): The ID of the event.

    Returns:
        list[api_structures.Competition]: A list of Competitions in the given event.
    """
    return [
        api_structures.Competition.from_json(c)
        for c in _fetch_json(f"Competitions?EventId={event_id}")
    ]


def fetch_results(race_id: str):
    return api_structures.Results.from_json(_fetch_json(f"Results?RaceId={race_id}"))
