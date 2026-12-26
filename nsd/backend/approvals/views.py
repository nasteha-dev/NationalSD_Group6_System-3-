from django.conf import settings
from django.db.models import Q
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from accounts.models import Role
from accounts.rbac import HasPerm
from schools.scoping import scope

from . import services
from audit.utils import log

from .models import ApprovalHistory, ApprovalRequest
from .serializers import RequestDetailSerializer, RequestListSerializer


class ApprovalRequestViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """
    GET    /api/requests/                 list (filters: status, request_type, region, school, mine=1, queue=1)
    POST   /api/requests/                 create {request_type, action, payload, school_id, target_id, submit}
    PATCH  /api/requests/{id}/            edit draft/returned payload
    POST   /api/requests/{id}/submit/
    POST   /api/requests/{id}/verify/     {decision: verify|return, comment}       (Regional Officer)
    POST   /api/requests/{id}/decide/     {decision: approve|return|reject, comment} (Ministry Officer)
    POST   /api/requests/{id}/cancel/
    """

    permission_classes = [HasPerm.of("school.view")]
    filterset_fields = ["status", "request_type", "region", "school", "action"]
    search_fields = ["reference", "title"]
    ordering_fields = ["updated_at", "created_at", "submitted_at", "reference"]

    def get_queryset(self):
        user = self.request.user
        qs = ApprovalRequest.objects.select_related("region", "school", "created_by", "verified_by", "decided_by")
        if self.action == "retrieve":
            qs = qs.prefetch_related("history__actor__role")
        qs = scope(qs, user)
        if user.role_code == Role.MINISTRY:
            # Ministry sees everything that has been submitted, never other people's private drafts
            qs = qs.exclude(status=ApprovalRequest.DRAFT)
        elif user.role_code == Role.DATA_ENTRY:
            qs = qs.filter(Q(created_by=user) | ~Q(status=ApprovalRequest.DRAFT))
        elif user.role_code == Role.REGIONAL:
            qs = qs.filter(Q(created_by=user) | ~Q(status=ApprovalRequest.DRAFT))
        p = self.request.query_params
        if p.get("mine") == "1":
            qs = qs.filter(created_by=user)
        if p.get("queue") == "1":
            if user.role_code == Role.REGIONAL:
                qs = qs.filter(status=ApprovalRequest.PENDING)
            elif user.role_code == Role.MINISTRY:
                qs = qs.filter(status=ApprovalRequest.REVIEW)
            else:
                qs = qs.none()
        if p.get("status__in"):
            qs = qs.filter(status__in=p["status__in"].split(","))
        return qs

    def get_serializer_class(self):
        return RequestDetailSerializer if self.action != "list" else RequestListSerializer

    def _detail(self, req):
        return Response(RequestDetailSerializer(req, context={"request": self.request}).data)

    def create(self, request):
        d = request.data
        req = services.create_request(
            request.user, d.get("request_type"), d.get("action", "CREATE"), d.get("payload") or {},
            school_id=d.get("school_id"), target_id=d.get("target_id"), submit=bool(d.get("submit")), request=request)
        resp = self._detail(req)
        resp.status_code = 201
        return resp

    def partial_update(self, request, pk=None):
        req = self.get_object()
        req = services.update_request(request.user, req, request.data.get("payload") or {}, request=request)
        if request.data.get("submit"):
            services.submit_request(request.user, req, request=request)
        return self._detail(req)

    @action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        return self._detail(services.submit_request(request.user, self.get_object(), request.data.get("comment", ""),
                                                    request=request))

    @action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        return self._detail(services.regional_action(request.user, self.get_object(), request.data.get("decision"),
                                                     request.data.get("comment", ""), request=request))

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        return self._detail(services.ministry_decision(request.user, self.get_object(), request.data.get("decision"),
                                                       request.data.get("comment", ""), request=request))

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        return self._detail(services.cancel_request(request.user, self.get_object(), request=request))

    @action(detail=True, methods=["post", "delete"], parser_classes=[MultiPartParser, FormParser])
    def photo(self, request, pk=None):
        """Attach / remove a proposed school photo (NEW_SCHOOL or SCHOOL_UPDATE, draft or returned only)."""
        req = self.get_object()
        if req.created_by_id != request.user.id or req.status not in ApprovalRequest.EDITABLE_STATUSES:
            raise PermissionDenied("Only the creator can change the photo of a draft or returned request.")
        if req.request_type not in ("NEW_SCHOOL", "SCHOOL_UPDATE"):
            raise ValidationError({"photo": ["Photos can only be attached to school registrations or profile updates."]})
        if request.method == "DELETE":
            req.photo = None
        else:
            f = request.FILES.get("photo")
            if not f:
                raise ValidationError({"photo": ["Choose an image file."]})
            if f.size > settings.MAX_PHOTO_MB * 1024 * 1024:
                raise ValidationError({"photo": [f"The photo must be smaller than {settings.MAX_PHOTO_MB} MB."]})
            try:
                from PIL import Image

                img = Image.open(f)
                img.verify()
                if img.format not in ("JPEG", "PNG", "WEBP"):
                    raise ValueError
            except Exception:
                raise ValidationError({"photo": ["Upload a JPG, PNG or WEBP image."]})
            f.seek(0)
            req.photo = f
        req.save()
        log("REQUEST_PHOTO", f"{'Removed' if request.method == 'DELETE' else 'Attached'} photo on {req.reference}",
            request=request, entity=req)
        return self._detail(req)

    @action(detail=False, methods=["get"])
    def notifications(self, request):
        """Bell menu: items that need the user's attention + recent decisions on their own requests."""
        user = request.user
        items = []
        base = self.get_queryset()
        if user.role_code == Role.REGIONAL:
            for r in base.filter(status=ApprovalRequest.PENDING).order_by("-submitted_at")[:10]:
                items.append({"kind": "action", "request_id": r.id, "reference": r.reference, "time": r.submitted_at,
                              "text": f"{r.title} is waiting for your verification"})
        if user.role_code == Role.MINISTRY:
            for r in base.filter(status=ApprovalRequest.REVIEW).order_by("-verified_at")[:10]:
                items.append({"kind": "action", "request_id": r.id, "reference": r.reference,
                              "time": r.verified_at or r.submitted_at, "text": f"{r.title} is ready for your decision"})
        hist = ApprovalHistory.objects.filter(request__created_by=user, action__in=["VERIFIED", "RETURNED", "APPROVED", "REJECTED"]) \
            .exclude(actor=user).select_related("request", "actor").order_by("-created_at")[:15]
        for h in hist:
            who = (h.actor.get_full_name() or h.actor.username) if h.actor else "System"
            items.append({"kind": "update", "request_id": h.request_id, "reference": h.request.reference,
                          "time": h.created_at, "status": h.to_status,
                          "text": f"{h.request.reference} {h.action.lower()} by {who}" + (f": {h.comment}" if h.comment else "")})
        items.sort(key=lambda x: x["time"].timestamp() if x["time"] else 0, reverse=True)
        return Response(items[:20])

    @action(detail=False, methods=["get"])
    def counts(self, request):
        from django.db.models import Count

        qs = self.get_queryset()
        by_status = dict(qs.values_list("status").annotate(c=Count("id")))
        user = request.user
        queue = 0
        if user.role_code == Role.REGIONAL:
            queue = by_status.get("PENDING", 0)
        elif user.role_code == Role.MINISTRY:
            queue = by_status.get("REVIEW", 0)
        mine_open = qs.filter(created_by=user, status__in=ApprovalRequest.EDITABLE_STATUSES).count()
        return Response({"by_status": by_status, "my_queue": queue, "my_open_drafts": mine_open})
