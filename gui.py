"""The window. Built with tkinter, which is included with Python."""
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

import logic
import models

NAVY, BLUE, LIGHT = "#0b1730", "#2563eb", "#f4f6fb"

CONCEPTS = """PYTHON CONCEPTS AND WHERE THEY ARE USED

LISTS         readings and appliances (logic.py DataStore), alerts queue, the undo stack (append and pop)
TUPLES        tariff SLABS, calculate_bill() returns (total, rows, units_left), analyze() returns (reading, average, status)
DICTIONARIES  each reading, RULES for advice, group_by_room(), saving to the JSON file
STRINGS       models.py name setter (strip, title), f-strings everywhere, date check, search box (lower, in)

OOP CONCEPTS
ABSTRACTION   models.Appliance is an abstract class: daily_kwh() has no body and must be written by subclasses
ENCAPSULATION private data like __watts, changed only through properties that validate it (models.py)
INHERITANCE   StandardAppliance, CyclingAppliance and SmartAppliance inherit from Appliance
              SmartAppliance inherits from StandardAppliance (two levels)
POLYMORPHISM  every class has its own daily_kwh(), and SmartAppliance overrides describe()
DUCK TYPING   logic.rank() works on Appliance and Room objects because both have monthly_kwh()
              (Room is not an Appliance). Try the Rooms option in the Ranking tab.
"""


