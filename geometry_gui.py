#!/usr/bin/env python3
"""Графический интерфейс геометрического калькулятора (tkinter).

Запуск: python geometry_gui.py
Файл geometry_calculator.py должен лежать рядом.
"""
import contextlib
import math
import random
import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont

import geometry_calculator as geo
from geometry_calculator import PI, fmt


# ----------------------------------------------------- разбор значений ---
def num(s, name, positive=True):
    s = s.strip().replace(",", ".")
    try:
        v = float(s)
    except ValueError:
        raise ValueError(f"«{name}»: введите число") from None
    if not math.isfinite(v):
        raise ValueError(f"«{name}»: введите конечное число")
    if positive and v <= 0:
        raise ValueError(f"«{name}» должно быть больше нуля")
    return v


def integer(s, name, lo, hi):
    v = num(s, name)
    if v != int(v) or not lo <= v <= hi:
        raise ValueError(f"«{name}»: целое число от {lo} до {hi}")
    return int(v)


# ------------------------------------------- формулы калькулятора ---
# Каждая функция получает список строк из полей, возвращает список строк результата.
def f_circle(v):
    r = num(v[0], "Радиус")
    return [f"Длина окружности = {fmt(2 * PI * r)}", f"Площадь = {fmt(PI * r * r)}"]


def f_rectangle(v):
    a, b = num(v[0], "a"), num(v[1], "b")
    return [f"Площадь = {fmt(a * b)}", f"Периметр = {fmt(2 * (a + b))}",
            f"Диагональ = {fmt(math.hypot(a, b))}"]


def _triangle_report(a, b, c, area):
    if math.isfinite(area) and area <= 1e-12 * a * b:
        raise ValueError("треугольник вырожденный (площадь равна нулю)")
    p = a + b + c
    return [f"Стороны: {fmt(a)}, {fmt(b)}, {fmt(c)}", f"Периметр = {fmt(p)}",
            f"Площадь = {fmt(area)}", f"Радиус вписанной окружности = {fmt(2 * area / p)}",
            f"Радиус описанной окружности = {fmt(a * b * c / (4 * area))}"]


def f_triangle_sss(v):
    a, b, c = num(v[0], "a"), num(v[1], "b"), num(v[2], "c")
    return _triangle_report(a, b, c, geo.heron(a, b, c))


def f_triangle_sas(v):
    a, b, g = num(v[0], "a"), num(v[1], "b"), num(v[2], "Угол")
    if g >= 180:
        raise ValueError("Угол должен быть меньше 180°")
    c, area = geo.sas_triangle(a, b, g)
    return _triangle_report(a, b, c, area)


def f_triangle_bh(v):
    b, h = num(v[0], "Основание"), num(v[1], "Высота")
    return [f"Площадь = {fmt(b * h / 2)}"]


def f_trapezoid(v):
    a, b, h = num(v[0], "a"), num(v[1], "b"), num(v[2], "Высота")
    return [f"Площадь = {fmt((a + b) / 2 * h)}", f"Средняя линия = {fmt((a + b) / 2)}"]


def f_regular(v):
    n, a = integer(v[0], "Число сторон", 3, 100), num(v[1], "Сторона")
    ap = a / (2 * math.tan(PI / n))
    return [f"Периметр = {fmt(n * a)}", f"Площадь = {fmt(n * a * ap / 2)}",
            f"Апофема (r вписанной) = {fmt(ap)}",
            f"R описанной = {fmt(a / (2 * math.sin(PI / n)))}",
            f"Угол при вершине = {fmt((n - 2) * 180 / n)}°"]


def f_polygon(v):
    pts = []
    for part in v[0].replace("\n", ";").split(";"):
        if not part.strip():
            continue
        xy = part.replace(",", " ").split()
        if len(xy) != 2:
            raise ValueError("Формат вершин: x y; x y; x y (через точку с запятой)")
        pts.append((num(xy[0], "x", False), num(xy[1], "y", False)))
    geo.check_polygon(pts)
    per = sum(math.dist(pts[i], pts[(i + 1) % len(pts)]) for i in range(len(pts)))
    return [f"Вершин: {len(pts)}", f"Площадь = {fmt(geo.polygon_area(pts))}", f"Периметр = {fmt(per)}"]


