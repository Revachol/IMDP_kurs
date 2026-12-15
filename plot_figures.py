"""Построение рисунков 1–7 курсовой работы. Запуск: python3 plot_figures.py."""

import csv
from functools import lru_cache
from math import atan2, cos, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from scheduler import HOUR, Job, simulate

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
OUTPUT = ROOT / "figures"
SCALE = 5
ink, blue, teal, red = "#182C3C", "#18558A", "#087568", "#A34015"
white, grid, pale = "#FFFFFF", "#C7D3DA", "#E9F1F7"


def rows(filename):
    path = RESULTS / filename
    if not path.exists():
        raise SystemExit(f"Нет файла {path}. Сначала запустите experiment.py.")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


@lru_cache(maxsize=None)
def font(size, bold):
    # Кириллица нужна во всех подписях. Рядом со скриптом также можно
    # положить DejaVuSans.ttf и DejaVuSans-Bold.ttf.
    for regular, heavy in [
        (ROOT / "DejaVuSans.ttf", ROOT / "DejaVuSans-Bold.ttf"),
        ("Arial.ttf", "Arial Bold.ttf"),
        ("arial.ttf", "arialbd.ttf"),
        ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf"),
        ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
    ]:
        try:
            return ImageFont.truetype(str(heavy if bold else regular), round(size * SCALE))
        except OSError:
            continue
    raise SystemExit("Установите Arial, Liberation Sans или DejaVu Sans.")


def px(x):
    return round(x * SCALE)


def begin(height):
    global image, draw
    image = Image.new("RGB", (px(460), px(height)), white)
    draw = ImageDraw.Draw(image)


def save(number):
    path = OUTPUT / f"figure_{number}.png"
    image.save(path, dpi=(360, 360))
    print(path)


def txt(x, y, text, size=11, bold=False, align="c", col=ink, limit=None):
    lines = str(text).split("\n")
    face = font(size, bold)
    if limit:
        while max(face.getlength(line) for line in lines) > px(limit) and size > 7:
            size -= 0.25
            face = font(size, bold)
    anchor = {"l": "lm", "c": "mm", "r": "rm"}[align]
    for i, line in enumerate(lines):
        dy = (i - (len(lines) - 1) / 2) * size * 1.14
        draw.text((px(x), px(y + dy)), line, font=face, anchor=anchor, fill=col)


def poly(pts, color=ink, width=1, fill=None):
    points = [(px(x), px(y)) for x, y in pts]
    if fill:
        draw.polygon(points, fill=fill)
        points.append(points[0])
    draw.line(points, fill=color, width=px(width), joint="curve")


def rect(x, y, w, h, fill=white, edge=ink, rad=0):
    draw.rounded_rectangle((px(x), px(y), px(x+w), px(y+h)), radius=px(rad),
                           fill=fill, outline=edge, width=SCALE)


def box(x, y, w, h, label, kind="", fill=white, size=11):
    if kind == "d":
        poly([(x-w/2, y), (x, y-h/2), (x+w/2, y), (x, y+h/2)], fill=fill)
    else:
        rect(x-w/2, y-h/2, w, h, fill, ink, h/2 if kind == "s" else 0)
    txt(x, y, label, size, kind == "s", limit=w * 0.71 if kind == "d" else w-8)


def arrow(*pts):
    poly(pts)
    (a, b), (x, y) = pts[-2:]
    angle = atan2(y-b, x-a)
    head = [(x-6*cos(angle+d), y-6*sin(angle+d)) for d in (-0.38, 0.38)]
    poly(head + [(x, y)], fill=ink)


def scheme():
    """Рисунок 1. Структура сервиса и передача данных между компонентами."""
    begin(251)
    box(59, 36, 110, 50, 'Источник\nзаданий')
    box(226, 36, 146, 50, 'Планировщик\nПриём и выбор', fill=pale)
    box(398, 36, 113, 50, 'Отказ\nНет места')
    arrow((114, 36), (153, 36))
    arrow((299, 36), (341, 36))
    box(71, 142, 133, 64, 'Общая очередь\nДо K заданий')
    arrow((172, 61), (172, 87), (48, 87), (48, 110))
    arrow((100, 110), (100, 98), (202, 98), (202, 61))
    txt(81, 76, 'Постановка', 10)
    txt(171, 111, 'Выбор', 10)
    box(302, 142, 142, 64, 'Пул из m\nисполнителей', fill=pale)
    arrow((254, 61), (254, 110))
    txt(259, 96, 'Запуск', 10, False, 'l')
    arrow((373, 142), (413, 142), (413, 82), (285, 82), (285, 61))
    txt(371, 95, 'Освобождение', 10)
    box(226, 227, 283, 40, 'Журнал заданий и событий. Статистика')
    arrow((302, 174), (302, 207))
    arrow((398, 61), (441, 61), (441, 227), (367.5, 227))
    arrow((71, 174), (71, 227), (84.5, 227))
    txt(80, 190, 'Длина очереди', 10, False, 'l')
    txt(315, 190, 'Результат', 10, False, 'l')
    save(1)


