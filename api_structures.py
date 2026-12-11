from __future__ import annotations

import datetime as dt
from typing import Any, Callable, Mapping, TypeVar


JSON = Mapping[str, Any]
T = TypeVar("T")


def _required_id(data: JSON, key: str, converter: Callable[[Any], T] = str) -> T:
    """Read an ID field, which must be present and non-null."""
    if key not in data:
        raise KeyError(f"Missing required ID field: {key}")

    value = data[key]
    if value is None or value == "":
        raise ValueError(f"Required ID field {key!r} cannot be None or empty")

    return converter(value)


def _optional(
    data: JSON,
    key: str,
    converter: Callable[[Any], T],
) -> T | None:
    """Read and convert an optional API field without converting None."""
    value = data.get(key)
    if value is None or value == "":
        return None

    try:
        return converter(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid value for optional field {key!r}: {value!r}") from error


def _optional_str(data: JSON, key: str) -> str | None:
    return _optional(data, key, str)


def _optional_int(data: JSON, key: str) -> int | None:
    return _optional(data, key, int)


def _optional_float(data: JSON, key: str) -> float | None:
    return _optional(data, key, float)


def _optional_float_or_str(data: JSON, key: str) -> float | str | None:
    """Read an optional numeric value that may also be a formatted time gap."""
    value = data.get(key)
    if value is None or value == "":
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        if isinstance(value, str):
            return value
        raise ValueError(f"Invalid value for optional field {key!r}: {value!r}")


def _competition_distance(value: Any) -> tuple[float | None, int | None, float | None]:
    """Return total distance, relay lap count, and distance per lap.

    The API normally provides a numeric distance (for example, ``10``).
    Relay distances may instead be expressed as ``"4x6"``, meaning four
    laps of six kilometres each.
    """
    if value is None or value == "":
        return None, None, None

    if isinstance(value, str) and "x" in value.lower():
        parts = value.lower().split("x")
        if len(parts) != 2:
            raise ValueError(f"Invalid competition distance: {value!r}")

        try:
            laps = int(parts[0].strip())
            km_per_lap = float(parts[1].strip())
        except (TypeError, ValueError) as error:
            raise ValueError(f"Invalid relay distance: {value!r}") from error

        if laps <= 0 or km_per_lap <= 0:
            raise ValueError(f"Relay laps and distance per lap must be positive: {value!r}")

        return laps * km_per_lap, laps, km_per_lap

    try:
        return float(value), None, None
    except (TypeError, ValueError) as error:
        raise ValueError(f"Invalid competition distance: {value!r}") from error


def _optional_bool(data: JSON, key: str) -> bool | None:
    def to_bool(value: Any) -> bool:
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return bool(value)
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {"true", "1", "yes", "y"}:
                return True
            if normalized in {"false", "0", "no", "n"}:
                return False
        raise ValueError(f"Cannot interpret {value!r} as a boolean")

    return _optional(data, key, to_bool)


def _optional_datetime(data: JSON, key: str) -> dt.datetime | None:
    def to_datetime(value: Any) -> dt.datetime:
        if isinstance(value, dt.datetime):
            return value
        if not isinstance(value, str):
            raise TypeError("Expected an ISO-formatted datetime string")
        # datetime.fromisoformat() accepts a UTC 'Z' suffix on newer Python
        # versions; replacing it also supports older versions.
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))

    return _optional(data, key, to_datetime)


def _optional_list(
    data: JSON,
    key: str,
    item_parser: Callable[[JSON], T],
) -> list[T] | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, list):
        raise TypeError(f"Expected a list or None for field {key!r}, got {type(value).__name__}")
    return [item_parser(item) for item in value]


def _optional_model(
    data: JSON,
    key: str,
    model_parser: Callable[[JSON], T],
) -> T | None:
    """Parse an optional nested JSON object."""
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, Mapping):
        raise TypeError(
            f"Expected an object or None for field {key!r}, "
            f"got {type(value).__name__}"
        )
    return model_parser(value)