def f_points(v):
    x1, y1 = num(v[0], "x1", False), num(v[1], "y1", False)
    x2, y2 = num(v[2], "x2", False), num(v[3], "y2", False)
    out = [f"Расстояние = {fmt(math.dist((x1, y1), (x2, y2)))}",
           f"Середина = ({fmt((x1 + x2) / 2)}; {fmt((y1 + y2) / 2)})"]
    if x1 == x2 and y1 == y2:
        return out
    out.append("Прямая: " + geo.line_through(x1, y1, x2, y2))
    return out


def f_sphere(v):
    r = num(v[0], "Радиус")
    return [f"Площадь поверхности = {fmt(4 * PI * r * r)}", f"Объём = {fmt(4 / 3 * PI * r ** 3)}"]


def f_cylinder(v):
    r, h = num(v[0], "Радиус"), num(v[1], "Высота")
    return [f"Боковая поверхность = {fmt(2 * PI * r * h)}",
            f"Полная поверхность = {fmt(2 * PI * r * (r + h))}", f"Объём = {fmt(PI * r * r * h)}"]


def f_cone(v):
    r, h = num(v[0], "Радиус"), num(v[1], "Высота")
    l = math.hypot(r, h)
    return [f"Образующая = {fmt(l)}", f"Боковая поверхность = {fmt(PI * r * l)}",
            f"Полная поверхность = {fmt(PI * r * (r + l))}", f"Объём = {fmt(PI * r * r * h / 3)}"]


def f_box(v):
    a, b, c = num(v[0], "Длина"), num(v[1], "Ширина"), num(v[2], "Высота")
    return [f"Объём = {fmt(a * b * c)}", f"Площадь поверхности = {fmt(2 * (a * b + b * c + a * c))}",
            f"Диагональ = {fmt(math.sqrt(a * a + b * b + c * c))}"]


def f_pyramid(v):
    n, a, h = integer(v[0], "Число сторон", 3, 50), num(v[1], "Сторона"), num(v[2], "Высота")
    ap = a / (2 * math.tan(PI / n))
    base = n * a * ap / 2
    slant = math.hypot(h, ap)
    side = n * a * slant / 2
    return [f"Площадь основания = {fmt(base)}", f"Апофема боковой грани = {fmt(slant)}",
            f"Боковая поверхность = {fmt(side)}", f"Полная поверхность = {fmt(base + side)}",
            f"Объём = {fmt(base * h / 3)}"]


# (название, подписи полей, функция)
FIGURES = [
    ("Круг / окружность", ["Радиус"], f_circle),
    ("Прямоугольник", ["Сторона a", "Сторона b"], f_rectangle),
    ("Треугольник: три стороны", ["Сторона a", "Сторона b", "Сторона c"], f_triangle_sss),
    ("Треугольник: две стороны и угол", ["Сторона a", "Сторона b", "Угол между ними (°)"], f_triangle_sas),
    ("Треугольник: основание и высота", ["Основание", "Высота"], f_triangle_bh),
    ("Трапеция", ["Основание a", "Основание b", "Высота"], f_trapezoid),
    ("Правильный многоугольник", ["Число сторон", "Длина стороны"], f_regular),
    ("Многоугольник по координатам", ["Вершины: x y; x y; ..."], f_polygon),
    ("Две точки", ["x1", "y1", "x2", "y2"], f_points),
    ("Шар", ["Радиус"], f_sphere),
    ("Цилиндр", ["Радиус", "Высота"], f_cylinder),
    ("Конус", ["Радиус основания", "Высота"], f_cone),
    ("Параллелепипед", ["Длина", "Ширина", "Высота"], f_box),
    ("Правильная пирамида", ["Число сторон основания", "Сторона основания", "Высота пирамиды"], f_pyramid),
]