def cycle():
    """Рисунок 2. Основной цикл функции simulate в scheduler.py."""
    begin(457)
    X = 183
    box(X, 18, 114, 30, 'Начало', 's', pale)
    box(X, 67, 274, 38, 'Построить поток. Освободить пул.\nОбнулить время и счётчики')
    box(X, 136, 224, 58, 'Есть события?', 'd')
    box(383, 136, 130, 38, 'Рассчитать\nпоказатели')
    box(391, 202, 88, 30, 'Конец', 's', pale)
    arrow((X, 33), (X, 48))
    arrow((X, 86), (X, 107))
    arrow((295, 136), (318, 136))
    arrow((391, 155), (391, 187))
    txt(306, 126, 'Нет', 10)
    txt(199, 175, 'Да', 10)
    last = 165
    for y, h, s in [(209, 42, 'Найти ближайший момент t. Накопить\nплощади до min(t, T)'), (271, 36, 'Завершить все работы момента t'), (326, 36, 'Заполнить свободные места из очереди'), (381, 36, 'Обработать приходы по возрастанию номера'), (436, 34, 'Проверить баланс и записать состояние')]:
        arrow((X, last), (X, y - h / 2))
        box(X, y, 300, h, s)
        last = y + h / 2
    arrow((33, 436), (10, 436), (10, 136), (71, 136))
    save(2)


def arrival():
    """Рисунок 3. Ветви обработки поступления в simulate."""
    begin(332)
    box(225, 19, 164, 30, 'Приход задания', 's', pale)
    box(225, 83, 234, 64, 'Есть свободный\nисполнитель?', 'd')
    arrow((225, 34), (225, 51))
    arrow((108, 83), (70, 83), (70, 207))
    box(312, 159, 165, 57, 'Очередь полна?', 'd')
    arrow((225, 115), (225, 120), (312, 120), (312, 130.5))
    txt(86, 72, 'Да', 10)
    txt(282, 110, 'Нет', 10)
    arrow((229.5, 159), (203, 159), (203, 207))
    arrow((394.5, 159), (406, 159), (406, 207))
    txt(216, 149, 'Нет', 10)
    txt(412, 149, 'Да', 10)
    for x, w, s in [(70, 132, 'Назначить работу.\nЗаписать время\nзавершения'), (203, 112, 'Добавить\nпо ключу\nдисциплины'), (406, 100, 'Учесть\nотказ')]:
        box(x, 236, w, 58, s)
        poly([(x, 265), (x, 282), (225, 282)])
    arrow((225, 282), (225, 299))
    box(225, 314, 178, 30, 'Возврат в цикл', 's', pale)
    save(3)


def timeline():
    """Рисунок 4. Входные данные таблицы 6, расписания рассчитаны моделью."""
    jobs = [Job(1, 0, 1, 12), Job(2, 1, 1, 8), Job(3, 2, 0, 6), Job(4, 3, 1, 9)]
    schedules = {}
    for rule in ("FIFO", "PR", "EDF"):
        _, _, log = simulate(jobs, rule, m=1, k=2, trace=True)
        # Поля записи 0, 6 и 7 содержат номер, запуск и завершение.
        intervals = sorted((r[6], r[7], r[0]) for r in log if r[-1] != "reject")
        schedules[rule] = intervals
    if schedules["PR"] != schedules["EDF"]:
        raise ValueError("Для таблицы 6 расписания PR и EDF должны совпасть.")
    begin(158)
    unit = 390 / max(r[-1][1] for r in schedules.values())
    for y, rule in [(34, "FIFO"), (89, "PR")]:
        txt(1, y, "FIFO" if rule == "FIFO" else "PR, EDF", 11, True, "l", limit=60)
        txt(64, y+25, 0, 10)
        for start, finish, ident in schedules[rule]:
            fill = {1: pale, 2: "#C3D7E5", 3: teal}[ident]
            rect(64+unit*start, y-16, (finish-start)*unit, 32, fill)
            txt(64+unit*(start+finish)/2, y, f"№ {ident}", 11, True,
                col=white if fill == teal else ink)
            txt(64+unit*finish, y+25, f"{finish:g}", 10)
    txt(259, 145, "Время от начала прогона, с")
    save(4)


