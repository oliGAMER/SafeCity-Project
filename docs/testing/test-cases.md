# SafeCity Test Cases: Sprints 1 and 2

See [test-plan.md](test-plan.md) for the approach.

**Types:** **Auto** = automated Django test (file and test names given). **Manual** = run by hand in Chrome on desktop and in device mode (phone).

**Results:**
- **Pass (CI)**: passed in GitHub Actions on `develop` (MySQL 8): 192 tests on 18 Nov 2026 (Sprint 1), 516 tests on 2 Dec 2026 (Sprint 2, after the Urdu toggle and hourly weather were merged).
- **Pass (date)**: run by hand on that date.
- **Pass (local)**: run by hand in a local copy of `develop` with sample data. "Phone-size" means Chrome's phone view (375 × 812), not a real phone.
- **Not run (live)**: needs the live site. Sprint 2 has been live since 2 Dec (release PRs #42 and #44); these are the next to run.
- **✏️**: not run yet. Run it, then write Pass or Fail with the date and who ran it.

Test files (all under `server/`): `accounts/tests.py`, `cooling_points/tests.py`, `core/tests.py`, `incidents/tests.py`, `incidents/test_accept.py`, `incidents/test_resolve.py`, `incidents/test_archive.py`, `incidents/test_urdu.py`, `risk_zones/tests.py`, `risk_zones/test_weather.py`, `risk_zones/test_severity.py`, `risk_zones/test_alerts.py`, `risk_zones/test_history.py`.

---

## US-1.1 Register

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-1.1-01 | Sign up with name, phone or email, password and role | Auto | `RegistrationTests`: `test_form_has_the_card_fields`, `test_worker_can_register_and_is_told_to_log_in`, `test_can_sign_up_with_only_a_phone`, `test_can_sign_up_with_only_an_email` | Account created; user told to log in | Pass (CI) |
| TC-1.1-02 | Missing name or contact is rejected | Auto | `test_name_is_required`, `test_phone_or_email_is_required` | Form error, no account | Pass (CI) |
| TC-1.1-03 | Duplicate email or phone is rejected | Auto | `test_same_email_cannot_register_twice`, `test_same_phone_cannot_register_twice` | Clear error message | Pass (CI) |
| TC-1.1-04 | Phone must be a Pakistani mobile; +92 stored as 03… | Auto | `test_phone_must_be_a_pakistani_mobile`, `test_phone_with_country_code_is_stored_as_03`, `PhoneNumberTests` | Bad numbers rejected; numbers stored the same way | Pass (CI) |
| TC-1.1-05 | Volunteers name an organization, which starts pending | Auto | `test_volunteer_must_name_their_organization`, `test_volunteer_organization_starts_pending`, `test_each_volunteer_gets_their_own_organization`, `test_worker_does_not_get_an_organization` | Organization saved as "pending verification" | Pass (CI) |
| TC-1.1-06 | Nobody can sign up as admin | Auto | `test_nobody_can_self_register_as_admin` | Admin role not offered or accepted | Pass (CI) |
| TC-1.1-07 | Register on a phone | Manual | Open /accounts/register/ in device mode; sign up as a volunteer | Organization box appears only for volunteers; form fits the screen | Pass (2 Dec, local preview, phone-size browser): account created, no sideways scrolling |

## US-1.2 Login / Logout

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-1.2-01 | Log in with email or phone, written any way | Auto | `EmailOrPhoneLoginTests`: `test_log_in_with_phone_written_any_way`, `test_log_in_with_email_in_any_case`; `test_new_user_can_log_in_with_their_email` | Logged in | Pass (CI) |
| TC-1.2-02 | Wrong password shows a general error | Auto | `test_wrong_password_does_not_log_in`, `test_wrong_password_shows_a_clear_message`, `FormStylingTests.test_wrong_password_shows_error_alert` | Not logged in; same message whichever part is wrong | Pass (CI) |
| TC-1.2-03 | Inactive account can't log in | Auto | `test_inactive_account_cannot_log_in` | Not logged in | Pass (CI) |
| TC-1.2-04 | After login, user lands on their role's home page | Auto | `test_login_redirects_home`, `HomePageLinkTests` | Home shows the links for that role | Pass (CI) |
| TC-1.2-05 | Logout ends the session | Auto | `test_logout_ends_session` | Protected pages ask to log in again | Pass (CI) |

## US-1.3 Reset and change password

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-1.3-01 | Change password needs the current one | Auto | `ChangePasswordTests`: `test_current_password_is_required`, `test_password_is_changed_and_you_stay_logged_in`, `test_you_must_be_logged_in` | Changed only with the right current password | Pass (CI) |
| TC-1.3-02 | "Forgot password" emails a link that works once | Auto | `ForgotPasswordTests`: `test_reset_email_is_sent_with_a_link`, `test_link_sets_a_new_password`, `test_link_works_only_once` | New password set; second use refused | Pass (CI) |
| TC-1.3-03 | Reset link expires after 30 minutes | Auto | `test_link_expires_after_30_minutes` | Expired link refused | Pass (CI) |
| TC-1.3-04 | Unknown email gets the same page and no email | Auto | `test_unknown_email_gets_the_same_page_and_no_email` | Page doesn't reveal who has an account | Pass (CI) |
| TC-1.3-05 | Changing the password cancels old reset links | Auto | `test_changing_password_cancels_old_reset_links` | Old link refused | Pass (CI) |

## US-1.4 Manage profile

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-1.4-01 | Edit name, phone and work area; email read-only | Auto | `ProfileTests`: `test_page_shows_current_details_and_read_only_email`, `test_changes_are_saved_and_shown_immediately`, `test_email_and_role_cannot_be_changed_here` | Changes saved and shown straight away | Pass (CI) |
| TC-1.4-02 | Profile validation | Auto | `test_name_is_required`, `test_phone_must_be_a_pakistani_mobile`, `test_phone_of_another_account_is_rejected`, `test_phone_only_user_must_keep_a_phone` | Bad input rejected with a message | Pass (CI) |
| TC-1.4-03 | Must be logged in | Auto | `test_you_must_be_logged_in` | Guest sent to login | Pass (CI) |

## US-1.5 Role-based access

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-1.5-01 | Workers can't open center or admin pages | Auto | `RoleAccessTests.test_worker_cannot_access_volunteer_page`, `test_worker_cannot_register_center`, `test_worker_cannot_view_pending_centers`, `test_worker_cannot_view_my_centers` | 403 | Pass (CI) |
| TC-1.5-02 | Volunteers only edit their own centers | Auto | `test_volunteer_cannot_edit_other_center`, `test_volunteer_cannot_archive_other_center`, `test_volunteer_cannot_view_other_centers` | Other centers not found / not shown | Pass (CI) |
| TC-1.5-03 | Admins reach verification and zone tools; others get 403 | Auto | `test_admin_can_view_pending_centers`, `test_volunteer_cannot_approve_center`, `RiskZonePermissionTests` | Admin allowed; others 403 | Pass (CI) |
| TC-1.5-04 | Superusers get the admin role | Auto | `SuperuserRoleTests` | `createsuperuser` makes an admin | Pass (CI) |
| TC-1.5-05 | Sidebar only shows pages the role can use | Auto | `test_worker_sidebar_has_no_volunteer_or_admin_pages`, `HomePageLinkTests` | Workers see no volunteer or admin links | Pass (CI) |

## US-2.1 Register a cooling center

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-2.1-01 | Form has name, address, pin, hours and amenities | Auto | `RegisterCenterFormTests.test_form_has_hours_amenities_and_map`, `test_hours_are_required` | All fields present; hours required | Pass (CI) |
| TC-2.1-02 | New center is saved as pending and closed | Auto | `test_volunteer_can_register_center`, `test_submission_saves_hours_amenities_and_organization_as_pending`, `test_volunteer_cannot_set_approval_or_manager` | Pending, owned by the volunteer | Pass (CI) |
| TC-2.1-03 | Pin must be inside Karachi | Auto | `test_pin_outside_karachi_is_rejected`, `test_karachi_check_also_applies_outside_the_form` | Error; not saved | Pass (CI) |
| TC-2.1-04 | Pick the location on the map | Manual | As a volunteer, open Register a center; click the map, drag the pin | Lat/long boxes fill in; map tiles show Karachi | Pass (18 Nov, live) |

## US-2.2 Admin verification

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-2.2-01 | Pending queue with approve, reject and a reason | Auto | `test_queue_has_a_reason_box_and_shows_the_organization`, `test_admin_can_approve_center`, `test_admin_can_reject_center`, `test_reject_needs_a_reason` | Decision saved with reason and time | Pass (CI) |
| TC-2.2-02 | Only approved, unarchived centers are public | Auto | `test_only_approved_unarchived_centers_are_public`, `NearbyCentersTests.test_only_approved_unarchived_centers_are_listed` | Pending, rejected and archived never shown to workers | Pass (CI) |
| TC-2.2-03 | Organization is told the decision in the app | Auto | `test_volunteer_is_told_on_their_home_page`, `test_the_whole_organization_is_told`, `test_other_organizations_are_not_told`, `test_my_centers_shows_the_rejection_reason` | Notice on home and My centers | Pass (CI) |
| TC-2.2-04 | A decided center can't be decided again | Auto | `test_already_decided_center_cannot_be_approved_again` | Refused | Pass (CI) |

## US-2.3 Edit and archive a listing

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-2.3-01 | Edits are saved and shown | Auto | `test_volunteer_can_edit_own_center`, `test_edit_page_ticks_saved_amenities` | Changes shown on My centers | Pass (CI) |
| TC-2.3-02 | Archive keeps the record and hides the center | Auto | `test_volunteer_can_archive_own_center`, `test_archive_requires_post`, `NearbyCentersTests.test_only_approved_unarchived_centers_are_listed` | Row kept; not on the map | Pass (CI) |
| TC-2.3-03 | Centers can't be deleted, even in Django admin | Auto | `AdminCannotDeleteCentersTests` | Delete refused | Pass (CI) |
| TC-2.3-04 | Archive asks for confirmation | Manual | On Edit center, click Archive center | Browser asks to confirm; Cancel keeps it | Pass (18 Nov, live) |

## US-2.4 Live status and capacity

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-2.4-01 | Volunteer changes status; − / + change people inside | Auto | `LiveStatusTests`: `test_volunteer_can_change_status`, `test_plus_and_minus_change_people_inside`, `test_my_centers_has_status_buttons_and_counter` | Saved, with a success message | Pass (local, 207 tests) |
| TC-2.4-02 | People inside stays between 0 and capacity | Auto | `test_people_inside_stay_between_zero_and_capacity`, `test_a_non_number_shows_an_error`, `test_an_unknown_status_is_rejected` | Clear error; nothing saved | Pass (local) |
| TC-2.4-03 | Reaching capacity switches Open to Full | Auto | `test_reaching_capacity_switches_open_to_full`, `test_a_status_chosen_at_capacity_is_kept` | Open becomes Full; a status the volunteer picked is kept | Pass (local) |
| TC-2.4-04 | Full and Closed centers are excluded from dispatch | Auto | `test_only_open_centers_with_room_are_available_for_dispatch` | Only approved, open centers below capacity | Pass (local) |
| TC-2.4-05 | Only the owner can change it | Auto | `test_another_volunteers_center_is_not_found`, `test_workers_get_403`, `test_status_change_requires_post`, `test_archived_center_cannot_be_changed` | 404 / 403 / 405 | Pass (local) |
| TC-2.4-06 | Public map shows the change within 15 seconds | Auto + Manual | `test_nearby_data_returns_the_live_status`, `test_nearby_page_refreshes_itself_and_shows_people_inside`; then open Nearby centers, change the status on My centers in another tab and wait | Badge and count update without reloading | Pass (22 Nov, local): updated after 10.2 s, no reload |
| TC-2.4-07 | Controls on a phone | Manual | Open My centers in device mode | Buttons at least 44 px; "12 / 40" on one line | Pass (2 Dec, local, phone-size): every control is 44 × 44 px; + changed 12 → 13; no sideways scrolling |

## US-2.5 Flag low supplies

Admins choose which supplies are critical and whether centers low on one are deprioritized or excluded (Django admin → Dispatch settings). Tests in `cooling_points/tests.py` and `incidents/tests.py`.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-2.5-01 | Volunteer flags and clears low supplies; only the center's own amenities; owner only | Auto | `LowSuppliesTests`: `test_volunteer_can_flag_and_clear_low_supplies`, `test_only_amenities_the_center_offers_can_be_flagged`, `test_only_the_owner_can_flag_and_only_by_post` | Saved and cleared with a message; others 404 / 403 / 405 | Pass (local, 250 tests) |
| TC-2.5-02 | My centers shows the flags; the Nearby listing marks low items unavailable | Auto | `test_my_centers_offers_the_centers_own_amenities`, `test_my_centers_shows_what_is_flagged`, `test_nearby_listing_marks_low_supplies_unavailable` | "Running low: Water"; Water struck through on Nearby | Pass (local) |
| TC-2.5-03 | A center low on a critical supply is pinged last; non-critical flags change nothing; clearing restores priority | Auto | `LowSupplyRoutingTests`: `test_a_center_low_on_a_critical_supply_is_pinged_last`, `test_a_non_critical_flag_does_not_change_routing`, `test_deprioritized_centers_are_still_used_if_everyone_is_low`, `test_clearing_the_flag_restores_priority` | As described | Pass (local) |
| TC-2.5-04 | "Excluded" never pings those centers; if nobody is left, the reporter is told to call | Auto | `test_exclude_never_pings_centers_low_on_a_critical_supply`, `test_exclude_with_nobody_left_tells_the_reporter_to_call` | Only unflagged centers pinged; "No cooling center is available right now" | Pass (local) |
| TC-2.5-05 | Admin chooses the critical supplies and the rule; there is one settings record | Auto | `test_defaults_are_water_and_first_aid_deprioritized`, `test_admin_chooses_which_supplies_are_critical`, `test_settings_page_is_a_single_record_with_checkboxes` | Defaults Water + First aid, deprioritized; changes saved; no second record | Pass (local) |
| TC-2.5-06 | Flag Water, see it on Nearby, then clear it | Manual | My centers → Running low → tick Water → Save; open Nearby centers; untick and save | Water struck through "(running low)", then back to normal | Pass (28 Nov, local) |
| TC-2.5-07 | An amenity removed after it was flagged no longer counts as low | Auto | `test_removing_an_amenity_clears_its_flag`, `test_adding_the_amenity_back_does_not_bring_the_flag_back`, `test_a_stale_flag_is_ignored_even_before_an_edit`, `test_a_flag_for_an_amenity_the_center_no_longer_offers_is_ignored` | Flag cleared on save; not back when re-added; routing ignores it | Pass (local) |
| TC-2.5-08 | Only approved centers can flag low supplies | Auto | `test_only_approved_centers_can_flag` | Pending / rejected: 404 and no "Running low?" form | Pass (local) |

## US-2.6 Find nearby centers

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-2.6-01 | List sorted by distance from the pin | Auto | `test_centers_are_sorted_by_distance_from_the_pin`, `test_without_a_pin_distances_are_from_central_karachi`, `test_only_the_nearest_20_are_listed`, `DistanceTests` | Nearest first | Pass (CI) |
| TC-2.6-02 | Each center shows status, amenities, hours and distance | Auto | `test_each_center_shows_status_amenities_hours_and_distance` | All shown | Pass (CI) |
| TC-2.6-03 | Bad or outside-Karachi pin falls back safely | Auto | `test_a_bad_or_outside_karachi_pin_falls_back_to_central_karachi` | Page loads from central Karachi | Pass (CI) |
| TC-2.6-04 | Guests and workers can open it; linked from home and sidebar | Auto | `test_guests_can_open_the_page`, `test_workers_can_open_the_page`, `test_signed_in_sidebar_links_here`, `test_worker_and_guest_home_pages_link_here` | 200; links present | Pass (CI) |
| TC-2.6-05 | Tap the map to move the pin | Manual | With 5 approved centers, tap the map near one center | Page reloads with that center first | Pass (17 Nov, local, desktop) |
| TC-2.6-06 | Map and list on a phone | Manual | Open the page in device mode | Map above the list; text and buttons readable | Pass (17 Nov, local) |
| TC-2.6-07 | "Use my location" | Manual | On the live site (HTTPS), click Use my location and allow it | List sorted from your location | Not run: needs a real phone that shares its location (the test browser can't) |

## US-2.3 Re-approval after edits

Changing the name, address or map pin of an approved center sends it back to an admin (decided 22 Nov, Trello card "Re-approve centers after address or pin changes").

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-2.3-05 | Hours, capacity or amenities changes keep the approval; retyping the same pin too; an invalid edit changes nothing | Auto | `ReapprovalAfterEditTests`: `test_changing_hours_keeps_the_approval`, `test_changing_capacity_or_amenities_keeps_the_approval`, `test_retyping_the_same_pin_keeps_the_approval`, `test_an_invalid_edit_changes_nothing`, `test_reviewed_fields_are_name_address_and_pin`, `test_unchanged_amenities_are_not_counted_as_changed` | Still approved; "Changes saved." | Pass (local, 205 tests) |
| TC-2.3-06 | Moving the pin, or changing the name or address, sends it back | Auto | `test_moving_the_pin_sends_it_back_for_approval`, `test_changing_the_name_or_address_sends_it_back` | Pending again, old decision cleared, hidden from the map, notice shown | Pass (local) |
| TC-2.3-07 | Editing a rejected center resubmits it with the old reason shown; pending stays pending | Auto | `test_editing_a_rejected_center_resubmits_it`, `test_admin_queue_shows_the_old_rejection_reason`, `test_editing_a_pending_center_keeps_it_pending` | Rejected becomes pending, "Rejected before: …" on My centers and the admin queue; pending unchanged | Pass (local) |
| TC-2.3-08 | The sent-back center is in the admin's queue | Auto | `test_sent_back_center_is_in_the_admin_queue` | Listed under Pending centers | Pass (local) |
| TC-2.3-09 | The edit page warns before saving | Auto | `test_edit_page_warns_before_saving` | Warning on approved and rejected centers only | Pass (local) |

## US-3.1 Manage risk zones

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-3.1-01 | Admin creates and edits a circle zone | Auto | `test_admin_can_create_a_circle_zone`, `test_admin_can_edit_zone`, `test_edit_page_shows_existing_center_and_radius`, `test_create_page_has_the_map_and_a_default_radius` | Zone saved with center and radius | Pass (CI) |
| TC-3.1-02 | Zone validation | Auto | `test_zone_needs_a_center`, `test_radius_is_required`, `test_radius_cannot_be_too_small_or_too_large`, `test_center_must_be_a_real_place_on_earth`, `test_cannot_set_severity_from_the_form` | Bad input rejected | Pass (CI) |
| TC-3.1-03 | Overlapping zones are flagged | Auto | `OverlapTests`, `test_overlapping_zone_is_saved_with_a_warning`, `test_separate_zone_gets_no_warning`, `test_editing_a_zone_into_an_overlap_warns`, `test_list_flags_overlapping_zones` | Warning shown; zone still saved | Pass (CI) |
| TC-3.1-04 | Archiving keeps the record | Auto | `RiskZoneArchiveTests`, `AdminCannotDeleteZonesTests` | Hidden from list; row kept; no delete | Pass (CI) |
| TC-3.1-05 | Zone list shows severity and radius | Auto | `test_list_shows_current_severity_and_radius` | Shown | Pass (CI) |
| TC-3.1-06 | Only admins | Auto | `RiskZonePermissionTests.test_non_admins_get_403_everywhere` | 403 for others | Pass (CI) |
| TC-3.1-07 | Draw a zone on the map | Manual | As admin, New zone → click the map → set radius → save; add a second zone next to it | Circle shown; overlap warning on the second | Pass (18 Nov, live): Saddar zone drawn, overlap warning with the existing Cantt zone; Korangi saved with no warning |

## US-3.2 Ingest weather data

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-3.2-01 | Heat index computed correctly | Auto | `HeatIndexTests` (4 tests, checked against the US weather service table) | Values within 1 °C | Pass (CI) |
| TC-3.2-02 | Reading stored per zone, from the zone's center point | Auto | `test_reads_temperature_and_humidity`, `test_reading_is_stored_with_heat_index`, `test_the_circle_center_is_the_query_point` | Temperature, humidity and heat index saved | Pass (CI) |
| TC-3.2-03 | Failed fetch is logged and the last reading kept | Auto | `test_network_failure_raises_weather_error`, `test_garbage_response_raises_weather_error`, `test_missing_fields_raise_weather_error`, `test_unrealistic_reading_is_rejected`, `test_failure_keeps_the_last_reading`, `test_failed_refresh_is_logged_and_keeps_the_last_reading` | Old reading stays; error logged | Pass (CI) |
| TC-3.2-04 | `fetch_weather` command updates every active zone | Auto | `FetchWeatherCommandTests` (4 tests) | Active zones updated; archived skipped; one failure doesn't stop others | Pass (CI) |
| TC-3.2-05 | Admin "Refresh weather" button | Auto | `RefreshWeatherViewTests` (5 tests), `test_list_shows_reading_and_its_age` | Admins only; POST only; age shown | Pass (CI) |
| TC-3.2-06 | Real reading from Open-Meteo | Manual | On the live site, create a zone and click Refresh weather | A temperature and heat index appear for Karachi | **Fail** (18 Nov, live): "Could not reach the weather service" for every zone, twice. The same request works from a local machine, so it is specific to the Render server. Last readings were kept as designed. Not re-run on the live site yet. Since 2 Dec the weather is fetched by a GitHub job instead (TC-3.2-07), which reaches Open-Meteo from outside Render |
| TC-3.2-07 | Runs every hour on the live site | Manual | GitHub Actions workflow `Hourly weather` (`.github/workflows/fetch-weather.yml`, at :17 each hour, from `main`). Actions tab → Hourly weather → **Run workflow**, then check Risk zones on the live site; leave it for an hour and check again | Run is green; each zone's reading is minutes old, and a newer one appears after the next hourly run | **Partly** (2 Dec, live): Omar ran it by hand on `main` at 20:39; green, "Weather updated for 3 zone(s), 0 failed". The runs on its own each hour are not checked yet |

## US-3.3 Auto-update severity

Tests in `risk_zones/test_severity.py`.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-3.3-01 | Severity follows the heat-index bands (US National Weather Service, in °C) | Auto | `SeverityThresholdTests` | None below 32.2, Watch from 32.2, Warning from 39.4, Emergency from 51.7 | Pass (CI) |
| TC-3.3-02 | Every change is saved with a time; no change, no record | Auto | `ApplySeverityTests`, `SeverityChangeAdminTests` | One history row per change, newest first; read-only in Django admin | Pass (CI) |
| TC-3.3-03 | Severity updates after each weather fetch, and a failed fetch keeps it | Auto | `SeverityAfterWeatherFetchTests` | As described | Pass (CI) |
| TC-3.3-04 | Heat risk map: every role, active zones only, never cached | Auto | `HeatMapTests` | As described | Pass (CI) |
| TC-3.3-05 | Heat risk map in the browser | Manual | Open Heat risk map on a phone-size screen | Circles coloured by severity, with a legend | Pass (2 Dec, local, phone-size). Note: a very large zone drawn over smaller ones tints their colour |

## US-3.4 Threshold alerts and check-ins

Tests in `risk_zones/test_alerts.py`.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-3.4-01 | A worker in a Warning or Emergency zone (by location or work area) gets the banner; the most severe zone wins | Auto | `ZoneContainsTests`, `FindAlertZoneTests`, `WorkAreaMatchTests`, `WorkerAlertViewTests` | As described | Pass (CI) |
| TC-3.4-02 | The banner names the nearest open center with room | Auto | `NearestOpenCenterTests` | Full, Closed, pending and archived centers never suggested | Pass (CI) |
| TC-3.4-03 | One check-in per new severity level, including levels set in Django admin; the first answer counts | Auto | `CheckInPromptTests`, `CheckInResponseTests`, `AdminSetSeverityTests`, `CheckInLockTests` | As described | Pass (CI) |
| TC-3.4-04 | Admins see response rates and who asked for help | Auto | `ResponseRateTests`, `HelpRequestListTests` | As described | Pass (CI) |
| TC-3.4-05 | Banner and check-in in the browser | Manual | Worker whose work area is in a Warning zone opens Home; press "I'm OK" | Banner with the nearest center; "You checked in: you're OK" | Pass (2 Dec, local, phone-size) |

## US-3.5 Zone history

Tests in `risk_zones/test_history.py`.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-3.5-01 | Only admins see the history | Auto | `HistoryAccessTests` | As described | Pass (CI) |
| TC-3.5-02 | Filter by zone and date range; pages; per-zone summary | Auto | `HistoryFilterTests`, `HistoryPaginationTests`, `ZoneSummaryTests`, `FilterFormTests` | As described | Pass (CI) |
| TC-3.5-03 | CSV export of the filtered rows | Auto | `HistoryExportTests` | A CSV with the same rows | Pass (CI) |
| TC-3.5-04 | Filter and export in the browser | Manual | Admin → Severity history → zone Lyari, 2 Dec → Export | 4 changes listed; `severity-history-2026-12-02.csv` with the same rows | Pass (2 Dec, local) |

## US-4.1 Report an emergency

Tests in `incidents/tests.py`.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-4.1-01 | Guests can open the report page; it has the map, three statuses, Send and the disclaimer | Auto | `ReportEmergencyTests`: `test_guests_can_open_the_report_page`, `test_page_has_the_map_three_statuses_and_send`, `test_page_has_a_fallback_if_the_map_fails` | 200, all present; "call 1122" fallback until the map loads | Pass (local, 210 tests) |
| TC-4.1-02 | A bystander reports without an account; a logged-in worker is recorded as reporter | Auto | `test_bystander_can_report_without_an_account`, `test_logged_in_worker_is_recorded_as_reporter` | Report saved as Open | Pass (local) |
| TC-4.1-03 | Pin and status are required, the pin must be inside Karachi, the note is optional | Auto | `test_pin_is_required`, `test_status_is_required`, `test_pin_outside_karachi_is_rejected`, `test_note_is_optional_and_kept` | Clear error and nothing saved, or saved with the note | Pass (local) |
| TC-4.1-04 | The report records the risk zone its pin falls in | Auto | `test_report_is_linked_to_the_zone_it_falls_in` | Smallest active zone containing the pin | Pass (local) |
| TC-4.1-05 | Confirmation shows the report number and the disclaimer; its address can't be guessed | Auto | `test_confirmation_shows_the_number_and_the_disclaimer`, `test_confirmation_address_uses_a_random_code`, `test_unknown_code_is_not_found`, `test_report_button_on_home_but_not_after_reporting`, `test_note_is_escaped`, `test_confirmation_does_not_show_the_pin` | Number and disclaimer shown; `/incidents/<number>/` is 404; note escaped; no pin shown | Pass (local) |
| TC-4.1-06 | Report in 3 taps as a guest | Manual | Home → Report an emergency → tap the map → tap a status → Send report | Confirmation page with the report number | Pass (24 Nov, local) |
| TC-4.1-07 | Report on a phone with "Use my location" | Manual | On the live site (HTTPS) in a phone browser | Pin placed at your location; report sent | Not run: needs a real phone that shares its location (the test browser can't) |
| TC-4.1-08 | Reports are view-only in Django admin: no adding, editing or deleting | Auto | `test_admin_is_view_only`, `test_incidents_cannot_be_deleted_in_django_admin` | Add and delete 403; change page has no Save; a POST changes nothing | Pass (local) |

## US-4.2 Auto-route to nearest centers

Tests in `incidents/tests.py`.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-4.2-01 | The 3 nearest available centers are pinged, with their distance | Auto | `AutoRouteTests`: `test_the_three_nearest_available_centers_are_pinged`, `test_centers_not_run_by_a_volunteer_are_not_pinged` | Nearest 3 pinged (even when created farthest first), distance stored to 2 decimals; only volunteers' centers | Pass (local, 248 tests) |
| TC-4.2-02 | Full, closed, at-capacity, pending and archived centers are never pinged | Auto | `test_unavailable_centers_are_never_pinged` | Only the open center with room is pinged | Pass (local) |
| TC-4.2-03 | Fewer than 3 available pings only those; none tells the reporter to call | Auto | `test_fewer_than_three_available_pings_only_those`, `test_no_available_center_tells_the_reporter_to_call`, `test_a_routing_error_still_saves_the_report_and_says_call` | Report saved; "No cooling center is available right now" with Rescue 1122, even if routing fails | Pass (local) |
| TC-4.2-04 | The reporter sees which centers were pinged; a center is pinged once per report | Auto | `test_reporter_sees_which_centers_were_pinged`, `test_a_center_is_pinged_only_once_per_report` | Center names and distances shown; duplicate refused | Pass (local) |
| TC-4.2-05 | Volunteers see their own centers' requests: status, distance, note, location, newest and nearest first | Auto | `test_volunteer_sees_pings_for_their_own_centers_only`, `test_request_shows_status_distance_note_and_location`, `test_requests_are_newest_first_then_nearest`, `test_requests_data_lists_the_pending_ping_ids`, `test_requests_page_refreshes_itself`, `test_requests_page_warns_when_the_connection_is_lost`, `test_volunteer_sidebar_links_to_requests` | As described | Pass (local) |
| TC-4.2-06 | Workers get 403, guests must log in; pings are visible read-only in Django admin | Auto | `test_workers_get_403_and_guests_must_log_in`, `test_pings_show_in_django_admin_read_only` | 403 / login page; pings listed in the report | Pass (local) |
| TC-4.2-07 | A new request appears on the volunteer's page within 15 seconds without clicking | Manual | Volunteer opens Emergency requests; someone sends a report; wait | The new request appears on its own | Pass (24 Nov, local) |

## US-4.3 Accept a dispatch

Tests in `incidents/test_accept.py`. Also covers the follow-ups decided on #29 and #30: the callback number, "Try again" and the new-request alert.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-4.3-01 | A waiting request offers both choices and Decline; accepting records the center, the choice and the time | Auto | `AcceptWithAChoiceTests`: `test_a_waiting_request_offers_both_choices_and_decline`, `test_accepting_records_the_center_the_choice_and_the_time`, `test_the_accepted_request_shows_the_choice`, `test_a_choice_is_required` | Report accepted with the center and response type; the ping's answer time saved; a missing or unknown choice changes nothing | Pass (local) |
| TC-4.3-02 | Only the center's own volunteer can answer, by POST; workers 403, guests log in | Auto | `test_a_volunteer_can_only_answer_their_own_centers_requests`, `test_answers_must_be_posted`, `test_workers_get_403_and_guests_must_log_in`, `test_the_accepting_center_shows_in_django_admin` | 404 / 405 / 403 / login page; nothing changes | Pass (local) |
| TC-4.3-03 | The first acceptance wins; the other centers see the request as taken, without the location | Auto | `FirstAcceptanceWinsTests`: all tests | Other pings marked taken; a second accept is refused with "Another center already accepted"; the report is locked while a center answers | Pass (local) |
| TC-4.3-04 | The reporter's status page shows who accepted and what happens next, and checks every 10 seconds | Auto | `ReporterSeesTheUpdateTests`: all tests | "Help is coming", the team or the center's address and directions; the status code changes when a center answers; never cached | Pass (local) |
| TC-4.3-05 | Declining marks the request declined; if every center declines, the reporter is told to call | Auto | `DeclineTests`: all tests | Declined, with a confirmation prompt; others can still accept; "No cooling center is available right now" | Pass (local) |
| TC-4.3-06 | Optional callback number: checked, saved in one format, shown only to the centers asked to help and to admins | Auto | `CallbackNumberTests`: all tests | Saved as 03001234567; a wrong number is refused; not on the status page or to taken centers | Pass (local) |
| TC-4.3-07 | "Try again" asks more centers about the same report, skipping centers already asked | Auto | `TryAgainTests`: all tests | Offered only when no center is left to answer; no second report; "Still no cooling center is available" if none | Pass (local) |
| TC-4.3-08 | Volunteers get a new-request banner on their other pages | Auto | `NewRequestAlertTests`: all tests | Banner on My centers and Home for volunteers only; counts only requests still waiting | Pass (local) |
| TC-4.3-09 | Accept a request and watch the reporter's page update | Manual | Phone (guest): send a report and keep the status page open. Laptop (volunteer): Emergency requests → "Send a team to the location" | Within 15 seconds the phone shows "Help is coming" without reloading | Pass (2 Dec, local): the volunteer accepted; the reporter's page showed "Help is coming" by itself about 10 s later |
| TC-4.3-10 | Two centers accept at the same moment | Manual | Two volunteers open the same request and press Accept together | One gets it; the other sees "Another center already accepted" | Partly (2 Dec, local SQLite): only one acceptance was recorded and the other pings were marked taken, but the second center got a server error ("database is locked", which only happens on SQLite). Re-run on the live MySQL database next |
| TC-4.3-11 | New-request banner on My centers | Manual | Volunteer opens My centers; someone sends a report nearby; wait | The red banner appears within 15 seconds; "Open requests" opens the list | Pass (2 Dec, local): the count went 2 → 4 within 10 s, without reloading |

## US-4.5 Resolve incident

Tests in `incidents/test_resolve.py`.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-4.5-01 | Resolving records the outcome, the time and the response time | Auto | `ResolveRecordsTheOutcomeTests`: `test_the_accepted_request_offers_resolve_with_the_outcomes`, `test_resolving_records_the_outcome_the_time_and_the_response_time`, `test_an_outcome_is_required` | Status Resolved; outcome and resolved time saved; response time = acceptance minus report time | Pass (local) |
| TC-4.5-02 | Only the accepting center can resolve, once, by POST | Auto | `test_only_the_accepting_center_can_resolve`, `test_a_report_is_resolved_only_once`, `test_a_report_nobody_accepted_cannot_be_resolved`, `test_the_report_is_locked_while_it_is_resolved`, `test_must_be_posted_by_a_volunteer` | Other centers refused (404 for someone else's request); a second resolve changes nothing; 405 / 403 / login | Pass (local) |
| TC-4.5-03 | Resolved reports leave the requests page and stay on record | Auto | `ResolvedLeavesTheListTests`: all tests | Gone from every center's list; record, pings, outcome and response time in Django admin; can't be deleted; reporter sees "Resolved" | Pass (local) |
| TC-4.5-04 | Outcomes and severity logs are kept as data | Auto | `KeptAsDataTests`: all tests | Outcome stored as a fixed category; the report keeps its zone; severity log can't be deleted | Pass (local) |
| TC-4.5-05 | Resolve from a phone | Manual | Volunteer accepts a request, then chooses an outcome and taps "Mark resolved / safe" | Request leaves the list; the reporter's page shows "Resolved" | Pass (2 Dec, local, phone-size): accepted and resolved with taps; the report left the list |

## US-4.8 Archive incident

Tests in `incidents/test_archive.py`.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-4.8-01 | Admins archive a resolved or mistaken report after a confirmation prompt | Auto | `ArchiveWithAPromptTests`: all tests | Prompt shown (extra warning if still open or accepted); status Archived; nobody can accept or resolve it afterwards | Pass (local) |
| TC-4.8-02 | Archived reports are hidden from the lists and kept on record | Auto | `ArchivedIsHiddenButKeptTests`: all tests | Not in the default Incidents list (shown under "Archived"), the requests pages or the new-request alert; row and pings kept; can't be deleted; reporter's page says it's closed | Pass (local) |
| TC-4.8-03 | Only admins can archive | Auto | `OnlyAdminsTests`: all tests | 403 for workers and volunteers; guests log in; POST only; no Incidents link for other roles | Pass (local) |
| TC-4.8-04 | Archive from the Incidents page | Manual | Admin → Incidents → Archive on a resolved report → OK | Report leaves the list and appears under "Archived" | Pass (2 Dec, local): the dialog asked first; the report left the list and appears under Archived |

## Spam limit for anonymous reports

Tests in `incidents/tests.py`. Limit set by admins in Dispatch settings (default 20 reports per 10 minutes).

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-SPAM-01 | Anonymous reports over the limit are blocked, with call buttons | Auto | `AnonymousReportLimitTests`: `test_anonymous_reports_over_the_limit_are_blocked_with_call_buttons` | HTTP 429, "Your report was not sent", Rescue 1122 link; no extra report saved | Pass (local, 257 tests) |
| TC-SPAM-02 | Each network has its own limit | Auto | `test_each_network_has_its_own_limit` | A different network can still report | Pass (local) |
| TC-SPAM-03 | Logged-in users and invalid forms don't count | Auto | `test_logged_in_users_are_never_limited`, `test_invalid_forms_do_not_use_up_the_limit` | All logged-in reports saved; failed forms don't use up the limit | Pass (local) |
| TC-SPAM-04 | A limit of 0 turns it off; the counter resets after the window | Auto | `test_a_limit_of_zero_turns_it_off`, `test_the_counter_resets_when_the_window_ends` | Unlimited reports at 0; reporting works again after the window | Pass (local) |
| TC-SPAM-05 | Admins change the limit in Dispatch settings | Auto | `test_admin_settings_show_the_spam_section` | "Spam protection" section with the limit and window fields | Pass (local) |
| TC-SPAM-06 | The limit works on the live site | Manual | After deploy: admin sets the limit to 2, then sends 3 anonymous reports from one phone; set it back to 20 | 3rd report shows the limit page | Not run (live) |
| TC-SPAM-07 | Reports sent at the same moment can't get past the limit | Auto | `test_a_report_sent_while_another_is_being_saved_is_counted` | With a limit of 1, a second report sent while the first is being saved gets the limit page; only one report is saved | Pass (local) |

## Urdu / English toggle (report screens)

Tests in `incidents/test_urdu.py`. Text in `incidents/translations.py`. Scope: Report an emergency, the reporter's status page and the "too many reports" page.

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-URDU-01 | Every English line has an Urdu line with the same placeholders; every choice has an Urdu label | Auto | `TranslationFileTests`: both tests | No missing keys; `{center}`, `{rescue}` and the like kept in every Urdu sentence | Pass (local) |
| TC-URDU-02 | English by default; the top-bar "اردو" button switches to Urdu, right to left, with the Nastaliq font; "English" switches back; an unknown language falls back to English; other pages stay English; the home page's "اردو میں اطلاع دیں" button opens the Urdu form (not shown on the status page) | Auto | `LanguageChoiceTests`: all tests | As described; the choice is kept in the `sc-lang` cookie | Pass (local) |
| TC-URDU-03 | Urdu carries over after Send report; the status page, "help is coming" and "Try again" are in Urdu; center names are escaped; call links still work | Auto | `test_urdu_carries_over_to_the_status_page_after_send`, `UrduStatusPageTests`: all tests | As described; the person's status is stored the same as in English | Pass (local) |
| TC-URDU-04 | Form labels, choices, "(optional)", map messages and every error message in Urdu; English errors unchanged | Auto | `UrduReportFormTests`: all tests | As described | Pass (local) |
| TC-URDU-05 | "Too many reports" page in Urdu, with the call buttons | Auto | `UrduLimitPageTests` | HTTP 429, Urdu text, call buttons and log-in link | Pass (local) |
| TC-URDU-06 | A fluent Urdu reader checks every line | Manual | Read `incidents/translations.py` (or the review sheet), especially the medical and safety lines | Natural, correct Urdu; nothing misleading | Pass (2 Dec, checked by Ahmad) |
| TC-URDU-07 | Report in Urdu on a phone | Manual | Phone browser: Report an emergency → اردو → place the pin → choose a status → Send; watch the status page; switch back to English | Readable Nastaliq, right-to-left layout, the map and phone numbers left to right, nothing cut off | Pass (2 Dec, checked by Ahmad) |
| TC-URDU-08 | Switching language keeps what's been entered | Manual | Report an emergency: place the pin, choose a status, type a note, then press اردو (and back to English) | The pin, status and note are still there after each switch; nothing is added to the address bar | Pass (2 Dec, local preview: English → Urdu → English) |

## Confirm before critical actions

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-CONF-01 | One shared dialog: labelled for screen readers, Cancel before the confirm button; no browser `confirm()` pop-ups left | Auto | `ConfirmDialogTests` (core): `test_dialog_is_labelled_and_cancel_comes_first`, `test_no_browser_confirm_popups_are_left` | As described | Pass (local, 274 tests) |
| TC-CONF-02 | Centers: Archive (My centers and Edit), Closed (not Open or Full), Save changes with the re-approval warning | Auto | `CenterConfirmationTests`: `test_archive_asks_first_on_my_centers_and_the_edit_page`, `test_closing_asks_but_open_and_full_do_not`, `test_a_closed_center_is_not_asked_again`, `test_save_warns_when_an_approved_center_goes_back_for_approval`, `test_saved_values_stay_the_saved_ones_after_a_failed_save`, `test_save_message_for_pending_and_rejected_centers`, `test_quotes_and_tags_in_names_are_safe` | Right title, message and button for each; warning compares with the saved name, address and pin | Pass (local) |
| TC-CONF-03 | Admin queue: Approve and Reject ask first; Reject needs a reason | Auto | `test_approve_and_reject_ask_first_and_reject_needs_a_reason` | Both ask; Reject is red and points to the reason box | Pass (local) |
| TC-CONF-04 | Zones: Archive (list and Edit) and Save ask first; Create doesn't | Auto | `ZoneConfirmationTests` (3 tests) | As described | Pass (local) |
| TC-CONF-05 | Use each dialog in the browser | Manual | Archive, Closed, Save (after moving the pin, and again after a failed save), Approve, Reject (empty and with a reason), Archive zone; press Cancel or Esc once, then confirm | Cancel and Esc change nothing; confirming does the action; Reject without a reason points to the reason box; the re-approval warning shows after moving the pin | Pass (1 Dec, local preview) |
| TC-CONF-06 | The dialog on a phone, with only a keyboard, and in dark mode | Manual | On a phone browser; then Tab / Enter / Esc on a laptop; then in dark mode (after the light/dark PR is merged) | Easy to tap; Enter on the opened dialog cancels; readable in both themes | Pass (2 Dec, local, phone-size, dark mode): Enter opens the dialog, Cancel has the focus, Enter and Esc both cancel; buttons 44 px tall; readable in dark |
| TC-CONF-07 | Emergency requests: Decline, and Incidents: Archive report use the same dialog | Auto | `test_decline_asks_first` (incidents/test_accept.py), `test_the_incident_list_offers_archive_with_a_prompt` (incidents/test_archive.py) | Title, message and red button; an open or accepted report warns to archive only by mistake | Pass (local) |

## Layout and navigation

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-UI-01 | Every page uses the theme and Bootstrap | Auto | `BaseLayoutTests.test_pages_load_bootstrap_and_theme`, `FormStylingTests` | Styled pages and form errors | Pass (CI) |
| TC-UI-02 | Sidebar for signed-in users only; current page marked | Auto | `test_guest_gets_no_sidebar_or_logout`, `test_signed_in_user_gets_sidebar_with_logout`, `test_current_page_is_marked_in_sidebar`, `test_top_bar_shows_name_and_role` | As described | Pass (CI) |
| TC-UI-03 | Map tiles aren't blocked | Auto | `test_map_tiles_are_sent_the_site_address` | Referrer-Policy header set | Pass (CI) |

## Light / dark mode

| ID | Test case | Type | Steps / automated tests | Expected | Result |
|---|---|---|---|---|---|
| TC-THEME-01 | Light by default; a toggle in the top bar (guests and signed-in users) and on the log-in and register pages | Auto | `ThemeToggleTests`: `test_light_is_the_default`, `test_toggle_is_in_the_top_bar_for_guests_and_signed_in_users`, `test_toggle_is_on_the_log_in_and_register_pages`, `test_toggle_is_an_accessible_toggle_button` | No dark theme until chosen; one "Dark mode" toggle button per page | Pass (local, 269 tests) |
| TC-THEME-02 | The saved choice applies before the page draws; dark colors defined; emergency red unchanged; only map tiles darkened | Auto | `test_saved_choice_is_applied_before_the_stylesheets`, `ThemeStylesheetTests` (3 tests) | Head script before the CSS; dark block present; `--sc-emergency` not overridden; no filter on pins or zones | Pass (local) |
| TC-THEME-03 | Switch to dark, open other pages and the log-in page, switch back | Manual | Press the moon; go to Report an emergency, Nearby centers and Log in; press the sun | Dark everywhere until switched back; light looks as before | Pass (1 Dec, local preview) |
| TC-THEME-04 | The choice is remembered after reloading and logging out, with no flash of light | Manual | Choose dark, reload, log out, log in again | Stays dark; pages never flash white while loading | Pass (2 Dec, local): dark stays after reloading and logging out; the theme is set in `<head>` before the page draws |
| TC-THEME-05 | Text contrast is at least 4.5:1 in both themes | Manual | Lighthouse accessibility audit on Home, Report an emergency, Nearby centers and My centers, once in each theme | No contrast failures | **Fail** (2 Dec, local): 10 pages measured in both themes; everything is at least 4.5:1 except the red "(running low)" label on Nearby centers (4.33:1 light, 4.36:1 dark). See "Bugs found" below |
| TC-THEME-06 | On a phone: the toggle is easy to tap and the dark maps are readable | Manual | On the live site in a phone browser | 44 px button; dark map with readable streets; pins and zones keep their colors | Pass (2 Dec, local, phone-size): the toggle is 44 × 44 px; the dark map is readable (tiles darkened, pins visible) |

## Bugs found by the Sprint 2 manual tests (2 Dec)

| Bug | Found by | Effect | Next step |
|---|---|---|---|
| The red "(running low)" label on Nearby centers is below the contrast minimum (4.33:1 light, 4.36:1 dark; needs 4.5:1) | TC-THEME-05 | Slightly hard to read for people with low vision | Use the darker red already used for other warnings |
| The volunteers' red new-request bar shows empty on the Emergency requests page, and for about a second on other pages after loading | TC-4.5-05 | An empty red bar with only a bell and "Open requests" | Its `d-flex` class overrides the `hidden` attribute; hide it when `hidden` is set |
| Two centers pressing Accept at the same instant: the second gets a server error locally | TC-4.3-10 | Local SQLite only ("database is locked"); the right center still wins | Re-check on the live MySQL database |

## Deployment smoke tests (live site)

https://safecity-yvcu.onrender.com/

Run on 18 Nov for Sprint 1. Sprint 2 reached the live site on 2 Dec (#42, #44). A quick check that evening without logging in: the theme and Urdu buttons and the report page are live, the nearby-centers data shows live status and occupancy, and a made-up report link answers "not found" rather than a server error, so the Sprint 2 tables are in the live database. The full run below, with DEP-07 now covering the hourly weather and the emergency flow, is next.

| ID | Test case | Steps | Expected | Result |
|---|---|---|---|---|
| DEP-01 | Main pages load | Open /, /accounts/login/, /accounts/register/, /cooling-points/nearby/, /admin/login/ | All load (200) | Pass (18 Nov) |
| DEP-02 | HTTPS only | Open http://safecity-yvcu.onrender.com/ | Redirects to https:// | Pass (18 Nov) |
| DEP-03 | Debug mode is off | Open a page that doesn't exist | Plain 404, no Django debug page | Pass (18 Nov) |
| DEP-04 | Static files and map tiles load | Open Nearby centers | Styled page; map shows Karachi | Pass (18 Nov) |
| DEP-05 | Protected pages need login | Open /risk-zones/ as a guest | Sent to the login page | Pass (18 Nov) |
| DEP-06 | Admin account works | Log in as admin on the live site | Pending centers and Risk zones in the sidebar | Pass (18 Nov) |
| DEP-07 | Demo flow | Register a center as a volunteer → admin approves → it shows on Nearby centers → admin creates a zone → Refresh weather | Each step works | **Fail** at the weather step (18 Nov): registration, approval and Nearby centers work; Refresh weather fails as in TC-3.2-06 |
