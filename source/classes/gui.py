import tkinter as tk
from tkinter import messagebox, ttk

from classes.system import SystemModel


class StepModeGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("СМО: Вариант 10 — ОД1 и ОР1")
        self.root.geometry("1040x760")
        self.model = SystemModel()

        self._build_top_config()

        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=8, pady=5)

        self.tab_step = ttk.Frame(self.notebook)
        self.tab_auto = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_step, text="Пошаговый режим (ОД1)")
        self.notebook.add(self.tab_auto, text="Автоматический режим (ОР1)")

        self._build_step_ui()
        self._build_auto_ui()
        self._update_display()

    def _build_top_config(self):
        param_frame = ttk.LabelFrame(
            self.root, text="Параметры конфигурации ВС", padding=8
        )
        param_frame.pack(fill=tk.X, padx=8, pady=(8, 2))

        ttk.Label(param_frame, text="Источников:").grid(row=0, column=0, padx=4)
        self.ent_sources = ttk.Entry(param_frame, width=5)
        self.ent_sources.insert(0, "3")
        self.ent_sources.grid(row=0, column=1, padx=4)

        ttk.Label(param_frame, text="Приборов:").grid(row=0, column=2, padx=4)
        self.ent_devices = ttk.Entry(param_frame, width=5)
        self.ent_devices.insert(0, "3")
        self.ent_devices.grid(row=0, column=3, padx=4)

        ttk.Label(param_frame, text="Буфер:").grid(row=0, column=4, padx=4)
        self.ent_buffer = ttk.Entry(param_frame, width=5)
        self.ent_buffer.insert(0, "5")
        self.ent_buffer.grid(row=0, column=5, padx=4)

        ttk.Label(param_frame, text="Интервал ИЗ2 [A; B]:").grid(
            row=0, column=6, padx=(12, 4)
        )
        self.ent_gen_min = ttk.Entry(param_frame, width=5)
        self.ent_gen_min.insert(0, "1.0")
        self.ent_gen_min.grid(row=0, column=7, padx=2)

        self.ent_gen_max = ttk.Entry(param_frame, width=5)
        self.ent_gen_max.insert(0, "3.0")
        self.ent_gen_max.grid(row=0, column=8, padx=2)

        ttk.Label(param_frame, text="Интенсивность ПЗ1 (λ):").grid(
            row=0, column=9, padx=(12, 4)
        )
        self.ent_rate = ttk.Entry(param_frame, width=6)
        self.ent_rate.insert(0, "0.8")
        self.ent_rate.grid(row=0, column=10, padx=4)

        ttk.Button(
            param_frame, text="Применить и сбросить", command=self._on_reset
        ).grid(row=0, column=11, padx=12)

    def _read_model_from_inputs(self) -> SystemModel:
        n_src = int(self.ent_sources.get())
        n_dev = int(self.ent_devices.get())
        b_sz = int(self.ent_buffer.get())
        g_min = float(self.ent_gen_min.get())
        g_max = float(self.ent_gen_max.get())
        rate = float(self.ent_rate.get())

        if (
            n_src <= 0
            or n_dev <= 0
            or b_sz <= 0
            or g_min < 0
            or g_max <= g_min
            or rate <= 0
        ):
            raise ValueError(
                "Проверьте корректность числовых значений (A < B, все > 0)."
            )

        return SystemModel(
            num_sources=n_src,
            num_devices=n_dev,
            buffer_size=b_sz,
            gen_min=g_min,
            gen_max=g_max,
            service_rate=rate,
        )

    def _build_step_ui(self):
        self.lbl_time = ttk.Label(
            self.tab_step, text="Время: 0.000", font=("Arial", 11, "bold")
        )
        self.lbl_time.pack(anchor=tk.W, padx=12, pady=6)

        cal_frame = ttk.LabelFrame(
            self.tab_step, text="Календарь событий и источники", padding=6
        )
        cal_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=3)

        self.tree_cal = ttk.Treeview(
            cal_frame,
            columns=("event", "time", "status", "gen", "dropped"),
            show="headings",
            height=5,
        )
        cal_cols = [
            ("event", "Элемент", 120),
            ("time", "Время след. события", 160),
            ("status", "Статус", 140),
            ("gen", "Сгенерировано", 140),
            ("dropped", "Отказов", 120),
        ]
        for col, text, w in cal_cols:
            self.tree_cal.heading(col, text=text)
            self.tree_cal.column(col, anchor=tk.CENTER, width=w, stretch=True)
        self.tree_cal.pack(fill=tk.BOTH, expand=True)

        mid_frame = ttk.Frame(self.tab_step)
        mid_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)
        mid_frame.columnconfigure(0, weight=1)
        mid_frame.columnconfigure(1, weight=1)
        mid_frame.rowconfigure(0, weight=1)

        buf_frame = ttk.LabelFrame(
            mid_frame, text="Буферная память (Д1ОЗ3, Д1ОО2)", padding=6
        )
        buf_frame.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        self.tree_buf = ttk.Treeview(
            buf_frame,
            columns=("pos", "req", "source", "time"),
            show="headings",
            height=6,
        )
        buf_cols = [
            ("pos", "Позиция", 80),
            ("req", "Заявка", 90),
            ("source", "Источник", 90),
            ("time", "Время ген.", 110),
        ]
        for col, text, w in buf_cols:
            self.tree_buf.heading(col, text=text)
            self.tree_buf.column(col, anchor=tk.CENTER, width=w, stretch=True)
        self.tree_buf.pack(fill=tk.BOTH, expand=True)

        dev_frame = ttk.LabelFrame(
            mid_frame, text="Приборы-воркеры (Д2П2, Д2Б5)", padding=6
        )
        dev_frame.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        self.tree_dev = ttk.Treeview(
            dev_frame,
            columns=("dev", "state", "req", "rel"),
            show="headings",
            height=6,
        )
        dev_cols = [
            ("dev", "Прибор", 80),
            ("state", "Статус", 100),
            ("req", "Текущая заявка", 110),
            ("rel", "Время освоб.", 110),
        ]
        for col, text, w in dev_cols:
            self.tree_dev.heading(col, text=text)
            self.tree_dev.column(col, anchor=tk.CENTER, width=w, stretch=True)
        self.tree_dev.pack(fill=tk.BOTH, expand=True)

        log_frame = ttk.LabelFrame(
            self.tab_step, text="Журнал последнего события", padding=6
        )
        log_frame.pack(fill=tk.X, padx=10, pady=4)
        self.lbl_action = ttk.Label(
            log_frame,
            text="",
            foreground="#0b4a8c",
            font=("Arial", 9, "italic"),
            wraplength=980,
        )
        self.lbl_action.pack(anchor=tk.W)

        ctrl_frame = ttk.Frame(self.tab_step)
        ctrl_frame.pack(fill=tk.X, padx=10, pady=6)

        tk.Button(
            ctrl_frame,
            text="Сделать шаг (Step) ▶",
            bg="#2e7d32",
            fg="white",
            font=("Arial", 10, "bold"),
            command=self._on_step,
            padx=12,
            pady=4,
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(
            ctrl_frame, text="+10 шагов", command=lambda: self._on_multi_step(10)
        ).pack(side=tk.LEFT, padx=5)

        ttk.Button(ctrl_frame, text="Сброс (Reset)", command=self._on_reset).pack(
            side=tk.RIGHT, padx=5
        )

    def _build_auto_ui(self):
        top_auto = ttk.Frame(self.tab_auto)
        top_auto.pack(fill=tk.X, padx=15, pady=12)

        btn_run = tk.Button(
            top_auto,
            text="Запустить автоматический расчет (ОР1)",
            bg="#0052cc",
            fg="white",
            font=("Arial", 11, "bold"),
            command=self._run_auto_mode,
            padx=16,
            pady=8,
        )
        btn_run.pack(side=tk.LEFT)

        self.lbl_auto_res = ttk.Label(
            top_auto,
            text="Нажмите кнопку для запуска симуляции с пристрелкой N.",
            font=("Arial", 10, "bold"),
        )
        self.lbl_auto_res.pack(side=tk.LEFT, padx=15)

        f1 = ttk.LabelFrame(
            self.tab_auto, text="Таблица 1. Характеристики источников ВС", padding=8
        )
        f1.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)

        self.tree_auto_src = ttk.Treeview(
            f1,
            columns=(
                "id",
                "gen",
                "p_otk",
                "t_preb",
                "t_bp",
                "t_obsl",
                "d_bp",
                "d_obsl",
            ),
            show="headings",
            height=7,
        )
        src_cols = [
            ("id", "Источник", 80),
            ("gen", "Заявок", 90),
            ("p_otk", "P отк.", 100),
            ("t_preb", "T преб.", 100),
            ("t_bp", "T БП (ожид.)", 110),
            ("t_obsl", "T обсл.", 100),
            ("d_bp", "Д БП", 100),
            ("d_obsl", "Д обсл.", 100),
        ]
        for col, text, w in src_cols:
            self.tree_auto_src.heading(col, text=text)
            self.tree_auto_src.column(col, anchor=tk.CENTER, width=w, stretch=True)
        self.tree_auto_src.pack(fill=tk.BOTH, expand=True)

        f2 = ttk.LabelFrame(
            self.tab_auto, text="Таблица 2. Характеристики приборов ВС", padding=8
        )
        f2.pack(fill=tk.BOTH, expand=True, padx=15, pady=(5, 12))

        self.tree_auto_dev = ttk.Treeview(
            f2, columns=("id", "k_isp"), show="headings", height=6
        )
        self.tree_auto_dev.heading("id", text="№ прибора")
        self.tree_auto_dev.column("id", anchor=tk.CENTER, width=150)
        self.tree_auto_dev.heading("k_isp", text="Коэффициент использования (K_исп)")
        self.tree_auto_dev.column("k_isp", anchor=tk.CENTER, width=250)
        self.tree_auto_dev.pack(fill=tk.BOTH, expand=True)

    def _on_step(self):
        self.model.step()
        self._update_display()

    def _on_multi_step(self, count: int):
        for _ in range(count):
            self.model.step()
        self._update_display()

    def _on_reset(self):
        try:
            self.model = self._read_model_from_inputs()
            self._update_display()
        except ValueError as e:
            messagebox.showerror("Ошибка параметров", str(e))

    def _run_auto_mode(self):
        try:
            self.model = self._read_model_from_inputs()
            self.lbl_auto_res.config(text="Выполняется расчет...")
            self.root.update_idletasks()

            stats = self.model.run_auto()

            self.lbl_auto_res.config(
                text=f"Готово! Сгенерировано заявок: {stats['total_gen']} | "
                f"Общее время реализации: {stats['total_time']:.2f}"
            )

            for item in self.tree_auto_src.get_children():
                self.tree_auto_src.delete(item)
            for s in stats["sources"]:
                self.tree_auto_src.insert(
                    "",
                    tk.END,
                    values=(
                        f"И{s['id']}",
                        s["gen"],
                        f"{s['p_otk']:.4f}",
                        f"{s['t_preb']:.4f}",
                        f"{s['t_bp']:.4f}",
                        f"{s['t_obsl']:.4f}",
                        f"{s['d_bp']:.4f}",
                        f"{s['d_obsl']:.4f}",
                    ),
                )

            for item in self.tree_auto_dev.get_children():
                self.tree_auto_dev.delete(item)
            for d in stats["devices"]:
                self.tree_auto_dev.insert(
                    "", tk.END, values=(f"П{d['id']}", f"{d['k_isp']:.4f}")
                )

        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Ошибка", str(e))

    def _update_display(self):
        active_pkg = self.model.dispatcher_get.active_package_source
        self.lbl_time.config(
            text=f"Время: {self.model.current_time:.3f} | "
            f"Указатель прибора (Д2П2): П{self.model.dispatcher_get.device_pointer + 1} | "
            f"Активный пакет (Д2Б5): {'И' + str(active_pkg) if active_pkg else 'нет'}"
        )
        self.lbl_action.config(text=self.model.last_action_desc)

        for item in self.tree_cal.get_children():
            self.tree_cal.delete(item)
        for i in range(self.model.num_sources):
            self.tree_cal.insert(
                "",
                tk.END,
                values=(
                    f"И{i + 1}",
                    f"{self.model.next_gen_times[i]:.3f}",
                    "Генерация",
                    self.model.sources[i].req_counter,
                    self.model.dropped_counters[i],
                ),
            )

        for item in self.tree_buf.get_children():
            self.tree_buf.delete(item)
        for idx, req in enumerate(self.model.buffer.queue):
            if req:
                self.tree_buf.insert(
                    "",
                    tk.END,
                    values=(
                        f"#{idx + 1}",
                        str(req),
                        f"И{req.get_source_id()}",
                        f"{req.get_generation_time():.3f}",
                    ),
                )
            else:
                self.tree_buf.insert("", tk.END, values=(f"#{idx + 1}", "—", "—", "—"))

        for item in self.tree_dev.get_children():
            self.tree_dev.delete(item)
        for i, dev in enumerate(self.model.devices):
            self.tree_dev.insert(
                "",
                tk.END,
                values=(
                    f"П{i + 1}",
                    "Занят" if dev.is_busy else "Свободен",
                    str(dev.current_req) if dev.current_req else "—",
                    f"{self.model.device_release_times[i]:.3f}" if dev.is_busy else "—",
                ),
            )
