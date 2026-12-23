"""Build a private, versioned reference from the teacher's question once."""
import ast
import json
import logging
import re
from functools import lru_cache

import sympy as sp

from probability_rules import experiment
from reference_math import x, expression, equivalent, equation_roots, integral_parts, math_text
from step_checks import grade

VERSION = 1
logger = logging.getLogger(__name__)


def _verified(kind, facts, rules, answer, steps):
    return {
        "status": "verified", "kind": kind, "facts": facts, "rules": rules,
        "correct_answer": str(answer).replace("**", "^"),
        "solution_steps": [
            {"step": i, "title": title, "detail": detail.replace("**", "^")}
            for i, (title, detail) in enumerate(steps, 1)
        ],
    }


def _probability(problem):
    facts = experiment(problem)
    if not facts:
        return None
    count, total = facts["favorable"], facts["total"]
    answer = sp.Rational(count, total)
    if count > total or answer * total != count:
        return None
    return _verified("probability", facts, ["Equally likely outcomes", "Complement rule"], answer, [
        ("Sample space", f"n(S) = {total}"),
        (f"Count outcomes for {facts['event']}", f"n(A) = {count}"),
        ("Apply the probability rule", "P(A) = n(A)/n(S)"),
        ("Substitute and simplify", f"P(A) = {count}/{total} = {answer}"),
    ])


def _mean(text):
    match = re.fullmatch(r"(?:find\s+(?:the\s+)?)?mean(?:\s+of)?\s*(?:\(([^()]+)\)|([^()]+))\s*[?]?", text, re.I)
    if not match:
        return None
    terms = (match[1] or match[2]).split(",")
    if len(terms) > 50 or not all(re.fullmatch(r"\s*-?\d+(?:\.\d+)?\s*", term) for term in terms):
        return None
    values = [expression(term) for term in terms]
    total, count = sum(values), len(values)
    answer = total / count
    if sum(value - answer for value in values) != 0:
        return None
    return _verified("mean", {"total": str(total), "count": count}, ["Arithmetic mean"], answer, [
        ("Add the values", f"sum = {total}"),
        ("Count the values", f"n = {count}"),
        ("Divide by the count", f"mean = ({total})/{count} = {answer}"),
    ])


def _derivative(text):
    match = re.fullmatch(r"(?:d/dx\((.+)\)|diff\((.+),\s*x\)|differentiate\s+(.+))", text, re.I)
    if not match:
        return None
    body = expression(next(p for p in match.groups() if p))
    if body.free_symbols - {x} or not body.is_polynomial(x) or sp.degree(body, x) > 20:
        return None
    answer = sp.diff(body, x)
    if equivalent(sp.integrate(answer, x) + body.subs(x, 0), body) is not True:
        return None
    return _verified("derivative", {"function": str(body)}, ["Power rule"], answer, [
        ("Identify the function", f"f(x) = {body}"),
        ("Differentiate each term", f"f'(x) = {answer}"),
    ])


def _algebra(text):
    equation = re.sub(r"^solve(?:\s+for\s+x)?\s*[: ]\s*", "", text, flags=re.I)
    roots = equation_roots(equation)
    if not isinstance(roots, sp.FiniteSet) or not roots:
        return None
    left, right = map(expression, equation.split("="))
    residual = sp.expand(left - right)
    if any(equivalent(residual.subs(x, root), sp.S.Zero) is not True for root in roots):
        return None
    values = [str(root) for root in roots]
    for value in values:
        expression(value)  # ensure the saved format is readable by the checker
    answer = f"x = {values[0]}" if len(values) == 1 else "x ∈ {" + ", ".join(values) + "}"
    steps = [("Collect terms", f"{residual} = 0")]
    if sp.degree(residual, x) == 1:
        steps.append(("Isolate the variable term", f"{residual.coeff(x)*x} = {-residual.subs(x, 0)}"))
    elif sp.factor(residual) != residual:
        steps.append(("Factor", f"{sp.factor(residual)} = 0"))
    steps.append(("Solve over the real numbers", answer))
    return _verified("equation", {"variable": "x", "roots": values}, ["Preserve all real solutions"], answer, steps)


