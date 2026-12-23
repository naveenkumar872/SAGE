"""Offline regression checks for the saved-reference grading path."""
import json
import os
from pathlib import Path
import runpy
import sys
import types
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, declarative_base
from sqlalchemy.pool import StaticPool

from latex_steps import latex_to_sympy_str
from question_reference import generate_reference
from step_checks import grade


KING = "Find the probability of drawing a king from a standard deck of 52 cards."


def check(problem, domain, *lines):
    return grade([latex_to_sympy_str(v) for v in lines], json.loads(generate_reference(problem, domain)))


class StepChecks(unittest.TestCase):
    def test_upgrade_preserves_ungraded_history(self):
        engine = create_engine("sqlite://")
        self.addCleanup(engine.dispose)
        with engine.begin() as conn:
            conn.exec_driver_sql("CREATE TABLE questions (id INTEGER PRIMARY KEY)")
            conn.exec_driver_sql("CREATE TABLE submissions (id INTEGER PRIMARY KEY, score FLOAT NOT NULL)")
            conn.exec_driver_sql("INSERT INTO submissions (id,score) VALUES (1,80)")
        with patch.dict(os.environ, {"DATABASE_URL": "postgresql://offline"}), \
                patch("sqlalchemy.create_engine", return_value=engine):
            upgrade = runpy.run_path(str(Path(__file__).with_name("database.py")))["ensure_schema"]
            upgrade()
            upgrade()
        with engine.connect() as conn:
            self.assertEqual(conn.exec_driver_sql("SELECT score, verdict FROM submissions").one(), (80, None))
            self.assertEqual(conn.exec_driver_sql("SELECT reference_json FROM questions").all(), [])

    def test_probability(self):
        cases = [
            (KING, ["n(A)=12", "n(S)=67", "P(A)=4/52"], [False, False, True]),
            (KING, ["n(S)=52", "P(A)=n(A)/n(S)", r"P(A)=\frac{4}{52}=\frac{1}{13}"], [True]*3),
            (KING, ["Non-kings = 48", "P(A)=1-48/52"], [True]*2),
            (KING, ["n(A')=52-4", "P(A')=48/52", "P(A)=1-P(A')=1/13"], [True]*3),
            (KING, ["P(K')=48/52", "P(K)=1-P(K')=1/13"], [True]*2),
            (KING, ["P(K′)=12/52", "P(K)=4/52"], [False, True]),
            (KING, [r"P\left(K^{c}\right)=\frac{48}{52}", r"P\left(K\right)=1-P\left(K^{c}\right)=\frac{1}{13}"], [True]*2),
            (KING, ["P(A)=12/67=4/52", "1/13"], [False, True]),
            (KING.replace("a king", "a red king"), ["n(A)=2", "P(A)=1/26"], [True]*2),
            (KING.replace("a king", "a king or queen"), ["n(A)=8", "P(A)=2/13"], [True]*2),
            ("Probability of getting heads on a fair coin toss?", ["Total outcomes=67", "P(H)=1/2"], [False, True]),
            ("Probability of an even number on a fair die?", ["n(A)=3", "P(A)=3/6"], [True]*2),
        ]
        for problem, lines, expected in cases:
            with self.subTest(lines=lines):
                result = check(problem, "stats", *lines)
                self.assertEqual([row["valid"] for row in result["steps"]], expected, result)
                self.assertEqual(result["verdict"], "Correct" if all(expected) else "Incorrect")

    def test_equation(self):
        problem = "2*x+3=11"
        for line in ["2x=8", "x+1.5=5.5", "4*x=16", "x + 3 / 2 = 11 / 2"]:
            self.assertEqual(check(problem, "algebra", line, "x=4")["verdict"], "Correct")
        self.assertEqual(check(problem, "algebra", "2x=10", "x=4")["score"], 50)
        self.assertEqual(check(problem, "algebra", "2x=8")["verdict"], "Incomplete")
        self.assertEqual(check("x*(x-2)=0", "algebra", "x=2")["verdict"], "Incorrect")
        self.assertEqual(check("x*(x-2)=0", "algebra", "x={0,2}")["verdict"], "Correct")

    def test_calculus(self):
        definite = "integrate(2*x, (x, 0, 3))"
        for line in ("F(x)=x^2", "F(x)=x^2+7"):
            self.assertEqual(check(definite, "integral", line, "F(3)-F(0)", "9")["verdict"], "Correct")
        self.assertEqual(check(definite, "integral", "F(x)=3x", "9")["score"], 50)
        self.assertEqual(check("x", "integral", "x", "x+99", "x^2/2+C")["verdict"], "Incorrect")
        self.assertEqual(check("x^2", "integral", "x^2")["verdict"], "Incomplete")
        self.assertEqual(check("x", "integral", "???", "x^2/2+C")["verdict"], "Needs Review")
        self.assertEqual(check("x", "integral", r"F(x)=\frac{x^{2}}{2}+C")["verdict"], "Correct")
        for coefficient in (2, 3):
            result = check("2*x*cos(x^2)", "integral", "u=x^2", f"du={coefficient}x dx",
                           "integrate(cos(u), u)", "sin(u)+C", "sin(x^2)+C")
            self.assertEqual(result["verdict"], "Correct" if coefficient == 2 else "Incorrect", result)
            self.assertTrue(result["steps"][-1]["valid"])

    def test_definite_integral_endpoints(self):
        problem = "integrate(2*x,(x,0,3))"
        self.assertEqual(check(problem, "integral", "F(x)=x^2", "F(3)=9")["verdict"], "Incomplete")
        result = check(problem, "integral", "F(x)=x^2+7", "F(0)=7", "F(3)=16", "F(3)-F(0)=9")
        self.assertEqual(result["verdict"], "Correct", result)
        result = check(problem, "integral", "F(x)=x^2", "F(0)=9", "9")
        self.assertEqual([s["valid"] for s in result["steps"]], [True, False, True])

    def test_integral_limits_and_chained_equalities(self):
        problem = "integrate(2*x,(x,0,3))"
        for step in (problem + "=9=7", r"\left[x^2\right]_{0}^{5}", r"[x^3]_0^3=9", r"\int_0^5 2x\,dx=9"):
            with self.subTest(step=step):
                result = check(problem, "integral", step, "9")
                self.assertEqual([s["valid"] for s in result["steps"]], [False, True], result)
        step = r"\int_0^3 2x\,dx=\left[x^2\right]_{0}^{3}=9"
        self.assertEqual(check(problem, "integral", step)["verdict"], "Correct")
        result = check(problem, "integral", "u=x^2", "du=2x dx", "integrate(1,(u,0,9))=9")
        self.assertEqual(result["verdict"], "Correct", result)
        result = check("x", "integral", "integrate(x,x)=x^2/2=x^2/2+99", "x^2/2+C")
        self.assertEqual([s["valid"] for s in result["steps"]], [False, True])

    def test_initial_condition_in_title_and_expression(self):
        problem = "dy/dx = 2x + 1"
        title = "Solve with initial condition y(1) = 3"
        for expr, heading in [(problem, title), (problem + ", y(1)=3", "")]:
            ref = json.loads(generate_reference(expr, "ode", heading))
            self.assertEqual(ref["correct_answer"], "y = x^2 + x + 1")
            self.assertEqual(grade(["y=x^2+x+C"], ref)["verdict"], "Incomplete")
            self.assertEqual(grade(["C=0", "y=x^2+x+1"], ref)["verdict"], "Incorrect")
            self.assertEqual(grade(["y=x^2+x+3"], ref)["verdict"], "Incorrect")
            self.assertEqual(grade(["y=x(x+1)+1"], ref)["verdict"], "Correct")
        conflict = json.loads(generate_reference(problem + ", y(1)=4", "ode", title))
        self.assertEqual(conflict["status"], "needs_review")

    def test_mean_and_derivative(self):
        problem = "find the mean of 5,6,7,8,9"
        self.assertEqual(check(problem,"stats","sum=35","n=5","mean=7")["verdict"], "Correct")
        self.assertEqual(check(problem,"stats","sum=36","mean=7")["verdict"], "Incorrect")
        self.assertEqual(check("d/dx(x^2)","general","f(x)=x^2","f'(x)=2x")["verdict"], "Correct")
        self.assertEqual(check("diff(x^2,x)","derivative","f'(x)=3x","2x")["verdict"], "Incorrect")

    def test_can_check_own_steps(self):
        for domain, problem in [
            ("stats", KING), ("algebra", "2*x+3=11"), ("integral", "x^2"),
            ("integral", "integrate(2*x,(x,0,3))"), ("ode", "dy/dx=2x+1"),
            ("matrix", "det(Matrix([[1,2],[3,4]]))"), ("transform", "L[exp(3*x)]"),
        ]:
            with self.subTest(problem=problem):
                ref = json.loads(generate_reference(problem, domain))
                self.assertEqual(ref["status"], "verified")
                result = grade([s["detail"] for s in ref["solution_steps"]], ref)
                self.assertEqual(result["verdict"], "Correct", result)

    def test_no_guessed_references(self):
        for problem in ("Two cards are drawn. Find the probability of two kings.",
                        "Heads on a biased coin", "Unknown distribution"):
            result = check(problem, "stats", "1/13")
            self.assertEqual(result["verdict"], "Needs Review")
            self.assertIsNone(result["score"])
            self.assertIsNone(result["correct_answer"])


class ReferenceAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Never import the application's live database configuration in these tests.
        database = types.ModuleType("database")
        database.Base, database.get_db = declarative_base(), lambda: cls.db
        modules = patch.dict(sys.modules, {"database": database})
        modules.start()
        cls.addClassCleanup(modules.stop)
        import models
        from routes import question_routes, validation_routes, dashboard_routes
        cls.models = models
        app = FastAPI()
        for module in (question_routes, validation_routes, dashboard_routes):
            app.include_router(module.router)
            app.dependency_overrides[module._resolve_user] = lambda: cls.actor
        cls.client = TestClient(app)
        cls.addClassCleanup(cls.client.close)

    def setUp(self):
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        self.models.Base.metadata.create_all(engine)
        self.addCleanup(engine.dispose)
        type(self).db = Session(engine)
        self.addCleanup(self.db.close)
        self.teacher, self.student, self.other = [
            self.models.User(username=name, email=name+"@example.test", password_hash="test", role=role)
            for name, role in [("teacher", "teacher"), ("student", "student"), ("other", "teacher")]
        ]
        self.db.add_all([self.teacher, self.student, self.other])
        self.db.commit()
        type(self).actor = self.teacher
        self.payload = {"title": "Draw a king", "problem_expr": KING, "problem_type": "stats", "topic": "Probability"}

    def test_formatting_uses_only_verified_tool_output(self):
        from unittest.mock import AsyncMock
        from routes.question_routes import _run_math_tool

        q = "Integrate x^2 from 0 to 1"
        request = {"name": "integrate", "input": "integrate(x^2,(x,0,1))"}
        fake = json.dumps({"tool": request, "correct_answer": "999", "problem_expr": "999"})
        with patch("ai_engine.get_ai_response", new=AsyncMock(return_value=fake)) as provider:
            result = self.client.post("/api/questions/format-natural", json={"question": q}).json()
            self.assertEqual(result["tool_result"]["correct_answer"], "1/3",result)
            self.assertEqual(result["fields"]["problem_expr"], request["input"])
            created = self.client.post("/api/questions",json=result["fields"])
            self.assertEqual(created.status_code,200,created.text)
            self.assertEqual(self.client.get("/api/questions/1/answer").json()["correct_answer"],"1/3")
            type(self).actor = self.student
            res = self.client.post("/api/validate", json={"question_id": 1, "steps":["1/3"]})
            self.assertEqual(res.json()["verdict"], "Correct")
            provider.assert_awaited_once()
        self.assertIsNone(_run_math_tool(q, {**request, "input": "integrate(x^2,(x,0,9))"}))
        self.assertIsNone(_run_math_tool(q, {**request, "name": "unknown"}))
        self.assertIsNone(_run_math_tool(q, {**request, "correct_answer": "999"}))
        self.assertIsNone(_run_math_tool("Draw two kings without replacement.", {"name":"probability","input":KING}))
        self.assertEqual(_run_math_tool(KING, {"name":"probability","input":"wrong"})["correct_answer"], "1/13")

    def test_saved_once_and_reused(self):
        generate_reference.cache_clear()
        preview = self.client.post("/api/questions/reference", json=self.payload).json()
        self.assertEqual(preview["correct_answer"], "1/13")
        created = self.client.post("/api/questions", json={**self.payload, "reference_json": "bad"}).json()
        self.assertEqual(generate_reference.cache_info().misses, 1)
        self.assertNotIn("reference_json", created["question"])
        self.assertNotIn("1/13", self.client.get("/api/questions").text)
        with patch("question_reference.generate_reference", side_effect=AssertionError("recomputed")):
            self.assertEqual(self.client.get("/api/questions/1/answer").json()["correct_answer"], "1/13")
            type(self).actor = self.student
            self.assertEqual(self.client.post("/api/questions/reference", json=self.payload).status_code, 403)
            self.assertEqual(self.client.get("/api/questions/1/solution").status_code, 403)
            lines = ["n(a)=12", "n(s)=67", r"p(a)=\frac{4}{52}"]
            result = self.client.post("/api/validate", json={"question_id": 1, "steps": lines, "latex_steps": lines}).json()
            self.assertEqual(result["verdict"], "Incorrect", result)
            self.assertAlmostEqual(result["score"], 100/3)
            self.assertEqual(result["gamification"]["xp_gained"], 10)
            self.assertEqual(self.client.get("/api/submissions/1").json()["correct_answer"], "1/13")
            self.assertEqual(self.client.get("/api/questions/1/solution").json()["solution_steps"], preview["solution_steps"])
            valid = self.client.post("/api/validate", json={"question_id": 1, "steps": ["P(A)=1-48/52"]}).json()
            self.assertEqual(valid["verdict"], "Correct")

    def test_manual_reference_and_review(self):
        req = {**self.payload, "problem_expr": "Draw two kings without replacement."}
        self.assertEqual(self.client.post("/api/questions", json=req).status_code, 422)
        req.update(teacher_answer="1/221", teacher_steps=["4/52 * 3/51"], confirm_manual=True)
        self.assertEqual(self.client.post("/api/questions", json=req).json()["reference_status"], "teacher_confirmed")
        type(self).actor = self.student
        result = self.client.post("/api/validate", json={"question_id": 1, "steps": ["1/221"]}).json()
        self.assertEqual(result["verdict"], "Needs Review")
        self.assertEqual(result["gamification"]["xp_gained"], 0)
        self.assertIsNone(self.client.get("/api/submissions/1").json()["score"])
        self.assertEqual(self.client.get("/api/dashboard/student").status_code, 200)
        self.assertEqual(self.client.get("/api/reviews").status_code, 403)
        decision = {"decisions": {"1": True}, "complete": True}
        type(self).actor = self.other
        self.assertEqual(self.client.post("/api/reviews/1", json=decision).status_code, 404)
        type(self).actor = self.teacher
        self.assertEqual(self.client.get("/api/dashboard/teacher").status_code, 200)
        self.assertIsNone(self.client.get("/api/reviews").json()[0]["steps"][0]["valid"])
        self.assertEqual(self.client.post("/api/reviews/1", json=decision).json()["score"], 100)
        self.assertEqual(self.client.post("/api/reviews/1", json=decision).status_code, 409)
        type(self).actor = self.student
        self.assertEqual(self.client.get("/api/submissions/1").json()["verdict"], "Correct")
        self.assertEqual(self.student.xp, 110)

    def test_existing_question_and_mixed_review(self):
        self.db.add(self.models.Question(**self.payload, created_by=self.teacher.id))
        self.db.commit()
        type(self).actor = self.student
        lines = ["n(A)=12", "new notation", "4/52"]
        result = self.client.post("/api/validate", json={"question_id": 1, "steps": lines}).json()
        self.assertIsNone(result["score"])
        self.assertTrue(self.db.get(self.models.Question, 1).reference_json)
        self.client.post("/api/validate", json={"question_id": 1, "steps": ["4/52"]})
        overview = self.client.get("/api/dashboard/student").json()["overview"]
        self.assertEqual(overview["avg_score"], 100)
        self.assertEqual(overview["accuracy"], 100)
        type(self).actor = self.teacher
        self.assertEqual(self.client.get("/api/dashboard/teacher").json()["overview"]["overall_accuracy"], 100)
        decision = {"decisions": {"1": True, "2": True}, "complete": True}
        self.assertEqual(self.client.post("/api/reviews/1", json=decision).status_code, 422)
        decision["decisions"].pop("1")
        self.assertEqual(self.client.post("/api/reviews/1", json=decision).json()["verdict"], "Incorrect")
