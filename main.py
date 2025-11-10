import customtkinter as ctk
from ui.main_ui import DCCRApp

if __name__ == "__main__":
    ctk.set_appearance_mode("dark")  # "dark"  modo oscuro
    ctk.set_default_color_theme("blue")

    app = DCCRApp()
    app.mainloop()
