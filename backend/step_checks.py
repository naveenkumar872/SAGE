"""Local step checks. No provider responses, generated prose or template matching."""
import re

import sympy as sp

from probability_rules import check_probability
from reference_math import NAMES, x, u, equivalent, equation_roots, expression, integral_parts

REVIEW = "Needs Review"


def _equation(line, facts):
    roots = sp.FiniteSet(*(expression(v) for v in facts["roots"]))
    match = re.fullmatch(r"(?:x\s*(?:∈|=)\s*)?\{(.+)\}", line)
    if match:
        proposed = sp.FiniteSet(*(expression(v) for v in match[1].split(",")))
        final = True
    elif "=" in line:
        left, right = map(str.strip, line.split("="))
        proposed = equation_roots(line)
        final = (left == "x" and not expression(right).free_symbols) or (
            right == "x" and not expression(left).free_symbols
        )
    else:
        proposed = sp.FiniteSet(expression(line))
        final = True
    return proposed == roots, final, "This changes the real solution set. Check both sides of the equation."


def _calculus(line, facts, state, ode):
    var = NAMES[facts["variable"]]
    body = expression(facts["integrand"])
    bounds = facts["bounds"]
    line = re.sub(r"^(?:let|set|substitute)\s+", "", line, flags=re.I)
    parts = [v.strip() for v in line.split("=")]
    label = parts[0].replace(" ", "") if len(parts) > 1 else ""
    initial = facts.get("initial") if ode else None
    if initial:
        point, target = expression(initial["point"]), expression(initial["value"])
        if label == "C" and len(parts) == 2:
            general = state.get("general", expression(facts["primitive"]) + NAMES["C"])
            candidate = general.subs({var: point, NAMES["C"]: expression(parts[1])})
            return equivalent(candidate, target), False, "Check the constant using the given initial value."
        condition = re.fullmatch(r"y\(([^()]+)\)", label)
        if condition and len(parts) == 2:
            if equivalent(expression(condition[1]), point) is not True:
                return None, False, ""
            return equivalent(expression(parts[1]), target), False, "Check the given initial value."
    if label == "u" and len(parts) == 2:
        value = expression(parts[1])
        if value.free_symbols != {var} or sp.diff(value, var) == 0:
            return None, False, ""
        state["u"] = value
        return True, False, ""
    if label in ("du", f"du/d{var}") and len(parts) == 2:
        if "u" not in state:
            return None, False, ""
        value = re.sub(rf"\s*\*?\s*d{var}$", "", parts[1]) if label == "du" else parts[1]
        return equivalent(expression(value), sp.diff(state["u"], var)), False, "Differentiate your substitution to check du."
    if ode and label in ("dy", "dy/dx", "Derivative(y,x)"):
        rhs = parts[1]
        if len(parts) != 2 or (label == "dy" and not rhs.endswith("dx")):
            return None, False, ""
        value = re.sub(r"\s*\*?\s*dx$", "", rhs) if label == "dy" else rhs
        return equivalent(expression(value), body), False, "Check the derivative against the original equation."

    integrand_label = f"f({var})"
    primitive_label = f"F({var})"
    labels = {integrand_label, primitive_label, "I"}
    if ode:
        labels.add("y")
    if label in labels:
        parts.pop(0)

    limits = tuple(expression(v) for v in bounds)
    primitive = state.get("primitive")
    if primitive is None and bounds:
        primitive = expression(facts["primitive"])

    def evaluate(match):
        point = expression(match[1])
        if point.free_symbols:
            raise ValueError
        return f"({primitive.subs(var, point)})"

    # An endpoint is an intermediate calculation, even when F(b) happens
    # to equal the entire definite integral.
    endpoint = bounds and re.fullmatch(r"F\(([^()]+)\)", parts[0])
    values = []
    setup = False
    substituted = False
    for part in parts:
        bracket = re.fullmatch(r"EvalAt\((.+),\s*([^,]+),\s*([^,]+)\)", part)
        if bracket or part.startswith(("integrate(", "Integral(", "∫", "int ")):
            if bracket:
                if not bounds:
                    return None, False, ""
                value = primitive if bracket[1] == primitive_label else expression(bracket[1])
                symbol = u if u in value.free_symbols else var
                integrand = sp.diff(value, symbol)
                proposed = (expression(bracket[2]), expression(bracket[3]))
            else:
                integrand, symbol, proposed = integral_parts(part)
            expected = limits
            if symbol == u and "u" in state:
                integrand = integrand.subs(u, state["u"]) * sp.diff(state["u"], var)
                expected = tuple(state["u"].subs(var, bound) for bound in limits)
            elif symbol != var:
                return None, False, ""
            if len(proposed) != len(expected):
                return None, False, ""
            for given, bound in zip(proposed, expected):
                match = equivalent(given, bound)
                if match is not True:
                    return match, False, "Check the lower and upper limits of integration."
            match = equivalent(integrand, body)
            if match is not True:
                return match, False, "The transformed integrand does not match the original."
            setup = True
            continue

        if bounds:
            part = re.sub(r"F\(([^()]+)\)", evaluate, part)
        value = expression(part)
        substituted = u in value.free_symbols
        if substituted:
            if "u" not in state:
                return None, False, ""
            value = value.subs(u, state["u"])
        if value.free_symbols - {var, NAMES["C"]}:
            return None, False, ""
        # Check every equality, including all sides after an integral sign.
        if values:
            match = equivalent(values[-1], value)
            if match is not True:
                return match, False, "The expressions on this line are not equal."
        values.append(value)

    if not values:
        return (None if label in (integrand_label, primitive_label) else True), False, ""
    value = values[-1]
    if endpoint and not setup:
        return True, False, ""
    if label == integrand_label and not setup:
        return equivalent(value, body), False, "Check the original integrand."
    if bounds and label != primitive_label and (setup or label == "I" or not value.free_symbols):
        return equivalent(value, state["answer"]), True, "Check the upper value minus the lower value."
    derivative_matches = equivalent(sp.diff(value, var), body)
    if derivative_matches is not True:
        if not setup and not label and equivalent(value, body) is True:
            return True, False, ""
        return derivative_matches, False, "Differentiating this expression does not recover the original integrand."
    state["primitive"] = value
    if initial:
        if NAMES["C"] in value.free_symbols:
            state["general"] = value
            return True, False, ""
        if label == primitive_label:
            return True, False, ""
        return equivalent(value.subs(var, point), target), not substituted, "This solution misses the initial condition."
    return True, not (substituted or bounds), ""


