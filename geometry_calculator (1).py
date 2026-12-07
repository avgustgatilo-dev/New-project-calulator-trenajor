#!/usr/bin/env python3
"""Геометрический калькулятор.

Режимы:
  1. Калькулятор фигур (плоские и объёмные)
  2. Тренажёр: задачи трёх уровней сложности (лёгкий / средний / сложный)

Запуск: python geometry_calculator.py
"""
import math
import random

PI = math.pi


# ---------------------------------------------------------------- ввод ---
def ask_float(prompt, positive=True):
    """Запрашивает число (допускается запятая). positive=True -> только > 0."""
    while True:
        raw = input(prompt).strip().replace(",", ".")
        try:
            value = float(raw)
        except ValueError:
            print("  Введите число.")
            continue
        if not math.isfinite(value):
            print("  Введите конечное число.")
            continue
        if positive and value <= 0:
            print("  Число должно быть больше нуля.")
            continue
        return value


def ask_int(prompt, lo, hi):
    while True:
        raw = input(prompt).strip()
        if raw.isdecimal() and lo <= int(raw) <= hi:
            return int(raw)
        print(f"  Введите целое число от {lo} до {hi}.")


def fmt(x):
    if not math.isfinite(x):
        raise OverflowError("число слишком большое для вычисления")
    s = f"{x:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s   # без «-0» для крошечных отрицательных чисел


# ----------------------------------------------------- формулы (чистые) ---
def heron(a, b, c):
    """Площадь по трём сторонам — устойчивая форма формулы Герона (Кахан):
    стороны по убыванию a >= b >= c, скобки не менять. Обычная p(p-a)(p-b)(p-c)
    у «тонких» треугольников теряет почти все верные цифры."""
    a, b, c = sorted((a, b, c), reverse=True)
    if not a - b < c:
        raise ValueError("Такого треугольника не существует (нарушено неравенство треугольника).")
    return math.sqrt((a + (b + c)) * (c - (a - b)) * (c + (a - b)) * (a + (b - c))) / 4


def sas_triangle(a, b, g):
    """Две стороны и угол между ними (в градусах) -> (третья сторона, площадь).
    c² = (a-b)² + 4ab·sin²(γ/2) — то же, что теорема косинусов, но без вычитания близких чисел;
    sin γ берём от острого угла (180° - γ вычитается точно), иначе у γ ≈ 180° пропадают цифры."""
    hs = math.sin(math.radians(g / 2))
    c = math.sqrt((a - b) ** 2 + 4 * a * b * hs * hs)
    area = 0.5 * a * b * math.sin(math.radians(180 - g if g > 90 else g))
    return c, area


def line_through(x1, y1, x2, y2):
    """Уравнение прямой через две различные точки в виде текста."""
    if x1 == x2:
        return f"x = {fmt(x1)}"
    k = (y2 - y1) / (x2 - x1)
    b = y1 - k * x1
    ks, bs = fmt(k), fmt(abs(b))
    if ks == "0":                           # горизонтальная прямая
        return f"y = {'-' if b < 0 and bs != '0' else ''}{bs}"
    return f"y = {ks}x" + ("" if bs == "0" else f" {'-' if b < 0 else '+'} {bs}")


