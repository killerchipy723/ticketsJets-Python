# login.py
import os
import sys
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import config
from config import obtener_carpeta_recursos
from database.usuarios import iniciar_sesion
from sesion import Sesion


def _es_error_conexion(mensaje: str) -> bool:
    texto = (mensaje or "").lower()
    claves = (
        "connect",
        "connection",
        "mysql",
        "database",
        "pool",
        "timed out",
        "timeout",
        "refused",
        "host",
        "access denied",
    )
    return any(clave in texto for clave in claves)


def validar_login():
    usuario = entry_usuario.get().strip()
    password = entry_password.get().strip()

    if not usuario or not password:
        messagebox.showwarning("Atención", "Por favor complete todos los campos.")
        return

    try:
        datos, error = iniciar_sesion(usuario, password)
    except Exception as exc:
        config.logger.error(
            f"Error crítico al iniciar sesión para '{usuario}': {exc}"
        )
        messagebox.showerror(
            "Error de Sistema / Conexión",
            "No se pudo iniciar el sistema ni establecer conexión con la base de datos.\n\n"
            "Revise la configuración del servidor y los archivos de log "
            "(carpeta logs / ticketsjets.log).",
        )
        return

    if error:
        config.logger.warning(f"Fallo en inicio de sesión ('{usuario}'): {error}")
        if _es_error_conexion(error):
            messagebox.showerror(
                "Error de Sistema / Conexión",
                f"No se pudo iniciar el sistema.\nDetalle: {error}\n\n"
                "Revise los archivos de log (carpeta logs / ticketsjets.log) "
                "y la configuración del servidor.",
            )
        else:
            messagebox.showerror("Error de Autenticación", error)
        return

    if datos:
        Sesion.iniciar(datos)
        rol_usuario = (datos.get("rol") or "").strip().lower()
        ventana.destroy()

        if rol_usuario in ["administrador", "admin"]:
            import admin
            app = admin.AdminDashboard()
            app.mainloop()

        elif "bolet" in rol_usuario:
            from views.boleteria import VistaBoleteria

            app_boleteria = tk.Tk()
            app_boleteria.title("TicketsJets - Módulo Boletería")
            app_boleteria.state("zoomed")

            ruta_ico_bol = os.path.join(obtener_carpeta_recursos(), "icono.ico")
            if not os.path.exists(ruta_ico_bol):
                ruta_ico_bol = os.path.join(
                    obtener_carpeta_recursos(), "static", "img", "logoJetSmall.ico"
                )
            if os.path.exists(ruta_ico_bol):
                try:
                    app_boleteria.iconbitmap(ruta_ico_bol)
                except tk.TclError:
                    pass

            session_data = {
                "idusuario": datos.get("id"),
                "nombre": datos.get("nombre"),
                "operador": datos.get("operador") or "Boletería",
                "idjornada": datos.get("idjornada"),
                "jornada_nombre": datos.get("nombre_jornada"),
                "idpunto": datos.get("idpunto"),
                "punto_nombre": datos.get("punto"),
            }

            def cerrar_sesion():
                Sesion.cerrar()
                app_boleteria.destroy()
                if getattr(sys, "frozen", False):
                    os.spawnl(os.P_NOWAIT, sys.executable, sys.executable)
                else:
                    os.spawnl(
                        os.P_NOWAIT,
                        sys.executable,
                        sys.executable,
                        os.path.abspath(__file__),
                    )

            vista = VistaBoleteria(
                app_boleteria, session_data, logout_callback=cerrar_sesion
            )
            vista.pack(fill="both", expand=True)
            app_boleteria.mainloop()

        else:
            import main
            main.iniciar_sistema()


# ==========================================================
# CONSTRUCCIÓN DE LA INTERFAZ GRÁFICA
# ==========================================================

ventana = tk.Tk()
ventana.title("TicketsJets - Login")
ventana.resizable(False, False)

DIRECTORIO_RECURSOS = obtener_carpeta_recursos()
RUTA_ICONO = os.path.join(DIRECTORIO_RECURSOS, "icono.ico")
if not os.path.exists(RUTA_ICONO):
    RUTA_ICONO = os.path.join(
        DIRECTORIO_RECURSOS, "static", "img", "logoJetSmall.ico"
    )

if os.path.exists(RUTA_ICONO):
    try:
        ventana.iconbitmap(RUTA_ICONO)
    except tk.TclError:
        pass

ancho_ventana = 400
alto_ventana = 550

ventana.update_idletasks()
ancho_pantalla = ventana.winfo_screenwidth()
alto_pantalla = ventana.winfo_screenheight()

