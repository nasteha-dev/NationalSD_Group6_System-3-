"""
Approval workflow — the heart of the NSD business rules.

Lifecycle (System Analysis, slide 5):
    DRAFT --submit--> PENDING --regional verify--> REVIEW --ministry--> APPROVED | RETURNED | REJECTED
    RETURNED --edit + resubmit--> PENDING
    (a Regional Officer's own submission is verified automatically and goes straight to REVIEW)

Decision rules implemented here:
  R1  Pending changes never touch official tables; data is applied only on APPROVED.
  R2  Data Entry / Regional users can only work on records of their assigned region.
  R3  Only the creator can edit, resubmit or cancel a DRAFT / RETURNED request.
  R4  Only a Regional Officer of the same region can verify or return a PENDING request.
  R5  Only a Ministry Officer can approve / return / reject, and only when status is REVIEW.
  R6  Returning or rejecting always requires a written reason.
  R7  Duplicate schools (same name in same district, or same email) are blocked at submit and again at approval.
  R8  Only one open request per record at a time (prevents conflicting edits).
  R9  If the official record changed after the request was created (version mismatch) it cannot be approved;
      it must be returned so the submitter can refresh it.
  R10 Every transition is written to ApprovalHistory and the AuditLog.
"""
import difflib

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from accounts.models import Role
from audit.utils import log
from schools.models import School
from schools.serializers import (PROPOSAL_SERIALIZERS, ContactProposalSerializer, SchoolDetailSerializer,
                                 SchoolProposalSerializer, BuildingProposalSerializer, FacilityProposalSerializer,
                                 EnrollmentProposalSerializer)

from .models import ApprovalHistory, ApprovalRequest as AR

SCHOOL_FIELDS = SchoolProposalSerializer.Meta.fields
NESTED = {
    "contacts": ContactProposalSerializer,
    "buildings": BuildingProposalSerializer,
    "facilities": FacilityProposalSerializer,
    "enrollments": EnrollmentProposalSerializer,
}
NESTED_UNIQUE_KEY = {"buildings": "name", "facilities": "facility_type", "enrollments": "academic_year"}


# ------------------------------------------------------------------ helpers

def _errors(ser):
    raise ValidationError(ser.errors)


def _clean(ser):
    """JSON-safe copy of the VALIDATED input (ser.data would return the unchanged instance on updates)."""
    return dict(ser.to_representation(ser.validated_data))


def check_region_access(user, region_id):
    if user.is_region_scoped and user.region_id != int(region_id):
        raise PermissionDenied("You can only work with records in your assigned region.")


def school_snapshot(school):
    data = SchoolDetailSerializer(school).data
    return {k: data[k] for k in SCHOOL_FIELDS if k in data}


def find_duplicates(name, district_id, email="", phone="", exclude_school_id=None, exclude_request_id=None):
    """Return {'blocking': [...], 'warnings': [...]} describing possible duplicate schools."""
    blocking, warnings = [], []
    norm = School.normalize(name)
    if not norm or not district_id:
        return {"blocking": blocking, "warnings": warnings}

    official = School.objects.filter(district_id=district_id).exclude(pk=exclude_school_id)
    for s in official.only("id", "code", "name", "normalized_name"):
        if s.normalized_name == norm:
            blocking.append({"kind": "school", "code": s.code, "name": s.name,
                             "reason": "A school with the same name is already registered in this district."})
        elif difflib.SequenceMatcher(None, s.normalized_name, norm).ratio() >= 0.88:
            warnings.append({"kind": "school", "code": s.code, "name": s.name,
                             "reason": "Very similar name in the same district — check it is not the same school."})

    open_new = AR.objects.filter(request_type="NEW_SCHOOL", status__in=AR.OPEN_STATUSES).exclude(pk=exclude_request_id)
    for r in open_new:
        s = r.payload.get("school", {})
        if str(s.get("district")) == str(district_id) and School.normalize(s.get("name")) == norm:
            blocking.append({"kind": "request", "code": r.reference, "name": s.get("name"),
                             "reason": f"An open registration request ({r.reference}) already exists for this school."})

    if email:
        for s in School.objects.filter(email__iexact=email).exclude(pk=exclude_school_id)[:3]:
            blocking.append({"kind": "school", "code": s.code, "name": s.name,
                             "reason": f"Email {email} is already used by another school."})
    if phone:
        for s in School.objects.filter(phone=phone).exclude(pk=exclude_school_id)[:3]:
            warnings.append({"kind": "school", "code": s.code, "name": s.name,
                             "reason": f"Phone {phone} is already used by another school."})
    return {"blocking": blocking, "warnings": warnings}


