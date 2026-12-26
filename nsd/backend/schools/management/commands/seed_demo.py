"""
Load realistic SYNTHETIC demo data (regions, districts, users, ~200 schools, buildings, facilities, enrollment,
and approval requests in every workflow stage).   python manage.py seed_demo [--reset] [--password X]
"""
import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Role, User
from accounts.rbac import sync_roles
from approvals import services
from approvals.models import ApprovalHistory, ApprovalRequest
from audit.models import AuditLog
from schools.models import (Building, District, EnrollmentRecord, Facility, Region, School, SchoolCodeSequence,
                            SchoolContact)

REGIONS = [  # code, name, Somali name, capital, lat, lon, weight, districts
    ("AW", "Awdal", "Awdal", "Borama", 9.94, 43.18, 5, ["Borama", "Zeila", "Baki", "Lughaya"]),
    ("WG", "Woqooyi Galbeed", "Woqooyi Galbeed", "Hargeisa", 9.56, 44.06, 12, ["Hargeisa", "Berbera", "Gabiley"]),
    ("TO", "Togdheer", "Togdheer", "Burao", 9.52, 45.53, 7, ["Burao", "Odweyne", "Buhodle"]),
    ("SN", "Sanaag", "Sanaag", "Erigavo", 10.62, 47.37, 4, ["Erigavo", "Badhan", "El Afweyn"]),
    ("SO", "Sool", "Sool", "Las Anod", 8.48, 47.36, 4, ["Las Anod", "Taleh", "Hudun"]),
    ("BR", "Bari", "Bari", "Bosaso", 11.28, 49.18, 11, ["Bosaso", "Qardho", "Iskushuban", "Alula"]),
    ("NU", "Nugaal", "Nugaal", "Garowe", 8.40, 48.48, 7, ["Garowe", "Eyl", "Burtinle"]),
    ("MU", "Mudug", "Mudug", "Galkayo", 6.77, 47.43, 9, ["Galkayo", "Hobyo", "Jariban", "Harardhere"]),
    ("GA", "Galgaduud", "Galgaduud", "Dhusamareb", 5.53, 46.39, 6, ["Dhusamareb", "Adado", "Abudwak", "El Bur"]),
    ("HI", "Hiiraan", "Hiiraan", "Beledweyne", 4.74, 45.20, 6, ["Beledweyne", "Bulo Burde", "Jalalaqsi"]),
    ("SD", "Middle Shabelle", "Shabeellaha Dhexe", "Jowhar", 2.78, 45.50, 7, ["Jowhar", "Balcad", "Adale", "Mahaday"]),
    ("BN", "Banaadir", "Banaadir", "Mogadishu", 2.05, 45.32, 30,
     ["Hodan", "Hawl Wadaag", "Wadajir", "Dharkenley", "Karan", "Yaqshid", "Kaxda", "Hamar Weyne", "Warta Nabadda",
      "Boondheere"]),
    ("SH", "Lower Shabelle", "Shabeellaha Hoose", "Marka", 1.71, 44.77, 8, ["Marka", "Afgooye", "Wanlaweyn", "Qoryooley", "Baraawe"]),
    ("BY", "Bay", "Bay", "Baidoa", 3.11, 43.65, 8, ["Baidoa", "Burhakaba", "Dinsoor", "Qansax Dheere"]),
    ("BK", "Bakool", "Bakool", "Hudur", 4.12, 43.89, 3, ["Hudur", "Wajid", "Elbarde", "Tiyeglow"]),
    ("GE", "Gedo", "Gedo", "Garbahaarey", 3.33, 42.22, 6, ["Garbahaarey", "Bardera", "Luuq", "Beled Hawo", "Dollow"]),
    ("JD", "Middle Juba", "Jubbada Dhexe", "Bu'aale", 1.08, 42.58, 3, ["Bu'aale", "Jilib", "Sakow"]),
    ("JH", "Lower Juba", "Jubbada Hoose", "Kismayo", -0.36, 42.55, 7, ["Kismayo", "Afmadow", "Badhaadhe", "Jamaame"]),
]
STEMS = ["Al-Nuur", "Imaam Shaafici", "Sheikh Sufi", "Horseed", "Iftin", "Ubax", "Dalsan", "Barakaat", "Mandeeq",
         "Nabad", "Hiil", "Sahan", "Jamhuuriya", "Waaberi", "Badbaado", "Kaah", "Rajo", "Midnimo", "Bilan", "Ilays",
         "Hanad", "Daljir", "Gacal", "Ifiye", "Najax", "Tawfiiq", "Salaama", "Amaana", "Hormuud", "Shabelle",
         "Al-Imra", "Darul Hijra", "Ummul Qura", "Sakiina", "Ufuq", "Hidaya", "Abu Hureyra", "Bilaal", "Maandeeq",
         "Xasan Geelle", "Galool", "Qalinle", "Ileys", "Hawa Taako", "Daryeel", "Kulmiye", "Barwaaqo", "Hodan"]
