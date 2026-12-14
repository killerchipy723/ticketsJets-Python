# views/vista_monitoreo_jornadas.py
import tkinter as tk
from tkinter import messagebox, ttk
from database.monitoreo_db import finalizar_jornada_activa, obtener_datos_monitoreo

# Constantes de Color y Estilo
COLOR_MAIN_BG = "#0f0f17"
COLOR_CARD_BG = "#181825"
COLOR_CARD_SELECTED_BG = "#1b2838"
COLOR_CARD_BORDER = "#313244"
COLOR_SELECTED_BORDER = "#009ef7"
COLOR_SUMMARY_BG = "#151521"
TEXT_LIGHT = "#f8f9fa"
TEXT_MUTED = "#a6adc8"
COLOR_SUCCESS = "#2ea043"
COLOR_ACCENT_BLUE = "#38bdf8"
COLOR_INACTIVE = "#313244"
COLOR_DANGER = "#da3633"


def _formatear_moneda_ar(monto) -> str:
    try:
        valor = float(monto or 0.0)
    except (TypeError, ValueError):
        valor = 0.0
    fmt = f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"$ {fmt}"


class VistaMonitoreoJornadas(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=COLOR_MAIN_BG)

        # Variables de estado
        self.jornada_actual = None
        self.bucle_monitoreo_id = None
        self.cajas_cache = []
        self.cajas_seleccionadas = set()

        self._crear_encabezado()
        self._crear_panel_totales_inferior()
        self._crear_contenedor_cards()

        # Iniciamos la carga dinámica de datos
        self.cargar_datos_dinamicos()

        # Limpieza al cerrar/destruir el widget para evitar fugas de timers
        self.bind("<Destroy>", self._al_destruir)

    @staticmethod
    def _clave_caja(datos_caja) -> str:
        if "idpunto" in datos_caja and datos_caja["idpunto"] is not None:
            return f"id_{datos_caja['idpunto']}"
        return f"nom_{datos_caja.get('nombre', '')}"

    def _crear_encabezado(self):
        """Encabezado superior compacto."""
        frame_header = tk.Frame(self, bg=COLOR_MAIN_BG)
        frame_header.pack(fill="x", padx=15, pady=(10, 10))

        f_info = tk.Frame(frame_header, bg=COLOR_MAIN_BG)
        f_info.pack(side="left")

        lbl_icon = tk.Label(
            f_info,
            text="📡",
            font=("Segoe UI", 13),
            fg=TEXT_LIGHT,
            bg=COLOR_MAIN_BG,
        )
        lbl_icon.pack(side="left", padx=(0, 6))

        lbl_titulo = tk.Label(
            f_info,
            text="Monitoreo de Jornada Activa",
            font=("Segoe UI", 13, "bold"),
            fg=TEXT_LIGHT,
            bg=COLOR_MAIN_BG,
        )
        lbl_titulo.pack(anchor="w")

        self.lbl_subtitulo = tk.Label(
            f_info,
            text="Buscando jornada activa...",
            font=("Segoe UI", 8),
            fg=COLOR_SUCCESS,
            bg=COLOR_MAIN_BG,
        )
        self.lbl_subtitulo.pack(anchor="w")

        f_acciones = tk.Frame(frame_header, bg=COLOR_MAIN_BG)
        f_acciones.pack(side="right")

        self.btn_limpiar_sel = tk.Button(
            f_acciones,
            text="Limpiar selección",
            font=("Segoe UI", 8, "bold"),
            bg=COLOR_INACTIVE,
            fg=TEXT_LIGHT,
            bd=0,
            cursor="hand2",
            padx=10,
            pady=4,
            command=self.limpiar_seleccion_cajas,
        )
        self.btn_limpiar_sel.pack(side="left", padx=(0, 8))

        self.btn_finalizar = tk.Button(
            f_acciones,
            text="⛔ Finalizar Jornada",
            font=("Segoe UI", 8, "bold"),
            bg=COLOR_DANGER,
            fg="white",
            bd=0,
            cursor="hand2",
            padx=10,
            pady=4,
            command=self.confirmar_finalizar_jornada,
        )
        self.btn_finalizar.pack(side="left")

    def _crear_panel_totales_inferior(self):
        """Panel inferior destacado con recaudación total de la jornada y cajas seleccionadas."""
        panel_inferior = tk.Frame(
            self,
            bg=COLOR_SUMMARY_BG,
            highlightbackground=COLOR_CARD_BORDER,
            highlightthickness=1,
            padx=18,
            pady=12,
        )
        panel_inferior.pack(fill="x", side="bottom", padx=15, pady=(8, 12))

        # Izquierda: Recaudación Total de todas las cajas de la jornada
        f_total_jornada = tk.Frame(panel_inferior, bg=COLOR_SUMMARY_BG)
        f_total_jornada.pack(side="left", fill="x", expand=True)

        tk.Label(
            f_total_jornada,
            text="RECAUDACIÓN TOTAL JORNADA (TODAS LAS CAJAS)",
            font=("Segoe UI", 9, "bold"),
            fg=TEXT_MUTED,
            bg=COLOR_SUMMARY_BG,
            anchor="w",
        ).pack(anchor="w")

        self.lbl_total_jornada = tk.Label(
            f_total_jornada,
            text="$ 0,00",
            font=("Segoe UI", 22, "bold"),
            fg=COLOR_SUCCESS,
            bg=COLOR_SUMMARY_BG,
            anchor="w",
        )
        self.lbl_total_jornada.pack(anchor="w")

        # Separador vertical sutil
        tk.Frame(panel_inferior, bg=COLOR_CARD_BORDER, width=2).pack(
            side="left", fill="y", padx=18
        )

        # Derecha: Recaudación por cajas seleccionadas
        f_total_seleccion = tk.Frame(panel_inferior, bg=COLOR_SUMMARY_BG)
        f_total_seleccion.pack(side="right", fill="x", expand=True)

        self.lbl_titulo_seleccion = tk.Label(
            f_total_seleccion,
            text="RECAUDACIÓN CAJAS SELECCIONADAS (0 cajas)",
            font=("Segoe UI", 9, "bold"),
            fg=TEXT_MUTED,
            bg=COLOR_SUMMARY_BG,
            anchor="e",
        )
        self.lbl_titulo_seleccion.pack(anchor="e")

        self.lbl_total_seleccion = tk.Label(
            f_total_seleccion,
            text="$ 0,00",
            font=("Segoe UI", 22, "bold"),
            fg=COLOR_ACCENT_BLUE,
            bg=COLOR_SUMMARY_BG,
            anchor="e",
        )
        self.lbl_total_seleccion.pack(anchor="e")

        self.lbl_detalle_seleccion = tk.Label(
            f_total_seleccion,
            text="Haz clic en las tarjetas de cajas para sumar su recaudación",
            font=("Segoe UI", 8, "italic"),
            fg=TEXT_MUTED,
            bg=COLOR_SUMMARY_BG,
            anchor="e",
        )
        self.lbl_detalle_seleccion.pack(anchor="e")

    def _crear_contenedor_cards(self):
        """Área scrolleable donde se dibujan las tarjetas de las cajas."""
        canvas = tk.Canvas(self, bg=COLOR_MAIN_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)

        self.f_cards_grid = tk.Frame(canvas, bg=COLOR_MAIN_BG)
        id_win = canvas.create_window((0, 0), window=self.f_cards_grid, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        def _on_canvas_configure(event):
            canvas.itemconfig(id_win, width=event.width)

        def _on_frame_configure(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        canvas.bind("<Configure>", _on_canvas_configure)
        self.f_cards_grid.bind("<Configure>", _on_frame_configure)
        canvas.pack(side="left", fill="both", expand=True, padx=15)
        scrollbar.pack(side="right", fill="y")

        self.f_cards_grid.columnconfigure((0, 1, 2, 3, 4, 5), weight=1)

    def _recalcular_totales_ui(self):
        """Actualiza los montos grandes inferiores de jornada total y cajas seleccionadas."""
        if not self.jornada_actual:
            self.lbl_total_jornada.config(text="$ 0,00")
            self.lbl_titulo_seleccion.config(
                text="RECAUDACIÓN CAJAS SELECCIONADAS (0 cajas)"
            )
            self.lbl_total_seleccion.config(text="$ 0,00")
            self.lbl_detalle_seleccion.config(text="Sin jornada activa")
            return

        total_jornada = 0.0
        total_seleccion = 0.0
        nombres_seleccionados = []

        claves_validas = set()
        for caja in self.cajas_cache:
            clave = self._clave_caja(caja)
            claves_validas.add(clave)
            recaudacion = float(caja.get("recaudacion") or 0.0)
            total_jornada += recaudacion

            if clave in self.cajas_seleccionadas:
                total_seleccion += recaudacion
                nombres_seleccionados.append(caja.get("nombre", "Caja"))

        # Limpiar claves que ya no existan en la lista actual
        self.cajas_seleccionadas &= claves_validas

        self.lbl_total_jornada.config(text=_formatear_moneda_ar(total_jornada))
        cant_sel = len(self.cajas_seleccionadas)
        self.lbl_titulo_seleccion.config(
            text=f"RECAUDACIÓN CAJAS SELECCIONADAS ({cant_sel} {'caja' if cant_sel == 1 else 'cajas'})"
        )
        self.lbl_total_seleccion.config(text=_formatear_moneda_ar(total_seleccion))

        if nombres_seleccionados:
            resumen = ", ".join(nombres_seleccionados)
            if len(resumen) > 85:
                resumen = resumen[:82] + "..."
            self.lbl_detalle_seleccion.config(
                text=f"Seleccionadas: {resumen}", fg=TEXT_LIGHT
            )
        else:
            self.lbl_detalle_seleccion.config(
                text="Haz clic en las tarjetas de cajas para sumar su recaudación",
                fg=TEXT_MUTED,
            )

    def alternar_seleccion_caja(self, clave_caja: str):
        """Selecciona o deselecciona una tarjeta de caja y actualiza el total inferior."""
        if clave_caja in self.cajas_seleccionadas:
            self.cajas_seleccionadas.remove(clave_caja)
        else:
            self.cajas_seleccionadas.add(clave_caja)

        self.cargar_datos_dinamicos(programar_siguiente=False)

    def limpiar_seleccion_cajas(self):
        """Limpia todas las cajas seleccionadas."""
        if not self.cajas_seleccionadas:
            return
        self.cajas_seleccionadas.clear()
        self.cargar_datos_dinamicos(programar_siguiente=False)

    def cargar_datos_dinamicos(self, programar_siguiente: bool = True):
        """Consulta la BD y dibuja las tarjetas. Se re-ejecuta cada 5 segundos."""
        if programar_siguiente and self.bucle_monitoreo_id:
            self.after_cancel(self.bucle_monitoreo_id)
            self.bucle_monitoreo_id = None

        jornada, cajas = obtener_datos_monitoreo()
        self.cajas_cache = cajas or []

        # Limpiar tarjetas anteriores
        for widget in self.f_cards_grid.winfo_children():
            widget.destroy()

        if not jornada:
            self.lbl_subtitulo.config(
                text="No hay ninguna jornada activa en este momento",
                fg=COLOR_DANGER,
            )
            self.btn_finalizar.config(state="disabled", bg=COLOR_INACTIVE)
            self.jornada_actual = None
        else:
            self.jornada_actual = jornada
            self.lbl_subtitulo.config(
                text=f"Jornada en curso: {jornada['nombre']}", fg=COLOR_SUCCESS
            )
            self.btn_finalizar.config(state="normal", bg=COLOR_DANGER)

            row = 0
            col = 0
            for caja in self.cajas_cache:
                self._crear_card_caja(self.f_cards_grid, caja, row, col)
                col += 1
                if col > 5:  # 6 tarjetas por fila
                    col = 0
                    row += 1

        self._recalcular_totales_ui()

        if programar_siguiente:
            self.bucle_monitoreo_id = self.after(5000, self.cargar_datos_dinamicos)

    def _enlazar_clic_recursivo(self, widget, clave_caja: str):
        widget.bind(
            "<Button-1>",
            lambda _e, c=clave_caja: self.alternar_seleccion_caja(c),
        )
        for hijo in widget.winfo_children():
            self._enlazar_clic_recursivo(hijo, clave_caja)

    def _crear_card_caja(self, parent, datos_caja, row, col):
        """Dibuja una tarjeta (Card) individual seleccionable."""
        clave = self._clave_caja(datos_caja)
        seleccionada = clave in self.cajas_seleccionadas
        es_activa = bool(datos_caja.get("activa"))

        if seleccionada:
            bg_card = COLOR_CARD_SELECTED_BG
            color_borde = COLOR_SELECTED_BORDER
            grosor_borde = 2
        else:
            bg_card = COLOR_CARD_BG
            color_borde = COLOR_SUCCESS if es_activa else COLOR_CARD_BORDER
            grosor_borde = 1

        card = tk.Frame(
            parent,
            bg=bg_card,
            highlightbackground=color_borde,
            highlightthickness=grosor_borde,
            padx=8,
            pady=8,
            cursor="hand2",
        )
        card.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")

        f_top = tk.Frame(card, bg=bg_card)
        f_top.pack(fill="x")

        tk.Label(
            f_top, text="🖥️", font=("Segoe UI", 10), bg=bg_card
        ).pack(side="left", padx=(0, 2))
        tk.Label(
            f_top,
            text=datos_caja["nombre"],
            font=("Segoe UI", 8, "bold"),
            fg=TEXT_LIGHT,
            bg=bg_card,
        ).pack(side="left")

        txt_estado = "ACTIVA" if es_activa else "INACTIVA"
        bg_badge = COLOR_SUCCESS if es_activa else COLOR_INACTIVE

        f_badges = tk.Frame(card, bg=bg_card)
        f_badges.pack(fill="x", pady=(2, 4))

        tk.Label(
            f_badges,
            text=txt_estado,
            font=("Segoe UI", 6, "bold"),
            fg="white",
            bg=bg_badge,
            padx=3,
            pady=1,
        ).pack(side="left")

        if seleccionada:
            tk.Label(
                f_badges,
                text="✓ SEL",
                font=("Segoe UI", 6, "bold"),
                fg="white",
                bg=COLOR_SELECTED_BORDER,
                padx=4,
                pady=1,
            ).pack(side="right")

        tk.Frame(card, bg=COLOR_CARD_BORDER, height=1).pack(
            fill="x", pady=(0, 4)
        )

        if es_activa:
            monto_fmt = _formatear_moneda_ar(datos_caja.get("recaudacion", 0.0))

            tk.Label(
                card,
                text=f"👤 {datos_caja['operador']}",
                font=("Segoe UI", 7),
                fg=TEXT_LIGHT,
                bg=bg_card,
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                card,
                text="Parcial:",
                font=("Segoe UI", 7),
                fg=TEXT_MUTED,
                bg=bg_card,
                anchor="w",
            ).pack(fill="x", pady=(2, 0))
            tk.Label(
                card,
                text=monto_fmt,
                font=("Segoe UI", 9, "bold"),
                fg=COLOR_SUCCESS,
                bg=bg_card,
                anchor="w",
            ).pack(fill="x")
        else:
            tk.Label(
                card,
                text="Sin asignar",
                font=("Segoe UI", 7, "italic"),
                fg=TEXT_MUTED,
                bg=bg_card,
                anchor="w",
            ).pack(fill="x", pady=(6, 6))

        self._enlazar_clic_recursivo(card, clave)

    def confirmar_finalizar_jornada(self):
        """Confirmación antes de dar por cerrada la jornada."""
        if not self.jornada_actual:
            return

        respuesta = messagebox.askyesno(
            "Finalizar Jornada",
            f"¿Está seguro de que desea finalizar la jornada '{self.jornada_actual['nombre']}'?\n\nNo se podrán realizar más ventas en las cajas hasta abrir una nueva.",
            icon="warning",
        )

        if respuesta:
            exito = finalizar_jornada_activa(self.jornada_actual["idjornada"])
            if exito:
                messagebox.showinfo(
                    "Éxito", "La jornada ha sido finalizada correctamente."
                )
                self.cajas_seleccionadas.clear()
                self.cargar_datos_dinamicos()
            else:
                messagebox.showerror(
                    "Error",
                    "Ocurrió un problema al intentar finalizar la jornada.",
                )

    def _al_destruir(self, event):
        """Limpia el timer de polling si la pantalla se cierra para evitar consumo en segundo plano."""
        if event.widget is self and self.bucle_monitoreo_id:
            self.after_cancel(self.bucle_monitoreo_id)
            self.bucle_monitoreo_id = None