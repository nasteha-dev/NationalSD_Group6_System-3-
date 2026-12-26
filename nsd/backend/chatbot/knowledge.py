"""Small retrieval knowledge base (the 'R' in RAG) for questions about how the NSD system works.
Statistics never come from here — they always come from database tools."""
import math
import re
from collections import Counter

DOCS = [
    ("Approval workflow",
     "Every new school or change goes through approval. DRAFT: the Data Entry Officer or Regional Officer enters "
     "the data. PENDING: the request is submitted and waits for the Regional Officer to verify it. REVIEW: the "
     "Ministry Officer checks it. The Ministry Officer can APPROVE (it becomes the official school record), RETURN "
     "it for correction, or REJECT it (closed). Pending changes never change official school data. "
     "Habka ansixinta: qabyo (draft) → sugitaan (pending) → dib-u-eegis (review) → la ansixiyey, la celiyey ama la diiday."),
    ("User roles",
     "Data Entry Officer: enters and corrects draft data for the assigned region. Regional Officer: submits and "
     "verifies regional school records; regional data stays within the assigned region. Ministry Officer: approves, "
     "returns or rejects submissions and has a national view. System Administrator: manages user accounts, roles, "
     "access policies and the audit log. Doorarka: sarkaalka gelinta xogta, sarkaalka gobolka, sarkaalka wasaaradda, "
     "maamulaha nidaamka."),
    ("Register a new school",
     "Open Schools → Register school. Fill the school profile (name, type, ownership, region, district, village, GPS "
     "coordinates, phone, email), add contacts, buildings, facilities and enrollment, then save as draft or submit. "
     "The system checks for duplicates (same name in the same district, or same email). The permanent school code "
     "(SCH-000001) is created only when the Ministry approves the registration. Diiwaangelinta dugsi cusub."),
    ("Updating records",
     "To change an approved school, open its profile and use Propose change on the profile, contacts, buildings, "
     "facilities or enrollment. Each change becomes an approval request. Only one open request per record is allowed. "
     "If the official record changes before approval, the request must be returned and refreshed."),
    ("Account security",
     "Passwords are stored hashed. After three failed login attempts the account is locked and only the System "
     "Administrator can unlock it. Sessions expire automatically. Every important action is recorded in the audit log. "
     "Koontada waxay xirantaa saddex isku day oo khaldan kadib."),
    ("Reports and exports",
     "The Reports page offers national, regional, school directory, enrollment, buildings & facilities and approval "
     "reports. Each can be filtered and exported to PDF or Excel. Exports are recorded in the audit log. Warbixinnada."),
    ("Data source",
     "This is an academic prototype by Somali National University Group 6 using synthetic sample data. It is not "
     "connected to live Somali government databases. The AI assistant answers only from approved records in the NSD "
     "database."),
    ("Building conditions",
     "Building condition values: Good, Fair, Poor, Critical/Unsafe. A building in poor or critical condition must have "
     "a maintenance status of Needed, Scheduled or In progress. Facilities include water, toilets, electricity, "
     "internet, library, labs, playground, first aid and fence."),
]

_tok = re.compile(r"[a-z0-9\u00c0-\u024f]+")
STOP = set("the a an of to and or is are in on for how what does do can i my it this with be by as at".split())


def _tokens(text):
    return [t for t in _tok.findall(text.lower()) if t not in STOP and len(t) > 1]


_docs_tokens = [Counter(_tokens(t + " " + b)) for t, b in DOCS]
_df = Counter(t for d in _docs_tokens for t in d)
_N = len(DOCS)


def search_knowledge(query, k=3):
    q = _tokens(query or "")
    scores = []
    for i, d in enumerate(_docs_tokens):
        s = sum((1 + math.log(d[t])) * math.log(1 + _N / _df[t]) for t in q if t in d)
        if s > 0:
            scores.append((s, i))
    scores.sort(reverse=True)
    return [{"topic": DOCS[i][0], "text": DOCS[i][1]} for _, i in scores[:k]]
