# utils/impresion_reportes.py
import os
import subprocess
import sys
from datetime import datetime
import tkinter as tk

try:
    import win32print
    WIN32PRINT_DISPONIBLE = True
except ImportError:
    WIN32PRINT_DISPONIBLE = False

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    REPORTLAB_DISPONIBLE = True
except ImportError:
    REPORTLAB_DISPONIBLE = False


class GeneradorReportes:

    @staticmethod
    def _obtener_impresora_80mm(nombre_impresora=None):
        """Obtiene la impresora indicada, la predeterminada de Windows o la primera disponible."""
        if nombre_impresora:
            return nombre_impresora

        if not WIN32PRINT_DISPONIBLE:
            return None

        try:
            predeterminada = win32print.GetDefaultPrinter()
            if predeterminada:
                return predeterminada
        except Exception:
            pass

        try:
            impresoras = win32print.EnumPrinters(
                win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
            )
            if impresoras:
                return impresoras[0][2]
        except Exception:
            pass

        return None

    @staticmethod
    def generar_pdf_a4(titulo, jornada, datos_tabla, columnas, total, ruta_guardado):
        """Genera un archivo PDF en formato A4 profesional (para Resumen o Detalle)."""
        if not REPORTLAB_DISPONIBLE:
            return False, "La librería 'reportlab' no está instalada. Ejecuta: pip install reportlab"

        try:
            doc = SimpleDocTemplate(
                ruta_guardado,
                pagesize=A4,
                rightMargin=20,
                leftMargin=20,
                topMargin=25,
                bottomMargin=25,
            )
            elements = []
            styles = getSampleStyleSheet()

            elements.append(Paragraph(f"<b>TICKETSJETS - {titulo.upper()}</b>", styles["Title"]))
            elements.append(
                Paragraph(
                    f"<b>Jornada:</b> {jornada} | <b>Fecha Reporte:</b> {datetime.now().strftime('%d/%m/%Y %H:%M')}",
                    styles["Normal"],
                )
            )
            elements.append(Spacer(1, 12))

            content = [columnas]
            for row in datos_tabla:
                content.append([str(cell) for cell in row])

            t = Table(content, repeatRows=1)
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#212529")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
                        ("TOPPADDING", (0, 0), (-1, -1), 4),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#F8F9FA")),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DEE2E6")),
                    ]
                )
            )
            elements.append(t)
            elements.append(Spacer(1, 12))

            total_val = float(total or 0.0)
            elements.append(Paragraph(f"<b>TOTAL RECAUDADO: ${total_val:,.2f}</b>", styles["Heading2"]))

            doc.build(elements)
            return True, "PDF A4 generado correctamente."
        except Exception as e:
            return False, f"Error generando PDF: {e}"

    @staticmethod
    def generar_ticket_resumen_cajas(jornada_nombre, resumen_cajas, total_general, detallado=False):
        """
        Genera el ticket térmico de 80mm con desglose por cada caja.
        Si detallado=False genera el formato resumido; si detallado=True incluye detalle de productos.
        """
        ANCHO = 42
        DOBLE_LINEA = "=" * ANCHO
        LINEA = "-" * ANCHO
        titulo_ticket = "DETALLE RECAUDACION CAJAS" if detallado else "RESUMEN RECAUDACION CAJAS"

        lineas = [
            "TicketJets".center(ANCHO),
            titulo_ticket.center(ANCHO),
            DOBLE_LINEA,
            f"Jornada : {str(jornada_nombre)[:31]}",
            f"Fecha   : {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            DOBLE_LINEA,
        ]

        for caja in resumen_cajas or []:
            nombre_caja = str(caja.get("caja", "Caja N/A"))
            operador = str(caja.get("operador", "Sin Asignar"))
            cant_prods = int(caja.get("cant_productos", 0) or 0)
            desglose_pagos = caja.get("pagos", {})
            total_caja = float(caja.get("total_caja", 0.0) or 0.0)

            lineas.append(f"CAJA    : {nombre_caja.upper()[:31]}")
            lineas.append(f"Operador: {operador[:31]}")
            lineas.append(f"Prod. Vendidos: {cant_prods}")

            if detallado:
                productos_caja = caja.get("productos", [])
                if productos_caja:
                    lineas.append(LINEA)
                    lineas.append("  Detalle Productos:")
                    for prod in productos_caja:
                        p_nom = str(prod.get("producto", "Item"))[:22]
                        p_cant = int(prod.get("cantidad", 0) or 0)
                        p_sub = float(prod.get("total_producto", prod.get("subtotal", 0.0)) or 0.0)
                        lineas.append(f"    {p_cant}x {p_nom:<22} ${p_sub:>9,.2f}")

            lineas.append(LINEA)
            lineas.append("  Medios de Pago:")

            if desglose_pagos:
                for modo, importe in desglose_pagos.items():
                    val = float(importe or 0.0)
                    lineas.append(f"    - {str(modo)[:19]:<19}: ${val:>12,.2f}")
            else:
                lineas.append("    (Sin movimientos)")

            lineas.append(f"  TOTAL CAJA{'':<13}: ${total_caja:>12,.2f}")
            lineas.append(LINEA)

        total_gen_val = float(total_general or 0.0)
        lineas.append(DOBLE_LINEA)
        lineas.append(f"TOTAL GENERAL: ${total_gen_val:>25,.2f}")
        lineas.append(DOBLE_LINEA)
        lineas.extend(["", "", "", "", ""])

        return "\n".join(lineas) + "\n"

    @staticmethod
    def imprimir_ticket_80mm_directo(texto_ticket, nombre_impresora=None):
        """
        Envía el ticket de 80mm directamente a la impresora térmica en modo RAW
        con comandos ESC/POS de avance y corte automático.
        """
        if not texto_ticket or not str(texto_ticket).strip():
            return False, "No hay contenido de reporte para imprimir."

        INICIALIZAR = b"\x1b\x40"
        AVANZAR_PAPEL = b"\x1b\x64\x05"
        CORTE_PARCIAL = b"\x1d\x56\x01"

        if sys.platform == "win32":
            if not WIN32PRINT_DISPONIBLE:
                return False, "El módulo 'win32print' (pywin32) no está disponible."

            printer_name = GeneradorReportes._obtener_impresora_80mm(nombre_impresora)
            if not printer_name:
                return False, "No se encontró ninguna impresora térmica instalada."

            hprinter = None
            try:
                hprinter = win32print.OpenPrinter(printer_name)
                win32print.StartDocPrinter(hprinter, 1, ("Reporte_Cajas_80mm", None, "RAW"))
                try:
                    win32print.StartPagePrinter(hprinter)
                    win32print.WritePrinter(hprinter, INICIALIZAR)
                    win32print.WritePrinter(
                        hprinter, str(texto_ticket).encode("cp850", errors="replace")
                    )
                    win32print.WritePrinter(hprinter, AVANZAR_PAPEL)
                    win32print.WritePrinter(hprinter, CORTE_PARCIAL)
                finally:
                    win32print.EndPagePrinter(hprinter)
                win32print.EndDocPrinter(hprinter)
                return True, f"Reporte enviado correctamente a '{printer_name}'."
            except Exception as e:
                return False, f"Error al imprimir en '{printer_name}': {e}"
            finally:
                if hprinter is not None:
                    try:
                        win32print.ClosePrinter(hprinter)
                    except Exception:
                        pass
        else:
            try:
                process = subprocess.Popen(["lpr", "-o", "raw"], stdin=subprocess.PIPE)
                datos_bytes = (
                    INICIALIZAR
                    + str(texto_ticket).encode("cp850", errors="replace")
                    + AVANZAR_PAPEL
                    + CORTE_PARCIAL
                )
                _, _ = process.communicate(datos_bytes)
                if process.returncode != 0:
                    return False, f"La cola de impresión devolvió código {process.returncode}."
                return True, "Reporte enviado al sistema de impresión."
            except Exception as e:
                return False, f"Error al imprimir: {e}"

    @staticmethod
    def imprimir_con_dialogo(contenido_o_archivo, es_pdf=False, nombre_impresora=None):
        """
        Imprime PDF con el visor/spooler o envía tickets de 80mm directamente
        en modo RAW a la impresora térmica configurada.
        """
        try:
            if es_pdf:
                if sys.platform == "win32":
                    import win32api
                    win32api.ShellExecute(0, "print", contenido_o_archivo, None, ".", 0)
                    return True, "PDF enviado al servicio de impresión."
                else:
                    os.system(f"lpr '{contenido_o_archivo}'")
                    return True, "PDF enviado al sistema de impresión."

            return GeneradorReportes.imprimir_ticket_80mm_directo(
                contenido_o_archivo,
                nombre_impresora=nombre_impresora,
            )
        except Exception as e:
            return False, f"Error al imprimir: {e}"

    @staticmethod
    def abrir_modal_dos_opciones(
        parent,
        titulo_ventana,
        encabezado,
        texto_btn_1,
        callback_1,
        texto_btn_2,
        callback_2,
    ):
        """Abre un modal pequeño centrado con dos botones de acción."""
        modal = tk.Toplevel(parent)
        modal.title(titulo_ventana)
        modal.geometry("360x210")
        modal.configure(bg="#11111b")
        modal.resizable(False, False)
        modal.transient(parent)
        modal.grab_set()

        modal.update_idletasks()
        x = (modal.winfo_screenwidth() // 2) - (360 // 2)
        y = (modal.winfo_screenheight() // 2) - (210 // 2)
        modal.geometry(f"+{x}+{y}")

        tk.Label(
            modal,
            text=encabezado,
            font=("Segoe UI", 11, "bold"),
            fg="#f8f9fa",
            bg="#11111b",
            pady=14,
        ).pack(fill="x")

        contenedor = tk.Frame(modal, bg="#11111b", padx=25)
        contenedor.pack(fill="both", expand=True)

        def ejecutar_y_cerrar(fn):
            modal.destroy()
            if callable(fn):
                fn()

        tk.Button(
            contenedor,
            text=texto_btn_1,
            font=("Segoe UI", 10, "bold"),
            bg="#0d6efd",
            fg="white",
            activebackground="#0b5ed7",
            activeforeground="white",
            bd=0,
            pady=10,
            cursor="hand2",
            command=lambda: ejecutar_y_cerrar(callback_1),
        ).pack(fill="x", pady=(0, 10))

        tk.Button(
            contenedor,
            text=texto_btn_2,
            font=("Segoe UI", 10, "bold"),
            bg="#198754",
            fg="white",
            activebackground="#157347",
            activeforeground="white",
            bd=0,
            pady=10,
            cursor="hand2",
            command=lambda: ejecutar_y_cerrar(callback_2),
        ).pack(fill="x")