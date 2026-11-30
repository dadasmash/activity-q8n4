from django.test import TestCase, override_settings

from activity.content import activity_pages, question_count
from activity.views import _validate


class SourceTests(TestCase):
    def test_all_source_items_are_present(self):
        pages = activity_pages()
        ids = [question["id"] for page in pages for question in page["questions"]]
        self.assertEqual(len(ids), 72)
        self.assertEqual(question_count(), 72)
        self.assertEqual(len(ids), len(set(ids)))
        essays = [page for page in pages if page["essay"]]
        self.assertEqual(len(essays), 3)
        self.assertIn("A1", ids)
        self.assertIn("S12", ids)
        self.assertIn("D8", ids)

    def test_readings_stay_with_their_questions(self):
        for page in activity_pages():
            ids = {question["id"] for question in page["questions"]}
            if "R1" in ids:
                self.assertGreater(len(page["essay"]), 0)
                self.assertIn("R8", ids)


class RuleTests(TestCase):
    def test_none_cannot_be_combined_with_another_checkbox(self):
        page = {
            "questions": [{
                "id": "C3",
                "kind": "check",
                "options": [{"value": "phone", "label": "Phone"}, {"value": "none", "label": "I do not play"}],
            }]
        }
        answers, errors = _validate(page, {"q_C3": ["phone", "none"]})
        self.assertIn("C3", errors)
        self.assertEqual(answers, {})

    def test_age_uses_the_source_limits(self):
        page = {"questions": [{"id": "B1", "kind": "age", "min": 18, "max": 99, "options": []}]}
        _answers, errors = _validate(page, {"q_B1": "17"})
        self.assertIn("B1", errors)
        answers, errors = _validate(page, {"q_B1": "21"})
        self.assertEqual(errors, {})
        self.assertEqual(answers["B1"], 21)


@override_settings(CANDIDATE_SURVEY_URL="http://127.0.0.1:8000/")
class FlowTests(TestCase):
    def test_intro_links_back_to_the_candidate_survey(self):
        response = self.client.get("/")
        self.assertContains(response, "Return to the candidate-selection survey")
        self.assertContains(response, "http://127.0.0.1:8000/")
        self.assertContains(response, "no pictures")
        self.assertNotContains(response, "Candidate 1")

    def test_completion_code_has_no_route_marker(self):
        self.client.get("/")
        self.client.post("/", {"nav": "begin"})
        pages = activity_pages()
        for page in pages:
            payload = {"nav": "next"}
            for question in page["questions"]:
                if question["kind"] == "check":
                    payload["q_%s" % question["id"]] = question["options"][0]["value"]
                elif question["kind"] == "age":
                    payload["q_%s" % question["id"]] = "21"
                elif question["kind"] == "scale":
                    payload["q_%s" % question["id"]] = "4"
                elif question["kind"] == "calc":
                    payload["q_%s" % question["id"]] = str(question["answer"])
                else:
                    payload["q_%s" % question["id"]] = question["options"][0]["value"]
            response = self.client.post("/", payload)
        self.assertEqual(response.status_code, 302)
        done = self.client.get("/")
        code = done.context["session"].completion_code
        parts = code.split("-")
        self.assertEqual(len(parts), 8)
        self.assertTrue(all(len(part) == 4 for part in parts))
        self.assertNotIn("ALT", code)
        self.assertNotIn("RES", code)
        again = self.client.get("/")
        self.assertEqual(again.context["session"].completion_code, code)
