"""Допустимое число ошибок в зависимости от длины названия.

Короткое название почти не оставляет места для ошибок. У слова из пяти букв две
правки меняют почти половину символов, и легко получить другое обычное слово.
Длинному названию можно простить больше. Ступени выбраны по результатам
проверки в evaluate.py.
"""

STEPS = ((3, 0), (5, 1), (8, 2))
LONG = 3


def ladder(steps, long):
    return lambda length: next((errors for limit, errors in steps if length <= limit), long)


stepped = ladder(STEPS, LONG)


def constant(errors):
    return lambda length: errors if length > 3 else 0


def proportional(share):
    return lambda length: int(length * share)


STRATEGIES = {
    "одна ошибка всегда": constant(1),
    "две ошибки всегда": constant(2),
    "четверть длины": proportional(0.25),
    "ступени 3, 6, 10": ladder(((3, 0), (6, 1), (10, 2)), 3),
    "ступени 3, 5, 8": stepped,
}