x = (ancho_pantalla // 2) - (ancho_ventana // 2)
y = max(0, ((alto_pantalla // 2) - (alto_ventana // 2)) - 30)

ventana.geometry(f"{ancho_ventana}x{alto_ventana}+{x}+{y}")

# --- Fondo Degradado Avanzado ---
canvas = tk.Canvas(
    ventana, width=ancho_ventana, height=alto_ventana, highlightthickness=0
)
canvas.pack(fill="both", expand=True)

R_INICIO, G_INICIO, B_INICIO = 141, 19, 36
R_FIN, G_FIN, B_FIN = 17, 17, 17
TEXT_COLOR = "#f8f9fa"
INPUT_BG = "#212529"
BTN_PRIMARY = "#0d6efd"
BTN_ACTIVE = "#0b5ed7"

for i in range(alto_ventana):
    factor = i / alto_ventana
    r = int(R_INICIO + (R_FIN - R_INICIO) * factor)
    g = int(G_INICIO + (G_FIN - G_INICIO) * factor)
    b = int(B_INICIO + (B_FIN - B_INICIO) * factor)
    color_hex = f"#{r:02x}{g:02x}{b:02x}"
    canvas.create_line(0, i, ancho_ventana, i, fill=color_hex)

img_logo_tk = None
RUTA_LOGO_PNG = os.path.join(
    DIRECTORIO_RECURSOS, "static", "img", "logoJetSmall.png"
)

if os.path.exists(RUTA_LOGO_PNG):
    try:
        img_raw = Image.open(RUTA_LOGO_PNG)
        img_resized = img_raw.resize((64, 64), Image.Resampling.LANCZOS)
        img_logo_tk = ImageTk.PhotoImage(img_resized)
        canvas.create_image(200, 75, image=img_logo_tk)
    except Exception:
        pass

# Título del Sistema
canvas.create_text(
    200, 130, text="TicketsJets", font=("Segoe UI", 24, "bold"), fill=TEXT_COLOR
)
canvas.create_text(
    200,
    160,
    text="Sistema de Gestión Integral",
    font=("Segoe UI", 10),
    fill="#adb5bd",
)

# --- Campos de Entrada ---
canvas.create_text(
    60,
    210,
    text="Usuario o Email",
    font=("Segoe UI", 11, "bold"),
    fill=TEXT_COLOR,
    anchor="w",
)
canvas.create_oval(60, 238, 72, 250, outline="#adb5bd", width=2)
canvas.create_arc(
    54, 252, 78, 268, start=0, extent=180, outline="#adb5bd", width=2, style="arc"
)

entry_usuario = tk.Entry(
    ventana,
    font=("Segoe UI", 12),
    bg=INPUT_BG,
    fg=TEXT_COLOR,
    bd=0,
    relief="flat",
    insertbackground="white",
)
canvas.create_window(230, 250, window=entry_usuario, width=280, height=35)

canvas.create_text(
    60,
    310,
    text="Contraseña",
    font=("Segoe UI", 11, "bold"),
    fill=TEXT_COLOR,
    anchor="w",
)
canvas.create_rectangle(58, 344, 74, 358, outline="#adb5bd", width=2)
canvas.create_arc(
    61, 336, 71, 348, start=0, extent=180, outline="#adb5bd", width=2, style="arc"
)

entry_password = tk.Entry(
    ventana,
    font=("Segoe UI", 12),
    show="*",
    bg=INPUT_BG,
    fg=TEXT_COLOR,
    bd=0,
    relief="flat",
    insertbackground="white",
)
canvas.create_window(230, 350, window=entry_password, width=280, height=35)

entry_usuario.bind("<Return>", lambda e: validar_login())
entry_password.bind("<Return>", lambda e: validar_login())

boton_login = tk.Button(
    ventana,
    text="Iniciar Sesión",
    font=("Segoe UI", 12, "bold"),
    bg=BTN_PRIMARY,
    fg=TEXT_COLOR,
    bd=0,
    cursor="hand2",
    activebackground=BTN_ACTIVE,
    activeforeground=TEXT_COLOR,
    command=validar_login,
)
canvas.create_window(200, 440, window=boton_login, width=320, height=45)

enlace = canvas.create_text(
    200,
    500,
    text="¿Olvidaste tu contraseña?",
    font=("Segoe UI", 10, "underline"),
    fill="#adb5bd",
)


def al_entrar_enlace(e):
    canvas.itemconfig(enlace, fill=BTN_PRIMARY)
    ventana.config(cursor="hand2")


def al_salir_enlace(e):
    canvas.itemconfig(enlace, fill="#adb5bd")
    ventana.config(cursor="")


canvas.tag_bind(enlace, "<Enter>", al_entrar_enlace)
canvas.tag_bind(enlace, "<Leave>", al_salir_enlace)

entry_usuario.focus_set()
ventana.mainloop()