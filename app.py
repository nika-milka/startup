import csv
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from database import init_db, save_idea, load_ideas, delete_idea
from scoring import evaluate_startup


class StartupApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Платформа для оценки и финансового анализа стартап-идей")
        self.geometry("1120x740")
        init_db()

        self._build_ui()
        self.refresh_registry()

    def _build_ui(self):
        # Верхняя часть: форма ввода + карточка результатов
        top_frame = ttk.Frame(self, padding=10)
        top_frame.pack(fill="x")

        # --- Левая колонка: ввод данных ---
        form_frame = ttk.LabelFrame(top_frame, text="1. Параметры стартап-идеи", padding=10)
        form_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))

        self.entries = {}
        fields = [
            ("name", "Название идеи *:", "Сервис бронирования коворкингов"),
            ("audience", "Целевая аудитория:", "Фрилансеры и IT-команды"),
            ("c0", "Затраты на разработку C0 (руб.):", "120000"),
            ("f_cost", "Постоянные расходы F (руб./мес.):", "20000"),
            ("price", "Цена подписки / чека P (руб.):", "1200"),
            ("v_cost", "Переменные расходы V (руб./клиент):", "200"),
            ("start_clients", "Клиенты в 1-й месяц (чел.):", "15"),
            ("growth", "Прирост клиентов в месяц (чел.):", "5"),
        ]

        for idx, (key, label, default) in enumerate(fields):
            ttk.Label(form_frame, text=label).grid(row=idx, column=0, sticky="w", pady=3)
            ent = ttk.Entry(form_frame, width=32)
            ent.insert(0, default)
            ent.grid(row=idx, column=1, sticky="ew", padx=5, pady=3)
            self.entries[key] = ent

        # Шкалы оценки спроса и конкуренции
        ttk.Label(form_frame, text="Оценка спроса (1–5):").grid(row=8, column=0, sticky="w", pady=3)
        self.demand_var = tk.IntVar(value=3)
        ttk.Spinbox(form_frame, from_=1, to=5, textvariable=self.demand_var, width=5).grid(
            row=8, column=1, sticky="w", padx=5
        )

        ttk.Label(form_frame, text="Уровень конкуренции (1–5):").grid(row=9, column=0, sticky="w", pady=3)
        self.comp_var = tk.IntVar(value=3)
        ttk.Spinbox(form_frame, from_=1, to=5, textvariable=self.comp_var, width=5).grid(
            row=9, column=1, sticky="w", padx=5
        )

        btn_calc = ttk.Button(form_frame, text="Рассчитать и сохранить", command=self.on_calculate)
        btn_calc.grid(row=10, column=0, columnspan=2, pady=(10, 0), sticky="ew")

        # --- Правая колонка: результаты и график ---
        res_frame = ttk.LabelFrame(top_frame, text="2. Результаты расчёта и график окупаемости (12 мес.)", padding=10)
        res_frame.pack(side="right", fill="both", expand=True)

        self.lbl_score = ttk.Label(res_frame, text="Индекс привлекательности: —", font=("Arial", 11, "bold"))
        self.lbl_score.pack(anchor="w")

        self.lbl_metrics = ttk.Label(res_frame, text="Точка безубыточности: — | Окупаемость C0: — | Маржа: —")
        self.lbl_metrics.pack(anchor="w", pady=2)

        self.lbl_status = ttk.Label(res_frame, text="Вердикт: нажмите «Рассчитать и сохранить»", foreground="#1f4e78")
        self.lbl_status.pack(anchor="w", pady=(0, 8))

        # Холст для графика накопленного денежного потока
        self.canvas = tk.Canvas(res_frame, width=520, height=220, bg="white", highlightthickness=1, highlightbackground="#ccc")
        self.canvas.pack(fill="both", expand=True)

        # --- Нижняя часть: вкладки (Помесячный прогноз / Реестр идей) ---
        notebook = ttk.Notebook(self, padding=10)
        notebook.pack(fill="both", expand=True)

        # Вкладка 1: Помесячный прогноз
        tab_forecast = ttk.Frame(notebook)
        notebook.add(tab_forecast, text="Помесячный финансовый прогноз (12 мес.)")

        f_cols = ("month", "clients", "revenue", "cost", "profit", "cumulative")
        self.tree_forecast = ttk.Treeview(tab_forecast, columns=f_cols, show="headings", height=8)
        f_headers = ["Месяц", "Клиенты", "Выручка, руб.", "Расходы, руб.", "Операц. прибыль, руб.", "Накопленный итог, руб."]
        for col, head in zip(f_cols, f_headers):
            self.tree_forecast.heading(col, text=head)
            self.tree_forecast.column(col, width=150, anchor="center")
        self.tree_forecast.pack(fill="both", expand=True)

        # Вкладка 2: Реестр оценённых идей
        tab_registry = ttk.Frame(notebook)
        notebook.add(tab_registry, text="Реестр оценённых идей (БД)")

        r_cols = ("id", "name", "audience", "price", "be", "payback", "score", "status")
        self.tree_registry = ttk.Treeview(tab_registry, columns=r_cols, show="headings", height=8)
        r_headers = ["ID", "Название", "Аудитория", "Цена P", "Безубыт. (кл.)", "Окупаемость", "Балл (0-100)", "Вердикт"]
        r_widths = [40, 200, 150, 80, 100, 100, 90, 260]
        for col, head, w in zip(r_cols, r_headers, r_widths):
            self.tree_registry.heading(col, text=head)
            self.tree_registry.column(col, width=w, anchor="center" if w < 150 else "w")
        self.tree_registry.pack(fill="both", expand=True)

        # Кнопки управления реестром
        reg_btns = ttk.Frame(tab_registry, padding=(0, 6, 0, 0))
        reg_btns.pack(fill="x")
        ttk.Button(reg_btns, text="Удалить выбранную идею", command=self.on_delete).pack(side="left")
        ttk.Button(reg_btns, text="Экспортировать реестр в CSV", command=self.on_export_csv).pack(side="right")

    def on_calculate(self):
        name = self.entries["name"].get().strip()
        audience = self.entries["audience"].get().strip()
        if not name:
            messagebox.showerror("Ошибка валидации", "Введите название стартап-идеи.")
            return

        try:
            c0 = float(self.entries["c0"].get())
            f_cost = float(self.entries["f_cost"].get())
            price = float(self.entries["price"].get())
            v_cost = float(self.entries["v_cost"].get())
            start_clients = int(self.entries["start_clients"].get())
            growth = int(self.entries["growth"].get())
            demand = int(self.demand_var.get())
            comp = int(self.comp_var.get())

            if c0 < 0 or f_cost < 0 or v_cost < 0 or price <= 0 or start_clients < 0 or growth < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка ввода", "Проверьте корректность числовых полей (цена > 0, остальные >= 0).")
            return

        total_score, n_be, payback_month, status, forecast = evaluate_startup(
            c0, f_cost, v_cost, price, start_clients, growth, demand, comp
        )

        save_idea((
            name, audience, c0, f_cost, v_cost, price,
            start_clients, growth, demand, comp,
            total_score, n_be, payback_month, status
        ))

        margin_pct = round((price - v_cost) / price * 100, 1)
        be_text = f"{n_be} кл." if n_be else "Недостижима"
        pb_text = f"{payback_month} мес." if payback_month else "> 12 мес."

        self.lbl_score.config(text=f"Индекс привлекательности: {total_score} / 100")
        self.lbl_metrics.config(text=f"Точка безубыточности: {be_text} | Окупаемость C0: {pb_text} | Маржа: {margin_pct}%")
        self.lbl_status.config(text=f"Вердикт: {status}")

        # Обновление таблицы прогноза
        for item in self.tree_forecast.get_children():
            self.tree_forecast.delete(item)
        for row in forecast:
            self.tree_forecast.insert("", "end", values=(
                row["month"], row["clients"], row["revenue"], row["cost"], row["profit"], row["cumulative"]
            ))

        self.draw_chart(forecast)
        self.refresh_registry()

    def draw_chart(self, forecast: list):
        self.canvas.delete("all")
        w = self.canvas.winfo_width() or 520
        h = self.canvas.winfo_height() or 220
        pad_l, pad_r, pad_t, pad_b = 55, 20, 20, 30

        values = [r["cumulative"] for r in forecast]
        min_v = min(min(values), 0)
        max_v = max(max(values), 0)
        span = (max_v - min_v) or 1

        def to_y(val):
            return pad_t + (max_v - val) / span * (h - pad_t - pad_b)

        # Линия нуля (граница окупаемости)
        y_zero = to_y(0)
        self.canvas.create_line(pad_l, y_zero, w - pad_r, y_zero, fill="#999", dash=(4, 2))
        self.canvas.create_text(pad_l - 5, y_zero, text="0", anchor="e", font=("Arial", 8))
        self.canvas.create_text(pad_l - 5, pad_t, text=f"{int(max_v)}", anchor="e", font=("Arial", 8))
        self.canvas.create_text(pad_l - 5, h - pad_b, text=f"{int(min_v)}", anchor="e", font=("Arial", 8))

        step_x = (w - pad_l - pad_r) / (len(forecast) - 1)
        points = []
        for i, row in enumerate(forecast):
            x = pad_l + i * step_x
            y = to_y(row["cumulative"])
            points.append((x, y))
            self.canvas.create_text(x, h - pad_b + 12, text=f"{row['month']}м", font=("Arial", 8))

        for i in range(len(points) - 1):
            self.canvas.create_line(*points[i], *points[i + 1], fill="#1f77b4", width=2)

        for x, y in points:
            self.canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#1f77b4", outline="")

    def refresh_registry(self):
        for item in self.tree_registry.get_children():
            self.tree_registry.delete(item)
        for row in load_ideas():
            # row: (0:id, 1:name, 2:audience, ..., 6:price, ..., 11:score, 12:be, 13:payback, 14:status)
            be_str = f"{row[12]}" if row[12] is not None else "—"
            pb_str = f"{row[13]} мес." if row[13] is not None else "> 12 мес."
            self.tree_registry.insert("", "end", values=(
                row[0], row[1], row[2], row[6], be_str, pb_str, row[11], row[14]
            ))

    def on_delete(self):
        selected = self.tree_registry.selection()
        if not selected:
            messagebox.showinfo("Удаление", "Выберите строку в таблице реестра.")
            return
        idea_id = self.tree_registry.item(selected[0])["values"][0]
        delete_idea(int(idea_id))
        self.refresh_registry()

    def on_export_csv(self):
        rows = load_ideas()
        if not rows:
            messagebox.showinfo("Экспорт", "Реестр пуст.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV файлы", "*.csv")])
        if path:
            with open(path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";")
                writer.writerow([
                    "ID", "Название", "Аудитория", "C0", "Постоянные F", "Переменные V",
                    "Цена P", "Клиенты 1 мес", "Прирост", "Спрос", "Конкуренция",
                    "Балл", "Безубыточность", "Месяц окупаемости", "Вердикт"
                ])
                writer.writerows(rows)
            messagebox.showinfo("Экспорт", "Файл успешно сохранён.")


if __name__ == "__main__":
    app = StartupApp()
    app.mainloop()