class App(tk.Tk):
    def __init__(self, data_path):
        super().__init__()
        self.title("POWERWISE")
        self.geometry("1100x720")
        self.minsize(950, 620)
        self.configure(bg=LIGHT)
        self.store = logic.DataStore(data_path)
        self.threshold = 1.5
        self.alerts = []
        self.setup_style()
        tk.Label(self, text="  POWERWISE   Electricity Bill Anomaly Detector & Smart Consumption Advisor", bg=NAVY, fg="white",
                 font=("Segoe UI", 14, "bold"), anchor="w", pady=14).pack(fill="x")
        self.tabs = ttk.Notebook(self)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=10)
        for title, builder in [("Dashboard", self.build_dashboard), ("Readings", self.build_readings), ("Appliances", self.build_appliances),
                               ("Bill Calculator", self.build_bill), ("Analysis and Alerts", self.build_analysis),
                               ("Ranking", self.build_ranking), ("Saving Advisor", self.build_advisor), ("Python Concepts", self.build_concepts)]:
            tab = ttk.Frame(self.tabs)
            self.tabs.add(tab, text=f"  {title}  ")
            builder(tab)
        self.refresh()

    def setup_style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TNotebook.Tab", padding=(12, 8), font=("Segoe UI", 10))
        style.map("TNotebook.Tab", background=[("selected", BLUE)], foreground=[("selected", "white")])
        style.configure("TButton", padding=6, font=("Segoe UI", 10))
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#e8eefb")
        style.configure("Big.TLabel", font=("Segoe UI", 18, "bold"))

    # ---------- small helpers ----------
    def form(self, parent, labels, defaults=None):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", padx=12, pady=8)
        variables = {}
        for column, label in enumerate(labels):
            ttk.Label(frame, text=label).grid(row=0, column=column, sticky="w", padx=4)
            variables[label] = tk.StringVar(value=(defaults or {}).get(label, ""))
            ttk.Entry(frame, textvariable=variables[label], width=15).grid(row=1, column=column, padx=4)
        return variables

    def buttons(self, parent, items):
        frame = ttk.Frame(parent)
        frame.pack(fill="x", padx=12, pady=4)
        for text, command in items:
            ttk.Button(frame, text=text, command=command).pack(side="left", padx=4)

    def table(self, parent, columns, widths, height=9):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=12, pady=6)
        tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
        for name, width in zip(columns, widths):
            tree.heading(name, text=name)
            tree.column(name, width=width, anchor="w")
        bar = ttk.Scrollbar(frame, command=tree.yview)
        tree.configure(yscrollcommand=bar.set)
        tree.pack(side="left", fill="both", expand=True)
        bar.pack(side="right", fill="y")
        return tree

    def fill(self, tree, rows):
        tree.delete(*tree.get_children())
        for iid, values in rows:
            tree.insert("", "end", iid=str(iid), values=values)

    def attempt(self, action):
        try:
            action()
        except ValueError as error:
            messagebox.showerror("Please check your input", str(error))
        self.refresh()

    def selected(self, tree, what):
        chosen = tree.selection()
        if not chosen:
            raise ValueError(f"Select a {what} in the table first.")
        return int(chosen[0])

    def undo(self):
        if not self.store.undo():
            messagebox.showinfo("Undo", "Nothing to undo.")
        self.refresh()

    # ---------- tabs ----------
    def build_dashboard(self, tab):
        cards = ttk.Frame(tab)
        cards.pack(fill="x", padx=12, pady=12)
        self.card_labels = {}
        for column, title in enumerate(["Total units", "Estimated monthly bill", "Appliances", "Top appliance", "Alerts", "Daily average"]):
            box = tk.Frame(cards, bg="white", highlightbackground="#dbe3f0", highlightthickness=1, padx=14, pady=10)
            box.grid(row=0, column=column, padx=5, sticky="nsew")
            cards.columnconfigure(column, weight=1)
            tk.Label(box, text=title, bg="white", fg="#687490").pack(anchor="w")
            self.card_labels[title] = tk.Label(box, text="-", bg="white", fg=NAVY, font=("Segoe UI", 15, "bold"))
            self.card_labels[title].pack(anchor="w")
        ttk.Label(tab, text="Daily consumption (kWh). Orange bars are unusual days.").pack(anchor="w", padx=14)
        self.chart = tk.Canvas(tab, height=230, bg="white", highlightthickness=1, highlightbackground="#dbe3f0")
        self.chart.pack(fill="x", padx=12, pady=8)
        self.chart.bind("<Configure>", lambda e: self.draw_chart())
        self.buttons(tab, [("Load sample data", lambda: self.attempt(self.store.load_sample)), ("Undo last change", self.undo)])

    def draw_chart(self):
        canvas = self.chart
        canvas.delete("all")
        rows = logic.analyze(self.store.readings, self.threshold)[-14:]
        if not rows:
            canvas.create_text(canvas.winfo_width() / 2, 100, text="Add a reading to see the chart", fill="#687490")
            return
        width, height = canvas.winfo_width(), 230
        top = max(r["units"] for r, _, _ in rows) or 1
        slot = width / len(rows)
        for i, (reading, _, status) in enumerate(rows):
            bar = reading["units"] / top * (height - 60)
            x = i * slot + slot * 0.2
            canvas.create_rectangle(x, height - 25 - bar, x + slot * 0.6, height - 25, fill=BLUE if status == "Normal" else "#ea580c", outline="")
            canvas.create_text(x + slot * 0.3, height - 12, text=reading["date"][5:], font=("Segoe UI", 8))
            canvas.create_text(x + slot * 0.3, height - 33 - bar, text=f"{reading['units']:g}", font=("Segoe UI", 8))

    def build_readings(self, tab):
        self.read_vars = self.form(tab, ["Date (YYYY-MM-DD)", "Units (kWh)", "Description"], {"Date (YYYY-MM-DD)": str(date.today())})
        self.buttons(tab, [("Add reading", lambda: self.attempt(self.add_reading)), ("Delete selected", lambda: self.attempt(self.delete_reading)),
                           ("Undo", self.undo)])
        search = ttk.Frame(tab)
        search.pack(fill="x", padx=12)
        ttk.Label(search, text="Search:").pack(side="left")
        self.search = tk.StringVar()
        self.search.trace_add("write", lambda *args: self.refresh_readings())
        ttk.Entry(search, textvariable=self.search, width=30).pack(side="left", padx=6)
        self.read_table = self.table(tab, ("Date", "Units (kWh)", "Description"), (160, 120, 400))
        self.read_summary = ttk.Label(tab, font=("Segoe UI", 10, "bold"))
        self.read_summary.pack(anchor="w", padx=14, pady=6)

    def add_reading(self):
        v = self.read_vars
        self.store.add_reading(v["Date (YYYY-MM-DD)"].get(), v["Units (kWh)"].get(), v["Description"].get())
        v["Units (kWh)"].set("")
        v["Description"].set("")

    def delete_reading(self):
        self.store.delete_reading(self.selected(self.read_table, "reading"))

    def refresh_readings(self):
        text = self.search.get().lower().strip()
        rows = [(i, (r["date"], r["units"], r["note"])) for i, r in enumerate(self.store.readings) if text in (r["date"] + " " + r["note"]).lower()]
        self.fill(self.read_table, rows)
        s = logic.summary(self.store.readings)
        self.read_summary.config(text=f"Total {s['total']:.1f} kWh    Average {s['average']:.1f}    Maximum {s['max']:g}    Minimum {s['min']:g}")

    def build_appliances(self, tab):
        labels = ["Name", "Room", "Watts", "Hours per day", "Days used"]
        self.app_vars = self.form(tab, labels, {"Room": "General", "Days used": "30"})
        self.kind = tk.StringVar(value="Standard")
        frame = ttk.Frame(tab)
        frame.pack(fill="x", padx=16)
        ttk.Label(frame, text="Type:").pack(side="left")
        ttk.Combobox(frame, textvariable=self.kind, values=list(models.KINDS), state="readonly", width=12).pack(side="left", padx=6)
        self.buttons(tab, [("Add appliance", lambda: self.attempt(self.add_appliance)), ("Update selected", lambda: self.attempt(self.update_appliance)),
                           ("Delete selected", lambda: self.attempt(self.delete_appliance)), ("Undo", self.undo)])
        self.app_table = self.table(tab, ("Name", "Type", "Room", "Watts", "Hours/day", "Days", "kWh per month"), (170, 90, 110, 80, 90, 70, 130))
        self.app_table.bind("<<TreeviewSelect>>", lambda e: self.pick_appliance())

    def app_values(self):
        v = self.app_vars
        return (self.kind.get(), v["Name"].get(), v["Watts"].get(), v["Hours per day"].get(), v["Days used"].get(), v["Room"].get())

    def add_appliance(self):
        self.store.add_appliance(*self.app_values())

    def update_appliance(self):
        self.store.update_appliance(self.selected(self.app_table, "appliance"), *self.app_values())

    def delete_appliance(self):
        self.store.delete_appliance(self.selected(self.app_table, "appliance"))

    def pick_appliance(self):                              # copy the chosen row into the form for editing
        chosen = self.app_table.selection()
        if chosen:
            a = self.store.appliances[int(chosen[0])]
            for label, value in (("Name", a.name), ("Room", a.room), ("Watts", a.watts), ("Hours per day", a.hours), ("Days used", a.days)):
                self.app_vars[label].set(f"{value:g}" if isinstance(value, float) else value)
            self.kind.set(a.kind)

    def build_bill(self, tab):
        self.bill_vars = self.form(tab, ["Total units"])
        self.buttons(tab, [("Calculate bill", self.show_bill)])
        self.bill_table = self.table(tab, ("Units charged", "Rate (Rs)", "Cost (Rs)"), (200, 150, 150), height=5)
        self.bill_text = ttk.Label(tab, style="Big.TLabel")
        self.bill_text.pack(anchor="w", padx=14, pady=8)
        ttk.Label(tab, text="Sample tariff for demonstration only. These are not official electricity rates.").pack(anchor="w", padx=14)

    def show_bill(self):
        try:
            units = models.check_number(self.bill_vars["Total units"].get(), "Units", 100000)
        except ValueError as error:
            return messagebox.showerror("Please check your input", str(error))
        total, rows, to_next = logic.calculate_bill(units)
        self.fill(self.bill_table, [(i, (f"{u:g}", r, f"{c:g}")) for i, (u, r, c) in enumerate(rows)])
        left = "You are in the top slab." if to_next is None else f"{to_next:g} units left in this slab."
        self.bill_text.config(text=f"Total bill: Rs. {total:g}     {left}")

    def build_analysis(self, tab):
        self.threshold_var = self.form(tab, ["High if above average x"], {"High if above average x": "1.5"})["High if above average x"]
        self.buttons(tab, [("Analyze", lambda: self.attempt(self.set_threshold)), ("Dismiss oldest alert", self.dismiss_alert)])
        self.analysis_table = self.table(tab, ("Date", "Units", "Previous average", "Status"), (150, 100, 160, 120), height=8)
        ttk.Label(tab, text="Alerts (oldest first)").pack(anchor="w", padx=14)
        self.alert_box = tk.Listbox(tab, height=6, font=("Segoe UI", 10))
        self.alert_box.pack(fill="x", padx=12, pady=6)

    def set_threshold(self):
        self.threshold = models.check_number(self.threshold_var.get(), "Threshold", 10)
        if self.threshold <= 1:
            self.threshold = 1.5
            raise ValueError("Threshold must be above 1.")

    def dismiss_alert(self):
        if self.alerts:
            self.alerts.pop(0)                             # remove the first (oldest) item
        self.refresh_alerts_view()

    def refresh_analysis(self):
        results = logic.analyze(self.store.readings, self.threshold)
        self.fill(self.analysis_table, [(i, (r["date"], f"{r['units']:g}", "-" if avg is None else f"{avg:.1f}", status)) for i, (r, avg, status) in enumerate(results)])
        self.alerts = [f"{status} on {r['date']}: {r['units']:g} kWh (previous average {avg:.1f})" for r, avg, status in results if status != "Normal"]
        self.refresh_alerts_view()

    def refresh_alerts_view(self):
        self.alert_box.delete(0, "end")
        for alert in self.alerts or ["No alerts."]:
            self.alert_box.insert("end", alert)
        self.card_labels["Alerts"].config(text=str(len(self.alerts)))

    def build_ranking(self, tab):
        self.rank_mode, self.rank_order = tk.StringVar(value="Appliances"), tk.StringVar(value="Highest first")
        frame = ttk.Frame(tab)
        frame.pack(fill="x", padx=12, pady=10)
        for variable, values in ((self.rank_mode, ["Appliances", "Rooms"]), (self.rank_order, ["Highest first", "Lowest first"])):
            box = ttk.Combobox(frame, textvariable=variable, values=values, state="readonly", width=16)
            box.pack(side="left", padx=6)
            box.bind("<<ComboboxSelected>>", lambda e: self.refresh_ranking())
        self.rank_table = self.table(tab, ("Position", "Name", "kWh per month"), (100, 300, 160))

    def refresh_ranking(self):
        things = list(logic.group_by_room(self.store.appliances).values()) if self.rank_mode.get() == "Rooms" else self.store.appliances
        ordered = logic.rank(things, self.rank_order.get() == "Highest first")      # same function for both
        self.fill(self.rank_table, [(i, (i + 1, t.name, f"{t.monthly_kwh():.1f}")) for i, t in enumerate(ordered)])

    def build_advisor(self, tab):
        ttk.Label(tab, text="Suggestions for the three biggest users", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=14, pady=10)
        self.advice_table = self.table(tab, ("Appliance", "Suggestion", "kWh saved per month", "Rs saved"), (180, 320, 170, 110), height=6)
        ttk.Label(tab, text="Savings are estimated for using each appliance one hour less per day.").pack(anchor="w", padx=14)

    def build_concepts(self, tab):
        text = tk.Text(tab, wrap="word", font=("Consolas", 10), bg="white", padx=12, pady=12)
        text.insert("1.0", CONCEPTS)
        text.config(state="disabled")
        text.pack(fill="both", expand=True, padx=12, pady=12)

    # ---------- refresh everything ----------
    def refresh(self):
        s = logic.summary(self.store.readings)
        apps = self.store.appliances
        self.card_labels["Total units"].config(text=f"{s['total']:.1f} kWh")
        self.card_labels["Estimated monthly bill"].config(text=f"Rs. {logic.calculate_bill(s['average'] * 30)[0]:.0f}")
        self.card_labels["Appliances"].config(text=str(len(apps)))
        self.card_labels["Top appliance"].config(text=logic.rank(apps)[0].name if apps else "None")
        self.card_labels["Daily average"].config(text=f"{s['average']:.1f} kWh")
        self.refresh_readings()
        self.fill(self.app_table, [(i, (a.name, a.kind, a.room, f"{a.watts:g}", f"{a.hours:g}", f"{a.days:g}", f"{a.monthly_kwh():.1f}")) for i, a in enumerate(apps)])
        self.refresh_analysis()
        self.refresh_ranking()
        self.fill(self.advice_table, [(i, (n, t, f"{k:.1f}", f"{m:.0f}")) for i, (n, t, k, m) in enumerate(logic.advise(apps))])
        self.draw_chart()
