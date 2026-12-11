import datetime as dt

import icalendar as ical

from util import (
    logger,
    DURATIONS,
    translate_place,
    competition_type_from_race_id,
    get_season_id,
)
from api import fetch_events, fetch_competitions, WC_LEVEL
from startlists import update_startlists


class Broadcast:
    def __init__(
        self,
        race_id: str,
        place: str,
        start_time: dt.datetime,
        end_time: dt.datetime | None = None,
        olympics: bool = False,
    ):
        self.start_time = start_time
        self.place_en = place
        self.place_sv = translate_place(place)
        self.competition_type = competition_type_from_race_id(race_id)
        self.race_id = race_id
        self.olympics = olympics
        if end_time is None:
            end_time = self.start_time + dt.timedelta(
                minutes=DURATIONS[self.competition_type]
            )
        self.end_time = end_time
        logger.debug("Created Broadcast object {}.".format(self.__repr__()))

    def to_ical_event(self) -> ical.Event:
        """Create an icalendar Event from this object."""
        event = ical.Event()

        event.add("dtstamp", ical.vDatetime(self.start_time))
        event.add("uid", self.race_id)
        event.add("dtstart", ical.vDatetime(self.start_time))
        event.add("dtend", ical.vDatetime(self.end_time))

        if self.olympics:
            event.add("summary", f"OS: {self.competition_type}")
        else:
            event.add("summary", self.competition_type)
        event.add("description", self.place_sv)

        return event

    def __str__(self):
        res = self.competition_type
        res += " - " + self.start_time.strftime("%d %b")
        return res

    def __repr__(self):
        return (
            self.race_id
            + "-"
            + self.start_time.strftime("%Y%m%dT%H%M")
            + "-"
            + self.place_en.upper()
        )


def update():
    """Retrieve biathlon events and overwrite the calendar.ics
    file with icalendar events based on them.
    """
    cal = ical.Calendar()
    cal.add("prodid", "sakerattminnas, " + dt.datetime.now().isoformat()[:22])
    cal.add("version", "0.5")

    season_id = get_season_id()

    events = fetch_events(season_id, level=WC_LEVEL)

    all_competitions = []

    for event in events:
        for competition in fetch_competitions(event.event_id):
            all_competitions.append(competition)
            try:
                broadcast = Broadcast(
                    race_id=competition.race_id,
                    place=event.organizer,
                    start_time=competition.start_time,
                    olympics=event.event_classification_id.endswith("OG"),
                )
                cal.add_component(broadcast.to_ical_event())
            except KeyError as key_error:
                logger.warning(
                    "Failed to add event for "
                    + competition.description
                    + "(ID="
                    + competition.race_id
                    + f"). {key_error}"
                )

    f = open("calendar.ics", "bw")
    f.write(cal.to_ical())
    f.close()

    # Pass "None" so more filtering is applied within the
    # function and therefore fewer network calls are made
    update_startlists(None)


if __name__ == "__main__":
    try:
        update()
        logger.info(
            "{} ran at {}\n".format(
                __file__.split("\\")[-1],
                dt.datetime.now().isoformat(timespec="seconds"),
            )
        )
    except Exception as e:
        logger.error(e)