class Season:
    id: int
    description: str | None
    sort_order: int | None
    is_current: bool | None
    is_current_results: bool | None
    is_current_scheduled: bool | None

    def __init__(
        self,
        id: int,
        description: str | None,
        sort_order: int | None,
        is_current: bool | None,
        is_current_results: bool | None,
        is_current_scheduled: bool | None,
    ):
        self.id = id
        self.description = description
        self.sort_order = sort_order
        self.is_current = is_current
        self.is_current_results = is_current_results
        self.is_current_scheduled = is_current_scheduled

    def __repr__(self) -> str:
        return str(self.id)

    def __str__(self) -> str:
        return self.description or str(self.id)

    @classmethod
    def from_json(cls, json: JSON) -> Season:
        return cls(
            _required_id(json, "SeasonId", int),
            _optional_str(json, "Description"),
            _optional_int(json, "SortOrder"),
            _optional_bool(json, "IsCurrent"),
            _optional_bool(json, "IsCurrentResults"),
            _optional_bool(json, "IsCurrentScheduled"),
        )


class Organizer:
    id: str
    description: str | None
    nation: str | None
    range_orientation: int | None
    range_lanes: int | None
    altitude: int | None
    latitude: float | None
    longitude: float | None

    def __init__(
        self,
        id: str,
        description: str | None,
        nation: str | None,
        range_orientation: int | None,
        range_lanes: int | None,
        altitude: int | None,
        latitude: float | None,
        longitude: float | None,
    ):
        self.id = id
        self.description = description
        self.nation = nation
        self.range_orientation = range_orientation
        self.range_lanes = range_lanes
        self.altitude = altitude
        self.latitude = latitude
        self.longitude = longitude

    def __repr__(self) -> str:
        return self.id

    def __str__(self) -> str:
        return self.description or self.id

    @classmethod
    def from_json(cls, json: JSON) -> Organizer:
        return cls(
            _required_id(json, "OrganizerId"),
            _optional_str(json, "Description"),
            _optional_str(json, "Nat"),
            _optional_int(json, "RangeOrientation"),
            _optional_int(json, "RangeLanes"),
            _optional_int(json, "Altitude"),
            _optional_float(json, "Latitude"),
            _optional_float(json, "Longitude"),
        )


class EventType:
    id: str
    description: str | None
    level: int | None

    def __init__(self, id: str, description: str | None, level: int | None):
        self.id = id
        self.description = description
        self.level = level

    def __repr__(self) -> str:
        return self.id

    def __str__(self) -> str:
        return self.description or self.id

    @classmethod
    def from_json(cls, json: JSON) -> EventType:
        return cls(
            _required_id(json, "Id"),
            _optional_str(json, "Description"),
            _optional_int(json, "Level"),
        )


