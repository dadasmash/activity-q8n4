import secrets

from django.conf import settings
from django.http import HttpResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie

from activity.content import INSTRUCTION_KEYS, activity_pages
from activity.models import ActivityAnswer, ActivitySession

COOKIE = "alternative_activity"
ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def _pages():
    return activity_pages()


def _session(request):
    token = request.COOKIES.get(COOKIE, "")
    if not token:
        return None
    return ActivitySession.objects.filter(token=token).first()


def _new_session(staff=False):
    return ActivitySession.objects.create(token=secrets.token_hex(16), staff=staff)


def _attach(response, session):
    response.set_cookie(
        COOKIE,
        session.token,
        httponly=True,
        samesite="Lax",
        secure=not settings.DEBUG,
    )
    return response


def _code():
    raw = "".join(secrets.choice(ALPHABET) for _ in range(32))
    return "-".join(raw[index:index + 4] for index in range(0, 32, 4))


def _mark_started(session):
    session.page_started_at = timezone.now()
    session.save(update_fields=["page_started_at"])


def _elapsed_ms(session):
    if session.page_started_at is None:
        return 0
    delta = timezone.now() - session.page_started_at
    return max(0, int(delta.total_seconds() * 1000))


def _saved(session, page):
    row = ActivityAnswer.objects.filter(session=session, page_key=page["key"]).first()
    return {} if row is None else row.answers


def _posted(post, field, many):
    if many and hasattr(post, "getlist"):
        return post.getlist(field)
    value = post.get(field, [] if many else "")
    if many and not isinstance(value, list):
        return [value] if value else []
    return value


def _validate(page, post):
    answers = {}
    errors = {}
    for question in page["questions"]:
        key = question["id"]
        field = "q_%s" % key
        if question["kind"] == "check":
            selected = _posted(post, field, True)
            allowed = {item["value"] for item in question["options"]}
            selected = [item for item in selected if item in allowed]
            if not selected:
                errors[key] = "Select at least one option."
                continue
            if "none" in selected and len(selected) > 1:
                errors[key] = "If you select the “none” option, do not select another option."
                continue
            answers[key] = selected
        elif question["kind"] == "age":
            raw = (post.get(field) or "").strip()
            if not raw.isdigit() or not question["min"] <= int(raw) <= question["max"]:
                errors[key] = "Enter an age from %s to %s." % (question["min"], question["max"])
                continue
            answers[key] = int(raw)
        elif question["kind"] == "calc":
            raw = (post.get(field) or "").strip().replace(" ", "")
            try:
                value = float(raw)
            except ValueError:
                errors[key] = "Enter a number. Use a minus sign if the result is negative."
                continue
            if abs(value - float(question["answer"])) > 0.01:
                errors[key] = "That value does not match. Check the calculation and try again."
                continue
            answers[key] = value
        elif question["kind"] == "scale":
            raw = post.get(field, "")
            if raw not in {str(number) for number in range(1, 8)}:
                errors[key] = "Select a number from 1 to 7."
                continue
            answers[key] = raw
        else:
            raw = post.get(field, "")
            allowed = {item["value"] for item in question["options"]}
            if raw not in allowed:
                errors[key] = "Select one option."
                continue
            answers[key] = raw
    return answers, errors


def _instruction_record(answers):
    record = {}
    for key, expected in INSTRUCTION_KEYS.items():
        if key in answers:
            record[key] = answers[key] == expected
    return record or None


def _display_page(page, saved, errors):
    shown = dict(page)
    shown["questions"] = []
    for question in page["questions"]:
        item = dict(question)
        current = saved.get(question["id"], "")
        item["current"] = "" if current is None else current
        item["error"] = (errors or {}).get(question["id"], "")
        if question["kind"] == "check":
            chosen = set(current or [])
            item["options"] = [dict(option, selected=option["value"] in chosen) for option in question["options"]]
        elif question["kind"] == "radio":
            item["options"] = [dict(option, selected=str(option["value"]) == str(current)) for option in question["options"]]
        elif question["kind"] == "calc":
            if isinstance(current, float) and current.is_integer():
                item["current"] = str(int(current))
            elif current == "":
                item["current"] = ""
            else:
                item["current"] = str(current)
        elif question["kind"] == "scale":
            item["points"] = [{"value": str(number), "selected": str(number) == str(current)} for number in range(1, 8)]
        shown["questions"].append(item)
    return shown


def _context(session, page=None, errors=None, posted=None):
    pages = _pages()
    saved = {}
    if page is not None:
        saved = dict(_saved(session, page))
        if posted:
            saved.update(posted)
        page = _display_page(page, saved, errors)
    if session.status == "complete":
        done = len(pages)
    elif session.status == "active":
        done = session.page_index + 1
    else:
        done = 0
    return {
        "session": session,
        "page": page,
        "pages": pages,
        "errors": errors or {},
        "saved": saved,
        "candidate_url": settings.CANDIDATE_SURVEY_URL,
        "progress": {"done": done, "total": len(pages)},
        "is_last": session.status == "active" and session.page_index + 1 == len(pages),
        "development_code": True,
    }


@ensure_csrf_cookie
def home(request):
    session = _session(request)
    created = False
    if session is None:
        session = _new_session()
        created = True
    if session.status == "complete":
        response = render(request, "activity/page.html", _context(session))
        return _attach(response, session) if created else response
    if request.method == "POST" and request.POST.get("nav") == "begin" and session.status == "intro":
        session.status = "active"
        session.page_index = 0
        session.save(update_fields=["status", "page_index"])
        _mark_started(session)
        return _attach(redirect("activity-home"), session)
    if session.status != "active":
        response = render(request, "activity/page.html", _context(session))
        return _attach(response, session) if created else response
    pages = _pages()
    if request.method == "POST" and session.staff and request.POST.get("nav") == "goto":
        try:
            target = int(request.POST.get("target", "0"))
        except ValueError:
            target = session.page_index
        session.page_index = min(max(target, 0), len(pages) - 1)
        session.save(update_fields=["page_index"])
        _mark_started(session)
        return _attach(redirect("activity-home"), session)
    page = pages[session.page_index]
    if request.method == "POST" and request.POST.get("nav") == "next":
        answers, errors = _validate(page, request.POST)
        if errors:
            posted = {}
            for question in page["questions"]:
                field = "q_%s" % question["id"]
                if question["kind"] == "check":
                    posted[question["id"]] = request.POST.getlist(field)
                else:
                    posted[question["id"]] = request.POST.get(field, "")
            response = render(request, "activity/page.html", _context(session, page, errors, posted))
            return _attach(response, session) if created else response
        ActivityAnswer.objects.update_or_create(
            session=session,
            page_key=page["key"],
            defaults={
                "answers": answers,
                "timing_ms": _elapsed_ms(session),
                "instruction_ok": _instruction_record(answers),
            },
        )
        if session.page_index + 1 >= len(pages):
            if not session.completion_code:
                session.completion_code = _code()
            session.status = "complete"
            session.completed_at = timezone.now()
            session.save(update_fields=["completion_code", "status", "completed_at", "page_index"])
        else:
            session.page_index += 1
            session.save(update_fields=["page_index"])
            _mark_started(session)
        return _attach(redirect("activity-home"), session)
    _mark_started(session)
    response = render(request, "activity/page.html", _context(session, page))
    return _attach(response, session) if created else response


def staff(request):
    session = _new_session(staff=True)
    session.status = "active"
    session.page_index = 0
    session.save(update_fields=["status", "page_index"])
    return _attach(redirect("activity-home"), session)


def health(request):
    return HttpResponse("ok", content_type="text/plain")
