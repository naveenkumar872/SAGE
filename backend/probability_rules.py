"""Finite, equally likely outcomes. Unknown experiments go to the teacher."""
import ast
import re
from fractions import Fraction
from itertools import product


def experiment(problem: str) -> dict | None:
    text = problem.lower().strip()
    # The assumptions below apply only to one fair draw, toss or roll.
    if re.search(
        r"\b(two|three|twice|multiple|both|neither|either|at least|at most|exactly|"
        r"given that|conditional|removed?|remaining|replaced?|replacement|without|"
        r"biased|unfair|weighted|loaded|jokers?|decks|dice|coins|times|pair|"
        r"not|except|other than|more|less|sum|product|after|before|second|again)\b", text
    ):
        return None
    numbers = re.findall(r"\b\d+\b", text)
    if re.search(r"\b(deck|cards?|pack)\b", text):
        if any(n not in {"1", "52"} for n in numbers) or re.search(r"\b(?:and then|once more|another|all|each)\b", text):
            return None
        suits = ("hearts", "diamonds", "clubs", "spades")
        ranks = ("ace", "jack", "queen", "king", *map(str, range(2, 11)))
        space = list(product(ranks, suits))
        filters = {}
        for rank in ranks[:4]:
            if re.search(rf"\b{rank}s?\b", text):
                filters[rank] = {c for c in space if c[0] == rank}
        for suit in suits:
            if re.search(rf"\b{suit[:-1]}s?\b", text):
                filters[suit] = {c for c in space if c[1] == suit}
        for colour, selected in (("red", suits[:2]), ("black", suits[2:])):
            if re.search(rf"\b{colour}\b", text):
                filters[colour] = {c for c in space if c[1] in selected}
        if re.search(r"\bface cards?\b", text):
            filters["face card"] = {c for c in space if c[0] in ranks[1:4]}
        if not filters or len(filters) > 2 or re.search(r"\b(numbered|number|odd|even|picture|non)\b", text):
            return None
        union = bool(re.search(r"\bor\b", text))
        if union and len(filters) != 2:
            return None
        selected = set.union(*filters.values()) if union else set.intersection(*filters.values())
        if not selected:
            return None
        event = (" or " if union else " and ").join(filters)
        total, count, model = len(space), len(selected), "One draw from a standard deck"
    elif re.search(r"\b(coin|toss)\b", text):
        events = set(re.findall(r"\b(head|tail)s?\b", text))
        if len(events) != 1 or any(n != "1" for n in numbers):
            return None
        event = events.pop() + "s"
        total, count, model = 2, 1, "One fair coin toss"
    elif re.search(r"\bdie\b", text):
        events = set(re.findall(r"\b(even|odd|[1-6])\b", text))
        if len(events) != 1 or re.search(r"\bor\b", text):
            return None
        event = events.pop()
        total, count, model = 6, (3 if event in {"even", "odd"} else 1), "One fair six-sided die"
    else:
        return None
    return {"experiment": model, "event": event, "total": total, "favorable": count}


def _number(text: str) -> Fraction:
    """Only arithmetic on literal numbers. Never execute user-supplied code."""
    if len(text) > 128 or not re.fullmatch(r"[\d.+*/()\-]+", text):
        raise ValueError
    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return Fraction(ast.get_source_segment(text, node))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -visit(node.operand)
        if isinstance(node, ast.BinOp):
            a, b = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if isinstance(node.op, ast.Div):
                return a / b
        raise ValueError
    return visit(ast.parse(text, mode="eval").body)


def check_probability(text: str, facts: dict) -> tuple[bool | None, bool, str]:
    """Return validity, whether a probability was computed, and feedback."""
    count, total = facts["favorable"], facts["total"]
    event = facts["event"].replace(" ", "")
    names = {"a", event, event + "s"}
    if "and" not in event and "or" not in event:
        names.add(event[0])
    if event in ("heads", "tails"):
        names.add(event[:-1])
    other = {"ac", "non" + event, "non-" + event}
    for name in names:
        other.update({name + "'", name + "ᶜ", name + "^c", f"conjugate({name})"})
    compact = re.sub(r"\s+|\\left|\\right", "", text.lower().replace("−", "-"))
    compact = compact.replace("′", "'").replace("’", "'")
    compact = re.sub(r"(?:\*\*|\^)\{?\\?(?:complement|c)\}?(?=\))", "^c", compact)
    compact = re.sub(r"\\?frac\{([^{}]+)\}\{([^{}]+)\}", r"(\1)/(\2)", compact)
    final = unknown = False
    for line in re.split(r"[,;]|\.(?=[a-z])", compact):
        line = line.removesuffix(".").removeprefix("so").removeprefix("=")
        line = re.sub(r"^(?:thereare|s=the)?(\d+)cards?(?:inastandarddeck)?$", r"n(s)=\1", line)
        line = re.sub(rf"^(?:thereare|a=the)?(\d+){event}s?(?:inastandarddeck)?$", r"n(a)=\1", line)
        line = re.sub(rf"^(\d+)non-?{event}s?$", r"n(a')=\1", line)
        parts = line.split("=")
        label = ""
        if len(parts) > 1 and re.search(r"[a-z]", parts[0]) and "/" not in parts[0]:
            label = parts.pop(0)
        is_total = label in {"n(s)", "totaloutcomes", "totalcards", "samplesize"}
        is_count = label in {"favorableoutcomes", "favourableoutcomes", event+"s"} or label in {f"n({n})" for n in names}
        is_other = label in {f"n({n})" for n in other} or label in {"non-"+event+"s", "non"+event+"s"}
        is_prob = label in {"", "p"} or label in {f"p({n})" for n in names}
        is_other_prob = label in {f"p({n})" for n in other}
        if not any((is_total, is_count, is_other, is_prob, is_other_prob)):
            unknown = True
            continue
        if is_total:
            units = "cards" if total == 52 else "outcomes"
            expected, error = total, f"Incorrect total count. The sample space has {total} {units}."
        elif is_count or is_other:
            expected = total-count if is_other else count
            error = f"Incorrect count. The {'complement' if is_other else 'event'} has {expected} outcomes."
            if not is_other and event in {"king", "queen", "jack", "ace"}:
                error = f"Incorrect count. A standard deck contains {expected} {event}s."
        else:
            expected = Fraction(total-count if is_other_prob else count, total)
            error = "Check the probability using the event count and the total number of outcomes."
        for value in parts:
            if is_prob and value in ("favorable/total", "favourable/total"):
                continue
            if is_total:
                value = value.removesuffix("cards")
            if is_count:
                value = value.removesuffix(event+"s")
            numeric = bool(re.search(r"\d", value))
            value = value.replace("n(s)", str(total))
            for name in names:
                value = value.replace(f"n({name})", str(count))
            for name in other:
                value = value.replace(f"n({name})", str(total-count)).replace(f"p({name})", f"({total-count}/{total})")
            try:
                number = _number(value)
            except ZeroDivisionError:
                return False, False, "A denominator cannot be zero."
            except (SyntaxError, ValueError, RecursionError):
                unknown = True
                continue
            if is_prob and numeric:
                final = True
            if number != expected:
                if is_prob and re.fullmatch(r"0?\.\d{3,}", value) and number == round(expected, len(value.split(".")[1])):
                    continue
                return False, False, error
    return (None if unknown else True), final, ""