class Competition:
    race_id: str
    km: float | None
    cat_id: str
    discipline_id: str
    status_id: int
    status_text: str | None
    schedule_status: str | None
    result_status: str | None
    has_live_data: bool | None
    is_live: bool | None
    start_time: dt.datetime | None
    description: str | None
    short_description: str | None
    location: str | None
    has_analysis: bool | None
    start_mode: str | None
    nr_shootings: int | None
    nr_spare_rounds: int | None
    has_spare_rounds: bool | None
    penalty_seconds: int | None
    nr_legs: int | None
    shooting_positions: str | None
    local_utc_offset: float | None
    rsc: str | None
    points_valid: bool | None
    nr_laps: int | None
    km_per_lap: float | None

    def __init__(
        self,
        race_id: str,
        km: float | None,
        cat_id: str,
        discipline_id: str,
        status_id: int,
        status_text: str | None,
        schedule_status: str | None,
        result_status: str | None,
        has_live_data: bool | None,
        is_live: bool | None,
        start_time: dt.datetime | None,
        description: str | None,
        short_description: str | None,
        location: str | None,
        has_analysis: bool | None,
        start_mode: str | None,
        nr_shootings: int | None,
        nr_spare_rounds: int | None,
        has_spare_rounds: bool | None,
        penalty_seconds: int | None,
        nr_legs: int | None,
        shooting_positions: str | None,
        local_utc_offset: float | None,
        rsc: str | None,
        points_valid: bool | None,
        nr_laps: int | None = None,
        km_per_lap: float | None = None,
    ):
        self.race_id = race_id
        self.km = km
        self.cat_id = cat_id
        self.discipline_id = discipline_id
        self.status_id = status_id
        self.status_text = status_text
        self.schedule_status = schedule_status
        self.result_status = result_status
        self.has_live_data = has_live_data
        self.is_live = is_live
        self.start_time = start_time
        self.description = description
        self.short_description = short_description
        self.location = location
        self.has_analysis = has_analysis
        self.start_mode = start_mode
        self.nr_shootings = nr_shootings
        self.nr_spare_rounds = nr_spare_rounds
        self.has_spare_rounds = has_spare_rounds
        self.penalty_seconds = penalty_seconds
        self.nr_legs = nr_legs
        self.shooting_positions = shooting_positions
        self.local_utc_offset = local_utc_offset
        self.rsc = rsc
        self.points_valid = points_valid
        self.nr_laps = nr_laps
        self.km_per_lap = km_per_lap

    def __repr__(self) -> str:
        return self.race_id

    def __str__(self) -> str:
        return self.description or self.race_id

    @classmethod
    def from_json(cls, json: JSON) -> Competition:
        total_km, nr_laps, km_per_lap = _competition_distance(json.get("km"))

        return cls(
            _required_id(json, "RaceId"),
            total_km,
            _required_id(json, "catId"),
            _required_id(json, "DisciplineId"),
            _required_id(json, "StatusId", int),
            _optional_str(json, "StatusText"),
            _optional_str(json, "ScheduleStatus"),
            _optional_str(json, "ResultStatus"),
            _optional_bool(json, "HasLiveData"),
            _optional_bool(json, "IsLive"),
            _optional_datetime(json, "StartTime"),
            _optional_str(json, "Description"),
            _optional_str(json, "ShortDescription"),
            _optional_str(json, "Location"),
            _optional_bool(json, "HasAnalysis"),
            _optional_str(json, "StartMode"),
            _optional_int(json, "NrShootings"),
            _optional_int(json, "NrSpareRounds"),
            _optional_bool(json, "HasSpareRounds"),
            _optional_int(json, "PenaltySeconds"),
            _optional_int(json, "NrLegs"),
            _optional_str(json, "ShootingPositions"),
            _optional_float(json, "LocalUTCOffset"),
            _optional_str(json, "RSC"),
            _optional_bool(json, "PointsValid"),
            nr_laps,
            km_per_lap,
        )


class Event:
    season_id: str
    event_id: str
    start_date: dt.datetime | None
    end_date: dt.datetime | None
    first_competition_date: dt.datetime | None
    description: str | None
    event_series_nr: str | None
    short_description: str | None
    altitude: int | None
    organizer_id: str
    organizer: str | None
    organizer_color: str | None
    nat: str | None
    nat_long: str | None
    event_classification_id: str
    level: int | None
    utc_offset: float | None
    is_actual: bool | None
    is_current: bool | None
    event_status_id: int
    event_status: str | None

    def __init__(
        self,
        season_id: str,
        event_id: str,
        start_date: dt.datetime | None,
        end_date: dt.datetime | None,
        first_competition_date: dt.datetime | None,
        description: str | None,
        event_series_nr: str | None,
        short_description: str | None,
        altitude: int | None,
        organizer_id: str,
        organizer: str | None,
        organizer_color: str | None,
        nat: str | None,
        nat_long: str | None,
        event_classification_id: str,
        level: int | None,
        utc_offset: float | None,
        is_actual: bool | None,
        is_current: bool | None,
        event_status_id: int,
        event_status: str | None,
    ):
        self.season_id = season_id
        self.event_id = event_id
        self.start_date = start_date
        self.end_date = end_date
        self.first_competition_date = first_competition_date
        self.description = description
        self.event_series_nr = event_series_nr
        self.short_description = short_description
        self.altitude = altitude
        self.organizer_id = organizer_id
        self.organizer = organizer
        self.organizer_color = organizer_color
        self.nat = nat
        self.nat_long = nat_long
        self.event_classification_id = event_classification_id
        self.level = level
        self.utc_offset = utc_offset
        self.is_actual = is_actual
        self.is_current = is_current
        self.event_status_id = event_status_id
        self.event_status = event_status

    def __repr__(self) -> str:
        return self.event_id

    def __str__(self) -> str:
        return self.description or self.event_id

    @classmethod
    def from_json(cls, json: JSON) -> Event:
        return cls(
            _required_id(json, "SeasonId"),
            _required_id(json, "EventId"),
            _optional_datetime(json, "StartDate"),
            _optional_datetime(json, "EndDate"),
            _optional_datetime(json, "FirstCompetitionDate"),
            _optional_str(json, "Description"),
            _optional_str(json, "EventSeriesNr"),
            _optional_str(json, "ShortDescription"),
            _optional_int(json, "Altitude"),
            _required_id(json, "OrganizerId"),
            _optional_str(json, "Organizer"),
            _optional_str(json, "OrganizerColor"),
            _optional_str(json, "Nat"),
            _optional_str(json, "NatLong"),
            _required_id(json, "EventClassificationId"),
            _optional_int(json, "Level"),
            _optional_float(json, "UTCOffset"),
            _optional_bool(json, "IsActual"),
            _optional_bool(json, "IsCurrent"),
            _required_id(json, "EventStatusId", int),
            _optional_str(json, "EventStatus"),
        )


