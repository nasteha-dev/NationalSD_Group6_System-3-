# NSD — Testing Documentation

## 1. Environments tested (20 Dec 2026)

| Layer | Version |
|---|---|
| Database | **MariaDB 10.11** (MySQL-compatible, strict mode) and SQLite (quick mode) |
| Backend | Python 3.13, Django 5.2.20, DRF 3.18.3 |
| Frontend | Node 22, React 19, Vite 8, Tailwind 4 — production build succeeds |
| Browser | Chromium (Playwright), desktop 1440×900 and mobile 390×844 |

Results: **42 / 42 automated API tests pass. Browser end-to-end test passes on the new Figma-based design (21 Dec 2026).**
(Running the suite on MariaDB found one real bug — an AI engine label longer than its column — which was fixed with migration `chatbot/0002`.)

## 2. How to run

```bash
cd backend
python manage.py test tests            # automated API tests (temporary test database)
python manage.py seed_demo --reset     # fresh demo data, then with both servers running:
python ../e2e/run.py                   # browser end-to-end test, screenshots in ./shots
```

## 3. Automated API tests (`backend/tests/`)

| # | Requirement checked | Test |
|---|---|---|
| 1 | Login returns tokens, role and permissions | `test_auth.test_login_returns_tokens_and_role` |
| 2 | Passwords stored hashed (PBKDF2) | `test_passwords_are_hashed` |
| 3 | Account locks after 3 failures; correct password refused while locked; audit entry; admin unlock works | `test_account_locks_after_three_failures` |
| 4 | Successful login resets failure counter | `test_successful_login_resets_counter` |
| 5 | Logout blacklists the refresh token | `test_logout_blacklists_refresh_token` |
| 6 | Unauthenticated requests rejected | `test_unauthenticated_access_denied` |
| 7 | Change password | `test_change_password` |
| 8 | Only System Admin manages users | `test_rbac.test_only_admin_manages_users` |
| 9 | Regional roles need a region; weak passwords refused | `test_admin_creates_user_with_region_rule` |
| 10 | Audit log is admin-only | `test_audit_log_admin_only` |
| 11 | Regional users see only their region (list and detail) | `test_regional_users_only_see_their_region` |
| 12 | Ministry has national view | `test_ministry_sees_national` |
| 13 | Ministry cannot create data | `test_ministry_cannot_create_requests` |
| 14 | Data entry cannot register in another region | `test_data_entry_cannot_register_in_other_region` |
| 15 | Dashboard forced to own region for regional users | `test_dashboard_scoped_for_regional_user` |
| 16 | Full registration workflow: draft → pending → review → approved; code SCH-######; contacts/buildings/facilities/enrollment created; history; audit | `test_workflow.test_new_school_full_workflow` |
| 17 | Codes unique and sequential | `test_school_codes_unique_and_sequential` |
| 18 | Pending registration does not create a school | `test_pending_school_not_created_before_approval` |
| 19 | Duplicate school blocked (case/space-insensitive) + duplicate-check endpoint | `test_duplicate_school_blocked` |
| 20 | Second open registration for the same school blocked | `test_duplicate_open_registration_blocked` |
| 21 | Update leaves official record unchanged until approved; version increments | `test_update_does_not_touch_official_until_approved` |
| 22 | Return / reject require a reason; returned request edited and resubmitted; rejected never created | `test_return_and_reject_require_reason_and_resubmit` |
| 23 | Wrong roles cannot verify / decide; other region cannot verify; admin cannot approve | `test_wrong_roles_cannot_act` |
| 24 | Regional Officer submission goes straight to ministry review | `test_regional_officer_submission_goes_to_review` |
| 25 | One open request per record; version conflict blocks stale approval | `test_one_open_request_per_record_and_version_conflict` |
| 26 | Facilities/buildings attach to the right school after approval | `test_child_records_are_linked_to_school` |
| 27 | Enrollment year format and one record per school per year | `test_enrollment_validation` |
| 28 | Poor/critical building needs a maintenance status | `test_poor_building_requires_maintenance_status` |
| 29 | Dashboard numbers equal database aggregates | `test_analytics_chatbot.test_dashboard_matches_database` |
| 30 | Every report exports real PDF (`%PDF`) and Excel (`PK`) files | `test_exports_produce_real_files` |
| 31 | Report filters | `test_directory_filters` |
| 32 | AI counts equal database counts (region and national) | `test_counts_come_from_database` |
| 33 | AI ignores pending requests as records | `test_pending_requests_are_not_counted_as_schools` |
| 34 | AI respects region restrictions | `test_regional_user_cannot_query_other_region` |
| 35 | AI answers Somali questions; follow-up keeps context | `test_somali_question_and_followup_context` |
| 36 | AI refuses unrelated questions instead of inventing | `test_unrelated_question_not_answered_with_made_up_data` |
| 37 | LLM mode: model must call a safe tool; answer built from tool result | `test_llm_mode_uses_safe_tools` (LLM mocked) |
| 38 | LLM failure falls back to built-in engine | `test_llm_failure_falls_back` |

| 39 | Sign in with email address | `test_design_features.test_login_with_email` |
| 40 | School photo: only images accepted, applied only on approval | `test_photo_applied_only_on_approval` |
| 41 | Buildings / facility overview / enrollment lists are region-scoped and stats add up | `test_cross_school_lists_are_scoped` |
| 42 | Notifications list items waiting for the user | `test_notifications` |

## 4. Browser end-to-end test (`e2e/run.py`)

1. Wrong password shows remaining attempts.
2. Data Entry (Banaadir) completes the 6-step registration wizard; server validation sends the user back to the Buildings step (poor building without maintenance); fixed and submitted → status *Pending verification*.
3. Typing the same name/district again shows the live "Possible duplicate" warning.
4. Regional Officer opens *My queue* → Verify → *Ministry review*.
5. Ministry Officer opens the queue → Approve with comment → new `SCH-` code → school profile and Buildings tab.
6. Dashboard, Schools list, Reports (preview + PDF and Excel downloads), AI assistant (two questions with tables) and Somali UI.
7. Admin: Users and Audit log pages.
8. Data Entry user opening `/users` gets *Access denied*; mobile layout renders.

## 5. Manual checklist for the presentation

- [ ] Sign in with each role and confirm the menu only shows permitted pages.
- [ ] Enter a wrong password three times for one user → locked → unlock as admin.
- [ ] Register a school, then try the same name in the same district → duplicate blocked.
- [ ] Propose a building condition change → check the school profile still shows the old value until approval.
- [ ] Return a request with a reason → edit and resubmit as the creator.
- [ ] Compare a dashboard KPI with the National report total.
- [ ] Ask the AI: "How many schools are registered in Banaadir?" and "Imisa arday ayaa dhigta Bari?"
- [ ] Ask the AI as `dataentry.bari` about Banaadir → access restricted.

## 6. Known limitations (academic prototype)

- Synthetic data only; no integration with live Ministry systems.
- Interactive map, enhanced analytics and online deployment are Phase 2.
- UI translation covers navigation, headings and main actions; some detailed labels and choice lists are English.
- LLM mode needs an API key and internet; without it the built-in engine handles the supported question types.