TYPE_SUFFIX = {"ECE": "Kindergarten", "PRIMARY": "Primary School", "SECONDARY": "Secondary School",
               "COMBINED": "Primary & Secondary School", "TVET": "Technical Institute"}
FIRST = ["Abdi", "Ahmed", "Ali", "Amina", "Asha", "Faadumo", "Hassan", "Hodan", "Ibrahim", "Khadija", "Maryan",
         "Mohamed", "Muna", "Nasra", "Omar", "Sahra", "Yusuf", "Zamzam", "Ilhan", "Abdirahman", "Hawa", "Said"]
LAST = ["Abdullahi", "Aden", "Farah", "Hirsi", "Jama", "Warsame", "Osman", "Nur", "Mohamud", "Ismail", "Elmi", "Guled"]
YEARS = ["2023-2024", "2024-2025", "2025-2026"]

# Schools shown in the Group 6 Figma design (photos taken from the design). Figures are synthetic.
DESIGN_SCHOOLS = [  # name, district, village, type, ownership, photo, (lat, lon)
    ("Hanti-Wadaag Primary & Secondary School", "Warta Nabadda", "Warta Nabadda", "COMBINED", "PUBLIC",
     "hanti_wadaag.jpg", (2.066670, 45.366700)),
    ("Wiil Waal Primary & Secondary School", "Boondheere", "Boondheere", "COMBINED", "PUBLIC", "wiil_waal.jpg",
     (2.048100, 45.338900)),
    ("Yaasiin Cismaan Primary & Secondary School", "Warta Nabadda", "Daljirka Dahsoon", "COMBINED", "PRIVATE",
     "yaasiin_cismaan.jpg", (2.042300, 45.341200)),
    ("Howlwadaag Secondary School", "Hawl Wadaag", "Howlwadaag", "SECONDARY", "PUBLIC", "howlwadaag.jpg",
     (2.045600, 45.330100)),
    ("21 November School", "Hodan", "Muqdisho", "COMBINED", "PUBLIC", "21_november.jpg", (2.036200, 45.313400)),
    ("11-ka Janaayo School", "Hamar Weyne", "Muqdisho", "COMBINED", "PUBLIC", "11_janaayo.jpg", (2.035100, 45.342800)),
]

USERS = [  # username, first, last, role, region code
    ("admin", "System", "Administrator", "ADMIN", None),
    ("ministry", "Faadumo", "Warsame", "MINISTRY", None),
    ("ministry2", "Abdirahman", "Jama", "MINISTRY", None),
    ("regional.banaadir", "Hassan", "Nur", "REGIONAL", "BN"),
    ("regional.bari", "Khadija", "Farah", "REGIONAL", "BR"),
    ("dataentry.banaadir", "Asha", "Mohamud", "DATA_ENTRY", "BN"),
    ("dataentry.bari", "Omar", "Elmi", "DATA_ENTRY", "BR"),
    ("dataentry.bay", "Muna", "Ismail", "DATA_ENTRY", "BY"),
]


