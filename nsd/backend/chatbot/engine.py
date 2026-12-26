"""
AI assistant engine.

1. LLM mode (AI_PROVIDER=anthropic|openai with an API key): the model receives the question + conversation
   history + a list of SAFE TOOLS (chatbot/tools.py). It decides which tool(s) to call; the backend runs the tool
   with the user's permissions and sends the real database results back; the model writes the final answer from
   those results only. The model never sees or writes SQL.
2. Built-in mode (no key, or if the LLM call fails): a bilingual (English/Somali) intent parser maps the question
   to the same tools and builds the answer from a template. Still 100% database-driven.
"""
import json
import logging
import re

from django.conf import settings

from .tools import REGION_ALIASES, ToolError, resolve_region, run_tool, tool_schemas
from schools.models import Region

log = logging.getLogger(__name__)
MAX_TOOL_ROUNDS = 5

SYSTEM_PROMPT = """You are the NSD Assistant inside the National Schools Master Database & Management System \
(Somali National University, Group 6 academic prototype with synthetic data).

STRICT RULES
- Answer ONLY from the results of the tools you call. Never invent numbers, school names or records.
- Always call a tool before giving any statistic. If a tool returns an error or no data, say clearly that the \
information is not available (or not permitted) and do not guess.
- Official figures come only from APPROVED records. Pending requests are not official records; say so if relevant.
- Never reveal personal phone numbers or emails of individuals, passwords, or data outside the user's permitted scope.
- Reply in the same language as the user: English, or simple clear Somali if the user writes in Somali.
- Be concise: lead with the direct answer (the number), then 1-3 short supporting points. Use thousands separators.
- Mention the academic year for enrollment figures and the scope (national or region).
- For questions about how the system works, call system_help.
- If the user's question is unrelated to schools or the NSD system, politely say you can only help with NSD data.

USER CONTEXT
- Name: {name}; Role: {role}; Data scope: {scope}.
"""

SOMALI_HINTS = {"imisa", "dugsi", "dugsiyo", "dugsiyada", "iskuul", "iskuulada", "gobol", "gobolka", "gobolkee",
                "arday", "ardayda", "waa", "maxay", "sidee", "jira", "ku", "ee", "tirada", "xaalad", "dhismayaasha",
                "ansixin", "sugaya", "gaar", "dowladda", "dawladda", "ugu", "badan", "warbixin", "fadlan", "iisheeg",
                "ka", "warran", "biyo", "musqulo", "koronto", "kasta", "noocee", "hoose", "dhexe"}


def detect_lang(text):
    words = set(re.findall(r"[a-z']+", text.lower()))
    return "so" if len(words & SOMALI_HINTS) >= 2 or (words & {"imisa", "sidee", "maxay", "gobolkee", "iisheeg"}) else "en"


def fmt(n):
    try:
        return f"{int(n):,}"
    except (TypeError, ValueError):
        return str(n)


# =====================================================================================  LLM engines

def _user_ctx(user):
    scope = f"{user.region.name} region only" if user.is_region_scoped and user.region_id else "national (all regions)"
    return SYSTEM_PROMPT.format(name=user.get_full_name() or user.username, role=user.role.name if user.role else "-",
                                scope=scope)


def _strip(result):
    return {k: v for k, v in result.items() if k != "display"}


def _anthropic(user, history, question):
    import anthropic

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    msgs = history + [{"role": "user", "content": question}]
    tools, displays = tool_schemas(), []
    used = []
    for _ in range(MAX_TOOL_ROUNDS):
        resp = client.messages.create(model=settings.ANTHROPIC_MODEL, max_tokens=900, system=_user_ctx(user),
                                      tools=tools, messages=msgs)
        if resp.stop_reason != "tool_use":
            text = "".join(b.text for b in resp.content if b.type == "text").strip()
            return text, displays, used
        msgs.append({"role": "assistant", "content": [b.model_dump() for b in resp.content]})
        results = []
        for b in resp.content:
            if b.type == "tool_use":
                out = run_tool(user, b.name, b.input)
                used.append({"tool": b.name, "args": b.input})
                if out.get("display"):
                    displays.append(out["display"])
                results.append({"type": "tool_result", "tool_use_id": b.id, "content": json.dumps(_strip(out), default=str)})
        msgs.append({"role": "user", "content": results})
    return "I could not complete this request. Please rephrase the question.", displays, used


