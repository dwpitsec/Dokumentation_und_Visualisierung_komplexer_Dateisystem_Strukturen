import os
import sqlite3
import tkinter as tk
from tkinter import messagebox, filedialog
import ttkbootstrap as tb
from ttkbootstrap.constants import *
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm


class DatabaseManager:
    def __init__(self, db_name="structure_explorer_pro.db"):
        self.conn = sqlite3.connect(db_name)
        self._create_table()

    def _create_table(self):
        cursor = self.conn.cursor()
        cursor.execute('''CREATE TABLE IF NOT EXISTS history
                          (
                              id        INTEGER PRIMARY KEY AUTOINCREMENT,
                              root_path TEXT,
                              timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                          )''')
        cursor.execute('''CREATE TABLE IF NOT EXISTS subfolders
                          (
                              id          INTEGER PRIMARY KEY AUTOINCREMENT,
                              history_id  INTEGER,
                              folder_name TEXT,
                              is_selected INTEGER
                          )''')
        self.conn.commit()

    def save_analysis(self, root_path, subfolder_data):
        cursor = self.conn.cursor()
        cursor.execute("INSERT INTO history (root_path) VALUES (?)", (root_path,))
        history_id = cursor.lastrowid
        for folder, selected in subfolder_data:
            cursor.execute("INSERT INTO subfolders (history_id, folder_name, is_selected) VALUES (?, ?, ?)",
                           (history_id, folder, 1 if selected else 0))
        self.conn.commit()