def _integral(text, ode=False, initial=None):
    body, variable, bounds = integral_parts(text)
    if body.free_symbols - {variable} or variable == sp.Symbol("u") or (ode and (bounds or variable != x)):
        return None
    primitive = sp.integrate(body, variable)
    if primitive.has(sp.Integral, sp.Piecewise) or equivalent(sp.diff(primitive, variable), body) is not True:
        return None
    expression(str(primitive))
    facts = {"integrand": str(body), "variable": str(variable), "primitive": str(primitive),
             "bounds": [str(v) for v in bounds]}
    rules = ["Differentiate to verify the antiderivative", "Substitution"]
    if ode:
        answer = f"y = {primitive} + C"
        steps = [("Separate variables", f"dy = ({body}) dx"), ("Integrate", answer)]
        if initial:
            point, target = initial
            constant = sp.simplify(target - primitive.subs(variable, point))
            particular = sp.simplify(primitive + constant)
            if (equivalent(particular.subs(variable, point), target) is not True or
                    equivalent(sp.diff(particular, variable), body) is not True):
                return None
            facts["initial"] = {"point": str(point), "value": str(target), "constant": str(constant)}
            rules.append("Apply the initial condition")
            answer = f"y = {particular}"
            steps.extend([("Use the given value", f"y({point}) = {target}"),
                          ("Determine the constant", f"C = {constant}"),
                          ("Substitute the constant", answer)])
    else:
        steps = [("Identify the integrand", f"f({variable}) = {body}")]
        if bounds:
            lo, hi = bounds
            if any(value.free_symbols for value in bounds):
                return None
            answer = sp.simplify(primitive.subs(variable, hi) - primitive.subs(variable, lo))
            definite = sp.integrate(body, (variable, lo, hi))
            if equivalent(answer, definite) is not True or answer.is_finite is not True:
                return None
            expression(str(answer))
            rules.append("Fundamental theorem of calculus")
            steps.extend([("Find an antiderivative", f"F({variable}) = {primitive}"),
                          ("Evaluate at the bounds", f"F({hi}) - F({lo}) = {answer}")])
        else:
            answer = f"{primitive} + C"
            steps.append(("Integrate", f"F({variable}) = {answer}"))
    return _verified("ode" if ode else "integral", facts, rules, answer, steps)


def _determinant(text):
    match = re.fullmatch(r"(?:det(?:erminant)?(?:\s+of)?\s*\(?\s*(?:Matrix\()?)?(\[\[.*\]\])\s*\)*", text, re.I)
    if not match or not re.match(r"det", text, re.I):
        return None
    rows = ast.literal_eval(match[1])
    if len(rows) != 2 or not all(len(row) == 2 and all(type(n) is int for n in row) for row in rows):
        return None
    (a, b), (c, d) = rows
    value = sp.Matrix(rows).det()
    if a*d-b*c != value:
        return None
    return _verified("determinant", {"matrix": rows}, ["2 by 2 determinant"], value, [
        ("Use the determinant formula", "det(A) = a*d - b*c"),
        ("Substitute the entries", f"det(A) = ({a})*({d}) - ({b})*({c})"),
        ("Simplify", f"det(A) = {value}"),
    ])


def _laplace(text):
    match = re.fullmatch(r"(?:find the )?laplace transform of (?:f\([tx]\)\s*=\s*)?(.+)|L\[(.+)\]|laplace_transform\((.+),\s*[tx],\s*s\)\[0\]", text, re.I)
    if not match:
        return None
    body = expression(next(part for part in match.groups() if part))
    t, s = sp.symbols("t s")
    var = t if t in body.free_symbols else x
    if body.free_symbols - {var}:
        return None
    result, plane, conditions = sp.laplace_transform(body, var, s)
    if conditions != sp.true or result.has(sp.LaplaceTransform):
        return None
    expression(str(result))
    recovered = sp.inverse_laplace_transform(result, s, var).replace(sp.Heaviside(var), sp.S.One)
    if equivalent(recovered, body) is not True:
        return None
    return _verified("laplace", {"function": str(body), "variable": str(var), "plane": str(plane)},
                     ["Laplace transform", "Check by inverse transform"], result, [
        ("Identify the function", f"f({var}) = {body}"),
        ("Apply the Laplace transform", f"F(s) = {result}"),
    ])


