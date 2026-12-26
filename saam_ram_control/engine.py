"""Calculs métier indépendants de l'interface et de l'ORM."""
from collections import Counter
from fractions import Fraction


def profile(root, describe):
    """describe(key) renvoie (type, Go, quantité de sortie, lignes (clé, quantité))."""
    result = Counter()

    def walk(key, count, path):
        if key in path or len(path) > 30:
            raise ValueError("Nomenclature circulaire ou trop profonde.")
        kind, size, output, lines = describe(key)
        if not path and kind != "pc":
            raise ValueError("Le produit fini doit être classé comme PC.")
        if kind == "other":
            return
        if kind == "ram":
            if not isinstance(size, int) or size < 1 or count.denominator != 1:
                raise ValueError("Capacité manquante ou quantité fractionnaire de barrettes.")
            result[size] += int(count)
            return
        if kind not in ("pc", "assembly") or output <= 0 or not lines:
            raise ValueError("Classification ou nomenclature incomplète.")
        for child, qty in lines:
            if qty <= 0:
                raise ValueError("Quantité de composant non positive.")
            walk(child, count * Fraction(str(qty)) / Fraction(str(output)), path + (key,))

    walk(root, Fraction(1), ())
    if not result:
        raise ValueError("Aucune barrette identifiée dans la nomenclature.")
    return {str(size): n for size, n in sorted(result.items())}


def demonstration(model):
    graph = {
        "PF1": ("pc", 0, 1, [("S1", 1), ("A2", 1), ("A3", 2)]),
        "PF2": ("pc", 0, 1, [("S1", 1), ("A5", 1), ("A1", 1), ("A2", 1), ("A3", 2)]),
        "S1": ("assembly", 0, 1, [("A4", 1), ("A5", 1)]),
        "A5": ("ram", 8, 1, []),
        **{key: ("other", 0, 1, []) for key in ("A1", "A2", "A3", "A4")},
    }
    return profile(model, graph.__getitem__)


def label(counts):
    return " + ".join(f"{counts[k]} × {k} Go" for k in sorted(counts, key=int)) or "Aucune barrette"


def total(counts):
    return sum(int(capacity) * n for capacity, n in counts.items())


def slot_name(value):
    name = " ".join((value or "").upper().split())
    if not name:
        raise ValueError("Donner un nom à chaque emplacement, par exemple DIMM1.")
    return name


def assess(expected, rows, complete):
    """Une capacité nulle explicite indique un emplacement vide."""
    used, detected = set(), Counter()
    for raw, capacity in rows:
        slot = slot_name(raw)
        if slot in used:
            raise ValueError("Deux relevés concernent le même emplacement.")
        used.add(slot)
        if not isinstance(capacity, int) or capacity < 0:
            raise ValueError("La capacité doit être un entier positif ou nul.")
        if capacity:
            detected[str(capacity)] += 1
    if not complete or not used:
        return "draft", None, "Relevé incomplet"
    difference = total(detected) - total(expected)
    if detected == expected:
        return "review", difference, "Répartition conforme"
    if difference == 0:
        return "rework", 0, "Total correct, répartition différente"
    return "rework", difference, "Capacité insuffisante" if difference < 0 else "Capacité excédentaire"