def _history(req, action, from_status, actor, comment=""):
    ApprovalHistory.objects.create(request=req, action=action, from_status=from_status or "",
                                   to_status=req.status, actor=actor, comment=comment)


# ------------------------------------------------------------------ validation of payloads

def validate_payload(request_type, action, payload, school=None, target=None, exclude_request_id=None):
    """Validate and normalise a payload. Returns the cleaned payload (JSON-safe)."""
    if action == "DELETE":
        return {}

    if request_type == "NEW_SCHOOL":
        school_data = payload.get("school") or {}
        has_contacts = bool(payload.get("contacts"))
        ser = SchoolProposalSerializer(data=school_data, context={"has_contacts": has_contacts})
        if not ser.is_valid():
            raise ValidationError({"school": ser.errors})
        clean = {"school": _clean(ser)}
        for key, ser_cls in NESTED.items():
            items, seen = [], set()
            for i, item in enumerate(payload.get(key) or []):
                s = ser_cls(data=item)
                if not s.is_valid():
                    raise ValidationError({key: {i: s.errors}})
                row = _clean(s)
                uk = NESTED_UNIQUE_KEY.get(key)
                if uk:
                    if row[uk] in seen:
                        raise ValidationError({key: {i: {uk: [f"Duplicate value '{row[uk]}'."]}}})
                    seen.add(row[uk])
                items.append(row)
            clean[key] = items
        if sum(1 for c in clean["contacts"] if c.get("is_primary")) > 1:
            raise ValidationError({"contacts": "Only one contact can be the primary contact."})
        if clean["contacts"] and not any(c.get("is_primary") for c in clean["contacts"]):
            clean["contacts"][0]["is_primary"] = True
        return clean

    if request_type == "SCHOOL_UPDATE":
        merged = {**school_snapshot(school), **{k: v for k, v in payload.items() if k in SCHOOL_FIELDS}}
        ser = SchoolProposalSerializer(instance=school, data=merged,
                                       context={"has_contacts": school.contacts.exists()})
        ser.is_valid() or _errors(ser)
        return _clean(ser)

    ser_cls, model, _, related = PROPOSAL_SERIALIZERS[request_type]
    ser = ser_cls(instance=target, data=payload)
    ser.is_valid() or _errors(ser)
    data = _clean(ser)
    # uniqueness within the school (official data)
    uk = NESTED_UNIQUE_KEY.get(related)
    if uk:
        clash = getattr(school, related).filter(**{uk: data[uk]})
        if target is not None:
            clash = clash.exclude(pk=target.pk)
        if clash.exists():
            raise ValidationError({uk: [f"This school already has a record with {uk.replace('_', ' ')} '{data[uk]}'."]})
    return data


def _assert_no_duplicates(req):
    if req.request_type == "NEW_SCHOOL":
        s = req.payload["school"]
        dup = find_duplicates(s["name"], s["district"], s.get("email"), s.get("phone"), exclude_request_id=req.pk)
    elif req.request_type == "SCHOOL_UPDATE":
        s = req.payload
        dup = find_duplicates(s["name"], s["district"], s.get("email"), s.get("phone"),
                              exclude_school_id=req.school_id, exclude_request_id=req.pk)
    else:
        return
    if dup["blocking"]:
        raise ValidationError({"duplicate": [d["reason"] + f" ({d['code']})" for d in dup["blocking"]]})