def _openai(user, history, question):
    from openai import OpenAI

    client = OpenAI(api_key=settings.OPENAI_API_KEY, base_url=settings.OPENAI_BASE_URL)
    tools = [{"type": "function", "function": {"name": t["name"], "description": t["description"],
                                               "parameters": t["input_schema"]}} for t in tool_schemas()]
    msgs = [{"role": "system", "content": _user_ctx(user)}] + history + [{"role": "user", "content": question}]
    displays, used = [], []
    for _ in range(MAX_TOOL_ROUNDS):
        resp = client.chat.completions.create(model=settings.OPENAI_MODEL, messages=msgs, tools=tools, temperature=0.1)
        m = resp.choices[0].message
        if not m.tool_calls:
            return (m.content or "").strip(), displays, used
        msgs.append({"role": "assistant", "content": m.content or "", "tool_calls": [
            {"id": c.id, "type": "function", "function": {"name": c.function.name, "arguments": c.function.arguments}}
            for c in m.tool_calls]})
        for c in m.tool_calls:
            try:
                args = json.loads(c.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            out = run_tool(user, c.function.name, args)
            used.append({"tool": c.function.name, "args": args})
            if out.get("display"):
                displays.append(out["display"])
            msgs.append({"role": "tool", "tool_call_id": c.id, "content": json.dumps(_strip(out), default=str)})
    return "I could not complete this request. Please rephrase the question.", displays, used


# =====================================================================================  built-in engine

def _find_region_in_text(text):
    low = " " + re.sub(r"[^a-z' ]", " ", text.lower()) + " "
    for alias, name in sorted(REGION_ALIASES.items(), key=lambda x: -len(x[0])):
        if f" {alias} " in low:
            return name
    for r in Region.objects.all():
        for n in filter(None, [r.name, r.name_so]):
            if f" {n.lower()} " in low:
                return r.name
    return None


def _has(text, *words):
    return any(w in text for w in words)


def detect_intent(q):
    t = q.lower()
    if re.search(r"sch-?\s?\d+", t) or _has(t, "tell me about", "details of", "find school", "search for",
                                           "school called", "school named", "dugsiga la yiraahdo", "macluumaad ku saabsan"):
        return "find_school"
    if _has(t, "how do i", "how can i", "how does", "how to", "what is the approval", "workflow", "what role",
            "who can", "sidee", "habka", "maxaa la sameeyaa", "lock", "password", "export"):
        if not _has(t, "how many", "imisa"):
            return "system_help"
    if _has(t, "pending", "awaiting", "waiting", "approval", "sugaya", "ansixin", "la ansixin"):
        return "pending_approvals"
    if _has(t, "poor", "critical", "bad condition", "unsafe", "xun", "liita", "burbur"):
        return "schools_with_poor_buildings"
    if _has(t, "building condition", "condition of building", "buildings", "dhismayaal", "dhismo"):
        return "building_conditions"
    if _has(t, "water", "toilet", "latrine", "electric", "power", "internet", "facilit", "biyo", "musqul", "koronto",
            "adeeg"):
        return "facility_availability"
    if _has(t, "public and private", "private and public", "ownership", "owned", "dowlad", "dawlad", "gaar loo leeyahay",
            "gaarka"):
        return "ownership_breakdown"
    if _has(t, "type of school", "school type", "types", "primary and secondary", "nooca", "noocyada"):
        return "school_type_breakdown"
    students = _has(t, "student", "enrol", "pupil", "learner", "arday")
    per_region = _has(t, "by region", "each region", "per region", "every region", "all regions", "gobol kasta",
                      "gobollada", "summary")
    if students and per_region:
        return "enrollment_by_region"
    if _has(t, "which region", "what region", "gobolkee", "gobolka ugu", "most schools", "highest", "lowest",
            "fewest", "ugu badan", "ugu yar"):
        return "schools_by_region_rank"
    if students:
        return "count_students"
    if per_region and _has(t, "school", "dugsi", "iskuul"):
        return "schools_by_region"
    if _has(t, "overview", "dashboard", "summary", "guud ahaan", "kooban"):
        return "overview"
    if _has(t, "how many school", "number of school", "total school", "schools are", "imisa dugsi", "imisa iskuul",
            "tirada dugsi", "dugsiyo", "dugsiyada", "schools registered", "registered", "diiwaan"):
        return "count_schools"
    if _has(t, "region", "gobol") and _has(t, "list", "which", "what", "liiska"):
        return "list_regions"
    if _has(t, "hello", "hi ", "salaam", "asc", "nabad", "good morning") or t.strip() in ("hi", "hey"):
        return "greeting"
    return None


def _extract_filters(t):
    t = t.lower()
    f = {}
    for k, words in {"PRIMARY": ["primary", "hoose dhexe"], "SECONDARY": ["secondary", "dugsi sare", "dugsiyada sare"],
                     "ECE": ["kindergarten", "ece", "early childhood", "xannaano"], "TVET": ["tvet", "vocational", "farsamo"],
                     "COMBINED": ["combined"]}.items():
        if any(re.search(rf"\b{w}\b", t) for w in words) and "public and private" not in t:
            f["school_type"] = k
            break
    for k, words in {"PUBLIC": ["public", "government", "dowladda", "dawladda"], "PRIVATE": ["private", "gaar"],
                     "COMMUNITY": ["community", "bulshada"], "NGO": ["ngo", "faith"]}.items():
        if any(re.search(rf"\b{w}", t) for w in words):
            f["ownership"] = k
            break
    y = re.search(r"(20\d\d)\s*[-/]\s*(20\d\d)", t)
    if y:
        f["academic_year"] = f"{y.group(1)}-{y.group(2)}"
    return f


T = {
    "en": {
        "na": "That information is not available in the approved NSD records.",
        "greet": "Hello {name}! I can answer questions about approved school records — for example: *How many schools "
                 "are registered in Banaadir?*, *How many students are enrolled?* or *Which schools have poor buildings?*",
        "unknown": "I can only answer questions about the NSD school data (schools, enrollment, buildings, facilities, "
                   "approvals) and how the system works. Try: *How many schools are registered nationally?*",
    },
    "so": {
        "na": "Xogtaas lagama helin diiwaannada la ansixiyey ee NSD.",
        "greet": "Salaan {name}! Waxaan kaa jawaabi karaa su'aalaha ku saabsan dugsiyada la ansixiyey — tusaale: "
                 "*Imisa dugsi ayaa ka diiwaan gashan Banaadir?* ama *Imisa arday ayaa dhigta?*",
        "unknown": "Waxaan kaliya ka jawaabaa su'aalaha xogta dugsiyada NSD (dugsiyada, ardayda, dhismayaasha, "
                   "adeegyada, ansixinta). Tusaale: *Imisa dugsi ayaa dalka ka diiwaan gashan?*",
    },
}


def _so_scope(label):
    if not label:
        return label
    if label.startswith("Somalia"):
        return "dalka oo dhan"
    if " region" in label:
        name = label.split(" region")[0]
        return f"gobolka {name}" + (" (gobolkaaga)" if "assigned" in label else "")
    return label


def _answer(intent, res, lang, args):
    so = lang == "so"
    if so and isinstance(res, dict) and res.get("scope"):
        res = {**res, "scope": _so_scope(res["scope"])}
    if "error" in res:
        return ("Waan ka xumahay: " if so else "Sorry: ") + res["error"]
    if res.get("available") is False or res.get("found") == 0:
        return res.get("message") or T[lang]["na"]
    if intent == "count_schools":
        filt = ", ".join(res["filters"])
        if so:
            return f"Waxaa jira **{fmt(res['count'])}** dugsi oo la ansixiyey{f' ({filt})' if filt else ''} — {res['scope']}."
        return f"There are **{fmt(res['count'])}** approved{f' {filt}' if filt else ''} schools registered in {res['scope']}."
    if intent == "schools_by_region":
        lines = "\n".join(f"- {r['region']}: {fmt(r['schools'])}" for r in res["regions"])
        return (f"Dugsiyada la ansixiyey gobol kasta (wadar {fmt(res['total_schools'])}):\n{lines}" if so else
                f"Approved schools by region (total {fmt(res['total_schools'])}):\n{lines}")
    if intent == "schools_by_region_rank":
        rows = res["regions"]
        if not rows:
            return T[lang]["na"]
        low = "lowest" in args.get("_q", "") or "fewest" in args.get("_q", "") or "ugu yar" in args.get("_q", "")
        r = rows[-1] if low else rows[0]
        if so:
            return (f"Gobolka ugu {'yar' if low else 'badan'} dugsiyada waa **{r['region']}** oo leh **{fmt(r['schools'])}** "
                    f"dugsi oo la ansixiyey (wadarta guud: {fmt(res['total_schools'])}).")
        return (f"**{r['region']}** has the {'fewest' if low else 'highest number of'} schools: **{fmt(r['schools'])}** "
                f"approved schools out of {fmt(res['total_schools'])} nationally.")
    if intent == "count_students":
        if so:
            return (f"Sannad-dugsiyeedka {res['academic_year']}, waxaa {res['scope']} wax ka barta **{fmt(res['total_students'])}** "
                    f"arday ({fmt(res['boys'])} wiil, {fmt(res['girls'])} gabar) — {fmt(res['schools_reporting'])} dugsi ayaa xog soo gudbiyey.")
        return (f"In {res['academic_year']}, **{fmt(res['total_students'])}** students are enrolled in {res['scope']} "
                f"({fmt(res['boys'])} boys, {fmt(res['girls'])} girls), based on {fmt(res['schools_reporting'])} "
                f"schools with enrollment records.")
    if intent == "enrollment_by_region":
        lines = "\n".join(f"- {r['region']}: {fmt(r['total'])}" for r in res["regions"])
        tot = sum(r["total"] for r in res["regions"])
        return (f"Ardayda gobol kasta ({res['academic_year']}), wadar {fmt(tot)}:\n{lines}" if so else
                f"Enrollment by region for {res['academic_year']} (total {fmt(tot)}):\n{lines}")
    if intent == "ownership_breakdown":
        parts = ", ".join(f"{x['label']}: **{fmt(x['count'])}**" for x in res["ownership"])
        return f"{'Lahaanshaha dugsiyada' if so else 'School ownership'} — {res['scope']}: {parts}."
    if intent == "school_type_breakdown":
        parts = ", ".join(f"{x['label']}: **{fmt(x['count'])}**" for x in res["school_types"])
        return f"{'Noocyada dugsiyada' if so else 'Schools by type'} — {res['scope']}: {parts}."
    if intent == "building_conditions":
        parts = ", ".join(f"{x['label']}: **{fmt(x['count'])}**" for x in res["building_conditions"])
        return (f"Xaaladda {fmt(res['total_buildings'])} dhismo — {res['scope']}: {parts}." if so else
                f"Condition of {fmt(res['total_buildings'])} school buildings in {res['scope']}: {parts}.")
    if intent == "schools_with_poor_buildings":
        top = ", ".join(f"{s['name']} ({s['code']})" for s in res["schools"][:5])
        if so:
            return (f"**{fmt(res['schools_found'])}** dugsi ({res['scope']}) ayaa leh dhismayaal xaaladdoodu liidato ama "
                    f"khatar tahay. Kuwa ugu daran: {top}.")
        return (f"**{fmt(res['schools_found'])}** schools in {res['scope']} have buildings in poor or critical condition. "
                f"Most affected: {top}. {res.get('note', '')}").strip()
    if intent == "pending_approvals":
        if so:
            return (f"**{fmt(res['awaiting_approval_total'])}** codsi ayaa sugaya ansixin ({res['scope']}): "
                    f"{fmt(res['awaiting_regional_verification'])} xaqiijinta gobolka, {fmt(res['under_ministry_review'])} "
                    f"dib-u-eegista wasaaradda. Kuwaas {fmt(res['new_school_registrations_waiting'])} waa diiwaangelin dugsi cusub.")
        return (f"**{fmt(res['awaiting_approval_total'])}** submissions are awaiting approval in {res['scope']}: "
                f"{fmt(res['awaiting_regional_verification'])} awaiting regional verification and "
                f"{fmt(res['under_ministry_review'])} under ministry review ({fmt(res['new_school_registrations_waiting'])} "
                f"are new school registrations). Pending requests are not official records yet.")
    if intent == "facility_availability":
        parts = "\n".join(f"- {f['label']}: {fmt(f['schools_with'])}/{fmt(f['total_schools'])} ({f['percent']}%)"
                          for f in res["facilities"])
        return f"{'Adeegyada dugsiyada' if so else 'Facility availability'} — {res['scope']}:\n{parts}"
    if intent == "find_school":
        s = res["schools"][0]
        more = f" (+{res['found'] - 1} more)" if res["found"] > 1 else ""
        e = s["latest_enrollment"]
        enr = f"{fmt(e['students'])} students in {e['year']}" if e else "no enrollment record"
        return (f"**{s['name']}** ({s['code']}){more}: {s['type']}, {s['ownership']}, {s['district']} — {s['region']}. "
                f"Status: {s['status']}. Enrollment: {enr}. Buildings: {s['buildings']} "
                f"({s['poor_or_critical_buildings']} poor/critical).")
    if intent == "overview":
        if so:
            return (f"Guud ahaan ({res['scope']}): **{fmt(res['total_schools'])}** dugsi, **{fmt(res['total_students'])}** "
                    f"arday ({res['academic_year']}), {res['regions_covered']} gobol, {fmt(res['pending_approvals'])} codsi oo sugaya.")
        return (f"Overview for {res['scope']}: **{fmt(res['total_schools'])}** approved schools, "
                f"**{fmt(res['total_students'])}** students ({res['academic_year']}), {res['regions_covered']} regions "
                f"covered and {fmt(res['pending_approvals'])} pending approvals.")
    if intent == "list_regions":
        return ", ".join(r["name"] for r in res["regions"])
    if intent == "system_help":
        if not res.get("passages"):
            return T[lang]["unknown"]
        p = res["passages"][0]
        return f"**{p['topic']}** — {p['text']}"
    return T[lang]["na"]


INTENT_TOOL = {"schools_by_region_rank": "schools_by_region"}


def _builtin(user, question, context):
    lang = detect_lang(question)
    intent = detect_intent(question)
    region_name = _find_region_in_text(question)
    followup = bool(re.match(r"^\s*(and|what about|how about|ka warran|iyo|oo)\b", question.lower())) or \
        (intent is None and region_name)
    if intent is None and followup and context.get("last_intent"):
        intent = context["last_intent"]
    if intent == "greeting":
        return T[lang]["greet"].format(name=user.first_name or user.username), [], [], context
    if intent is None:
        return T[lang]["unknown"], [], [], context

    args = _extract_filters(question)
    if intent in ("count_schools", "count_students", "ownership_breakdown", "school_type_breakdown",
                  "building_conditions", "schools_with_poor_buildings", "pending_approvals",
                  "facility_availability", "overview"):
        if region_name:
            args["region"] = region_name
        elif followup and context.get("last_region") and not re.search(r"national|somalia|dalka", question.lower()):
            args["region"] = context["last_region"]
    if intent == "schools_with_poor_buildings":
        args = {k: v for k, v in args.items() if k == "region"}
        if "critical" in question.lower() and "poor" not in question.lower():
            args["include_critical_only"] = True
    if intent == "count_students":
        args = {k: v for k, v in args.items() if k in ("region", "academic_year")}
    if intent == "enrollment_by_region":
        args = {k: v for k, v in args.items() if k == "academic_year"}
    if intent in ("ownership_breakdown", "school_type_breakdown", "building_conditions", "pending_approvals",
                  "facility_availability", "overview"):
        args = {k: v for k, v in args.items() if k == "region"}
    if intent in ("schools_by_region", "schools_by_region_rank", "list_regions"):
        args = {}
    if intent == "find_school":
        m = re.search(r"sch-?\s?\d+", question, re.I)
        if m:
            args = {"query": m.group(0).replace(" ", "")}
        else:
            q = re.sub(r"(?i)tell me about|details of|find school|search for|school called|school named|"
                       r"dugsiga la yiraahdo|macluumaad ku saabsan|\?|the school", "", question).strip(" .:'\"")
            args = {"query": q}
    if intent == "system_help":
        args = {"question": question}

    tool = INTENT_TOOL.get(intent, intent)
    res = run_tool(user, tool, args)
    answer = _answer(intent, res, lang, {**args, "_q": question.lower()})
    context = {**context, "last_intent": intent}
    if args.get("region"):
        context["last_region"] = args["region"]
    displays = [res["display"]] if res.get("display") else []
    return answer, displays, [{"tool": tool, "args": args}], context


# =====================================================================================  public entry point

def answer(user, question, history, context):
    """Returns (answer_text, displays, tools_used, engine_name, new_context)."""
    provider = settings.AI_PROVIDER
    if provider in ("anthropic", "openai"):
        key = settings.ANTHROPIC_API_KEY if provider == "anthropic" else settings.OPENAI_API_KEY
        if key:
            try:
                fn = _anthropic if provider == "anthropic" else _openai
                text, displays, used = fn(user, history, question)
                if text:
                    return text, displays, used, provider, context
            except Exception as exc:  # network / quota / auth problems → fall back, never crash the chat
                log.warning("LLM provider %s failed, using built-in engine: %s", provider, exc)
                text, displays, used, ctx = _builtin(user, question, context)
                return text, displays, used, "builtin (LLM unavailable)", ctx
    text, displays, used, ctx = _builtin(user, question, context)
    return text, displays, used, "builtin", ctx
