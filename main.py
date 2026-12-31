import os

from gui import App

if __name__ == "__main__":
    folder = os.path.dirname(os.path.abspath(__file__))
    App(os.path.join(folder, "data", "powerwise.json")).mainloop()