class Cup:
    cup_id: str
    description: str | None
    short_description: str | None
    level: int | None
    display_order: int | None
    printed_report_uri: str | None
    cat_id: str
    season_id: str
    discipline_id: str
    status: str | None

    def __init__(
        self,
        cup_id: str,
        description: str | None,
        short_description: str | None,
        level: int | None,
        display_order: int | None,
        printed_report_uri: str | None,
        cat_id: str,
        season_id: str,
        discipline_id: str,
        status: str | None,
    ):
        self.cup_id = cup_id
        self.description = description
        self.short_description = short_description
        self.level = level
        self.display_order = display_order
        self.printed_report_uri = printed_report_uri
        self.cat_id = cat_id
        self.season_id = season_id
        self.discipline_id = discipline_id
        self.status = status

    def __repr__(self) -> str:
        return self.cup_id

    def __str__(self) -> str:
        return self.description or self.cup_id

    @classmethod
    def from_json(cls, json: JSON) -> Cup:
        return cls(
            _required_id(json, "CupId"),
            _optional_str(json, "Description"),
            _optional_str(json, "ShortDescription"),
            _optional_int(json, "Level"),
            _optional_int(json, "DisplayOrder"),
            _optional_str(json, "PrintedReportURI"),
            _required_id(json, "CatId"),
            _required_id(json, "SeasonId"),
            _required_id(json, "DisciplineId"),
            _optional_str(json, "Status"),
        )


