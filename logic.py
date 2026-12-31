"""Billing, analysis, advice and saving. Shows: lists, tuples, dictionaries, strings."""
import json
import os
from datetime import datetime

from models import Room, check_number, create_appliance

# TUPLES: fixed data that never changes. (units in the slab, rate). None means no limit.
SLABS = ((100, 10), (100, 15), (100, 20), (None, 25))

# DICTIONARY: a keyword in the appliance name -> advice text
RULES = {"ac": "Reduce usage by one hour a day", "air": "Reduce usage by one hour a day",
         "heater": "Run it only when needed", "light": "Switch off unnecessary lights",
         "fridge": "Check the door seal and thermostat", "refrigerator": "Check the door seal and thermostat"}

SAMPLE_READINGS = [("2026-12-01", 12), ("2026-12-02", 11), ("2026-12-03", 13), ("2026-12-04", 30),
                   ("2026-12-05", 12), ("2026-12-06", 5), ("2026-12-07", 13)]
SAMPLE_APPLIANCES = [("Standard", "Air Conditioner", 1500, 5, 30, "Bedroom"), ("Standard", "Water Heater", 2000, 1.5, 30, "Bathroom"),
                     ("Cycling", "Refrigerator", 150, 24, 30, "Kitchen"), ("Smart", "Television", 100, 4, 30, "Lounge"),
                     ("Standard", "Ceiling Fan", 75, 12, 30, "Bedroom")]


def calculate_bill(units):
    """Returns a TUPLE: (total, rows, units_left_in_slab). Rows is a LIST of tuples."""
    left, total, rows, boundary, to_next = units, 0, [], 0, None
    for size, rate in SLABS:
        used = left if size is None else min(left, size)
        if used > 0:
            rows.append((used, rate, used * rate))
        left -= used
        if size is not None:
            boundary += size
            if to_next is None and units <= boundary:
                to_next = boundary - units
        total += used * rate
    return total, rows, to_next


def summary(readings):
    units = [r["units"] for r in readings]               # list comprehension
    if not units:
        return {"total": 0, "average": 0, "max": 0, "min": 0}
    return {"total": sum(units), "average": sum(units) / len(units), "max": max(units), "min": min(units)}


def analyze(readings, threshold=1.5):
    """Compare each reading with the average of the readings before it.
    Returns a list of tuples: (reading, previous_average, status)."""
    results = []
    for index, reading in enumerate(readings):
        before = [r["units"] for r in readings[:index]]  # list slicing
        average = sum(before) / len(before) if before else None
        status = "Normal"
        if average is not None:
            if reading["units"] > average * threshold:
                status = "High"
            elif reading["units"] < average * 0.5:
                status = "Low"
        results.append((reading, average, status))
    return results


def rank(things, high_first=True):
    """DUCK TYPING: works for Appliance objects AND Room objects,
    because both have a monthly_kwh() method. No type checks are needed."""
    return sorted(things, key=lambda thing: thing.monthly_kwh(), reverse=high_first)


def group_by_room(appliances):
    rooms = {}                                            # dictionary of Room objects
    for appliance in appliances:
        rooms.setdefault(appliance.room, Room(appliance.room)).items.append(appliance)
    return rooms


def advise(appliances):
    """Advice for the three biggest users: a list of (name, text, kwh_saved, rupees_saved)."""
    total = sum(a.monthly_kwh() for a in appliances)
    tips = []
    for appliance in rank(appliances)[:3]:
        text = "Use an energy efficient model"
        words = appliance.name.lower().split()           # string split gives a list of words
        for keyword, advice in RULES.items():
            if any(word.startswith(keyword) for word in words):
                text = advice
                break
        hours_cut = min(1, appliance.hours)
        saved = appliance.daily_kwh() / appliance.hours * hours_cut * appliance.days if appliance.hours else 0
        money = calculate_bill(total)[0] - calculate_bill(total - saved)[0]
        tips.append((appliance.name, text, saved, money))
    return tips


class DataStore:
    """Keeps the readings (list of dictionaries) and appliances (list of objects) and saves them."""

    def __init__(self, path):
        self.__path = path                                # private
        self.readings = []
        self.appliances = []
        self.__undo = []                                  # a LIST used as a stack
        self.__load()

    def __state(self):
        return {"readings": self.readings, "appliances": [a.to_dict() for a in self.appliances]}

    def __apply(self, data):
        self.readings = list(data.get("readings", []))
        self.appliances = [create_appliance(d["kind"], d["name"], d["watts"], d["hours"], d["days"], d["room"])
                           for d in data.get("appliances", [])]

    def __load(self):
        try:
            with open(self.__path) as file:
                self.__apply(json.load(file))
        except (OSError, ValueError, KeyError):           # missing or damaged file: start empty
            self.readings, self.appliances = [], []

    def __save(self):
        os.makedirs(os.path.dirname(self.__path), exist_ok=True)
        with open(self.__path, "w") as file:
            json.dump(self.__state(), file, indent=2)

    def __remember(self):
        self.__undo.append(json.dumps(self.__state()))    # push the old state

    def undo(self):
        if not self.__undo:
            return False
        self.__apply(json.loads(self.__undo.pop()))       # pop the latest state
        self.__save()
        return True

    def add_reading(self, date_text, units, note=""):
        date_text = date_text.strip()
        try:
            datetime.strptime(date_text, "%Y-%m-%d")
        except ValueError:
            raise ValueError("Date must look like 2026-12-31.")
        units = check_number(units, "Units", 10000)
        self.__remember()
        self.readings.append({"date": date_text, "units": units, "note": note.strip()})
        self.readings.sort(key=lambda r: r["date"])
        self.__save()

    def delete_reading(self, index):
        self.__remember()
        del self.readings[index]
        self.__save()

    def __check_name(self, name, skip=None):
        for i, a in enumerate(self.appliances):
            if i != skip and a.name.lower() == name.strip().lower():
                raise ValueError("An appliance with that name already exists.")

    def add_appliance(self, kind, name, watts, hours, days, room):
        appliance = create_appliance(kind, name, watts, hours, days, room)   # validates everything
        self.__check_name(appliance.name)
        self.__remember()
        self.appliances.append(appliance)
        self.__save()

    def update_appliance(self, index, kind, name, watts, hours, days, room):
        appliance = create_appliance(kind, name, watts, hours, days, room)
        self.__check_name(appliance.name, skip=index)
        self.__remember()
        self.appliances[index] = appliance
        self.__save()

    def delete_appliance(self, index):
        self.__remember()
        del self.appliances[index]
        self.__save()

    def load_sample(self):
        self.__remember()
        self.readings = [{"date": d, "units": u, "note": "Sample"} for d, u in SAMPLE_READINGS]
        self.appliances = [create_appliance(*item[:5], item[5]) for item in SAMPLE_APPLIANCES]
        self.__save()
