
import customtkinter as ctk
from tkinter import messagebox
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from mpl_toolkits.mplot3d import Axes3D
from scipy.optimize import minimize
import pandas as pd
import os
from datetime import datetime

# importaciones núcleo del modelo DCCR
from core.dccr_core import (
    build_ccd,
    fit_quadratic_ols,
    grid_for_pair,
    predict_on_grid,
    load_factors_csv,
    design_matrix_quadratic
)



# FUNCIÓN DE EXPORTACIÓN

def export_results(fit, factors, design_df, fig, x_opt=None, Xreal=None, y_opt=None):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    export_dir = os.path.join("exports", f"export_{timestamp}")
    os.makedirs(export_dir, exist_ok=True)

    design_path = os.path.join(export_dir, "diseño_experimental.csv")
    design_df.to_csv(design_path, index=False)

    coef_df = pd.DataFrame({
        "Término": fit["terms"],
        "Beta": fit["beta"],
        "p_valor": fit["pvals"]
    })
    coef_path = os.path.join(export_dir, "coeficientes_modelo.csv")
    coef_df.to_csv(coef_path, index=False)

    if x_opt is not None:
        opt_path = os.path.join(export_dir, "punto_optimo.csv")
        opt_data = pd.DataFrame({
            "Factor": [f.name for f in factors],
            "Valor codificado": x_opt,
            "Valor real": Xreal
        })
        opt_data["Y_predicho"] = y_opt
        opt_data.to_csv(opt_path, index=False)

    fig_path = os.path.join(export_dir, "grafica_superficie.png")
    fig.savefig(fig_path, dpi=300, bbox_inches="tight")

    return export_dir



# FUNCIÓN DE OPTIMIZACIÓN AUTOMÁTICA

def optimize_model(fit, factors):
    k = len(factors)

    def neg_model(x):
        X = np.array(x).reshape(1, -1)
        Xd, _ = design_matrix_quadratic(X)
        return -float(fit["result"].predict(Xd))

    x0 = np.zeros(k)
    res = minimize(neg_model, x0, method="Nelder-Mead", options={"maxiter": 500})
    x_opt = res.x
    y_opt = -res.fun
    Xreal = [f.decode(x_opt[i]) for i, f in enumerate(factors)]
    return x_opt, Xreal, y_opt



# DASHBOARD INTERACTIVO