def polygon_area(points):
    """Площадь многоугольника по формуле Гаусса (шнуровки). Вершины сдвинуты к первой,
    чтобы далёкие от нуля координаты не съедали точность."""
    x0, y0 = points[0]
    s = 0
    for i in range(len(points)):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % len(points)]
        s += (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    return abs(s) / 2


def _segments_intersect(p1, p2, p3, p4):
    """Пересекаются ли отрезки p1p2 и p3p4 (включая касание и наложение)."""
    def orient(a, b, c):
        # значения в пределах ошибки округления считаем нулём (точки 0.2 0.1 / 0.3 0.15 лежат на одной прямой)
        ux, uy, wx, wy = b[0] - a[0], b[1] - a[1], c[0] - a[0], c[1] - a[1]
        d = ux * wy - uy * wx
        m = max(abs(a[0]), abs(a[1]), abs(b[0]), abs(b[1]), abs(c[0]), abs(c[1]))
        return 0 if abs(d) <= 1e-14 * m * (math.hypot(ux, uy) + math.hypot(wx, wy)) else d

    def on_segment(a, b, c):
        return min(a[0], b[0]) <= c[0] <= max(a[0], b[0]) and min(a[1], b[1]) <= c[1] <= max(a[1], b[1])

    d1, d2 = orient(p3, p4, p1), orient(p3, p4, p2)
    d3, d4 = orient(p1, p2, p3), orient(p1, p2, p4)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return True
    return ((d1 == 0 and on_segment(p3, p4, p1)) or (d2 == 0 and on_segment(p3, p4, p2)) or
            (d3 == 0 and on_segment(p1, p2, p3)) or (d4 == 0 and on_segment(p1, p2, p4)))


def check_polygon(points):
    """Бросает ValueError, если многоугольник вырожденный или его стороны пересекаются
    (для такого многоугольника формула шнуровки даёт неверную площадь)."""
    n = len(points)
    if n < 3:
        raise ValueError("нужно минимум 3 вершины")
    for i in range(n):
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue  # соседние стороны всегда имеют общую вершину
            if _segments_intersect(points[i], points[(i + 1) % n], points[j], points[(j + 1) % n]):
                raise ValueError("стороны многоугольника пересекаются — введите вершины в порядке обхода")
    w = max(p[0] for p in points) - min(p[0] for p in points)
    h = max(p[1] for p in points) - min(p[1] for p in points)
    if polygon_area(points) <= 1e-12 * (w * w + h * h):
        raise ValueError("многоугольник вырожденный (площадь равна нулю)")


def angle_between(v1, v2):
    dot = v1[0] * v2[0] + v1[1] * v2[1]
    n = math.hypot(*v1) * math.hypot(*v2)
    return math.degrees(math.acos(max(-1, min(1, dot / n))))


# ------------------------------------------------------ режим: калькулятор ---
def calc_circle():
    r = ask_float("Радиус: ")
    print(f"Длина окружности = {fmt(2 * PI * r)}\nПлощадь = {fmt(PI * r * r)}")


def calc_rectangle():
    a = ask_float("Сторона a: ")
    b = ask_float("Сторона b: ")
    print(f"Площадь = {fmt(a * b)}\nПериметр = {fmt(2 * (a + b))}\nДиагональ = {fmt(math.hypot(a, b))}")


def calc_triangle():
    print("Задайте треугольник: 1 - три стороны, 2 - две стороны и угол между ними, 3 - основание и высота")
    mode = ask_int("Выбор: ", 1, 3)
    try:
        if mode == 1:
            a, b, c = (ask_float(f"Сторона {n}: ") for n in "abc")
            area = heron(a, b, c)
        elif mode == 2:
            a = ask_float("Сторона a: ")
            b = ask_float("Сторона b: ")
            g = ask_float("Угол между ними (градусы, больше 0 и меньше 180): ")
            if g >= 180:
                raise ValueError("Угол должен быть меньше 180°.")
            c, area = sas_triangle(a, b, g)
        else:
            base = ask_float("Основание: ")
            h = ask_float("Высота: ")
            area = 0.5 * base * h
            print(f"Площадь = {fmt(area)}")
            return
    except (ValueError, ZeroDivisionError, OverflowError) as e:
        print("  Ошибка:", e)
        return
    if math.isfinite(area) and area <= 1e-12 * a * b:
        print("  Ошибка: треугольник вырожденный (площадь равна нулю).")
        return
    p = a + b + c
    print(f"Третья/все стороны: {fmt(a)}, {fmt(b)}, {fmt(c)}")
    print(f"Периметр = {fmt(p)}\nПлощадь = {fmt(area)}")
    print(f"Радиус вписанной окружности = {fmt(2 * area / p)}")
    print(f"Радиус описанной окружности = {fmt(a * b * c / (4 * area))}")


def calc_trapezoid():
    a = ask_float("Основание a: ")
    b = ask_float("Основание b: ")
    h = ask_float("Высота: ")
    print(f"Площадь = {fmt((a + b) / 2 * h)}\nСредняя линия = {fmt((a + b) / 2)}")


def calc_regular_polygon():
    n = ask_int("Число сторон (3..100): ", 3, 100)
    a = ask_float("Длина стороны: ")
    apothem = a / (2 * math.tan(PI / n))
    R = a / (2 * math.sin(PI / n))
    print(f"Периметр = {fmt(n * a)}\nПлощадь = {fmt(n * a * apothem / 2)}")
    print(f"Апофема (r вписанной) = {fmt(apothem)}\nR описанной = {fmt(R)}")
    print(f"Угол при вершине = {fmt((n - 2) * 180 / n)}°")


def calc_polygon_coords():
    n = ask_int("Число вершин (3..20): ", 3, 20)
    pts = []
    for i in range(n):
        x = ask_float(f"  x{i + 1}: ", positive=False)
        y = ask_float(f"  y{i + 1}: ", positive=False)
        pts.append((x, y))
    check_polygon(pts)
    per = sum(math.dist(pts[i], pts[(i + 1) % n]) for i in range(n))
    print(f"Площадь = {fmt(polygon_area(pts))}\nПериметр = {fmt(per)}")


def calc_two_points():
    x1 = ask_float("x1: ", False); y1 = ask_float("y1: ", False)
    x2 = ask_float("x2: ", False); y2 = ask_float("y2: ", False)
    print(f"Расстояние = {fmt(math.dist((x1, y1), (x2, y2)))}")
    print(f"Середина = ({fmt((x1 + x2) / 2)}; {fmt((y1 + y2) / 2)})")
    if x1 == x2 and y1 == y2:
        return
    print("Прямая: " + line_through(x1, y1, x2, y2))


def calc_sphere():
    r = ask_float("Радиус: ")
    print(f"Площадь поверхности = {fmt(4 * PI * r * r)}\nОбъём = {fmt(4 / 3 * PI * r ** 3)}")


def calc_cylinder():
    r = ask_float("Радиус: ")
    h = ask_float("Высота: ")
    print(f"Боковая поверхность = {fmt(2 * PI * r * h)}")
    print(f"Полная поверхность = {fmt(2 * PI * r * (r + h))}\nОбъём = {fmt(PI * r * r * h)}")


def calc_cone():
    r = ask_float("Радиус основания: ")
    h = ask_float("Высота: ")
    l = math.hypot(r, h)
    print(f"Образующая = {fmt(l)}")
    print(f"Боковая поверхность = {fmt(PI * r * l)}")
    print(f"Полная поверхность = {fmt(PI * r * (r + l))}\nОбъём = {fmt(PI * r * r * h / 3)}")


def calc_box():
    a = ask_float("Длина: ")
    b = ask_float("Ширина: ")
    c = ask_float("Высота: ")
    print(f"Объём = {fmt(a * b * c)}\nПлощадь поверхности = {fmt(2 * (a * b + b * c + a * c))}")
    print(f"Диагональ = {fmt(math.sqrt(a * a + b * b + c * c))}")


def calc_pyramid():
    n = ask_int("Число сторон правильного основания (3..50): ", 3, 50)
    a = ask_float("Сторона основания: ")
    h = ask_float("Высота пирамиды: ")
    apothem = a / (2 * math.tan(PI / n))
    base = n * a * apothem / 2
    slant = math.hypot(h, apothem)
    side = n * a * slant / 2
    print(f"Площадь основания = {fmt(base)}\nАпофема боковой грани = {fmt(slant)}")
    print(f"Боковая поверхность = {fmt(side)}\nПолная поверхность = {fmt(base + side)}")
    print(f"Объём = {fmt(base * h / 3)}")


CALC_MENU = [
    ("Круг / окружность", calc_circle),
    ("Прямоугольник", calc_rectangle),
    ("Треугольник", calc_triangle),
    ("Трапеция", calc_trapezoid),
    ("Правильный многоугольник", calc_regular_polygon),
    ("Многоугольник по координатам", calc_polygon_coords),
    ("Две точки (расстояние, середина, прямая)", calc_two_points),
    ("Шар", calc_sphere),
    ("Цилиндр", calc_cylinder),
    ("Конус", calc_cone),
    ("Параллелепипед", calc_box),
    ("Правильная пирамида", calc_pyramid),
]


def calculator_mode():
    while True:
        print("\n=== КАЛЬКУЛЯТОР ===")
        for i, (name, _) in enumerate(CALC_MENU, 1):
            print(f"{i:2}. {name}")
        print(" 0. Назад")
        c = ask_int("Выбор: ", 0, len(CALC_MENU))
        if c == 0:
            return
        print()
        try:
            CALC_MENU[c - 1][1]()
        except (ValueError, ZeroDivisionError, OverflowError) as e:
            print("  Ошибка вычисления:", e)


# ------------------------------------------------------------ режим: задачи ---
# Каждый генератор возвращает (текст, правильный ответ, единицы)

def easy_rect_area():
    a, b = random.randint(3, 20), random.randint(3, 20)
    return f"Стороны прямоугольника {a} и {b}. Найдите его площадь.", a * b, ""


def easy_rect_perimeter():
    a, b = random.randint(3, 25), random.randint(3, 25)
    return f"Стороны прямоугольника {a} и {b}. Найдите периметр.", 2 * (a + b), ""


def easy_circle_length():
    r = random.randint(1, 12)
    return f"Радиус окружности {r}. Найдите длину окружности.", 2 * PI * r, ""


def easy_triangle_area():
    b, h = random.randint(4, 24), random.randint(3, 20)
    return f"Основание треугольника {b}, высота {h}. Найдите площадь.", b * h / 2, ""


def easy_third_angle():
    a, b = random.randint(30, 80), random.randint(30, 80)
    return f"В треугольнике два угла равны {a}° и {b}°. Найдите третий угол (в градусах).", 180 - a - b, ""


def easy_cube_volume():
    a = random.randint(2, 12)
    return f"Ребро куба равно {a}. Найдите его объём.", a ** 3, ""


def medium_pythagoras():
    a, b, c = random.choice([(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29)])
    k = random.randint(1, 4)
    a, b, c = a * k, b * k, c * k
    return f"Катеты прямоугольного треугольника {a} и {b}. Найдите гипотенузу.", c, ""


def medium_heron():
    a, b, c = random.choice([(13, 14, 15), (5, 12, 13), (9, 10, 17), (7, 15, 20), (6, 25, 29), (17, 25, 26)])
    return f"Стороны треугольника {a}, {b}, {c}. Найдите площадь.", heron(a, b, c), ""


def medium_trapezoid():
    a, b, h = random.randint(4, 14), random.randint(15, 30), random.randint(3, 15)
    return f"Основания трапеции {a} и {b}, высота {h}. Найдите площадь.", (a + b) / 2 * h, ""


def medium_cylinder_volume():
    r, h = random.randint(2, 9), random.randint(3, 15)
    return f"Радиус основания цилиндра {r}, высота {h}. Найдите объём.", PI * r * r * h, ""


def medium_sector():
    r, deg = random.randint(3, 12), random.choice([30, 45, 60, 90, 120, 150])
    return f"Радиус круга {r}. Найдите площадь сектора с углом {deg}°.", PI * r * r * deg / 360, ""


def medium_polygon_angle():
    n = random.choice([5, 6, 8, 9, 10, 12])
    return f"Найдите (в градусах) угол правильного {n}-угольника.", (n - 2) * 180 / n, ""


def medium_cone_volume():
    r, h = random.randint(2, 9), random.randint(3, 15)
    return f"Радиус основания конуса {r}, высота {h}. Найдите объём.", PI * r * r * h / 3, ""


def hard_cosine_law():
    a, b, g = random.randint(5, 15), random.randint(5, 15), random.choice([60, 120, 90, 45])
    c = math.sqrt(a * a + b * b - 2 * a * b * math.cos(math.radians(g)))
    return f"В треугольнике стороны {a} и {b}, угол между ними {g}°. Найдите третью сторону.", c, ""


def hard_inradius():
    a, b, c = random.choice([(13, 14, 15), (5, 12, 13), (17, 25, 26), (9, 10, 17)])
    s = heron(a, b, c)
    return f"Найдите радиус вписанной окружности треугольника со сторонами {a}, {b}, {c}.", 2 * s / (a + b + c), ""


def hard_circumradius():
    a, b, c = random.choice([(13, 14, 15), (5, 12, 13), (17, 25, 26), (7, 15, 20)])
    s = heron(a, b, c)
    return f"Найдите радиус описанной окружности треугольника со сторонами {a}, {b}, {c}.", a * b * c / (4 * s), ""


def hard_shoelace():
    pts = [(random.randint(-6, 0), random.randint(-6, 0)),
           (random.randint(1, 8), random.randint(-6, 0)),
           (random.randint(1, 8), random.randint(1, 8)),
           (random.randint(-6, 0), random.randint(1, 8))]
    text = "Найдите площадь четырёхугольника с вершинами " + ", ".join(f"({x}; {y})" for x, y in pts) + "."
    return text, polygon_area(pts), ""


def hard_vectors_angle():
    v1 = (random.randint(1, 8), random.randint(1, 8))
    v2 = (random.randint(-8, -1), random.randint(1, 8))
    return f"Найдите угол (в градусах) между векторами {v1} и {v2}.", angle_between(v1, v2), ""


def hard_cone_surface():
    r, h = random.choice([(3, 4), (5, 12), (6, 8), (8, 15), (9, 12)])
    return f"Радиус основания конуса {r}, высота {h}. Найдите площадь полной поверхности.", PI * r * (r + math.hypot(r, h)), ""


def hard_median():
    a, b, c = random.choice([(6, 8, 10), (13, 14, 15), (10, 10, 12), (7, 9, 12)])
    m = 0.5 * math.sqrt(2 * b * b + 2 * c * c - a * a)
    return f"Стороны треугольника {a}, {b}, {c}. Найдите медиану, проведённую к стороне {a}.", m, ""


def hard_sphere_in_cube():
    a = random.choice([4, 6, 8, 10, 12])
    return (f"В куб с ребром {a} вписан шар. Найдите объём шара.", 4 / 3 * PI * (a / 2) ** 3, "")


def hard_pyramid():
    a, h = random.choice([(6, 4), (8, 3), (10, 12), (12, 8)])
    return (f"Основание правильной четырёхугольной пирамиды — квадрат со стороной {a}, высота {h}. "
            f"Найдите площадь боковой поверхности."), 2 * a * math.sqrt(h * h + (a / 2) ** 2), ""


LEVELS = {
    1: ("Лёгкий", [easy_rect_area, easy_rect_perimeter, easy_circle_length,
                   easy_triangle_area, easy_third_angle, easy_cube_volume]),
    2: ("Средний", [medium_pythagoras, medium_heron, medium_trapezoid, medium_cylinder_volume,
                    medium_sector, medium_polygon_angle, medium_cone_volume]),
    3: ("Сложный", [hard_cosine_law, hard_inradius, hard_circumradius, hard_shoelace, hard_vectors_angle,
                    hard_cone_surface, hard_median, hard_sphere_in_cube, hard_pyramid]),
}


# Подсказки: для каждого типа задачи две ступени —
# 1) какая формула/идея нужна, 2) как действовать по шагам.
HINTS = {
    "easy_rect_area": ("Площадь прямоугольника: S = a · b.",
                       "Перемножьте две заданные стороны."),
    "easy_rect_perimeter": ("Периметр прямоугольника: P = 2 · (a + b).",
                            "Сложите стороны и умножьте сумму на 2."),
    "easy_circle_length": ("Длина окружности: C = 2πr.",
                           "Умножьте радиус на 2, затем на π ≈ 3,14159."),
    "easy_triangle_area": ("Площадь треугольника: S = ½ · a · h.",
                           "Перемножьте основание и высоту и разделите на 2."),
    "easy_third_angle": ("Сумма углов треугольника равна 180°.",
                         "Вычтите из 180° два известных угла."),
    "easy_cube_volume": ("Объём куба: V = a³.",
                         "Умножьте ребро само на себя три раза."),
    "medium_pythagoras": ("Теорема Пифагора: c² = a² + b².",
                          "Сложите квадраты катетов и извлеките квадратный корень."),
    "medium_heron": ("Формула Герона: S = √(p(p−a)(p−b)(p−c)), где p = (a+b+c)/2 — полупериметр.",
                     "Сначала найдите p, затем три разности p−a, p−b, p−c, перемножьте всё и извлеките корень."),
    "medium_trapezoid": ("Площадь трапеции: S = (a + b)/2 · h.",
                         "Найдите полусумму оснований и умножьте на высоту."),
    "medium_cylinder_volume": ("Объём цилиндра: V = πr²h.",
                               "Площадь основания πr² умножьте на высоту."),
    "medium_sector": ("Площадь сектора: S = πr² · α/360.",
                      "Найдите площадь всего круга и возьмите долю α/360 от неё."),
    "medium_polygon_angle": ("Угол правильного n-угольника: (n − 2) · 180° / n.",
                             "Подставьте n: сумма углов (n−2)·180° делится на n равных углов."),
    "medium_cone_volume": ("Объём конуса: V = ⅓ πr²h.",
                           "Площадь основания πr² умножьте на высоту и разделите на 3."),
    "hard_cosine_law": ("Теорема косинусов: c² = a² + b² − 2ab·cos γ.",
                        "Вычислите a² + b², вычтите 2ab·cos γ и извлеките корень. cos 60° = 0,5; cos 90° = 0; cos 120° = −0,5; cos 45° ≈ 0,7071."),
    "hard_inradius": ("Радиус вписанной окружности: r = S / p, где p — полупериметр.",
                      "Площадь S найдите по формуле Герона, затем разделите на p = (a+b+c)/2."),
    "hard_circumradius": ("Радиус описанной окружности: R = abc / (4S).",
                          "Площадь S найдите по формуле Герона, затем разделите произведение сторон на 4S."),
    "hard_shoelace": ("Формула шнуровки: S = ½ |Σ (xᵢ·yᵢ₊₁ − xᵢ₊₁·yᵢ)|.",
                      "Обходите вершины по порядку (последняя соединяется с первой), для каждой пары считайте xᵢ·yᵢ₊₁ − xᵢ₊₁·yᵢ, сложите, возьмите модуль и разделите на 2."),
    "hard_vectors_angle": ("cos φ = (a·b) / (|a|·|b|), где a·b = x₁x₂ + y₁y₂.",
                           "Найдите скалярное произведение и длины векторов √(x²+y²), затем возьмите арккосинус и переведите в градусы."),
    "hard_cone_surface": ("Полная поверхность конуса: S = πr(r + l), где l — образующая.",
                          "Образующая l = √(r² + h²). Затем вычислите πr(r + l)."),
    "hard_median": ("Длина медианы: m = ½ √(2b² + 2c² − a²) (медиана к стороне a).",
                    "Подставьте стороны: удвойте квадраты b и c, вычтите a², извлеките корень и разделите на 2."),
    "hard_sphere_in_cube": ("Вписанный шар касается граней куба, поэтому его диаметр равен ребру: r = a/2.",
                            "Найдите r = a/2 и подставьте в V = 4/3 · πr³."),
    "hard_pyramid": ("Боковая поверхность правильной пирамиды: S = ½ · P · l, где l — апофема боковой грани.",
                     "Апофема l = √(h² + (a/2)²). У квадрата P = 4a, поэтому S = 2a · l."),
}


def get_hints(func):
    """Подсказки (кортеж из двух строк) для функции-генератора задачи."""
    return HINTS.get(func.__name__, ("Подсказки для этой задачи нет.",))


def new_problem(level):
    """Создаёт задачу уровня 1..3. Возвращает (текст, ответ, подсказки, название уровня)."""
    func = random.choice(LEVELS[level][1])
    text, answer, _ = func()
    return text, answer, get_hints(func), LEVELS[level][0]


def grade_text(score, asked):
    pct = score * 100 / asked
    grade = "Отлично!" if pct >= 90 else "Хорошо" if pct >= 70 else "Нужно повторить" if pct >= 40 else "Попробуйте уровнем ниже"
    return f"Итог: {score} из {asked} ({pct:.0f}%). {grade}"


def is_correct(user, answer):
    """Точный ответ (целое или не больше двух знаков после запятой) принимается только точным, с запасом
    на округление в сотых: иначе 1730 засчитывалось бы за 12³ = 1728. Ответы с π и корнями округляют
    по-разному, для них допуск шире: 0,5 %."""
    exact = abs(answer * 100 - round(answer * 100)) < 1e-7 * max(1, abs(answer * 100))
    return abs(user - answer) <= (0.005 if exact else max(0.01, abs(answer) * 0.005))


def quiz_mode():
    print("\n=== ТРЕНАЖЁР ===")
    for k, (name, _) in LEVELS.items():
        print(f"{k}. {name}")
    print("4. Смешанный")
    print("0. Назад")
    lvl = ask_int("Уровень: ", 0, 4)
    if lvl == 0:
        return
    count = ask_int("Сколько задач (1..20): ", 1, 20)
    print("Ответы округляйте до 2 знаков. Целые ответы вводите точно, для ответов с π и корнями допуск 0.5%. π = 3.14159...\n"
          "'h' - подсказка (можно дважды), Enter - пропустить задачу, 'q' - закончить.\n")

    score, asked = 0, 0
    for i in range(1, count + 1):
        level = lvl if lvl != 4 else random.randint(1, 3)
        text, answer, hints, level_name = new_problem(level)
        print(f"Задача {i}/{count} [{level_name}]\n  {text}")
        shown = 0
        quit_now = False
        while True:
            raw = input("  Ответ: ").strip().replace(",", ".")
            if raw.lower() == "q":
                quit_now = True
                break
            if raw.lower() == "h":
                if shown < len(hints):
                    print(f"  Подсказка {shown + 1}: {hints[shown]}")
                    shown += 1
                else:
                    print("  Больше подсказок нет.")
                continue
            break
        if quit_now:
            break
        if raw == "":
            print(f"  Пропущено. Правильный ответ: {answer:.2f}\n")
            continue
        asked += 1
        try:
            ok = is_correct(float(raw), answer)
        except ValueError:
            ok = False
        if ok:
            score += 1
            print("  ✓ Верно!" + (" (с подсказкой)" if shown else "") + "\n")
        else:
            print(f"  ✗ Неверно. Правильный ответ: {answer:.2f}\n")

    if asked:
        print(grade_text(score, asked))


# ------------------------------------------------------------------ main ---
def main():
    print("Геометрический калькулятор")
    while True:
        print("\n1. Калькулятор фигур\n2. Тренажёр (задачи)\n0. Выход")
        c = ask_int("Выбор: ", 0, 2)
        if c == 1:
            calculator_mode()
        elif c == 2:
            quiz_mode()
        else:
            print("До свидания!")
            return


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nДо свидания!")