def _assert_single_open_request(req):
    if req.request_type == "NEW_SCHOOL":
        return
    qs = AR.objects.filter(status__in=AR.OPEN_STATUSES, school_id=req.school_id,
                           request_type=req.request_type).exclude(pk=req.pk)
    if req.request_type != "SCHOOL_UPDATE":
        if req.action == "CREATE":
            return
        qs = qs.filter(target_id=req.target_id)
    other = qs.first()
    if other:
        raise ValidationError({"detail": f"Another open request ({other.reference}) already changes this record. "
                                         "Finish or cancel it first."})


def _resolve_target(request_type, school, target_id):
    if request_type in ("NEW_SCHOOL", "SCHOOL_UPDATE"):
        return None
    _, model, _, related = PROPOSAL_SERIALIZERS[request_type]
    try:
        return getattr(school, related).get(pk=target_id)
    except model.DoesNotExist:
        raise ValidationError({"target_id": "The selected record does not belong to this school."})


def _title(request_type, action, payload, school, target):
    label = dict(AR.TYPE_CHOICES)[request_type]
    if request_type == "NEW_SCHOOL":
        return f"New school: {payload['school']['name']}"
    name = school.name
    what = {
        "CONTACT": lambda d: d.get("full_name"),
        "BUILDING": lambda d: d.get("name"),
        "FACILITY": lambda d: d.get("facility_type"),
        "ENROLLMENT": lambda d: d.get("academic_year"),
    }.get(request_type)
    detail = ""
    if what:
        detail = what(payload) if payload else what(target.__dict__) if target else ""
        detail = f" — {detail}" if detail else ""
    verb = {"CREATE": "Add", "UPDATE": "Update", "DELETE": "Remove"}[action]
    if request_type == "SCHOOL_UPDATE":
        return f"Update profile: {name}"
    return f"{verb} {label.lower()}{detail} ({name})"


def _target_snapshot(request_type, target):
    if target is None:
        return {}
    _, _, read_ser, _ = PROPOSAL_SERIALIZERS[request_type]
    return dict(read_ser(target).data)


# ------------------------------------------------------------------ workflow actions

@transaction.atomic
def create_request(user, request_type, action, payload, school_id=None, target_id=None, submit=False, request=None):
    if not user.has_perm_code("school.propose"):
        raise PermissionDenied("Your role cannot create change requests.")
    if request_type not in dict(AR.TYPE_CHOICES):
        raise ValidationError({"request_type": "Unknown request type."})
    if action not in dict(AR.ACTION_CHOICES):
        raise ValidationError({"action": "Unknown action."})

    school = target = None
    if request_type == "NEW_SCHOOL":
        action = "CREATE"
        region_id = (payload.get("school") or {}).get("region")
        if not region_id:
            if user.is_region_scoped:
                payload.setdefault("school", {})["region"] = region_id = user.region_id
            else:
                raise ValidationError({"school": {"region": ["Region is required."]}})
    else:
        school = School.objects.filter(pk=school_id).first()
        if not school:
            raise ValidationError({"school_id": "School not found."})
        region_id = school.region_id
        if request_type == "SCHOOL_UPDATE":
            if action != "UPDATE":
                raise ValidationError({"action": "School profiles can only be updated (set status to Closed instead of deleting)."})
        elif action in ("UPDATE", "DELETE"):
            target = _resolve_target(request_type, school, target_id)
    check_region_access(user, region_id)

    clean = validate_payload(request_type, action, payload, school, target)
    if request_type == "SCHOOL_UPDATE":
        check_region_access(user, clean["region"])

    req = AR(request_type=request_type, action=action, school=school, target_id=target.pk if target else None,
             region_id=region_id, payload=clean, created_by=user,
             original=school_snapshot(school) if request_type == "SCHOOL_UPDATE" else _target_snapshot(request_type, target),
             base_version=school.version if school else None)
    req.title = _title(request_type, action, clean, school, target)[:200]
    _assert_single_open_request(req)
    req.save()
    _history(req, "CREATED", "", user)
    log("REQUEST_CREATED", f"Created {req.reference}: {req.title}", user=user, request=request, entity=req)
    if submit:
        submit_request(user, req, request=request)
    return req