def _initial_value(text, title):
    # Some questions put the initial value only in the title.
    pattern = r"\by\s*\(\s*(-?[\d.]+(?:/\d+)?)\s*\)\s*=\s*(-?[\d.]+(?:/\d+)?)"
    conditions = set()
    for source in (text, title):
        for match in re.finditer(pattern + r"(?=\s*(?:$|[,;]))", source):
            conditions.add(tuple(expression(v) for v in match.groups()))
        remaining = re.sub(pattern + r"(?=\s*(?:$|[,;]))", "", source)
        if re.search(r"\by\s*\(", remaining):
            raise ValueError
    if len(conditions) > 1 or (not conditions and re.search(r"initial condition", title, re.I)):
        raise ValueError
    rhs = re.sub(r"\s*,?\s*(?:with\s+)?(?:initial condition\s*)?" + pattern + r"\s*$", "", text, flags=re.I)
    return rhs, next(iter(conditions), None)


def _build(problem, domain, title=""):
    text = problem.strip()
    if domain == "manual":
        return None
    if domain in ("stats", "general", "other", "mean") and re.search(r"\bmean\b", text or title, re.I):
        return _mean(text or title.strip())
    if domain == "derivative" or re.match(r"^(?:d/dx\(|diff\(|differentiate\s)", text, re.I):
        return _derivative(text)
    if domain == "stats" or re.search(r"\b(probability|deck|coin|die)\b", text, re.I):
        return _probability(text)
    if domain == "matrix" or re.match(r"det", text, re.I):
        return _determinant(text)
    if domain == "transform" or re.match(r"(?:find the )?laplace|L\[", text, re.I):
        return _laplace(text)
    text = math_text(text)
    ode = re.fullmatch(r"(?:dy\s*/\s*dx|Derivative\(y,\s*x\))\s*=\s*(.+)", text, re.I)
    if ode:
        rhs, initial = _initial_value(ode[1], title)
        return _integral(rhs, ode=True, initial=initial)
    if "=" in text and domain in ("algebra", "general", "other", "equation"):
        return _algebra(text)
    if domain == "integral" or text.startswith(("integrate(", "Integral(", "∫")):
        return _integral(text)
    return None


@lru_cache(maxsize=128)
def generate_reference(problem: str, domain: str, title: str = "") -> str:
    """Cache only serialized, server-generated previews. Never accept a client-supplied key."""
    try:
        ref = _build(problem, domain, title)
        if ref:
            lines = [s["detail"] for s in ref["solution_steps"]]
            if grade(lines, ref)["verdict"] != "Correct":
                ref = None
    except Exception as exc:
        logger.info("Reference requires review (%s)", type(exc).__name__)
        ref = None
    if not ref:
        ref = {"status": "needs_review", "kind": "manual", "facts": {}, "rules": [],
               "solution_steps": [], "correct_answer": None}
    return json.dumps(dict(ref, version=VERSION, problem=problem, domain=domain, source_title=title), ensure_ascii=False)


def stored_reference(db, question):
    """Legacy questions are upgraded locally on first use, without a bulk migration."""
    domain = question.problem_type or "general"
    if question.reference_json:
        ref = json.loads(question.reference_json)
        title_matches = "source_title" not in ref or ref["source_title"] == question.title
        if title_matches and ref.get("problem") == question.problem_expr and ref.get("domain") == domain and (
            ref.get("version") == VERSION or ref.get("status") == "teacher_confirmed"
        ):
            return ref
    raw = generate_reference(question.problem_expr, domain, question.title)
    question.reference_json = raw
    ref = json.loads(raw)
    question.validation_strategy = ref["kind"]
    db.commit()
    return ref
