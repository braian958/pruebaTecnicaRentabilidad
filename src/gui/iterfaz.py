import sys
import threading
import queue
import traceback
import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import os
from pathlib import Path
from tkinter import messagebox


# ======================================================================
# Paleta de colores y fuentes centralizadas
# ======================================================================
class Tema:
    FONDO = "#0F1B2B"          # azul noche (fondo general)
    FONDO_PANEL = "#16243A"    # panel superior
    FONDO_CONSOLA = "#0B1220"  # consola
    TEXTO_CONSOLA = "#3DDC97"  # verde menta
    ACENTO = "#2E86AB"         # azul acento
    ACENTO_HOVER = "#256E8A"
    VERDE = "#2E7D32"
    VERDE_HOVER = "#256428"
    AZUL = "#1565C0"
    AZUL_HOVER = "#0F4C9C"
    GRIS_TEXTO = "#9AA7B8"
    BLANCO = "#F2F5F9"
    ROJO = "#C62828"
    NARANJA = "#F39C12"

    FUENTE_TITULO = ("Segoe UI", 18, "bold")
    FUENTE_SUBTITULO = ("Segoe UI", 10)
    FUENTE_BOTON = ("Segoe UI", 11, "bold")
    FUENTE_LABEL = ("Segoe UI", 10, "bold")
    FUENTE_CONSOLA = ("Consolas", 10)


class ConsoleRedirector:

    def __init__(self, output_queue: queue.Queue):
        self.output_queue = output_queue

    def write(self, text):
        if text:
            self.output_queue.put(text)

    def flush(self):
        # Requerido por la interfaz de stream de Python
        pass


class ReconciliacionGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Reconciliación de Pagos")
        self.root.geometry("860x600")
        self.root.minsize(760, 520)
        self.root.configure(bg=Tema.FONDO)

        self._configurar_estilos_ttk()

        # ------------------------------------------------------------
        # Encabezado / mensaje de bienvenida
        # ------------------------------------------------------------
        header_frame = tk.Frame(root, bg=Tema.FONDO_PANEL)
        header_frame.pack(fill=tk.X)

        header_inner = tk.Frame(header_frame, bg=Tema.FONDO_PANEL)
        header_inner.pack(fill=tk.X, padx=20, pady=(16, 14))

        tk.Label(
            header_inner,
            text="💳  Reconciliación de Pagos",
            font=Tema.FUENTE_TITULO,
            bg=Tema.FONDO_PANEL,
            fg=Tema.BLANCO,
        ).pack(anchor="w")

        tk.Label(
            header_inner,
            text="¡Bienvenido/a! Presiona \"Ejecutar\" para iniciar el proceso de conciliación de transacciones.",
            font=Tema.FUENTE_SUBTITULO,
            bg=Tema.FONDO_PANEL,
            fg=Tema.GRIS_TEXTO,
        ).pack(anchor="w", pady=(4, 0))

        separador = tk.Frame(root, bg=Tema.ACENTO, height=2)
        separador.pack(fill=tk.X)

        # ------------------------------------------------------------
        # Barra de controles
        # ------------------------------------------------------------
        top_frame = tk.Frame(root, bg=Tema.FONDO)
        top_frame.pack(fill=tk.X, padx=20, pady=16)

        self.btn_ejecutar = tk.Button(
            top_frame,
            text="▶  Ejecutar",
            command=self.on_ejecutar,
            bg=Tema.VERDE,
            fg="white",
            activebackground=Tema.VERDE_HOVER,
            activeforeground="white",
            font=Tema.FUENTE_BOTON,
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
            padx=24,
            pady=10,
        )
        self.btn_ejecutar.pack(side=tk.LEFT)
        self._agregar_hover(self.btn_ejecutar, Tema.VERDE, Tema.VERDE_HOVER)

        estado_frame = tk.Frame(top_frame, bg=Tema.FONDO)
        estado_frame.pack(side=tk.LEFT, padx=20)

        self.status_dot = tk.Label(
            estado_frame, text="●", font=("Segoe UI", 12), bg=Tema.FONDO, fg=Tema.GRIS_TEXTO
        )
        self.status_dot.pack(side=tk.LEFT)

        self.status_label = tk.Label(
            estado_frame,
            text=" Listo",
            font=Tema.FUENTE_LABEL,
            bg=Tema.FONDO,
            fg=Tema.GRIS_TEXTO,
        )
        self.status_label.pack(side=tk.LEFT)

        # ------------------------------------------------------------
        # Consola (widget de texto)
        # ------------------------------------------------------------
        console_frame = tk.Frame(root, bg=Tema.FONDO)
        console_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))

        tk.Label(
            console_frame,
            text="🖥  Consola",
            anchor="w",
            font=Tema.FUENTE_LABEL,
            bg=Tema.FONDO,
            fg=Tema.BLANCO,
        ).pack(fill=tk.X, pady=(0, 6))

        consola_borde = tk.Frame(console_frame, bg=Tema.ACENTO, bd=0)
        consola_borde.pack(fill=tk.BOTH, expand=True)

        self.console = scrolledtext.ScrolledText(
            consola_borde,
            bg=Tema.FONDO_CONSOLA,
            fg=Tema.TEXTO_CONSOLA,
            insertbackground="white",
            font=Tema.FUENTE_CONSOLA,
            wrap=tk.WORD,
            state=tk.DISABLED,
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=10,
        )
        self.console.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        # Mensaje de bienvenida inicial en la consola
        self._mensaje_bienvenida_consola()

        # --- Redirección de stdout/stderr ---
        self.output_queue = queue.Queue()
        self._original_stdout = sys.stdout
        self._original_stderr = sys.stderr
        redirector = ConsoleRedirector(self.output_queue)
        sys.stdout = redirector
        sys.stderr = redirector

        # Empezamos a revisar la cola periódicamente
        self.root.after(100, self.procesar_cola)

        # Restaurar stdout/stderr al cerrar la ventana
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    # ----------------------------------------------------------------
    def _configurar_estilos_ttk(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

    def _agregar_hover(self, widget, color_normal, color_hover):
        widget.bind("<Enter>", lambda e: widget.configure(bg=color_hover))
        widget.bind("<Leave>", lambda e: widget.configure(bg=color_normal))

    def _mensaje_bienvenida_consola(self):
        self.console.configure(state=tk.NORMAL)
        self.console.insert(
            tk.END,
            "══════════════════════════════════════════════════════════\n"
            "  Bienvenido al sistema de Reconciliación de Pagos\n"
            "  Todo listo para comenzar. Presiona \"Ejecutar\" cuando quieras.\n"
            "══════════════════════════════════════════════════════════\n\n",
        )
        self.console.configure(state=tk.DISABLED)

    # ----------------------------------------------------------------
    def _log(self, text):
        """Escribe texto directo en el widget (uso interno de la GUI)."""
        self.console.configure(state=tk.NORMAL)
        self.console.insert(tk.END, text)
        self.console.see(tk.END)
        self.console.configure(state=tk.DISABLED)

    def procesar_cola(self):

        try:
            while True:
                text = self.output_queue.get_nowait()
                self._log(text)
        except queue.Empty:
            pass
        finally:
            self.root.after(100, self.procesar_cola)

    # ----------------------------------------------------------------
    def on_ejecutar(self):
        self.btn_ejecutar.configure(state=tk.DISABLED)
        self.status_label.configure(text=" Ejecutando...", fg=Tema.NARANJA)
        self.status_dot.configure(fg=Tema.NARANJA)
        self._log("\n" + "=" * 60 + "\n")
        self._log("Iniciando ejecución de reconciliar()...\n")
        self._log("=" * 60 + "\n")

        hilo = threading.Thread(target=self._ejecutar_reconciliar, daemon=True)
        hilo.start()

    def _ejecutar_reconciliar(self):
        try:
            from src.exporters.archivo import archivo
            archivo()
            self.output_queue.put("\n✔ Ejecución finalizada correctamente.\n")
            self.root.after(0, lambda: self.status_label.configure(
                text=" Finalizado", fg=Tema.VERDE))
            self.root.after(0, lambda: self.status_dot.configure(fg=Tema.VERDE))
            self.root.after(0, self.mostrar_popup_finalizado)
        except ImportError as e:
            self.output_queue.put(f"\n✘ No se pudo importar 'reconciliar': {e}\n")
            self.output_queue.put(
                "Verifica que main.py esté en la raíz del proyecto y que "
                "exista src/services/detectorFraude.py\n"
            )
            self.root.after(0, lambda: self.status_label.configure(
                text=" Error", fg=Tema.ROJO))
            self.root.after(0, lambda: self.status_dot.configure(fg=Tema.ROJO))
        except Exception:
            self.output_queue.put("\n✘ Ocurrió un error durante la ejecución:\n")
            self.output_queue.put(traceback.format_exc())
            self.root.after(0, lambda: self.status_label.configure(
                text=" Error", fg=Tema.ROJO))
            self.root.after(0, lambda: self.status_dot.configure(fg=Tema.ROJO))
        finally:
            self.root.after(0, lambda: self.btn_ejecutar.configure(state=tk.NORMAL))

    # ----------------------------------------------------------------
    def mostrar_popup_finalizado(self):
        """Popup que aparece cuando reconciliar() termina con éxito."""
        popup = tk.Toplevel(self.root)
        popup.title("Proceso finalizado")
        popup.geometry("360x180")
        popup.resizable(False, False)
        popup.configure(bg=Tema.FONDO)
        popup.grab_set()  # modal: bloquea la ventana principal hasta cerrarlo

        tk.Label(
            popup,
            text="✔",
            font=("Segoe UI", 22, "bold"),
            bg=Tema.FONDO,
            fg=Tema.VERDE,
        ).pack(pady=(18, 0))

        tk.Label(
            popup,
            text="Ejecución terminada",
            font=("Segoe UI", 13, "bold"),
            bg=Tema.FONDO,
            fg=Tema.BLANCO,
        ).pack(pady=(4, 14))

        botones_frame = tk.Frame(popup, bg=Tema.FONDO)
        botones_frame.pack(pady=6)

        btn_visualizar = tk.Button(
            botones_frame,
            text="Visualizar datos",
            command=lambda: self.abrir_visualizacion_datos(popup),
            bg=Tema.AZUL,
            fg="white",
            activebackground=Tema.AZUL_HOVER,
            activeforeground="white",
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
            font=Tema.FUENTE_LABEL,
            padx=14,
            pady=7,
        )
        btn_visualizar.pack(side=tk.LEFT, padx=6)
        self._agregar_hover(btn_visualizar, Tema.AZUL, Tema.AZUL_HOVER)

        btn_cerrar = tk.Button(
            botones_frame,
            text="Cerrar",
            command=popup.destroy,
            bg=Tema.FONDO_PANEL,
            fg=Tema.BLANCO,
            activebackground=Tema.ACENTO,
            activeforeground="white",
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
            font=Tema.FUENTE_LABEL,
            padx=14,
            pady=7,
        )
        btn_cerrar.pack(side=tk.LEFT, padx=6)
        self._agregar_hover(btn_cerrar, Tema.FONDO_PANEL, Tema.ACENTO)

    def abrir_visualizacion_datos(self, popup_padre=None):
        from src.services.calculosInterfaz import montos
        import tkinter as tk

        if popup_padre is not None:
            popup_padre.destroy()

        (
        reconciliados,
        total,
        porcentaje,
        cantidad_diferencias,
        total_diferencias
        ) = montos()

        ventana = tk.Toplevel(self.root)
        ventana.title("Visualización de datos")
        ventana.geometry("620x540")
        ventana.configure(bg=Tema.FONDO)

        tk.Label(
            ventana,
            text="📊  Visualización de datos",
            font=("Segoe UI", 15, "bold"),
            bg=Tema.FONDO,
            fg=Tema.BLANCO,
        ).pack(pady=18)

        tarjeta1 = tk.Frame(ventana, bg=Tema.FONDO_PANEL)
        tarjeta1.pack(fill=tk.X, padx=30, pady=(0, 16))

        # Reconciliación
        tk.Label(
            tarjeta1,
            text="Porcentaje de Reconciliación",
            font=Tema.FUENTE_LABEL,
            bg=Tema.FONDO_PANEL,
            fg=Tema.GRIS_TEXTO,
        ).pack(pady=(16, 4))

        tk.Label(
            tarjeta1,
            text=f"{porcentaje:.2f}%",
            font=("Segoe UI", 30, "bold"),
            bg=Tema.FONDO_PANEL,
            fg=Tema.VERDE,
        ).pack()

        tk.Label(
            tarjeta1,
            text="Registros Reconciliados",
            font=Tema.FUENTE_LABEL,
            bg=Tema.FONDO_PANEL,
            fg=Tema.GRIS_TEXTO,
        ).pack(pady=(14, 4))

        tk.Label(
            tarjeta1,
            text=f"{reconciliados:,} de {total:,}",
            font=("Segoe UI", 16),
            bg=Tema.FONDO_PANEL,
            fg=Tema.BLANCO,
        ).pack(pady=(0, 16))

        # Diferencias de monto
        tarjeta2 = tk.Frame(ventana, bg=Tema.FONDO_PANEL)
        tarjeta2.pack(fill=tk.X, padx=30, pady=(0, 20))

        tk.Label(
            tarjeta2,
            text="Diferencias de Monto",
            font=Tema.FUENTE_LABEL,
            bg=Tema.FONDO_PANEL,
            fg=Tema.GRIS_TEXTO,
        ).pack(pady=(16, 6))

        tk.Label(
            tarjeta2,
            text=f"Cantidad de diferencias: {cantidad_diferencias:,}",
            font=("Segoe UI", 11),
            bg=Tema.FONDO_PANEL,
            fg=Tema.BLANCO,
        ).pack()

        tk.Label(
            tarjeta2,
            text=f"Valor total de diferencias: ${total_diferencias:,.2f}",
            font=("Segoe UI", 11),
            bg=Tema.FONDO_PANEL,
            fg=Tema.BLANCO,
        ).pack(pady=(0, 16))

        def abrir_excel():

            ruta_excel = (
                Path(__file__).resolve().parents[2]
                / "salida"
                / "resultado_conciliacion.xlsx"
            )

            if ruta_excel.exists():

                os.startfile(str(ruta_excel))

            else:

                messagebox.showerror(

            "Error",

            f"No se encontró el archivo:\n{ruta_excel.resolve()}"

            )

        btn_abrir = tk.Button(
            ventana,
            text="📂  Abrir archivo de conciliación",
            font=Tema.FUENTE_BOTON,
            bg=Tema.VERDE,
            fg="white",
            activebackground=Tema.VERDE_HOVER,
            activeforeground="white",
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
            padx=16,
            pady=10,
            command=abrir_excel,
        )
        btn_abrir.pack(pady=10)
        self._agregar_hover(btn_abrir, Tema.VERDE, Tema.VERDE_HOVER)

    # ----------------------------------------------------------------
    def on_close(self):
        sys.stdout = self._original_stdout
        sys.stderr = self._original_stderr
        self.root.destroy()

def iniciar_gui():
    root = tk.Tk()
    ReconciliacionGUI(root)
    root.mainloop()