class IndividualResult:
    start_order: int | None
    result_order: int | None
    ibu_id: str
    is_team: bool | None
    name: str | None
    short_name: str | None
    family_name: str | None
    given_name: str | None
    nat: str | None
    bib: int | None
    leg: int | None
    rank: str | None
    shootings: str | None
    shooting_total: int | None
    total_time: str | None
    wc: int | None
    nc: int | None
    start_time: dt.datetime | None
    start_info: str | None
    start_row: int | None
    start_lane: int | None
    behind: float | str | None
    pursuit_start_distance: int | None
    result: str | None
    start_confirmed: bool | None
    para_percentage: float | None
    ranking_points: float | None

    def __init__(
        self,
        start_order: int | None,
        result_order: int | None,
        ibu_id: str,
        is_team: bool | None,
        name: str | None,
        short_name: str | None,
        family_name: str | None,
        given_name: str | None,
        nat: str | None,
        bib: int | None,
        leg: int | None,
        rank: str | None,
        shootings: str | None,
        shooting_total: str | None,
        total_time: str | None,
        wc: int | None,
        nc: int | None,
        start_time: dt.datetime | None,
        start_info: str | None,
        start_row: int | None,
        start_lane: int | None,
        behind: float | str | None,
        pursuit_start_distance: int | None,
        result: str | None,
        start_confirmed: bool | None,
        para_percentage: float | None,
        ranking_points: float | None,
    ):
        self.start_order = start_order
        self.result_order = result_order
        self.ibu_id = ibu_id
        self.is_team = is_team
        self.name = name
        self.short_name = short_name
        self.family_name = family_name
        self.given_name = given_name
        self.nat = nat
        self.bib = bib
        self.leg = leg
        self.rank = rank
        self.shootings = shootings
        self.shooting_total = shooting_total
        self.total_time = total_time
        self.wc = wc
        self.nc = nc
        self.start_time = start_time
        self.start_info = start_info
        self.start_row = start_row
        self.start_lane = start_lane
        self.behind = behind
        self.pursuit_start_distance = pursuit_start_distance
        self.result = result
        self.start_confirmed = start_confirmed
        self.para_percentage = para_percentage
        self.ranking_points = ranking_points

    def __repr__(self) -> str:
        return self.ibu_id

    def __str__(self) -> str:
        return self.name or self.ibu_id

    @classmethod
    def from_json(cls, json: JSON) -> IndividualResult:
        return cls(
            _optional_int(json, "StartOrder"),
            _optional_int(json, "ResultOrder"),
            _required_id(json, "IBUId"),
            _optional_bool(json, "IsTeam"),
            _optional_str(json, "Name"),
            _optional_str(json, "ShortName"),
            _optional_str(json, "FamilyName"),
            _optional_str(json, "GivenName"),
            _optional_str(json, "Nat"),
            _optional_int(json, "Bib"),
            _optional_int(json, "Leg"),
            _optional_str(json, "Rank"),
            _optional_str(json, "Shootings"),
            _optional_str(json, "ShootingTotal"),
            _optional_str(json, "TotalTime"),
            _optional_int(json, "WC"),
            _optional_int(json, "NC"),
            _optional_datetime(json, "StartTime"),
            _optional_str(json, "StartInfo"),
            _optional_int(json, "StartRow"),
            _optional_int(json, "StartLane"),
            _optional_float_or_str(json, "Behind"),
            _optional_int(json, "PursuitStartDistance"),
            _optional_str(json, "Result"),
            _optional_bool(json, "StartConfirmed"),
            _optional_float(json, "ParaPercentage"),
            _optional_float(json, "RankingPoints"),
        )


class CISBiosResult:
    race_id: str
    season: str | None
    comp: str | None
    level: str | None
    place: str | None
    place_nat: str | None
    rank: str | None
    so: int | None
    pen: int | None
    shootings: str | None

    def __init__(
        self,
        race_id: str,
        season: str | None,
        comp: str | None,
        level: str | None,
        place: str | None,
        place_nat: str | None,
        rank: str | None,
        so: int | None,
        pen: int | None,
        shootings: str | None,
    ):
        self.race_id = race_id
        self.season = season
        self.comp = comp
        self.level = level
        self.place = place
        self.place_nat = place_nat
        self.rank = rank
        self.so = so
        self.pen = pen
        self.shootings = shootings

    def __repr__(self) -> str:
        return self.race_id

    def __str__(self) -> str:
        if self.place and self.season:
            return f"{self.place} ({self.season})"
        return self.place or self.season or self.race_id

    @classmethod
    def from_json(cls, json: JSON) -> CISBiosResult:
        return cls(
            _required_id(json, "RaceId"),
            _optional_str(json, "Season"),
            _optional_str(json, "Comp"),
            _optional_str(json, "Level"),
            _optional_str(json, "Place"),
            _optional_str(json, "PlaceNat"),
            _optional_str(json, "Rank"),
            _optional_int(json, "SO"),
            _optional_int(json, "Pen"),
            _optional_str(json, "Shootings"),
        )