# ------------------------------------------------------ вкладка: калькулятор ---
class CalculatorTab(ttk.Frame):
    def __init__(self, master):
        super().__init__(master, padding=12)
        self.entries = []

        top = ttk.Frame(self)
        top.pack(fill="x")
        ttk.Label(top, text="Фигура:").pack(side="left")
        self.combo = ttk.Combobox(top, state="readonly", width=38,
                                  values=[f[0] for f in FIGURES])
        self.combo.pack(side="left", padx=8)
        self.combo.current(0)
        self.combo.bind("<<ComboboxSelected>>", lambda e: self.build_fields())

        self.fields = ttk.Frame(self)
        self.fields.pack(fill="x", pady=10)

        ttk.Button(self, text="Вычислить", command=self.calculate).pack(anchor="w")

        self.result = tk.Text(self, height=12, state="disabled", font="TkFixedFont",
                              wrap="word", relief="solid", borderwidth=1)
        self.result.pack(fill="both", expand=True, pady=(10, 0))
        self.build_fields()

    def build_fields(self):
        for w in self.fields.winfo_children():
            w.destroy()
        self.entries = []
        _, labels, _ = FIGURES[self.combo.current()]
        for i, text in enumerate(labels):
            ttk.Label(self.fields, text=text + ":").grid(row=i, column=0, sticky="w", pady=3)
            e = ttk.Entry(self.fields, width=36 if len(labels) == 1 else 18)
            e.grid(row=i, column=1, sticky="w", padx=8)
            e.bind("<Return>", lambda ev: self.calculate())
            self.entries.append(e)
        if self.entries:
            self.entries[0].focus_set()
        self.show([])

    def show(self, lines):
        self.result.configure(state="normal")
        self.result.delete("1.0", "end")
        self.result.insert("1.0", "\n".join(lines))
        self.result.configure(state="disabled")

    def calculate(self):
        func = FIGURES[self.combo.current()][2]
        try:
            lines = func([e.get() for e in self.entries])
        except (ValueError, ZeroDivisionError, OverflowError) as err:
            self.show([f"Ошибка: {err}"])
            return
        self.show(lines)


