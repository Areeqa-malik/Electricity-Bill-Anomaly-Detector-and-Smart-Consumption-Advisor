# POWERWISE

**Electricity Bill Anomaly Detector and Smart Consumption Advisor**

A Python desktop app (Tkinter, standard library only) that turns daily meter readings and a list of appliances into a bill estimate, unusual-day alerts, rankings and saving advice.

## Features

- Dashboard with summary cards and a consumption chart
- Readings and appliances: add, update, delete, search, undo, saved to JSON
- Progressive bill calculator (sample slabs, not official tariffs)
- Anomaly detection: High above 1.5 x the earlier average, Low below half of it
- Ranking of appliances or rooms
- Saving advice for the three biggest consumers

## Run

Requires Python 3.9 or newer.

```bash
python main.py
```

On Windows, double-click `run.bat`. Press **Load sample data** on the Dashboard for a demo.

## Structure

| File | Role |
|---|---|
| `main.py` | Starts the app |
| `gui.py` | Tkinter window and tabs |
| `logic.py` | Billing, analysis, ranking, advice, saving (`DataStore`) |
| `models.py` | `Appliance` classes and `Room` |

## Concepts demonstrated

| Concept | Where |
|---|---|
| Lists | Readings, appliances, undo stack, alert queue |
| Tuples | Tariff `SLABS`, multiple return values |
| Dictionaries | Readings, advice `RULES`, `KINDS`, JSON saving |
| Strings | Input cleaning, f-strings, search, date check |
| Abstraction | Abstract `Appliance` with required `daily_kwh()` |
| Encapsulation | Private attributes with validated properties |
| Inheritance | `Standard`, `Cycling` and `Smart` appliances |
| Polymorphism | Each class's own `daily_kwh()` |
| Duck typing | `rank()` works on `Appliance` and `Room` |