class Bib:
    code: str | None
    color: str | None
    description: str | None

    def __init__(
        self,
        code: str | None,
        color: str | None,
        description: str | None,
    ):
        self.code = code
        self.color = color
        self.description = description

    def __repr__(self) -> str:
        return str(self.code or "")

    def __str__(self) -> str:
        return self.description or self.code or ""

    @classmethod
    def from_json(cls, json: JSON) -> Bib:
        return cls(
            _optional_str(json, "Code"),
            _optional_str(json, "Color"),
            _optional_str(json, "Description"),
        )


class CupResultRow:
    rank: str | None
    bibs: list[Bib] | None
    result_order: int | None
    ibu_id: str
    name: str | None
    short_name: str | None
    family_name: str | None
    given_name: str | None
    nat: str | None
    score: str | None
    scrachable: str | None
    diff: str | None
    rnk_diff: int | None
    groups: str | None
    para_sport_class: str | None

    def __init__(
        self,
        rank: str | None,
        bibs: list[Bib] | None,
        result_order: int | None,
        ibu_id: str,
        name: str | None,
        short_name: str | None,
        family_name: str | None,
        given_name: str | None,
        nat: str | None,
        score: str | None,
        scrachable: str | None,
        diff: str | None,
        rnk_diff: int | None,
        groups: str | None,
        para_sport_class: str | None,
    ):
        self.rank = rank
        self.bibs = bibs
        self.result_order = result_order
        self.ibu_id = ibu_id
        self.name = name
        self.short_name = short_name
        self.family_name = family_name
        self.given_name = given_name
        self.nat = nat
        self.score = score
        self.scrachable = scrachable
        self.diff = diff
        self.rnk_diff = rnk_diff
        self.groups = groups
        self.para_sport_class = para_sport_class

    def __repr__(self) -> str:
        return self.ibu_id

    def __str__(self) -> str:
        return self.name or self.ibu_id

    @classmethod
    def from_json(cls, json: JSON) -> CupResultRow:
        return cls(
            _optional_str(json, "Rank"),
            _optional_list(json, "Bibs", Bib.from_json),
            _optional_int(json, "ResultOrder"),
            _required_id(json, "IBUId"),
            _optional_str(json, "Name"),
            _optional_str(json, "ShortName"),
            _optional_str(json, "FamilyName"),
            _optional_str(json, "GivenName"),
            _optional_str(json, "Nat"),
            _optional_str(json, "Score"),
            _optional_str(json, "Scrachable"),
            _optional_str(json, "Diff"),
            _optional_int(json, "RnkDiff"),
            _optional_str(json, "Groups"),
            _optional_str(json, "ParaSportClass"),
        )


class CupResults:
    cup_id: str
    cup_name: str | None
    cup_short_name: str | None
    cup_info: str | None
    as_of: str | None
    race_count: int | None
    total_races: int | None
    max_possible_points: int | None
    notes: str | None
    rows: list[CupResultRow] | None

    def __init__(
        self,
        cup_id: str,
        cup_name: str | None,
        cup_short_name: str | None,
        cup_info: str | None,
        as_of: str | None,
        race_count: int | None,
        total_races: int | None,
        max_possible_points: int | None,
        notes: str | None,
        rows: list[CupResultRow] | None,
    ):
        self.cup_id = cup_id
        self.cup_name = cup_name
        self.cup_short_name = cup_short_name
        self.cup_info = cup_info
        self.as_of = as_of
        self.race_count = race_count
        self.total_races = total_races
        self.max_possible_points = max_possible_points
        self.notes = notes
        self.rows = rows

    def __repr__(self) -> str:
        return self.cup_id

    def __str__(self) -> str:
        return self.cup_name or self.cup_id

    @classmethod
    def from_json(cls, json: JSON) -> CupResults:
        return cls(
            _required_id(json, "CupId"),
            _optional_str(json, "CupName"),
            _optional_str(json, "CupShortName"),
            _optional_str(json, "CupInfo"),
            _optional_str(json, "AsOf"),
            _optional_int(json, "RaceCount"),
            _optional_int(json, "TotalRaces"),
            _optional_int(json, "MaxPossiblePoints"),
            _optional_str(json, "Notes"),
            _optional_list(json, "Rows", CupResultRow.from_json),
        )