def queue_history():
    """Рисунок 5. Между событиями сохраняется предыдущее значение очереди."""
    begin(269)
    for top, m in ((31, 4), (150, 6)):
        events = rows(f"events_34_{m}_EDF.csv")
        txt(39, top-21, "4 исполнителя" if m == 4 else "6 исполнителей", 11, True, "l")
        txt(450, top-21, "Длина очереди, заданий", 10, False, "r")

        def x(t):
            return 39 + t / HOUR * 409

        def y(q):
            return top + 77 * (1-q/20)

        rect(x(1200), top, x(2400)-x(1200), 77, "#E8EFF3", "#E8EFF3")
        for q in (0, 10, 20):
            poly([(39, y(q)), (448, y(q))], grid, 0.6)
            txt(30, y(q), q, 10, False, "r")
        for t in range(0, HOUR+1, 600):
            poly([(x(t), top), (x(t), top+77)], grid, 0.6)
            if m == 6:
                txt(x(t), top+90, t//60, 10)
        points, last = [(x(0), y(0))], 0
        for event in events:
            t, q = float(event["time"]), int(event["queue"])
            if t > HOUR:
                break
            points.extend([(x(t), y(last)), (x(t), y(q))])
            last = q
        points.append((x(HOUR), y(last)))
        poly(points, blue if m == 4 else teal, 0.8)
    txt(243, 258, "Время, мин")
    save(5)


def loss_curve(summary):
    """Рисунок 6. Средняя доля отказов EDF при четырёх исполнителях."""
    begin(232)
    data = sorted((rate, float(r["loss_avg"])) for (rate, m), r in summary.items() if m == 4)
    lo, hi = data[0][0], data[-1][0]
    ymax = max(18, 3 * (1 + int(max(v for _, v in data) / 3)))

    def x(rate):
        return 40 + (rate-lo) * 400 / (hi-lo)

    def y(value):
        return 191 - 165 * value / ymax

    for level in range(0, ymax+1, 3):
        if level == 3:
            for start in range(40, 440, 7):
                poly([(start, y(level)), (start+4, y(level))], red, 0.9)
        else:
            poly([(40, y(level)), (440, y(level))], grid, 0.6)
        txt(31, y(level), level, 10, False, "r")
    txt(10, 9, "Доля отказов, %", 11, True, "l")
    txt(439, 9, "EDF, 4 исполнителя, 20 мест", 10, False, "r")
    points = [(x(rate), y(value)) for rate, value in data]
    poly(points, blue, 1.8)
    for rate, value in data:
        if round(rate*100) % 2 == 0:
            txt(x(rate), 203, f"{rate:.2f}".replace(".", ","), 10)
        draw.ellipse((px(x(rate)-2.7), px(y(value)-2.7),
                      px(x(rate)+2.7), px(y(value)+2.7)), fill=blue)
    txt(440, y(3)-10, "Порог 3 %", 10, False, "r", red)
    txt(240, 222, "Пик интенсивности, заданий/с")
    save(6)


def successful_hours(summary):
    """Рисунок 7. Число часов с выполнением всех трёх условий."""
    begin(199)
    txt(1, 9, "Число прогонов, в которых выполнены все требования", 11, True, "l")
    profiles = [(0.26, blue), (0.34, teal)]
    for i, m in enumerate(range(4, 8)):
        y = 46 + i * 38
        txt(6, y, f"m = {m}", 11, True, "l")
        for j, (rate, color) in enumerate(profiles):
            count = int(summary[rate, m]["passed"])
            width = 332 * count / 200
            rect(66, y-14+j*15, 332, 12, "#EEF1F4", "#EEF1F4")
            if count:
                rect(66, y-14+j*15, width, 12, color, color)
            txt(73+width, y-8+j*15, count, 10, True, "l")
    for x, (rate, color) in zip((6, 236), profiles):
        rect(x, 183, 15, 9, color, color)
        label = f"Пик интенсивности {rate:.2f} задания/с".replace(".", ",")
        txt(x+22, 187, label, 10, False, "l", limit=195)
    save(7)


def main():
    summary = {(float(r["peak"]), int(r["m"])): r for r in rows("summary.csv")
               if r["rule"] == "EDF" and int(r["k"]) == 20}
    OUTPUT.mkdir(exist_ok=True)
    scheme()
    cycle()
    arrival()
    timeline()
    queue_history()
    loss_curve(summary)
    successful_hours(summary)


if __name__ == "__main__":
    main()
