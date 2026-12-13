"""Редакционные расстояния между строками.

levenshtein считает вставки, удаления и замены. damerau_levenshtein дополнительно
считает перестановку двух соседних символов за одну правку (вариант optimal string
alignment, в котором переставленные символы больше не редактируются).
"""


def levenshtein(a, b):
    return _table(a, b, transpositions=False)


def damerau_levenshtein(a, b):
    return _table(a, b, transpositions=True)


def _table(a, b, transpositions):
    rows = [list(range(len(b) + 1))]
    for i in range(1, len(a) + 1):
        rows.append(_row(a, b, i, rows, transpositions))
    return rows[-1][-1]


def _row(a, b, i, rows, transpositions):
    row = [i]
    for j in range(1, len(b) + 1):
        row.append(_cell(a, b, (i, j), rows, row, transpositions))
    return row


def _cell(a, b, at, rows, row, transpositions):
    i, j = at
    best = min(rows[i - 1][j] + 1, row[j - 1] + 1, rows[i - 1][j - 1] + (a[i - 1] != b[j - 1]))
    swap = transpositions and i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]
    return min(best, rows[i - 2][j - 2] + 1) if swap else best