@transaction.atomic
def update_request(user, req, payload, request=None):
    if req.created_by_id != user.id:
        raise PermissionDenied("Only the person who created this request can edit it.")
    if req.status not in AR.EDITABLE_STATUSES:
        raise ValidationError({"detail": "Only draft or returned requests can be edited."})
    school = req.school
    target = _resolve_target(req.request_type, school, req.target_id) if req.target_id else None
    clean = validate_payload(req.request_type, req.action, payload, school, target, exclude_request_id=req.pk)
    region_id = clean["school"]["region"] if req.request_type == "NEW_SCHOOL" else req.region_id
    check_region_access(user, region_id)
    req.payload = clean
    req.region_id = region_id
    req.title = _title(req.request_type, req.action, clean, school, target)[:200]
    req.save()
    _history(req, "UPDATED", req.status, user)
    log("REQUEST_UPDATED", f"Edited {req.reference}", user=user, request=request, entity=req)
    return req


@transaction.atomic
def submit_request(user, req, comment="", request=None):
    if not user.has_perm_code("request.submit"):
        raise PermissionDenied("Your role cannot submit requests.")
    if req.created_by_id != user.id:
        raise PermissionDenied("Only the person who created this request can submit it.")
    if req.status not in AR.EDITABLE_STATUSES:
        raise ValidationError({"detail": f"A request with status {req.status} cannot be submitted."})
    _assert_no_duplicates(req)
    _assert_single_open_request(req)
    prev = req.status
    req.status = AR.PENDING
    req.submitted_at = timezone.now()
    req.save()
    _history(req, "RESUBMITTED" if prev == AR.RETURNED else "SUBMITTED", prev, user, comment)
    log("REQUEST_SUBMITTED", f"Submitted {req.reference} for approval", user=user, request=request, entity=req)
    if user.role_code == Role.REGIONAL:
        # the regional officer is the verifier — record the verification automatically
        _verify(user, req, "Submitted by Regional Officer (verified automatically).", request)
    return req


def _verify(user, req, comment, request):
    prev = req.status
    req.status = AR.REVIEW
    req.verified_by = user
    req.verified_at = timezone.now()
    req.save()
    _history(req, "VERIFIED", prev, user, comment)
    log("REQUEST_VERIFIED", f"Regional verification of {req.reference}", user=user, request=request, entity=req)


@transaction.atomic
def regional_action(user, req, decision, comment="", request=None):
    if not user.has_perm_code("request.verify"):
        raise PermissionDenied("Only Regional Officers can verify submissions.")
    check_region_access(user, req.region_id)
    if req.status != AR.PENDING:
        raise ValidationError({"detail": "Only requests pending regional verification can be verified or returned."})
    if decision == "verify":
        _assert_no_duplicates(req)
        _verify(user, req, comment, request)
    elif decision == "return":
        if not comment.strip():
            raise ValidationError({"comment": ["Please explain what must be corrected."]})
        prev = req.status
        req.status = AR.RETURNED
        req.save()
        _history(req, "RETURNED", prev, user, comment)
        log("REQUEST_RETURNED", f"Regional officer returned {req.reference}", user=user, request=request, entity=req,
            comment=comment)
    else:
        raise ValidationError({"decision": "Use 'verify' or 'return'."})
    return req