class DirectoryVisualizerApp(tb.Window):
    def __init__(self):
        super().__init__(themename="flatly")
        self.title("Enterprise Structure Architect Pro v1.4")
        self.geometry("1800x1100")

        self.db = DatabaseManager()
        self.folder_widgets = []  # Liste von Dicts: {'entry': entry, 'var': var, 'frame': frame}
        self.last_structure_data = []

        self._build_ui()

    def _build_ui(self):
        # --- Header ---
        header = tb.Frame(self, padding=20)
        header.pack(fill=X)
        tb.Label(header, text="System Structure Explorer Pro", font=("Segoe UI", 18, "bold")).pack(side=LEFT)

        # --- Hauptbereich ---
        main_content = tb.Frame(self, padding=20)
        main_content.pack(fill=BOTH, expand=True)

        # 1. Basispfad mit Event-Binding
        path_lf = tb.LabelFrame(main_content, text=" 1. Basispfad (Kopieren für Auto-Scan) ")
        path_lf.pack(fill=X, pady=5)
        path_inner = tb.Frame(path_lf, padding=10)
        path_inner.pack(fill=X)

        self.path_var = tk.StringVar()
        self.path_var.trace_add("write", self._on_path_change)  # Auto-Scan Trigger
        self.path_entry = tb.Entry(path_inner, textvariable=self.path_var)
        self.path_entry.pack(fill=X)

        # 2. Dynamische Ordnerliste mit Scrollbar
        list_lf = tb.LabelFrame(main_content, text=" 2. Erkannte Unterordner (Dateien via Checkbox einblenden) ")
        list_lf.pack(fill=X, pady=10)

        # Scrollbarer Bereich für die Checkboxen
        list_canvas = tk.Canvas(list_lf, height=200, highlightthickness=0)
        list_sb = tb.Scrollbar(list_lf, orient=VERTICAL, command=list_canvas.yview)
        self.subfolder_container = tb.Frame(list_canvas)

        self.subfolder_container.bind("<Configure>",
                                      lambda e: list_canvas.configure(scrollregion=list_canvas.bbox("all")))
        list_canvas.create_window((0, 0), window=self.subfolder_container, anchor="nw")
        list_canvas.configure(yscrollcommand=list_sb.set)

        list_sb.pack(side=RIGHT, fill=Y)
        list_canvas.pack(side=LEFT, fill=BOTH, expand=True)

        # 3. Action Buttons
        btn_frame = tb.Frame(main_content)
        btn_frame.pack(fill=X, pady=10)

        tb.Button(btn_frame, text="🚀 Visualisierung aktualisieren", bootstyle=PRIMARY,
                  command=self._visualize_logic).pack(side=LEFT, padx=5)
        tb.Button(btn_frame, text="✨ Reset", bootstyle=WARNING, command=self._reset_all).pack(side=LEFT, padx=5)
        tb.Button(btn_frame, text="📋 Kopieren", bootstyle=INFO, command=self._copy_to_clipboard).pack(side=LEFT, padx=5)
        tb.Button(btn_frame, text="💾 PDF Export", bootstyle=SECONDARY, command=self._export_to_pdf).pack(side=LEFT,
                                                                                                         padx=5)

        # 4. Der große Visualisierungs-Canvas (Scrollbar Fix)
        viz_lf = tb.LabelFrame(main_content, text=" 3. Visualisierung ")
        viz_lf.pack(fill=BOTH, expand=True, pady=5)

        # Container für Canvas + 2 Scrollbars
        viz_container = tb.Frame(viz_lf)
        viz_container.pack(fill=BOTH, expand=True, padx=5, pady=5)

        self.canvas = tk.Canvas(viz_container, bg="#ffffff", highlightthickness=0)
        v_sb = tb.Scrollbar(viz_container, orient=VERTICAL, command=self.canvas.yview)
        h_sb = tb.Scrollbar(viz_lf, orient=HORIZONTAL, command=self.canvas.xview)

        self.canvas.configure(yscrollcommand=v_sb.set, xscrollcommand=h_sb.set)

        v_sb.pack(side=RIGHT, fill=Y)
        h_sb.pack(side=BOTTOM, fill=X)
        self.canvas.pack(side=LEFT, fill=BOTH, expand=True)

        # Mousewheel support
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units"))

    def _on_path_change(self, *args):
        """Wird getriggert, wenn Text in das Pfadfeld eingegeben wird."""
        path = self.path_var.get().strip()
        if os.path.isdir(path):
            self._auto_scan(path)

    def _auto_scan(self, path):
        """Scannt den Pfad und erstellt Checkboxen für Ordner."""
        self._clear_folder_list()
        try:
            items = sorted(os.listdir(path))
            for item in items:
                if os.path.isdir(os.path.join(path, item)):
                    self._add_folder_row(item)
        except Exception as e:
            print(f"Scan Fehler: {e}")

    def _add_folder_row(self, folder_name):
        row = tb.Frame(self.subfolder_container)
        row.pack(fill=X, pady=1)

        var = tk.BooleanVar(value=False)
        cb = tb.Checkbutton(row, variable=var, command=self._visualize_logic)
        cb.pack(side=LEFT, padx=5)

        ent = tb.Entry(row, bootstyle="secondary")
        ent.insert(0, folder_name)
        ent.pack(side=LEFT, fill=X, expand=True)

        self.folder_widgets.append({'entry': ent, 'var': var, 'frame': row})

    def _clear_folder_list(self):
        for w in self.folder_widgets:
            w['frame'].destroy()
        self.folder_widgets = []

    def _visualize_logic(self):
        """Hauptlogik für das Zeichnen im Canvas."""
        self.canvas.delete("all")
        root = self.path_entry.get().strip()
        if not os.path.isdir(root): return

        self.last_structure_data = [("root", root)]
        y = 30
        self.canvas.create_text(20, y, anchor=W, text=f"🏠 ROOT: {root}", font=("Segoe UI", 12, "bold"))

        for w in self.folder_widgets:
            sub = w['entry'].get()
            show_files = w['var'].get()
            full_path = os.path.join(root, sub)

            y += 35
            self.canvas.create_text(40, y, anchor=W, text=f"📁 {sub}", font=("Segoe UI", 10, "bold"), fill="#18bc9c")
            self.last_structure_data.append(("dir", sub))

            if show_files and os.path.isdir(full_path):
                try:
                    files = [f for f in os.listdir(full_path) if os.path.isfile(os.path.join(full_path, f))]
                    for f in files:
                        y += 25
                        # Baum-Linie
                        self.canvas.create_line(50, y - 15, 50, y, fill="#bdc3c7")
                        self.canvas.create_line(50, y, 65, y, fill="#bdc3c7")
                        self.canvas.create_text(75, y, anchor=W, text=f"📄 {f}", font=("Segoe UI", 9), fill="#7f8c8d")
                        self.last_structure_data.append(("file", f))
                except Exception as e:
                    y += 25
                    self.canvas.create_text(75, y, anchor=W, text="(!) Zugriff verweigert", fill="orange")

        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

        # In DB speichern bei jeder großen Änderung
        sub_data = [(w['entry'].get(), w['var'].get()) for w in self.folder_widgets]
        self.db.save_analysis(root, sub_data)

    def _reset_all(self):
        self.path_var.set("")
        self._clear_folder_list()
        self.canvas.delete("all")
        self.last_structure_data = []

    def _copy_to_clipboard(self):
        text = "\n".join([f"[{n}]" if t == "dir" else f"  - {n}" for t, n in self.last_structure_data])
        self.clipboard_clear();
        self.clipboard_append(text)
        messagebox.showinfo("Clipboard", "Struktur kopiert!")

    def _export_to_pdf(self):
        path = filedialog.asksaveasfilename(defaultextension=".pdf")
        if not path: return
        c = canvas.Canvas(path, pagesize=A4)
        y = 800
        for t, n in self.last_structure_data:
            if y < 50: c.showPage(); y = 800
            prefix = "ORDNER: " if t == "dir" else "  FILE: " if t == "file" else "ROOT: "
            c.drawString(50, y, f"{prefix}{n}")
            y -= 15
        c.save()
        messagebox.showinfo("PDF", "Export erfolgreich!")


if __name__ == "__main__":
    app = DirectoryVisualizerApp()
    app.mainloop()