class Category:
    id: str
    description: str | None
    is_para: bool | None
    is_competition_only: bool | None

    def __init__(
        self,
        id: str,
        description: str | None,
        is_para: bool | None,
        is_competition_only: bool | None,
    ):
        self.id = id
        self.description = description
        self.is_para = is_para
        self.is_competition_only = is_competition_only

    def __repr__(self) -> str:
        return self.id

    def __str__(self) -> str:
        return self.description or self.id

    @classmethod
    def from_json(cls, json: JSON) -> Category:
        return cls(
            _required_id(json, "Id"),
            _optional_str(json, "Description"),
            _optional_bool(json, "IsPara"),
            _optional_bool(json, "IsCompetitionOnly"),
        )


class Discipline:
    id: str
    description: str | None

    def __init__(self, id: str, description: str | None):
        self.id = id
        self.description = description

    def __repr__(self) -> str:
        return self.id

    def __str__(self) -> str:
        return self.description or self.id

    @classmethod
    def from_json(cls, json: JSON) -> Discipline:
        return cls(
            _required_id(json, "Id"),
            _optional_str(json, "Description"),
        )


class Athlete:
    ibu_id: str
    family_name: str | None
    given_name: str | None
    short_name: str | None
    nat: str | None
    nf: str | None
    birthdate: dt.datetime | None
    age: int | None
    gender_id: str
    functions: str | None
    badge_order: int | None
    percentage: float | None

    def __init__(
        self,
        ibu_id: str,
        family_name: str | None,
        given_name: str | None,
        short_name: str | None,
        nat: str | None,
        nf: str | None,
        birthdate: dt.datetime | None,
        age: int | None,
        gender_id: str,
        functions: str | None,
        badge_order: int | None,
        percentage: float | None,
    ):
        self.ibu_id = ibu_id
        self.family_name = family_name
        self.given_name = given_name
        self.short_name = short_name
        self.nat = nat
        self.nf = nf
        self.birthdate = birthdate
        self.age = age
        self.gender_id = gender_id
        self.functions = functions
        self.badge_order = badge_order
        self.percentage = percentage

    def __repr__(self) -> str:
        return self.ibu_id

    def __str__(self) -> str:
        full_name = " ".join(part for part in (self.given_name, self.family_name) if part)
        return full_name or self.ibu_id

    @classmethod
    def from_json(cls, json: JSON) -> Athlete:
        return cls(
            _required_id(json, "IBUId"),
            _optional_str(json, "FamilyName"),
            _optional_str(json, "GivenName"),
            _optional_str(json, "ShortName"),
            _optional_str(json, "NAT"),
            _optional_str(json, "NF"),
            _optional_datetime(json, "Birthdate"),
            _optional_int(json, "Age"),
            _required_id(json, "GenderId"),
            _optional_str(json, "Functions"),
            _optional_int(json, "BadgeOrder"),
            _optional_float(json, "Percentage"),
        )

class Results:
    """Complete response for a competition's start list or results."""

    race_id: str
    is_start_list: bool | None
    is_result: bool | None
    competition: Competition | None
    sport_evt: Event | None
    results: list[IndividualResult] | None

    def __init__(
        self,
        race_id: str,
        is_start_list: bool | None,
        is_result: bool | None,
        competition: Competition | None,
        sport_evt: Event | None,
        results: list[IndividualResult] | None,
    ):
        self.race_id = race_id
        self.is_start_list = is_start_list
        self.is_result = is_result
        self.competition = competition
        self.sport_evt = sport_evt
        self.results = results

    def __repr__(self) -> str:
        return self.race_id

    def __str__(self) -> str:
        if self.competition and self.competition.description:
            return self.competition.description
        return self.race_id

    @classmethod
    def from_json(cls, json: JSON) -> Results:
        return cls(
            _required_id(json, "RaceId"),
            _optional_bool(json, "IsStartList"),
            _optional_bool(json, "IsResult"),
            _optional_model(json, "Competition", Competition.from_json),
            _optional_model(json, "SportEvt", Event.from_json),
            _optional_list(json, "Results", IndividualResult.from_json),
        )

