"""English and Urdu text for the bystander pages (Urdu / English toggle).

Scope (Trello card, 28 Nov): Report an emergency, the reporter's status page and the
"too many reports" page. The text lives here instead of Django's gettext toolkit, so
nothing extra is needed on Windows or Render.

Every key in TEXT["en"] must also be in TEXT["ur"] (a test checks this). The Urdu must be
checked by a fluent team member, and checked again after any change to medical or safety wording.

Placeholders like {rescue}, {edhi}, {center} are filled in by the views. {rescue} and
{edhi} become call links (see call_text).
"""
from django.utils.html import format_html

LANGUAGES = ("en", "ur")
DEFAULT = "en"
COOKIE = "sc-lang"

TEXT = {
    "en": {
        # The switch shows the other language, written in that language.
        "switch_to": "اردو",
        "switch_lang": "ur",
        "dir": "ltr",
        "date_format": "j M Y, g:i a",

        # Shared
        "rescue": "Rescue 1122",
        "edhi": "Edhi 115",
        "optional": "(optional)",
        "disclaimer": "SafeCity supplements, and does not replace, local emergency services.",
        "call_now": "Call {rescue} or {edhi} now.",
        "emergency_title": "In an emergency",
        "emergency_text": "If someone collapses or stops making sense in the heat, call for help first. "
                          "Move them to shade and loosen their clothing while you wait.",
        "call_rescue": "Call Rescue 1122",
        "call_edhi": "Call Edhi 115",

        # Report an emergency
        "report_title": "Report an emergency",
        "report_also_call": "If the person's life is in danger, also call {rescue} or {edhi}.",
        "where": "Where is the person?",
        "map_label": "Map of Karachi. Tap to mark where the person is.",
        "use_location": "Use my location",
        "pin_hint": "Tap the map where the person is.",
        "map_loading": "Map loading…",
        "map_fallback": "If it doesn't appear, call {rescue} or {edhi} now.",
        "send": "Send report",
        "js_outside": "That spot is outside Karachi. Tap inside the outlined area.",
        "js_pin_title": "The person is here",
        "js_pin_placed": "Pin placed. Tap again to move it.",
        "js_locating": "Finding your location…",
        "js_no_location": "Couldn't get your location. Tap the map instead.",
        "js_sending": "Sending…",

        # The form
        "victim_label": "How is the person?",
        "victim_required": "Choose how the person is.",
        "note_label": "Note",
        "note_placeholder": "e.g. Rickshaw driver collapsed at the bus stop",
        "phone_label": "Your phone number",
        "phone_placeholder": "e.g. 0300 1234567",
        "phone_help": "So the center that helps can call you back. Only the centers asked to help can see it.",
        "error_phone": "Enter a Pakistani mobile number, like 0300 1234567, or leave it empty.",
        "error_no_pin": "Tap the map (or use your location) to show where the person is.",
        "error_outside": "The pin must be inside Karachi. Tap a place inside the outlined area.",

        # Status page
        "received_title": "Report #{number} received",
        "sent_at": "Sent {when}",
        "updates": "this page updates every 10 seconds",
        "no_connection": "Can't reach SafeCity. Retrying every 10 seconds; keep this page open.",
        "resolved": "Resolved: {outcome}.",
        "resolved_detail": "{center} closed this report {when}. Thank you for reporting.",
        "closed": "This report is closed.",
        "closed_detail": "If someone still needs help, call {rescue} or {edhi}.",
        "accepted": "Help is coming: {center} accepted your report.",
        "dispatch": "A team from {center} is on the way to the location.",
        "on_site": "{center} will receive the person. If you can do it safely, take them there: {address}.",
        "directions": "Get directions",
        "sent_to_one": "Sent to the nearest cooling center",
        "sent_to_many": "Sent to the {count} nearest cooling centers",
        "km_away": "{km} km away",
        "waiting": "Waiting for a center to accept. You'll see it here.",
        "none_available": "No cooling center is available right now.",
        "try_again": "Try again",
        "try_again_help": "Asks other cooling centers that have opened or have room now.",
        "report_number": "Report number",
        "the_person": "The person",
        "note": "Note",
        "keep_open": "Keep this page open or bookmark it: it's the only link to this report.",
        "call_now_plain": "If the person's life is in danger, call Rescue 1122 or Edhi 115 now.",
        "while_you_wait": "While you wait",
        "while_you_wait_text": "Move the person to shade, loosen their clothing, "
                               "and give small sips of water if they are conscious.",
        # "Try again" messages
        "msg_already_accepted": "A center already accepted your report.",
        "msg_closed": "This report is closed.",
        "msg_still_waiting": "Your report is still waiting for a center to answer.",
        "msg_sent_one_more": "Sent to 1 more cooling center.",
        "msg_sent_more": "Sent to {count} more cooling centers.",
        "msg_still_none": "Still no cooling center is available. Call Rescue 1122 or Edhi 115 now.",

        # Too many reports
        "limited_title": "Too many reports",
        "limited_heading": "Too many reports from this network",
        "limited_not_sent": "Your report was <strong>not</strong> sent.",
        "limited_call": "If someone needs help, call now.",
        "limited_explain": "To stop spam, SafeCity accepts only a limited number of reports without an account "
                           "from one network in a short time. Please try again in a few minutes, or {login} "
                           "to report without this limit.",
        "log_in": "log in",
    },
    "ur": {
        "switch_to": "English",
        "switch_lang": "en",
        "dir": "rtl",
        "date_format": "j/n/Y، H:i",

        "rescue": "ریسکیو 1122",
        "edhi": "ایدھی 115",
        "optional": "(اختیاری)",
        "disclaimer": "سیف سٹی مقامی ایمرجنسی سروسز کی جگہ نہیں لیتی، بلکہ ان کے ساتھ مدد کرتی ہے۔",
        "call_now": "ابھی {rescue} یا {edhi} کو فون کریں۔",
        "emergency_title": "ایمرجنسی میں",
        "emergency_text": "اگر گرمی میں کوئی گر جائے یا بہکی بہکی باتیں کرنے لگے تو پہلے مدد کے لیے فون کریں۔ "
                          "انتظار کے دوران اسے سائے میں لے جائیں اور اس کے کپڑے ڈھیلے کر دیں۔",
        "call_rescue": "ریسکیو 1122 کو فون کریں",
        "call_edhi": "ایدھی 115 کو فون کریں",

        "report_title": "ایمرجنسی کی اطلاع دیں",
        "report_also_call": "اگر اس شخص کی جان خطرے میں ہو تو {rescue} یا {edhi} کو بھی فون کریں۔",
        "where": "وہ شخص کہاں ہے؟",
        "map_label": "کراچی کا نقشہ۔ اس شخص کی جگہ پر نشان لگانے کے لیے ٹیپ کریں۔",
        "use_location": "میری لوکیشن استعمال کریں",
        "pin_hint": "نقشے پر وہاں ٹیپ کریں جہاں وہ شخص ہے۔",
        "map_loading": "نقشہ لوڈ ہو رہا ہے…",
        "map_fallback": "اگر نقشہ نظر نہ آئے تو ابھی {rescue} یا {edhi} کو فون کریں۔",
        "send": "اطلاع بھیجیں",
        "js_outside": "یہ جگہ کراچی سے باہر ہے۔ نشان زدہ حد کے اندر ٹیپ کریں۔",
        "js_pin_title": "وہ شخص یہاں ہے",
        "js_pin_placed": "نشان لگ گیا۔ جگہ بدلنے کے لیے دوبارہ ٹیپ کریں۔",
        "js_locating": "آپ کی لوکیشن معلوم کی جا رہی ہے…",
        "js_no_location": "آپ کی لوکیشن نہیں مل سکی۔ اس کے بجائے نقشے پر ٹیپ کریں۔",
        "js_sending": "بھیجی جا رہی ہے…",

        "victim_label": "اس شخص کی حالت کیسی ہے؟",
        "victim_required": "اس شخص کی حالت منتخب کریں۔",
        "note_label": "مزید تفصیل",
        "note_placeholder": "مثلاً بس اسٹاپ پر ایک رکشہ ڈرائیور گر گیا",
        "phone_label": "آپ کا فون نمبر",
        "phone_placeholder": "0300 1234567",
        "phone_help": "تاکہ مدد کرنے والا سینٹر آپ کو واپس فون کر سکے۔ یہ نمبر صرف وہی سینٹر دیکھ سکتے ہیں جن سے مدد مانگی گئی ہے۔",
        "error_phone": "پاکستانی موبائل نمبر لکھیں، جیسے 0300 1234567، یا یہ خانہ خالی چھوڑ دیں۔",
        "error_no_pin": "نقشے پر ٹیپ کریں (یا اپنی لوکیشن استعمال کریں) تاکہ معلوم ہو وہ شخص کہاں ہے۔",
        "error_outside": "نشان کراچی کے اندر ہونا چاہیے۔ نشان زدہ حد کے اندر کسی جگہ ٹیپ کریں۔",

        "received_title": "اطلاع نمبر {number} موصول ہو گئی",
        "sent_at": "بھیجی گئی: {when}",
        "updates": "یہ صفحہ ہر 10 سیکنڈ بعد خود اپ ڈیٹ ہوتا ہے",
        "no_connection": "سیف سٹی سے رابطہ نہیں ہو پا رہا۔ ہر 10 سیکنڈ بعد دوبارہ کوشش ہو رہی ہے؛ یہ صفحہ کھلا رکھیں۔",
        "resolved": "معاملہ نمٹ گیا: {outcome}۔",
        "resolved_detail": "{center} نے یہ اطلاع {when} کو بند کی۔ اطلاع دینے کا شکریہ۔",
        "closed": "یہ اطلاع بند ہو چکی ہے۔",
        "closed_detail": "اگر کسی کو اب بھی مدد کی ضرورت ہو تو {rescue} یا {edhi} کو فون کریں۔",
        "accepted": "مدد آ رہی ہے: {center} نے آپ کی اطلاع قبول کر لی ہے۔",
        "dispatch": "{center} کی ٹیم موقع پر پہنچنے کے لیے روانہ ہو چکی ہے۔",
        "on_site": "{center} اس شخص کو وہاں سنبھالے گا۔ اگر آپ محفوظ طریقے سے ایسا کر سکیں تو اسے وہاں لے جائیں: {address}۔",
        "directions": "راستہ دیکھیں",
        "sent_to_one": "قریب ترین کولنگ سینٹر کو بھیج دی گئی",
        "sent_to_many": "قریب ترین {count} کولنگ سینٹرز کو بھیج دی گئی",
        "km_away": "{km} کلومیٹر دور",
        "waiting": "کسی سینٹر کے قبول کرنے کا انتظار ہے۔ قبول ہوتے ہی یہاں نظر آ جائے گا۔",
        "none_available": "اس وقت کوئی کولنگ سینٹر دستیاب نہیں۔",
        "try_again": "دوبارہ کوشش کریں",
        "try_again_help": "ان دوسرے کولنگ سینٹرز سے پوچھتا ہے جو اب کھل گئے ہیں یا جن میں جگہ ہے۔",
        "report_number": "اطلاع نمبر",
        "the_person": "متاثرہ شخص",
        "note": "تفصیل",
        "keep_open": "یہ صفحہ کھلا رکھیں یا بک مارک کر لیں: اس اطلاع تک پہنچنے کا یہی واحد لنک ہے۔",
        "call_now_plain": "اگر اس شخص کی جان خطرے میں ہو تو ابھی ریسکیو 1122 یا ایدھی 115 کو فون کریں۔",
        "while_you_wait": "انتظار کے دوران",
        "while_you_wait_text": "اس شخص کو سائے میں لے جائیں، اس کے کپڑے ڈھیلے کر دیں، "
                               "اور اگر وہ ہوش میں ہو تو تھوڑا تھوڑا پانی پلائیں۔",
        "msg_already_accepted": "ایک سینٹر آپ کی اطلاع پہلے ہی قبول کر چکا ہے۔",
        "msg_closed": "یہ اطلاع بند ہو چکی ہے۔",
        "msg_still_waiting": "آپ کی اطلاع ابھی کسی سینٹر کے جواب کی منتظر ہے۔",
        "msg_sent_one_more": "ایک اور کولنگ سینٹر کو بھیج دی گئی۔",
        "msg_sent_more": "مزید {count} کولنگ سینٹرز کو بھیج دی گئی۔",
        "msg_still_none": "اب بھی کوئی کولنگ سینٹر دستیاب نہیں۔ ابھی ریسکیو 1122 یا ایدھی 115 کو فون کریں۔",

        "limited_title": "بہت زیادہ اطلاعات",
        "limited_heading": "اس نیٹ ورک سے بہت زیادہ اطلاعات آ چکی ہیں",
        "limited_not_sent": "آپ کی اطلاع <strong>نہیں</strong> بھیجی گئی۔",
        "limited_call": "اگر کسی کو مدد کی ضرورت ہے تو ابھی فون کریں۔",
        "limited_explain": "فضول اور جھوٹی اطلاعات روکنے کے لیے سیف سٹی ایک نیٹ ورک سے تھوڑے وقت میں بغیر اکاؤنٹ "
                           "کے صرف محدود تعداد میں اطلاعات قبول کرتی ہے۔ براہِ کرم چند منٹ بعد دوبارہ کوشش کریں، "
                           "یا اس حد کے بغیر اطلاع دینے کے لیے {login}۔",
        "log_in": "لاگ اِن کریں",
    },
}

