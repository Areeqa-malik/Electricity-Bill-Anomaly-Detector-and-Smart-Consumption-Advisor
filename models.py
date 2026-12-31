"""Appliance classes. Shows: abstraction, encapsulation, inheritance, polymorphism."""
from abc import ABC, abstractmethod


def check_number(value, label, maximum):
    """Turn text into a number and make sure it is in range."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{label} must be a number.")
    if not 0 <= number <= maximum:
        raise ValueError(f"{label} must be between 0 and {maximum}.")
    return number


class Appliance(ABC):
    """ABSTRACTION: a base class that cannot be used directly.
    Every real appliance must say how much electricity it uses per day."""
    kind = "Base"

    def __init__(self, name, watts, hours, days, room="General"):
        self.name = name        # these lines call the property setters below
        self.watts = watts
        self.hours = hours
        self.days = days
        self.room = room

    # ENCAPSULATION: the data is private (__name) and can only be changed
    # through properties that check the value first.
    @property
    def name(self):
        return self.__name

    @name.setter
    def name(self, value):
        value = str(value).strip().title()        # string methods
        if not value:
            raise ValueError("Name cannot be empty.")
        self.__name = value

    @property
    def room(self):
        return self.__room

    @room.setter
    def room(self, value):
        self.__room = str(value).strip().title() or "General"

    @property
    def watts(self):
        return self.__watts

    @watts.setter
    def watts(self, value):
        self.__watts = check_number(value, "Watts", 100000)

    @property
    def hours(self):
        return self.__hours

    @hours.setter
    def hours(self, value):
        self.__hours = check_number(value, "Hours per day", 24)

    @property
    def days(self):
        return self.__days

    @days.setter
    def days(self, value):
        self.__days = check_number(value, "Days used", 31)

    @abstractmethod
    def daily_kwh(self):
        """Each subclass must write its own version."""

    def monthly_kwh(self):
        return self.daily_kwh() * self.days

    def describe(self):
        return f"{self.name} ({self.kind}, {self.room}): {self.monthly_kwh():.1f} kWh/month"

    def to_dict(self):
        """A dictionary is used to save the object in the JSON file."""
        return {"kind": self.kind, "name": self.name, "watts": self.watts,
                "hours": self.hours, "days": self.days, "room": self.room}


class StandardAppliance(Appliance):
    """INHERITANCE: gets everything from Appliance, adds only daily_kwh."""
    kind = "Standard"

    def daily_kwh(self):
        return self.watts * self.hours / 1000


class CyclingAppliance(Appliance):
    """A fridge motor switches on and off, so it runs about 40 percent of the time."""
    kind = "Cycling"
    DUTY_CYCLE = 0.4

    def daily_kwh(self):                          # POLYMORPHISM: same name, different result
        return self.watts * self.hours * self.DUTY_CYCLE / 1000


class SmartAppliance(StandardAppliance):
    """Inherits from StandardAppliance and adds standby power when switched off."""
    kind = "Smart"
    STANDBY_WATTS = 5

    def daily_kwh(self):
        return super().daily_kwh() + self.STANDBY_WATTS * (24 - self.hours) / 1000

    def describe(self):                           # POLYMORPHISM: overriding a method
        return super().describe() + " including standby"


KINDS = {"Standard": StandardAppliance, "Cycling": CyclingAppliance, "Smart": SmartAppliance}


def create_appliance(kind, name, watts, hours, days, room="General"):
    if kind not in KINDS:
        raise ValueError("Choose Standard, Cycling or Smart.")
    return KINDS[kind](name, watts, hours, days, room)


class Room:
    """NOT an Appliance, but it also has monthly_kwh(). That is DUCK TYPING:
    code that only calls monthly_kwh() works for both classes."""

    def __init__(self, name):
        self.name = name
        self.items = []

    def monthly_kwh(self):
        return sum(item.monthly_kwh() for item in self.items)