# --------------------------------------------------------- вкладка: тренажёр ---
class QuizTab(ttk.Frame):
    LEVEL_NAMES = ["Лёгкий", "Средний", "Сложный", "Смешанный"]

    def __init__(self, master):
        super().__init__(master, padding=12)
        self.active = False
        self.score = self.asked = self.number = self.total = 0
        self.hints = ()
        self.shown = 0
        self.answered = False
        self.answer = 0.0

        # настройки
        setup = ttk.Frame(self)
        setup.pack(fill="x")
        ttk.Label(setup, text="Уровень:").pack(side="left")
        self.level = ttk.Combobox(setup, state="readonly", width=12, values=self.LEVEL_NAMES)
        self.level.current(0)
        self.level.pack(side="left", padx=6)
        ttk.Label(setup, text="Задач:").pack(side="left", padx=(10, 0))
        self.count = ttk.Spinbox(setup, from_=1, to=20, width=4)
        self.count.set(5)
        self.count.pack(side="left", padx=6)
        ttk.Button(setup, text="Начать", command=self.start).pack(side="left", padx=10)

        self.status = ttk.Label(self, text="Выберите уровень и нажмите «Начать».")
        self.status.pack(anchor="w", pady=(12, 4))

        # шрифты берём из системных именованных, чтобы не зависеть от установленных гарнитур
        self.font_big = tkfont.nametofont("TkDefaultFont").copy()
        self.font_big.configure(size=13)
        self.font_mid = tkfont.nametofont("TkDefaultFont").copy()
        self.font_mid.configure(size=11)

        self.question = ttk.Label(self, text="", wraplength=520, justify="left",
                                 font=self.font_big, anchor="w")
        self.question.pack(fill="x", pady=6)

        row = ttk.Frame(self)
        row.pack(fill="x", pady=6)
        ttk.Label(row, text="Ответ:").pack(side="left")
        self.entry = ttk.Entry(row, width=18, state="disabled")
        self.entry.pack(side="left", padx=8)
        self.entry.bind("<Return>", lambda e: self.check())
        self.btn_check = ttk.Button(row, text="Проверить", command=self.check, state="disabled")
        self.btn_check.pack(side="left")
        self.btn_hint = ttk.Button(row, text="Подсказка", command=self.hint, state="disabled")
        self.btn_hint.pack(side="left", padx=6)
        self.btn_next = ttk.Button(row, text="Дальше →", command=self.next_problem, state="disabled")
        self.btn_next.pack(side="left")

        self.feedback = ttk.Label(self, text="", wraplength=520, justify="left",
                                  font=self.font_mid, anchor="w")
        self.feedback.pack(fill="x", pady=(8, 0))
        self.hint_box = tk.Label(self, text="", wraplength=520, justify="left", anchor="w",
                                 fg="#7a5200", bg="#fff6d6", font=self.font_mid, padx=8, pady=6)

        self.score_label = ttk.Label(self, text="")
        self.score_label.pack(anchor="w", pady=(14, 0))

    def start(self):
        try:
            self.total = max(1, min(20, int(self.count.get())))
        except ValueError:
            messagebox.showerror("Ошибка", "Количество задач — целое число от 1 до 20.")
            return
        self.active = True
        self.score = self.asked = self.number = 0
        self.next_problem()

    def next_problem(self):
        if self.number >= self.total:
            self.finish()
            return
        self.number += 1
        idx = self.level.current()
        lvl = idx + 1 if idx < 3 else random.randint(1, 3)
        text, self.answer, self.hints, name = geo.new_problem(lvl)
        self.shown = 0
        self.answered = False
        self.status.configure(text=f"Задача {self.number} из {self.total} · {name}")
        self.question.configure(text=text)
        self.feedback.configure(text="")
        self.hint_box.pack_forget()
        self.entry.configure(state="normal")
        self.entry.delete(0, "end")
        self.entry.focus_set()
        self.btn_check.configure(state="normal")
        self.btn_hint.configure(state="normal", text="Подсказка")
        self.btn_next.configure(state="normal", text="Пропустить")
        self.update_score()

    def hint(self):
        if self.shown >= len(self.hints):
            return
        parts = [f"Подсказка {i + 1}: {self.hints[i]}" for i in range(self.shown + 1)]
        self.shown += 1
        self.hint_box.configure(text="\n".join(parts))
        self.hint_box.pack(fill="x", pady=(8, 0), before=self.score_label)
        if self.shown >= len(self.hints):
            self.btn_hint.configure(state="disabled")
        else:
            self.btn_hint.configure(text="Ещё подсказка")

    def check(self):
        if not self.active or self.answered:
            return
        raw = self.entry.get().strip().replace(",", ".")
        try:
            value = float(raw)
        except ValueError:
            self.feedback.configure(text="Введите число.", foreground="#b00020")
            return
        self.answered = True
        self.asked += 1
        if geo.is_correct(value, self.answer):
            self.score += 1
            extra = " (с подсказкой)" if self.shown else ""
            self.feedback.configure(text=f"✓ Верно!{extra}", foreground="#1b7f3b")
        else:
            self.feedback.configure(text=f"✗ Неверно. Правильный ответ: {self.answer:.2f}", foreground="#b00020")
        self.entry.configure(state="disabled")
        self.btn_check.configure(state="disabled")
        self.btn_hint.configure(state="disabled")
        last = self.number >= self.total
        self.btn_next.configure(text="Результат" if last else "Дальше →")
        self.update_score()

    def update_score(self):
        self.score_label.configure(text=f"Правильных ответов: {self.score} из {self.asked}")

    def finish(self):
        self.active = False
        for w in (self.entry, self.btn_check, self.btn_hint, self.btn_next):
            w.configure(state="disabled")
        self.hint_box.pack_forget()
        self.status.configure(text="Тренировка завершена.")
        if self.asked:
            self.question.configure(text=geo.grade_text(self.score, self.asked))
        else:
            self.question.configure(text="Вы не ответили ни на одну задачу.")
        self.feedback.configure(text="Нажмите «Начать», чтобы сыграть ещё раз.", foreground="#444444")


# --------------------------------------------------------------------- main ---
def main():
    root = tk.Tk()
    root.title("Геометрический калькулятор")
    root.geometry("640x560")
    root.minsize(560, 500)
    with contextlib.suppress(tk.TclError):
        ttk.Style().theme_use("clam")
    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True, padx=8, pady=8)
    nb.add(CalculatorTab(nb), text="Калькулятор")
    nb.add(QuizTab(nb), text="Тренажёр")
    root.mainloop()


if __name__ == "__main__":
    main()