@transaction.atomic
def ministry_decision(user, req, decision, comment="", request=None):
    if not user.has_perm_code("request.decide"):
        raise PermissionDenied("Only Ministry Officers can approve, return or reject submissions.")
    req = AR.objects.select_for_update().get(pk=req.pk)
    if req.status != AR.REVIEW:
        raise ValidationError({"detail": "Only requests under ministry review can be decided."})
    if req.created_by_id == user.id:
        raise PermissionDenied("You cannot decide on a request you created.")
    comment = (comment or "").strip()
    prev = req.status
    if decision in ("return", "reject"):
        if not comment:
            raise ValidationError({"comment": ["A reason is required when returning or rejecting."]})
        req.status = AR.RETURNED if decision == "return" else AR.REJECTED
    elif decision == "approve":
        if req.school_id and req.base_version is not None:
            req.school.refresh_from_db()
            if req.school.version != req.base_version:
                raise ValidationError({"detail": "The official record was changed after this request was created. "
                                                 "Return it so the submitter can review the latest data."})
        _assert_no_duplicates(req)
        apply_request(req, user)
        req.status = AR.APPROVED
    else:
        raise ValidationError({"decision": "Use 'approve', 'return' or 'reject'."})
    req.decided_by = user
    req.decided_at = timezone.now()
    req.decision_comment = comment
    req.save()
    _history(req, decision.upper() + ("D" if decision.endswith("e") else "ED"), prev, user, comment)
    log(f"REQUEST_{req.status}", f"Ministry {decision} {req.reference}: {req.title}", user=user, request=request,
        entity=req, comment=comment)
    return req


@transaction.atomic
def cancel_request(user, req, request=None):
    if req.created_by_id != user.id:
        raise PermissionDenied("Only the creator can cancel this request.")
    if req.status not in AR.EDITABLE_STATUSES:
        raise ValidationError({"detail": "Only draft or returned requests can be cancelled."})
    prev = req.status
    req.status = AR.CANCELLED
    req.save()
    _history(req, "CANCELLED", prev, user)
    log("REQUEST_CANCELLED", f"Cancelled {req.reference}", user=user, request=request, entity=req)
    return req


# ------------------------------------------------------------------ apply approved data to official tables

def _set_primary(school, contact):
    if contact.is_primary:
        school.contacts.exclude(pk=contact.pk).update(is_primary=False)


def apply_request(req, approver):
    """Write the approved payload into the official tables (called inside the decision transaction)."""
    now = timezone.now()
    p = req.payload
    if req.request_type == "NEW_SCHOOL":
        s = p["school"]
        school = School(**{k: v for k, v in s.items() if k not in ("region", "district")},
                        region_id=s["region"], district_id=s["district"], approved_by=approver, approved_at=now)
        school.full_clean(exclude=["code", "normalized_name"])
        school.save()
        for c in p.get("contacts", []):
            school.contacts.create(**c)
        for b in p.get("buildings", []):
            school.buildings.create(**b)
        for f in p.get("facilities", []):
            school.facilities.create(**f)
        for e in p.get("enrollments", []):
            school.enrollments.create(**e)
        if req.photo:
            school.photo = req.photo.name
            school.save(update_fields=["photo"])
        req.school = school
        return school

    school = School.objects.select_for_update().get(pk=req.school_id)
    if req.request_type == "SCHOOL_UPDATE":
        if req.photo:
            school.photo = req.photo.name
        for k, v in p.items():
            if k == "region":
                school.region_id = v
            elif k == "district":
                school.district_id = v
            else:
                setattr(school, k, v)
    else:
        _, model, _, related = PROPOSAL_SERIALIZERS[req.request_type]
        manager = getattr(school, related)
        if req.action == "CREATE":
            obj = manager.create(**p)
        else:
            obj = manager.filter(pk=req.target_id).first()
            if obj is None:
                raise ValidationError({"detail": "The record to change no longer exists. Reject or return this request."})
            if req.action == "DELETE":
                obj.delete()
                obj = None
            else:
                for k, v in p.items():
                    setattr(obj, k, v)
                obj.save()
        if req.request_type == "CONTACT" and obj is not None:
            _set_primary(school, obj)
    school.version += 1
    school.approved_by = approver
    school.approved_at = now
    school.full_clean(exclude=["code", "normalized_name"])
    school.save()
    return school