# Model choices shown on these pages, by stored value.
VICTIM_STATUS = {
    "en": {"conscious": "Conscious", "unconscious": "Unconscious", "needs_transport": "Needs transport"},
    "ur": {"conscious": "ہوش میں ہے", "unconscious": "بے ہوش ہے", "needs_transport": "لے جانے کے لیے سواری چاہیے"},
}
OUTCOME = {
    "en": {"recovered": "Safe: recovered on site", "hospital": "Taken to hospital",
           "handed_over": "Handed over to Rescue 1122 or Edhi", "not_found": "Person not found"},
    "ur": {"recovered": "محفوظ: موقع پر ہی طبیعت سنبھل گئی", "hospital": "ہسپتال لے جایا گیا",
           "handed_over": "ریسکیو 1122 یا ایدھی کے حوالے کر دیا گیا", "not_found": "وہ شخص نہیں ملا"},
}


def language(request):
    """The page language: "?lang=" if it's one we have, then the cookie, else English."""
    for value in (request.GET.get("lang"), request.COOKIES.get(COOKIE)):
        if value in LANGUAGES:
            return value
    return DEFAULT


def texts(lang):
    """All strings for one language; any key missing in Urdu falls back to English."""
    return {**TEXT["en"], **TEXT.get(lang, {})}


def call_text(template, lang, **values):
    """Fill a sentence's placeholders; {rescue} and {edhi} become tap-to-call links. Returns safe HTML."""
    t = texts(lang)
    links = {
        "rescue": format_html('<a href="tel:1122">{}</a>', t["rescue"]),
        "edhi": format_html('<a href="tel:115">{}</a>', t["edhi"]),
    }
    # The sentence itself is ours (trusted); values from the database are escaped by format_html.
    return format_html(template, **links, **values)


def remember(response, lang, secure=False):
    """Keep the chosen language for the next page (e.g. after Send report). One year, this site only.
    secure=True (on HTTPS) sends it only over HTTPS, like the session and CSRF cookies."""
    response.set_cookie(COOKIE, lang, max_age=365 * 24 * 3600, samesite="Lax", secure=secure)
    return response