def phone(rng):
    return f"+252 6{rng.choice('1235789')} {rng.randint(1000000, 9999999)}"


class Command(BaseCommand):
    help = "Load synthetic demo data for the NSD academic prototype"

    def add_arguments(self, parser):
        parser.add_argument("--reset", action="store_true", help="Delete existing school/approval data first")
        parser.add_argument("--password", default="Nsd@2026demo", help="Password for all demo users")
        parser.add_argument("--schools", type=int, default=200)

    @transaction.atomic
    def handle(self, *args, reset=False, password="Nsd@2026demo", schools=200, **kw):
        rng = random.Random(2026)
        sync_roles()
        if reset:
            ApprovalHistory.objects.all().delete()
            ApprovalRequest.objects.all().delete()
            School.objects.all().delete()
            SchoolCodeSequence.objects.all().delete()
            AuditLog.objects.all().delete()
            import shutil

            from django.conf import settings as dj_settings

            shutil.rmtree(dj_settings.MEDIA_ROOT / "schools", ignore_errors=True)
            shutil.rmtree(dj_settings.MEDIA_ROOT / "requests", ignore_errors=True)
            User.objects.filter(username__in=[u[0] for u in USERS]).delete()
        if School.objects.exists():
            self.stdout.write(self.style.WARNING("Schools already exist — use --reset to reload demo data."))
            return

        regions = {}
        for code, name, so, cap, lat, lon, w, dists in REGIONS:
            r, _ = Region.objects.update_or_create(code=code, defaults={"name": name, "name_so": so, "capital": cap})
            regions[code] = (r, lat, lon, w, [District.objects.get_or_create(region=r, name=d)[0] for d in dists])

        roles = {r.code: r for r in Role.objects.all()}
        users = {}
        for uname, first, last, role, reg in USERS:
            u = User(username=uname, first_name=first, last_name=last, role=roles[role],
                     region=regions[reg][0] if reg else None, email=f"{uname.replace('.', '_')}@nsd.example.so",
                     phone=phone(rng), is_staff=(role == "ADMIN"), is_superuser=(role == "ADMIN"))
            u.set_password(password)
            u.save()
            users[uname] = u
        ministry = users["ministry"]

        # ----------------------------------------------------------- schools from the Figma design (codes SCH-000001…)
        import os

        from django.core.files import File

        photo_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "seed_photos")
        bn_r = regions["BN"][0]
        used = set()
        now = timezone.now()
        for k, (name, dist, village, st, ow, photo, (lat, lon)) in enumerate(DESIGN_SCHOOLS):
            d = District.objects.get(region=bn_r, name=dist)
            used.add((d.id, name))
            s = School(name=name, school_type=st, ownership=ow, region=bn_r, district=d, village=village,
                       address=f"{village}, Muqdisho", latitude=lat, longitude=lon, phone=phone(rng),
                       established_year=rng.randint(1975, 2010), status="ACTIVE", approved_by=ministry,
                       approved_at=now - timedelta(days=k + 1), version=1)
            if k == 0:
                s.phone = "+252 61 8475558"
            s.save()
            with open(os.path.join(photo_dir, photo), "rb") as fh:
                s.photo.save(photo, File(fh), save=True)
            SchoolContact.objects.create(school=s, full_name=f"{rng.choice(FIRST)} {rng.choice(LAST)}", role="HEAD_TEACHER",
                                         phone=phone(rng), is_primary=True)
            for b, (cls_, yr, cond, maint) in enumerate([(2 + 2 * k, 2002 + 2 * k, ["GOOD", "FAIR", "POOR", "GOOD", "FAIR", "GOOD"][k],
                                                          ["NONE", "SCHEDULED", "NEEDED", "NONE", "SCHEDULED", "NONE"][k])]):
                Building.objects.create(school=s, name=f"Block {'ABCDAB'[k]}", building_type="CLASSROOM_BLOCK",
                                        classrooms=cls_, year_built=yr, condition=cond, maintenance_status=maint,
                                        last_inspection_date=date(2026, 3, 1))
            for ft in ["WATER", "ELECTRICITY", "TOILETS", "INTERNET", "LIBRARY", "SCIENCE_LAB", "PLAYGROUND"]:
                avail = rng.random() < 0.7
                Facility.objects.create(school=s, facility_type=ft, is_available=avail, quantity=(4 if ft == "TOILETS" else 1) if avail else 0,
                                        condition="GOOD" if avail else "NOT_FUNCTIONAL")
            boys, girls = 120 + 23 * k, 105 + 27 * k
            for y in YEARS:
                EnrollmentRecord.objects.create(school=s, academic_year=y, male_students=boys, female_students=girls,
                                                teachers=max(4, (boys + girls) // 30))
                boys, girls = int(boys * 1.05), int(girls * 1.06)

        # ----------------------------------------------------------- approved (official) schools
        codes = list(regions)
        weights = [regions[c][3] for c in codes]
        for i in range(schools):
            rc = rng.choices(codes, weights)[0]
            r, lat, lon, _, dists = regions[rc]
            d = rng.choice(dists)
            st = rng.choices(["PRIMARY", "SECONDARY", "COMBINED", "ECE", "TVET"], [45, 22, 18, 9, 6])[0]
            ow = rng.choices(["PUBLIC", "PRIVATE", "COMMUNITY", "NGO"], [38, 34, 18, 10])[0]
            for _ in range(20):
                name = f"{rng.choice(STEMS)} {TYPE_SUFFIX[st]}"
                if rng.random() < 0.35:
                    name = f"{d.name} {TYPE_SUFFIX[st]}" if rng.random() < .5 else f"{rng.choice(STEMS)} {d.name} {TYPE_SUFFIX[st]}"
                if (d.id, name) not in used:
                    break
            used.add((d.id, name))
            slug = "".join(ch for ch in name.lower() if ch.isalnum())[:18]
            s = School.objects.create(
                name=name, school_type=st, ownership=ow, region=r, district=d,
                village=rng.choice(["", "Bulo", "Waaberi", "Hantiwadaag", "Wadajir", "Shirkole", "Xero Awr", "Kaawo"]),
                address=f"{d.name}, {r.name}",
                latitude=round(lat + rng.uniform(-0.25, 0.25), 6), longitude=round(lon + rng.uniform(-0.25, 0.25), 6),
                phone=phone(rng), email=f"{slug}{i}@schools.example.so" if rng.random() < .7 else "",
                established_year=rng.randint(1975, 2022),
                status=rng.choices(["ACTIVE", "INACTIVE", "CLOSED"], [94, 4, 2])[0],
                approved_by=ministry, approved_at=now - timedelta(days=rng.randint(1, 600)),
                version=rng.randint(1, 4))
            for k in range(rng.choice([1, 1, 2])):
                SchoolContact.objects.create(school=s, full_name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
                                             role="HEAD_TEACHER" if k == 0 else rng.choice(["DEPUTY", "ADMIN", "CEC_CHAIR"]),
                                             phone=phone(rng), is_primary=(k == 0))
            nb = {"ECE": 1, "PRIMARY": rng.randint(1, 3), "SECONDARY": rng.randint(2, 4), "COMBINED": rng.randint(2, 5),
                  "TVET": rng.randint(2, 4)}[st]
            btypes = ["CLASSROOM_BLOCK", "CLASSROOM_BLOCK", "ADMIN_BLOCK", "LIBRARY", "LABORATORY", "HALL"]
            for b in range(nb):
                cond = rng.choices(["GOOD", "FAIR", "POOR", "CRITICAL"], [44, 34, 16, 6])[0]
                maint = {"GOOD": rng.choice(["NONE", "NONE", "COMPLETED"]), "FAIR": rng.choice(["NONE", "SCHEDULED", "NEEDED"]),
                         "POOR": rng.choice(["NEEDED", "SCHEDULED", "IN_PROGRESS"]), "CRITICAL": rng.choice(["NEEDED", "IN_PROGRESS"])}[cond]
                bt = btypes[b] if b < len(btypes) else "OTHER"
                Building.objects.create(
                    school=s, name=f"Block {chr(65 + b)}", building_type=bt,
                    material=rng.choices(["CONCRETE", "IRON_SHEET", "WOOD", "TEMPORARY"], [60, 25, 8, 7])[0],
                    classrooms=rng.randint(3, 10) if bt == "CLASSROOM_BLOCK" else rng.randint(0, 2),
                    floors=rng.choice([1, 1, 1, 2]), year_built=rng.randint(max(s.established_year, 1975), 2025),
                    condition=cond, maintenance_status=maint,
                    last_inspection_date=date(2025, 1, 1) + timedelta(days=rng.randint(0, 600)))
            probs = {"WATER": .72, "TOILETS": .9, "ELECTRICITY": .55, "INTERNET": .25, "LIBRARY": .3,
                     "SCIENCE_LAB": .2 if st in ("SECONDARY", "COMBINED", "TVET") else .03,
                     "COMPUTER_LAB": .18, "PLAYGROUND": .6, "FIRST_AID": .35, "FENCE": .65}
            for ft, p in probs.items():
                if rng.random() < 0.85:  # some schools did not report every facility
                    avail = rng.random() < p
                    Facility.objects.create(school=s, facility_type=ft, is_available=avail,
                                            quantity=(rng.randint(2, 12) if ft == "TOILETS" else 1) if avail else 0,
                                            condition=rng.choices(["GOOD", "FAIR", "POOR"], [45, 40, 15])[0] if avail else "NOT_FUNCTIONAL")
            base = {"ECE": (40, 200), "PRIMARY": (180, 1100), "SECONDARY": (150, 850), "COMBINED": (300, 1500),
                    "TVET": (60, 380)}[st]
            n = rng.randint(*base)
            for y in YEARS[3 - rng.choice([1, 2, 3, 3, 3]):]:
                if rng.random() < 0.06:
                    continue
                girls = int(n * rng.uniform(0.38, 0.52))
                EnrollmentRecord.objects.create(school=s, academic_year=y, male_students=n - girls, female_students=girls,
                                                students_with_disability=int(n * rng.uniform(0, .03)),
                                                teachers=max(2, int(n / rng.uniform(25, 55))))
                n = int(n * rng.uniform(1.0, 1.09))

        # ----------------------------------------------------------- approval requests in every stage
        de_bn, de_br, de_by = users["dataentry.banaadir"], users["dataentry.bari"], users["dataentry.bay"]
        ro_bn, ro_br = users["regional.banaadir"], users["regional.bari"]
        bn, br, by = regions["BN"][0], regions["BR"][0], regions["BY"][0]

        def new_school(user, region, district_name, name, st="PRIMARY", ow="PRIVATE", submit=False):
            d = District.objects.get(region=region, name=district_name)
            payload = {
                "school": {"name": name, "school_type": st, "ownership": ow, "region": region.id, "district": d.id,
                           "village": "Waaberi", "latitude": "2.0412", "longitude": "45.3101", "phone": phone(rng),
                           "email": "", "established_year": 2025, "status": "ACTIVE"},
                "contacts": [{"full_name": f"{rng.choice(FIRST)} {rng.choice(LAST)}", "role": "HEAD_TEACHER",
                              "phone": phone(rng), "email": "", "is_primary": True}],
                "buildings": [{"name": "Block A", "building_type": "CLASSROOM_BLOCK", "material": "CONCRETE",
                               "classrooms": 6, "floors": 1, "year_built": 2024, "condition": "GOOD",
                               "maintenance_status": "NONE"}],
                "facilities": [{"facility_type": "WATER", "is_available": True, "quantity": 1, "condition": "GOOD"},
                               {"facility_type": "TOILETS", "is_available": True, "quantity": 6, "condition": "GOOD"}],
                "enrollments": [{"academic_year": "2025-2026", "male_students": 210, "female_students": 195,
                                 "students_with_disability": 4, "teachers": 11}],
            }
            if region.id == br.id:
                payload["school"].update(latitude="11.2801", longitude="49.1722")
            if region.id == by.id:
                payload["school"].update(latitude="3.1140", longitude="43.6501")
            return services.create_request(user, "NEW_SCHOOL", "CREATE", payload, submit=submit)

        ministry2 = users["ministry2"]
        r1 = new_school(de_bn, bn, "Hodan", "Hiigsi Primary School", submit=True)            # PENDING
        r2 = new_school(de_bn, bn, "Wadajir", "Mustaqbal Secondary School", "SECONDARY", "PRIVATE", submit=True)
        services.regional_action(ro_bn, r2, "verify", "Site visited, details confirmed.")      # REVIEW
        r3 = new_school(de_br, br, "Bosaso", "Badweyn Primary School", "PRIMARY", "PUBLIC", submit=True)
        services.regional_action(ro_br, r3, "verify", "Checked with district education office.")
        services.ministry_decision(ministry, r3, "approve", "Approved — meets registration requirements.")  # APPROVED
        r4 = new_school(de_bn, bn, "Karan", "Karan Community Kindergarten", "ECE", "COMMUNITY", submit=True)
        services.regional_action(ro_bn, r4, "verify", "")
        services.ministry_decision(ministry2, r4, "return", "GPS coordinates are outside Karan district. Please correct.")
        r5 = new_school(de_by, by, "Baidoa", "Daryeel Technical Institute", "TVET", "NGO", submit=True)
        r6 = new_school(de_bn, bn, "Hodan", "Taleex Primary School")                          # DRAFT
        r7 = new_school(ro_br, br, "Qardho", "Qardho Girls Secondary School", "SECONDARY", "PUBLIC", submit=True)  # auto REVIEW

        # change requests on existing schools
        bn_school = School.objects.filter(region=bn, buildings__condition="POOR").first()
        if bn_school:
            b = bn_school.buildings.filter(condition="POOR").first()
            data = {"name": b.name, "building_type": b.building_type, "material": b.material, "classrooms": b.classrooms,
                    "floors": b.floors, "year_built": b.year_built, "condition": "FAIR", "maintenance_status": "COMPLETED",
                    "last_inspection_date": "2026-11-20", "notes": "Roof replaced in November 2026"}
            q = services.create_request(de_bn, "BUILDING", "UPDATE", data, school_id=bn_school.id, target_id=b.id, submit=True)
            services.regional_action(ro_bn, q, "verify", "Repairs confirmed by photos.")
        br_school = School.objects.filter(region=br).exclude(enrollments__academic_year="2025-2026").first() or \
            School.objects.filter(region=br).first()
        if br_school and not br_school.enrollments.filter(academic_year="2025-2026").exists():
            services.create_request(de_br, "ENROLLMENT", "CREATE",
                                    {"academic_year": "2025-2026", "male_students": 320, "female_students": 290,
                                     "students_with_disability": 6, "teachers": 15},
                                    school_id=br_school.id, submit=True)
        bn2 = School.objects.filter(region=bn, status="ACTIVE").exclude(pk=getattr(bn_school, "pk", None)).first()
        q = services.create_request(de_bn, "SCHOOL_UPDATE", "UPDATE", {"phone": "+252 61 7000001", "village": "Siinay"},
                                    school_id=bn2.id, submit=True)
        services.regional_action(ro_bn, q, "verify", "")
        services.ministry_decision(ministry, q, "reject", "Phone number belongs to another institution.")

        self.stdout.write(self.style.SUCCESS(
            f"Loaded {Region.objects.count()} regions, {District.objects.count()} districts, "
            f"{School.objects.count()} approved schools, {Building.objects.count()} buildings, "
            f"{Facility.objects.count()} facilities, {EnrollmentRecord.objects.count()} enrollment records, "
            f"{ApprovalRequest.objects.count()} approval requests and {len(users)} users."))
        self.stdout.write("Demo users (password: %s): %s" % (password, ", ".join(users)))
