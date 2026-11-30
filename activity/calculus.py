"""Calculus 1 checks placed after each reading. Answers are checked so the work takes time; a wrong number can be tried again."""


def _item(item_id, stem, answer):
    return {"id": item_id, "kind": "calc", "stem": stem, "answer": answer, "options": []}


def _page(title, essay, note, questions):
    return {
        "title": title,
        "intro": [
            "The essay stays on this page. Read the calculus note, then enter each result as a number. A decimal such as 5.5 is allowed. Use a minus sign for a negative number. A wrong number can be tried again and does not end the activity.",
        ],
        "essay": list(essay) + note,
        "questions": questions,
    }


def sleep_page(essay):
    note = [
        "Calculus note for this essay. A lab models alertness for the first 10 hours after waking by A(t) = -0.5 t^2 + 6t + 40, where t is hours after waking and 0 ≤ t ≤ 10. The derivative A'(t) = -t + 6 is the instantaneous rate of change, in alertness points per hour. A positive rate means alertness is rising. A negative rate means it is falling. Alertness on this interval is highest at the one time where A'(t) = 0.",
        "Worked example, not one of the questions: A(0) = 40 and A'(0) = 6. Just after waking, the index is 40 and is rising by 6 points per hour.",
    ]
    questions = [
        _item("RC1", "Using A(t) = -0.5 t^2 + 6t + 40, what is A(4)?", 56),
        _item("RC2", "What is A'(4), the rate of change of alertness at 4 hours, in points per hour?", 2),
        _item("RC3", "At what value of t, in hours, is A'(t) = 0?", 6),
        _item("RC4", "What is A(t) at the time you found in the previous item?", 58),
        _item("RC5", "What is A'(8)? Use a minus sign if the rate is negative.", -2),
        _item("RC6", "What is the average rate of change of A from t = 0 to t = 6, that is (A(6) - A(0)) / 6?", 3),
        _item("RC7", "What is A(10)?", 50),
        _item("RC8", "At what value of t is the rate A'(t) equal to 4 points per hour?", 2),
    ]
    return _page("Reading 1 — calculus: rate of change", essay, note, questions)


def health_page(essay):
    note = [
        "Calculus note for this essay. Strain from uninterrupted sitting is modeled by E(t) = 2t^3 - 9t^2 + 12t, where t is hours of continuous sitting and 0 ≤ t ≤ 3. The derivative is E'(t) = 6t^2 - 18t + 12, which factors as 6(t - 1)(t - 2). E'(t) = 0 at t = 1 and t = 2. Those are the critical points. The sign of E'(t) tells whether strain is rising or falling.",
        "Worked example, not one of the questions: E(0) = 0 and E'(0) = 12. At the start, strain is 0 and is rising by 12 units per hour.",
    ]
    questions = [
        _item("HC1", "What is E(1)?", 5),
        _item("HC2", "What is E'(0)?", 12),
        _item("HC3", "What is the smaller value of t at which E'(t) = 0?", 1),
        _item("HC4", "What is the larger value of t at which E'(t) = 0?", 2),
        _item("HC5", "What is E(2)?", 4),
        _item("HC6", "By how much does E change from t = 0 to t = 3? Compute E(3) - E(0).", 9),
        _item("HC7", "What is E'(3)?", 12),
        _item("HC8", "What is E'(1.5)? Use a minus sign if it is negative, and use a decimal if needed.", -1.5),
    ]
    return _page("Reading 2 — calculus: derivative and critical points", essay, note, questions)


def school_page(essay):
    note = [
        "Calculus note for this essay. While a game is available, a student's reading rate is r(t) = 6 - t pages per hour, for 0 ≤ t ≤ 4 hours after they sit down. The derivative r'(t) = -1 means the rate falls by 1 page per hour each hour. The number of pages read from time a to time b is the definite integral of r from a to b. An antiderivative is R(t) = 6t - t^2/2, so the integral from a to b is R(b) - R(a). The average value of r on [0, 4] is (1/4) times the integral from 0 to 4.",
        "Worked example, not one of the questions: from t = 0 to t = 1, R(1) - R(0) = (6 - 0.5) - 0 = 5.5 pages.",
    ]
    questions = [
        _item("WC1", "What is r(2), in pages per hour?", 4),
        _item("WC2", "What is r'(3)? Use a minus sign if it is negative.", -1),
        _item("WC3", "How many pages are read from t = 0 to t = 2? Compute R(2) - R(0).", 10),
        _item("WC4", "How many pages are read from t = 2 to t = 4? Compute R(4) - R(2).", 6),
        _item("WC5", "How many pages are read from t = 0 to t = 4?", 16),
        _item("WC6", "What is the average value of r on the interval from 0 to 4?", 4),
        _item("WC7", "What is r(0), the reading rate at the moment they sit down?", 6),
        _item("WC8", "How many pages are read from t = 1 to t = 3? Compute R(3) - R(1).", 8),
    ]
    return _page("Reading 3 — calculus: derivative and definite integral", essay, note, questions)


def attach(pages):
    """Place each calculus check immediately after its reading, with that essay still visible."""
    builders = {"R1": sleep_page, "H1": health_page, "W1": school_page}
    combined = []
    for page in pages:
        combined.append(page)
        ids = {question["id"] for question in page["questions"]}
        for marker, builder in builders.items():
            if marker in ids:
                combined.append(builder(page.get("essay") or []))
    for index, page in enumerate(combined, start=1):
        page["key"] = "page-%02d" % index
    return combined