def launch_dashboard(parent):
    # --- FRAME PRINCIPAL CON SCROLL ---
    scroll_frame = ctk.CTkScrollableFrame(parent, width=900, height=600)
    scroll_frame.pack(fill="both", expand=True, padx=10, pady=10)

    title = ctk.CTkLabel(scroll_frame, text="📊 Dashboard – Superficie de Respuesta",
                         font=("Arial", 18, "bold"))
    title.pack(pady=(5, 10))

    try:
        factors = load_factors_csv("data/factors_template.csv")
    except Exception:
        messagebox.showerror("Error", "No se pudo leer el archivo 'factors_template.csv'")
        return

    design_df = build_ccd(factors, n_center=6)
    Xcoded = design_df[[c for c in design_df.columns if c.endswith("_coded")]].values

    rng = np.random.default_rng(123)
    y = 0.8 + 0.25 * Xcoded[:, 0] - 0.15 * Xcoded[:, 1] ** 2 + \
        0.1 * Xcoded[:, 2] * Xcoded[:, 3] + rng.normal(0, 0.05, len(Xcoded))
    fit = fit_quadratic_ols(Xcoded, y)

    names = [f.name for f in factors]
    label_ejes = ctk.CTkLabel(scroll_frame, text="Selecciona los ejes a visualizar:", font=("Arial", 13))
    label_ejes.pack(pady=(5, 2))

    axes_frame = ctk.CTkFrame(scroll_frame)
    axes_frame.pack(pady=5)

    i_var = ctk.StringVar(value=names[0])
    j_var = ctk.StringVar(value=names[1])

    x_menu = ctk.CTkOptionMenu(axes_frame, variable=i_var, values=names, width=150)
    x_menu.grid(row=0, column=0, padx=5)
    y_menu = ctk.CTkOptionMenu(axes_frame, variable=j_var, values=names, width=150)
    y_menu.grid(row=0, column=1, padx=5)

    sliders = []
    fixed_frame = ctk.CTkFrame(scroll_frame)
    fixed_frame.pack(pady=(10, 5))

    ctk.CTkLabel(fixed_frame, text="Valores fijos (codificados) para otras variables:",
                 font=("Arial", 12, "italic")).pack(pady=(5, 3))

    for f in names:
        s = ctk.CTkSlider(fixed_frame, from_=-1.5, to=1.5, number_of_steps=30, width=200)
        sliders.append(s)
        lbl = ctk.CTkLabel(fixed_frame, text=f"{f}: 0.0")
        s.configure(command=lambda v, l=lbl, n=f: l.configure(text=f"{n}: {float(v):+.2f}"))
        s.pack(pady=3)
        lbl.pack()

    Xi, Xj, Xcoded_grid, _ = grid_for_pair(factors, (0, 1))
    Z = predict_on_grid(fit, Xcoded_grid)

    fig = plt.figure(figsize=(5.5, 4.5))
    ax = fig.add_subplot(111, projection='3d')
    ax.plot_surface(Xi, Xj, Z, cmap='viridis', alpha=0.8)
    ax.set_xlabel(f"{names[0]} (codificado)")
    ax.set_ylabel(f"{names[1]} (codificado)")
    ax.set_zlabel("Respuesta Y")
    plt.tight_layout()

    canvas = FigureCanvasTkAgg(fig, master=scroll_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True, pady=10)

    # --- Estado de variables ---
    state = {"x_opt": None, "Xreal": None, "y_opt": None}

    def actualizar_grafico():
        i = names.index(i_var.get())
        j = names.index(j_var.get())

        fixed = {}
        for idx in range(len(names)):
            if idx not in [i, j]:
                fixed[idx] = sliders[idx].get()

        Xi2, Xj2, Xcoded_grid2, _ = grid_for_pair(factors, (i, j), fixed_coded=fixed)
        Z2 = predict_on_grid(fit, Xcoded_grid2)

        ax.clear()
        ax.plot_surface(Xi2, Xj2, Z2, cmap='viridis', alpha=0.85)
        ax.set_xlabel(f"{names[i]} (codificado)")
        ax.set_ylabel(f"{names[j]} (codificado)")
        ax.set_zlabel("Respuesta Y")

        if state["x_opt"] is not None:
            x_opt = state["x_opt"]
            y_opt = state["y_opt"]
            if i < len(x_opt) and j < len(x_opt):
                ax.scatter(x_opt[i], x_opt[j], y_opt, color="red", s=60, label="Óptimo")
                ax.legend()

        canvas.draw()

    def run_optimization():
        x_opt, Xreal, y_opt = optimize_model(fit, factors)
        state["x_opt"], state["Xreal"], state["y_opt"] = x_opt, Xreal, y_opt

        msg_lines = ["Punto óptimo encontrado:"]
        for idx, fct in enumerate(factors):
            msg_lines.append(f"• {fct.name}: {Xreal[idx]:.3f} ({x_opt[idx]:+.2f} cod.)")
        msg_lines.append(f"\nRespuesta máxima predicha: {y_opt:.3f}")
        messagebox.showinfo("Resultado de optimización", "\n".join(msg_lines))

        i = names.index(i_var.get())
        j = names.index(j_var.get())
        if i < len(x_opt) and j < len(x_opt):
            ax.scatter(x_opt[i], x_opt[j], y_opt, color="red", s=60, label="Óptimo")
            ax.legend()
            canvas.draw()

    def exportar():
        try:
            export_dir = export_results(
                fit, factors, design_df, fig,
                x_opt=state["x_opt"],
                Xreal=state["Xreal"],
                y_opt=state["y_opt"]
            )
            messagebox.showinfo("Exportación completada", f"Archivos guardados en:\n{export_dir}")
        except Exception as e:
            messagebox.showerror("Error en exportación", str(e))

    # --- Botones ---
    btn_frame = ctk.CTkFrame(scroll_frame)
    btn_frame.pack(pady=10)

    btn_update = ctk.CTkButton(btn_frame, text="🔄 Actualizar gráfica", command=actualizar_grafico)
    btn_update.grid(row=0, column=0, padx=10)

    btn_opt = ctk.CTkButton(btn_frame, text="🔍 Buscar punto óptimo", fg_color="#1a2b4e", command=run_optimization)
    btn_opt.grid(row=0, column=1, padx=10)

    btn_info = ctk.CTkButton(btn_frame, text="📈 Mostrar resumen modelo",
                             command=lambda: messagebox.showinfo("Modelo ajustado", fit["summary_text"]))
    btn_info.grid(row=0, column=2, padx=10)

    btn_export = ctk.CTkButton(
        btn_frame, text="💾 Exportar resultados y gráfica",
        fg_color="#4c7cff", text_color="white",
        command=exportar
    )
    btn_export.grid(row=1, column=0, columnspan=3, pady=10)

    footer = ctk.CTkLabel(scroll_frame, text="DCCR Dashboard • PyCharm GUI", font=("Arial", 10, "italic"))
    footer.pack(side="bottom", pady=5)
