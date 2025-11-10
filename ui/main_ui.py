import customtkinter as ctk
from tkinter import messagebox, filedialog
from core.dccr_database import init_db, insert_project, insert_factors
from core.dccr_core import build_ccd, load_factors_csv
import pandas as pd

class DCCRApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(" DCCR – Diseño Compuesto Central Rotacional")
        self.geometry("1150x750")
        self.db = init_db("data/dccr.db")

        # sidebar
        self.sidebar = ctk.CTkFrame(self, width=220, corner_radius=0)
        self.sidebar.pack(side="left", fill="y")

        self.title_label = ctk.CTkLabel(self.sidebar, text="Menú principal", font=("Arial", 16, "bold"))
        self.title_label.pack(pady=(20, 10))

        self.pages = {
            "Ingreso de datos": self.show_ingreso,
            "Diseño y modelo": self.show_diseno,
            "Dashboard": self.show_dashboard
        }

        for name, func in self.pages.items():
            b = ctk.CTkButton(self.sidebar, text=name, command=func)
            b.pack(pady=8, fill="x")

        self.content = ctk.CTkFrame(self, corner_radius=10)
        self.content.pack(side="right", expand=True, fill="both")
        self.show_ingreso()

    def clear_content(self):
        for widget in self.content.winfo_children():
            widget.destroy()

    def show_ingreso(self):
        self.clear_content()
        ctk.CTkLabel(self.content, text="📋 Ingreso de datos", font=("Arial", 20, "bold")).pack(pady=10)

        project_name = ctk.CTkEntry(self.content, width=300, placeholder_text="Nombre del proyecto")
        project_name.pack(pady=5)

        def guardar_proyecto():
            pid = insert_project(self.db, project_name.get())
            messagebox.showinfo("Proyecto", f"Proyecto '{project_name.get()}' creado (ID {pid})")

        ctk.CTkButton(self.content, text="Guardar proyecto", command=guardar_proyecto).pack(pady=10)

        frame_factores = ctk.CTkFrame(self.content)
        frame_factores.pack(pady=20, fill="x", padx=20)
        entries = []

        for i in range(4):
            row = ctk.CTkFrame(frame_factores)
            row.pack(pady=5)
            ctk.CTkLabel(row, text=f"Factor {i+1}:").pack(side="left", padx=5)
            name = ctk.CTkEntry(row, width=100)
            name.insert(0, f"Factor{i+1}")
            name.pack(side="left")
            mini = ctk.CTkEntry(row, width=60)
            mini.insert(0, "0")
            mini.pack(side="left", padx=2)
            cent = ctk.CTkEntry(row, width=60)
            cent.insert(0, "1")
            cent.pack(side="left", padx=2)
            maxi = ctk.CTkEntry(row, width=60)
            maxi.insert(0, "2")
            maxi.pack(side="left", padx=2)
            unit = ctk.CTkEntry(row, width=60)
            unit.insert(0, "-")
            unit.pack(side="left", padx=2)
            entries.append((name, mini, cent, maxi, unit))

        def guardar_factores():
            data = [{
                "name": e[0].get(),
                "min": float(e[1].get()),
                "center": float(e[2].get()),
                "max": float(e[3].get()),
                "unit": e[4].get()
            } for e in entries]
            insert_factors(self.db, 1, data)
            pd.DataFrame(data).to_csv("data/factors_template.csv", index=False)
            messagebox.showinfo("Factores", "Factores guardados en base y CSV.")

        ctk.CTkButton(self.content, text="Guardar factores", command=guardar_factores).pack(pady=10)

    def show_diseno(self):
        self.clear_content()
        ctk.CTkLabel(self.content, text="⚗️ Generar diseño DCCR", font=("Arial", 20, "bold")).pack(pady=10)

        def generar():
            factors = load_factors_csv("data/factors_template.csv")
            df = build_ccd(factors)
            df.to_csv("data/diseño_actual.csv", index=False)
            box = ctk.CTkTextbox(self.content, width=850, height=350)
            box.insert("1.0", df.to_string())
            box.pack(pady=10)
            messagebox.showinfo("Diseño", f"Diseño generado con {len(df)} corridas.")

        ctk.CTkButton(self.content, text="Generar diseño", command=generar).pack(pady=10)

    def show_dashboard(self):
        from ui.dccr_dashboard import launch_dashboard
        self.clear_content()
        launch_dashboard(self.content)
