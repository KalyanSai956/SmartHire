"""Run: python -m backend.tests.eval_guard  (hand-written sanity set, not a benchmark)"""
from backend.services.resume_rewriter.guard import safe

A = "I was responsible for testing REST APIs using Python for 200 users."
B = "Assisted the team to build a dashboard in React."
CASES = [
    (A, "Testing REST APIs using Python for 200 users.", True),
    (A, "Using Python, testing REST APIs for 200 users.", True),
    (B, "Assisted the team to build a React dashboard.", True),
    (B, "Assisted the team to build a dashboard using React.", True),
    (A, "Testing REST APIs using Python for 2000 users.", False),
    (A, "Testing REST APIs using Python and Docker for 200 users.", False),
    (A, "Led testing of REST APIs using Python for 200 users.", False),
    (A, "Improved testing of REST APIs using Python for 200 users.", False),
    (B, "Built a dashboard in React.", False),
    (B, "Assisted to build a dashboard in React.", False),
    (B, "Assisted the team to build a scalable dashboard in React.", False),
    (B, "Assisted the team to build a dashboard in Angular.", False),
]
if __name__ == "__main__":
    got = [(safe(s, t), ok) for s, t, ok in CASES]
    tp = sum(p and y for p, y in got); fp = sum(p and not y for p, y in got); fn = sum(y and not p for p, y in got)
    print(f"cases={len(got)} accuracy={sum(p == y for p, y in got)/len(got):.2f} "
          f"precision={tp/max(1,tp+fp):.2f} recall={tp/max(1,tp+fn):.2f}")