def _determinant(line, facts, answer):
    (a, b), (c, d) = facts["matrix"]
    entries = dict(a=a, b=b, c=c, d=d)
    if re.match(r"^[abcd]\s*=", line):
        for assignment in line.split(","):
            name, value = map(str.strip, assignment.split("="))
            if name not in entries or expression(value) != entries[name]:
                return False, False, "Check the entries of the matrix."
        return True, False, ""
    parts = re.sub(r"^(?:det\(A\)|\|A\|)\s*=\s*", "", line, flags=re.I).split("=")
    numeric = False
    for part in parts:
        if part.replace(" ", "") in ("ad-bc", "a*d-b*c", "a·d-b·c"):
            continue
        if equivalent(expression(part), answer) is not True:
            return False, False, "The determinant is the product of the diagonal entries minus the other product."
        numeric = True
    return True, numeric, ""


def _check(line, ref, state):
    kind, facts = ref["kind"], ref["facts"]
    line = re.sub(r"^=\s*", "", line.strip())
    if kind == "probability":
        return check_probability(line, facts)
    if kind == "equation":
        return _equation(line, facts)
    if kind in ("mean", "derivative"):
        intermediate = ({"sum": expression(facts["total"]), "n": sp.Integer(facts["count"])}
                        if kind == "mean" else {"f(x)": expression(facts["function"])})
        final_labels = {"mean", "average"} if kind == "mean" else {"f'(x)", "dy/dx"}
        parts = [p.strip() for p in line.split("=")]
        label = parts[0].replace(" ", "") if len(parts) > 1 else ""
        if label in intermediate or label in final_labels:
            parts.pop(0)
        expected = intermediate.get(label, expression(ref["correct_answer"]))
        for part in parts:
            value = expression(part)
            match = equivalent(value, expected)
            if match is not True:
                if not label and kind == "mean" and len(parts) == 1:
                    return None, False, ""
                return match, False, "Check the calculation for this line."
        return True, label not in intermediate, ""
    if kind in ("integral", "ode"):
        return _calculus(line, facts, state, kind == "ode")
    if kind == "determinant":
        return _determinant(line, facts, state["answer"])
    if kind == "laplace":
        if line.startswith(f"f({facts['variable']})") and line.count("=") == 1:
            return equivalent(expression(line.split("=")[1]), expression(facts["function"])), False, "Check the input function."
        parts = re.sub(r"^F\(s\)\s*=\s*", "", line).split("=")
        for part in parts:
            if equivalent(expression(part), state["answer"]) is not True:
                return False, False, "Check the transform and its simplification."
        return True, True, ""
    return None, False, ""


def summarize(steps, complete):
    valid = sum(row["valid"] is True for row in steps)
    if any(row["valid"] is None for row in steps):
        return REVIEW, None, 0
    if valid < len(steps):
        verdict = "Incorrect"
    elif not complete:
        verdict = "Incomplete"
    else:
        verdict = "Correct"
    possible = len(steps) + int(verdict == "Incomplete")
    return verdict, 100 * valid / max(1, possible), 10 * valid + (100 if verdict == "Correct" else 0)


def grade(steps, ref):
    rows, state = [], {}
    if ref["kind"] in ("determinant", "laplace") or ref["facts"].get("bounds"):
        state["answer"] = expression(ref["correct_answer"])
    complete = False
    for index, text in enumerate(steps, 1):
        candidate = state.copy()
        try:
            valid, final, message = _check(text, ref, candidate)
        except (ValueError, TypeError, SyntaxError, ArithmeticError, RecursionError, NotImplementedError):
            valid, final, message = None, False, ""
        if valid is True:
            state = candidate
            complete |= final
            message = None
        elif valid is None:
            message = "This line needs teacher review. Its score is pending."
        rows.append({"step": index, "expression": text, "valid": valid, "error": message})
    verdict, score, xp = summarize(rows, complete)
    return {"steps": rows, "verdict": verdict, "score": score, "xp": xp, "correct_answer": ref["correct_answer"]}
