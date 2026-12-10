import csv
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from database import delete_idea, init_db, load_ideas, save_idea
from scoring import evaluate_startup


class StartupEvaluatorApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Платформа для оценки и финансового анализа стартап-идей")
        self.root.geometry("1180x700")
        self.root.minsize(1050, 640)

        init_db()
        self._build_ui()
        self._refresh_registry()

    def _build_ui(self):
        top_frame = ttk.Frame(self.root, padding=10)
        top_frame.pack(fill=tk.X)

        # Левая панель: параметры стартап-идеи
        left_frame = ttk.LabelFrame(top_frame, text="1. Параметры стартап-идеи", padding=10)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))

        fields = [
            ("Название идеи *:", "Сервис бронирования коворкинга"),
            ("Целевая аудитория:", "Фрилансеры и IT-команды"),
            ("Затраты на разработку C0 (руб.):", "120000"),
            ("Постоянные расходы F (руб./мес.):", "20000"),
            ("Цена подписки / чека P (руб.):", "1200"),
            ("Переменные расходы V (руб./клиент):", "200"),
            ("Ставка налога УСН (%):", "6"),
            ("Клиенты в 1-й месяц (чел.):", "15"),
            ("Прирост клиентов в месяц (чел.):", "5"),
        ]

        self.entries = {}
        for row_idx, (label_text, default_val) in enumerate(fields):
            ttk.Label(left_frame, text=label_text).grid(row=row_idx, column=0, sticky=tk.W, pady=3)
            entry = ttk.Entry(left_frame, width=32)
            entry.insert(0, default_val)
            entry.grid(row=row_idx, column=1, sticky=tk.W, padx=(10, 0), pady=3)
            self.entries[label_text] = entry

        # Счётчики спроса и конкуренции
        ttk.Label(left_frame, text="Оценка спроса (1-5):").grid(row=len(fields), column=0, sticky=tk.W, pady=3)
        self.demand_spin = ttk.Spinbox(left_frame, from_=1, to=5, width=5)
        self.demand_spin.set(3)
        self.demand_spin.grid(row=len(fields), column=1, sticky=tk.W, padx=(10, 0), pady=3)

        ttk.Label(left_frame, text="Уровень конкуренции (1-5):").grid(row=len(fields) + 1, column=0, sticky=tk.W, pady=3)
        self.comp_spin = ttk.Spinbox(left_frame, from_=1, to=5, width=5)
        self.comp_spin.set(3)
        self.comp_spin.grid(row=len(fields) + 1, column=1, sticky=tk.W, padx=(10, 0), pady=3)

        calc_btn = ttk.Button(left_frame, text="Рассчитать и сохранить", command=self._on_calculate)
        calc_btn.grid(row=len(fields) + 2, column=0, columnspan=2, sticky=tk.EW, pady=(10, 0))

        # Правая панель: результаты и график
        right_frame = ttk.LabelFrame(top_frame, text="2. Результаты расчёта и график окупаемости (12 мес.)", padding=10)
        right_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.score_label = ttk.Label(right_frame, text="Индекс привлекательности: — / 100", font=("Segoe UI", 13, "bold"))
        self.score_label.pack(anchor=tk.W)

        self.metrics_label = ttk.Label(right_frame, text="Точка безубыточности: — | Окупаемость C0: — | Чистая маржа: —")
        self.metrics_label.pack(anchor=tk.W, pady=(2, 2))

        self.status_label = ttk.Label(right_frame, text="Вердикт: введите параметры и нажмите расчёт", foreground="#1a4e8a")
        self.status_label.pack(anchor=tk.W, pady=(0, 8))

        self.canvas = tk.Canvas(right_frame, bg="white", height=230, highlightthickness=1, highlightbackground="#cccccc")
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Нижняя панель: вкладки с прогнозом и реестром БД
        bottom_frame = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        bottom_frame.pack(fill=tk.BOTH, expand=True)

        notebook = ttk.Notebook(bottom_frame)
        notebook.pack(fill=tk.BOTH, expand=True)

        # Вкладка 1: Помесячный прогноз
        forecast_tab = ttk.Frame(notebook)
        notebook.add(forecast_tab, text="Помесячный финансовый прогноз (12 мес.)")

        f_cols = ("month", "clients", "revenue", "tax", "cost", "profit", "cumulative")
        self.forecast_tree = ttk.Treeview(forecast_tab, columns=f_cols, show="headings", height=12)
        f_headers = {
            "month": "Месяц",
            "clients": "Клиенты",
            "revenue": "Выручка, руб.",
            "tax": "Налог УСН, руб.",
            "cost": "Полные расходы, руб.",
            "profit": "Чистая прибыль, руб.",
            "cumulative": "Накопленный итог, руб.",
        }
        for col in f_cols:
            self.forecast_tree.heading(col, text=f_headers[col])
            self.forecast_tree.column(col, anchor=tk.CENTER, width=145)
        self.forecast_tree.pack(fill=tk.BOTH, expand=True)

        # Вкладка 2: Реестр БД
        registry_tab = ttk.Frame(notebook)
        notebook.add(registry_tab, text="Реестр оценённых идей (БД)")

        r_cols = ("id", "name", "price", "tax_rate", "be", "payback", "score", "status")
        self.registry_tree = ttk.Treeview(registry_tab, columns=r_cols, show="headings", height=10)
        r_headers = {
            "id": "ID",
            "name": "Название идеи",
            "price": "Цена, руб.",
            "tax_rate": "Налог, %",
            "be": "Безубыт., кл.",
            "payback": "Окупаемость, мес.",
            "score": "Балл (0-100)",
            "status": "Вердикт",
        }
        r_widths = {"id": 45, "name": 220, "price": 90, "tax_rate": 80, "be": 100, "payback": 120, "score": 95, "status": 300}
        for col in r_cols:
            self.registry_tree.heading(col, text=r_headers[col])
            self.registry_tree.column(col, anchor=tk.CENTER if col != "name" else tk.W, width=r_widths[col])
        self.registry_tree.pack(fill=tk.BOTH, expand=True)

        btn_bar = ttk.Frame(registry_tab, padding=(0, 6, 0, 0))
        btn_bar.pack(fill=tk.X)
        ttk.Button(btn_bar, text="Удалить выбранную идею", command=self._on_delete).pack(side=tk.LEFT)
        ttk.Button(btn_bar, text="Экспортировать реестр в CSV", command=self._on_export_csv).pack(side=tk.RIGHT)

    def _on_calculate(self):
        name = self.entries["Название идеи *:"].get().strip()
        if not name:
            messagebox.showerror("Ошибка валидации", "Поле «Название идеи» не может быть пустым.")
            return

        audience = self.entries["Целевая аудитория:"].get().strip()

        try:
            c0 = float(self.entries["Затраты на разработку C0 (руб.):"].get().replace(",", "."))
            f_cost = float(self.entries["Постоянные расходы F (руб./мес.):"].get().replace(",", "."))
            price = float(self.entries["Цена подписки / чека P (руб.):"].get().replace(",", "."))
            v_cost = float(self.entries["Переменные расходы V (руб./клиент):"].get().replace(",", "."))
            tax_rate = float(self.entries["Ставка налога УСН (%):"].get().replace(",", "."))
            start_clients = int(self.entries["Клиенты в 1-й месяц (чел.):"].get())
            growth = int(self.entries["Прирост клиентов в месяц (чел.):"].get())
            demand = int(self.demand_spin.get())
            competition = int(self.comp_spin.get())
        except ValueError:
            messagebox.showerror("Ошибка ввода", "Проверьте корректность числовых значений в полях формы.")
            return

        if c0 < 0 or f_cost < 0 or v_cost < 0 or price <= 0 or not (0 <= tax_rate < 100) or start_clients < 0:
            messagebox.showerror("Ошибка валидации", "Затраты не могут быть отрицательными, цена должна быть больше нуля, а ставка налога — от 0 до 99 %.")
            return

        score, n_be, payback, margin_pct, status, forecast = evaluate_startup(
            c0, f_cost, v_cost, price, start_clients, growth, demand, competition, tax_rate
        )

        be_str = f"{n_be} кл." if n_be is not None else "недостижима"
        payback_str = f"{payback} мес." if payback is not None else "> 12 мес."

        self.score_label.config(text=f"Индекс привлекательности: {score} / 100")
        self.metrics_label.config(
            text=f"Точка безубыточности: {be_str} | Окупаемость C0: {payback_str} | Чистая маржа: {margin_pct}%"
        )
        self.status_label.config(text=f"Вердикт: {status}")

        for item in self.forecast_tree.get_children():
            self.forecast_tree.delete(item)
        for row in forecast:
            self.forecast_tree.insert("", tk.END, values=(
                row["month"], row["clients"], row["revenue"],
                row["tax"], row["cost"], row["profit"], row["cumulative"]
            ))

        self._draw_chart(forecast)

        save_idea((
            name, audience, c0, f_cost, v_cost, price, tax_rate,
            start_clients, growth, demand, competition,
            score, n_be, payback, status
        ))
        self._refresh_registry()

    def _draw_chart(self, forecast: list):
        self.canvas.delete("all")
        self.canvas.update_idletasks()
        w = max(self.canvas.winfo_width(), 560)
        h = max(self.canvas.winfo_height(), 210)

        pad_l, pad_r, pad_t, pad_b = 70, 25, 20, 30
        plot_w = w - pad_l - pad_r
        plot_h = h - pad_t - pad_b

        values = [r["cumulative"] for r in forecast]
        min_v = min(min(values), 0)
        max_v = max(max(values), 0)
        if max_v == min_v:
            max_v += 1

        def y_coord(val: float) -> float:
            return pad_t + plot_h * (1 - (val - min_v) / (max_v - min_v))

        # Оси и нулевая линия
        self.canvas.create_line(pad_l, pad_t, pad_l, h - pad_b, fill="#444444")
        self.canvas.create_line(pad_l, h - pad_b, w - pad_r, h - pad_b, fill="#444444")

        y0 = y_coord(0)
        self.canvas.create_line(pad_l, y0, w - pad_r, y0, fill="#888888", dash=(4, 4))
        self.canvas.create_text(pad_l - 8, y0, text="0", anchor=tk.E, font=("Segoe UI", 8))
        self.canvas.create_text(pad_l - 8, pad_t, text=f"{int(max_v):,}".replace(",", " "), anchor=tk.E, font=("Segoe UI", 8))
        self.canvas.create_text(pad_l - 8, h - pad_b, text=f"{int(min_v):,}".replace(",", " "), anchor=tk.E, font=("Segoe UI", 8))

        points = []
        for idx, r in enumerate(forecast):
            x = pad_l + (plot_w / 11) * idx
            y = y_coord(r["cumulative"])
            points.extend([x, y])
            self.canvas.create_text(x, h - pad_b + 12, text=f"{r['month']}м", font=("Segoe UI", 8))

        self.canvas.create_line(points, fill="#1b6ca8", width=2.5)

    def _refresh_registry(self):
        for item in self.registry_tree.get_children():
            self.registry_tree.delete(item)
        for row in load_ideas():
            # row: id(0), name(1), audience(2), c0(3), f(4), v(5), price(6), tax(7),
            #      start(8), growth(9), demand(10), comp(11), score(12), be(13), payback(14), status(15)
            be_txt = str(row[13]) if row[13] is not None else "—"
            pb_txt = str(row[14]) if row[14] is not None else "> 12"
            self.registry_tree.insert("", tk.END, values=(
                row[0], row[1], row[6], row[7], be_txt, pb_txt, row[12], row[15]
            ))

    def _on_delete(self):
        selected = self.registry_tree.selection()
        if not selected:
            messagebox.showinfo("Удаление", "Выберите запись в таблице реестра.")
            return
        idea_id = self.registry_tree.item(selected[0])["values"][0]
        delete_idea(idea_id)
        self._refresh_registry()

    def _on_export_csv(self):
        rows = load_ideas()
        if not rows:
            messagebox.showinfo("Экспорт", "Реестр пуст.")
            return
        file_path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV файлы", "*.csv")],
            initialfile="startup_ideas_report.csv",
        )
        if not file_path:
            return
        with open(file_path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow([
                "ID", "Название", "Аудитория", "C0", "Постоянные", "Переменные",
                "Цена", "Налог УСН (%)", "Старт кл.", "Прирост", "Спрос", "Конкуренция",
                "Балл", "Безубыточность", "Окупаемость (мес.)", "Вердикт"
            ])
            writer.writerows(rows)
        messagebox.showinfo("Экспорт завершён", f"Данные сохранены в файл:\n{file_path}")


if __name__ == "__main__":
    root = tk.Tk()
    app = StartupEvaluatorApp(root)
    root.mainloop()