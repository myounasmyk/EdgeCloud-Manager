const ICONS = {
  home: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 11.5 12 4l8 7.5V20a1 1 0 0 1-1 1h-5v-6H10v6H5a1 1 0 0 1-1-1z"/></svg>',
  fields: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 19V8l8-4 8 4v11"/><path d="M4 13h16M9 19v-6m6 6v-6"/></svg>',
  check: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="11" cy="11" r="6"/><path d="m20 20-3.5-3.5"/></svg>',
  history: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 12a8 8 0 1 0 2.3-5.6"/><path d="M4 5v4h4M12 8v5l3 2"/></svg>',
  settings: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="3"/><path d="M12 3v2m0 14v2M3 12h2m14 0h2M5.6 5.6l1.4 1.4m10 10 1.4 1.4m0-12.8-1.4 1.4m-10 10-1.4 1.4"/></svg>',
  water: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 3s6 7 6 11a6 6 0 1 1-12 0c0-4 6-11 6-11z"/></svg>',
  weather: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="4"/><path d="M12 3v2m0 14v2M3 12h2m14 0h2M5.6 5.6l1.4 1.4m10 10 1.4 1.4m0-12.8-1.4 1.4m-10 10-1.4 1.4"/></svg>',
  sick: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M5 19c8 0 14-6 14-14-8 0-14 6-14 14z"/><path d="M5 19c3-4 7-7 12-9"/></svg>',
  above: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="4" y="6" width="16" height="12" rx="2"/><path d="m4 15 4-4 3 3 4-5 5 6"/></svg>',
  farm: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M4 19h16M7 19V9l5-4 5 4v10"/></svg>',
  moisture: '<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 4s5 6 5 9a5 5 0 1 1-10 0c0-3 5-9 5-9z"/></svg>',
};

const I18N = {
  en: {
    app_kicker: "My Farm",
    app_title: "Farm care",
    loading: "Please wait…",
    welcome: "Welcome to My Farm",
    welcome_help: "Check water, weather and crop photos in plain language. Your farm records stay private to your account.",
    demo_btn: "Open the demo farm",
    sign_in: "Sign in",
    sign_up: "Create an account",
    username: "Username",
    password: "Password",
    your_name: "Your name",
    password_help: "Use at least 8 characters.",
    operator_link: "Operator view",
    setup_title: "Set up your farm",
    setup_help: "Add the farm, then add at least one field and crop.",
    farm_name: "Farm name",
    farm_location: "Place",
    field_name: "Field name",
    crop: "Crop",
    save_farm: "Save and continue",
    nav_home: "Home",
    nav_fields: "Fields",
    nav_check: "Check",
    nav_history: "History",
    nav_settings: "Settings",
    sample_note: "Sample data",
    demo_farm: "Demo farm",
    demo_location: "Sample place, not a real farm",
    north_plot: "North plot",
    south_plot: "South plot",
    crop_wheat: "wheat",
    crop_tomato: "tomato",
    no_alerts: "Nothing needs attention right now.",
    alerts: "Needs attention",
    nav_alert: "Open alerts",
    mark_handled: "Mark as done",
    q_water: "Do I need to water?",
    q_weather: "How is the weather?",
    q_sick: "Does this leaf look sick?",
    q_above: "How does the field look from above?",
    q_farm: "How is the farm doing?",
    add_field: "Add field",
    save: "Save",
    remove: "Remove",
    no_reading: "No reading yet",
    moisture: "Soil moisture",
    avg_moisture: "Soil moisture",
    temperature: "Temperature",
    humidity: "Humidity",
    rainfall: "Rain",
    import_csv: "Use a spreadsheet file",
    download_template: "Download a blank sheet",
    take_photo: "Take a photo",
    choose_photo: "Choose a photo",
    sample_photo: "Use a sample photo",
    last_reading: "Use the last saved reading",
    type_reading: "Type a new reading",
    get_answer: "Get the answer",
    choose_field: "Which field?",
    history_empty: "No checks yet.",
    report: "Print or save a report",
    language: "Language",
    units: "Units",
    metric: "Celsius and millimetres",
    imperial: "Fahrenheit and inches",
    sign_out: "Sign out",
    device_help: "A sensor can send readings with the token created here.",
    create_device: "Create a sensor token",
    disease_crops: "The leaf check covers pepper, potato and tomato only. It is a suggestion, not a diagnosis.",
    leaf_unavailable: "The leaf check is only available for pepper, potato and tomato.",
    today: "Today",
    yesterday: "Yesterday",
    above_help: "Use a field photo from above. This is a picture summary, not a field visit.",
    pick_sample: "Choose one sample photo first.",
    need_reading: "Enter the reading first.",
    ran_local: "Checked on this device.",
    ran_online: "Checked online.",
    good: "Looks fine",
    watch: "Keep an eye on this",
    act: "Needs attention",
    water_yes: "The soil looks dry. This field may need water.",
    water_no: "The soil does not look dry from this reading.",
    weather_alert: "The weather reading is hotter or more humid than the limit set for this field.",
    weather_ok: "The weather reading is within the limits set for this field.",
    photo_summary: "This photo summary is not a diagnosis.",
    disease_healthy_suggestion: "The photo check suggests the leaf may be healthy. This is not a diagnosis.",
    disease_problem_suggestion: "The photo check suggests a possible leaf problem. This is not a diagnosis.",
    farm_summary: "This is a summary of the readings that were checked.",
    field_from_above: "This is a picture summary, not a field visit.",
    no_result: "No answer came back.",
    expert: "Please ask an agriculture expert before you act on a leaf result.",
    empty_fields: "Add a field to get started.",
    error_generic: "Something went wrong. Please try again.",
    farm_status: "Farm status",
    status_ok: "All clear",
    status_attention: "Needs attention",
    last_updated: "Last reading",
    fields_count: "Fields",
    alerts_count: "Alerts",
    trend_title: "Soil moisture over time",
    thresholds: "Alert limits",
    moisture_min: "Water if moisture falls below",
    temp_max: "Watch if hotter than",
    humidity_max: "Watch if humidity rises above",
    change_password: "Change password",
    current_password: "Current password",
    new_password: "New password",
    moisture_low: "The soil is drier than the limit set for this field.",
    temp_high: "The temperature is higher than the limit set for this field.",
    humidity_high: "The humidity is higher than the limit set for this field.",
    water_yes_code: "The soil looks dry. This field may need water.",
    choose_method: "How do you want to check?",
    saved: "Saved.",
    imported: "Readings added.",
  },
  ur: {
    app_kicker: "میرا کھیت",
    app_title: "کھیت کی دیکھ بھال",
    loading: "براہ کرم انتظار کریں…",
    welcome: "میرا کھیت میں خوش آمدید",
    welcome_help: "پانی، موسم اور فصل کی تصویر سادہ زبان میں دیکھیں۔ آپ کا ریکارڈ صرف آپ کے کھاتے میں رہتا ہے۔",
    demo_btn: "نمونہ کھیت کھولیں",
    sign_in: "داخل ہوں",
    sign_up: "نیا کھاتہ بنائیں",
    username: "صارف نام",
    password: "پاس ورڈ",
    your_name: "آپ کا نام",
    password_help: "کم از کم ۸ حروف لکھیں۔",
    operator_link: "آپریٹر صفحہ",
    setup_title: "اپنا کھیت سیٹ کریں",
    setup_help: "پہلے کھیت لکھیں، پھر کم از کم ایک قطعہ اور فصل شامل کریں۔",
    farm_name: "کھیت کا نام",
    farm_location: "جگہ",
    field_name: "قطعہ کا نام",
    crop: "فصل",
    save_farm: "محفوظ کریں",
    nav_home: "گھر",
    nav_fields: "قطعات",
    nav_check: "جانچ",
    nav_history: "ریکارڈ",
    nav_settings: "ترتیب",
    sample_note: "نمونہ ڈیٹا",
    demo_farm: "نمونہ کھیت",
    demo_location: "نمونہ جگہ، اصلی کھیت نہیں",
    north_plot: "شمالی قطعہ",
    south_plot: "جنوبی قطعہ",
    crop_wheat: "گندم",
    crop_tomato: "ٹماٹر",
    no_alerts: "ابھی کسی بات کی فکر نہیں۔",
    alerts: "توجہ درکار",
    nav_alert: "کھلے الرٹ",
    mark_handled: "نمٹا دیا",
    q_water: "کیا پانی دینا ہے؟",
    q_weather: "موسم کیسا ہے؟",
    q_sick: "کیا یہ پتہ بیمار لگتا ہے؟",
    q_above: "اوپر سے کھیت کیسا لگتا ہے؟",
    q_farm: "کھیت کیسا چل رہا ہے؟",
    add_field: "قطعہ شامل کریں",
    save: "محفوظ کریں",
    remove: "ہٹائیں",
    no_reading: "ابھی کوئی ریڈنگ نہیں",
    moisture: "مٹی کی نمی",
    avg_moisture: "مٹی کی نمی",
    temperature: "درجہ حرارت",
    humidity: "ہوا میں نمی",
    rainfall: "بارش",
    import_csv: "شیٹ فائل استعمال کریں",
    download_template: "خالی شیٹ اتاریں",
    take_photo: "تصویر لیں",
    choose_photo: "تصویر چنیں",
    sample_photo: "نمونہ تصویر استعمال کریں",
    last_reading: "آخری محفوظ ریڈنگ استعمال کریں",
    type_reading: "نئی ریڈنگ لکھیں",
    get_answer: "جواب دیکھیں",
    choose_field: "کون سا قطعہ؟",
    history_empty: "ابھی کوئی جانچ نہیں۔",
    report: "رپورٹ چھاپیں یا محفوظ کریں",
    language: "زبان",
    units: "اکائیاں",
    metric: "سینٹی گریڈ اور ملی میٹر",
    imperial: "فارن ہائیٹ اور انچ",
    sign_out: "باہر نکلیں",
    device_help: "سینسر یہاں بنائے گئے ٹوکن سے ریڈنگ بھیج سکتا ہے۔",
    create_device: "سینسر ٹوکن بنائیں",
    disease_crops: "پتے کی جانچ صرف مرچ، آلو اور ٹماٹر کے لیے ہے۔ یہ مشورہ ہے، تشخیص نہیں۔",
    leaf_unavailable: "پتے کی جانچ صرف مرچ، آلو اور ٹماٹر کے لیے دستیاب ہے۔",
    today: "آج",
    yesterday: "کل",
    above_help: "اوپر سے کھیت کی تصویر استعمال کریں۔ یہ تصویر کا خلاصہ ہے، کھیت کا دورہ نہیں۔",
    pick_sample: "پہلے ایک نمونہ تصویر چنیں۔",
    need_reading: "پہلے ریڈنگ لکھیں۔",
    ran_local: "جانچ اسی آلے پر ہوئی۔",
    ran_online: "جانچ آن لائن ہوئی۔",
    good: "ٹھیک لگتا ہے",
    watch: "اس پر نظر رکھیں",
    act: "توجہ درکار",
    water_yes: "مٹی خشک لگتی ہے۔ اس قطعے کو پانی چاہیے ہو سکتا ہے۔",
    water_no: "اس ریڈنگ سے مٹی خشک نہیں لگتی۔",
    weather_alert: "موسم اس قطعے کی مقرر حد سے زیادہ گرم یا مرطوب ہے۔",
    weather_ok: "موسم اس قطعے کی مقرر حد کے اندر ہے۔",
    photo_summary: "یہ تصویر کا خلاصہ ہے، تشخیص نہیں۔",
    disease_healthy_suggestion: "تصویر کی جانچ کہتی ہے پتہ صحت مند ہو سکتا ہے۔ یہ تشخیص نہیں۔",
    disease_problem_suggestion: "تصویر کی جانچ پتے میں ممکنہ مسئلہ بتاتی ہے۔ یہ تشخیص نہیں۔",
    farm_summary: "یہ ان ریڈنگز کا خلاصہ ہے جن کی جانچ ہوئی۔",
    field_from_above: "یہ تصویر کا خلاصہ ہے، کھیت کا دورہ نہیں۔",
    no_result: "کوئی جواب نہیں آیا۔",
    expert: "پتے کے نتیجے پر عمل سے پہلے زرعی ماہر سے پوچھیں۔",
    empty_fields: "شروع کرنے کے لیے ایک قطعہ شامل کریں۔",
    error_generic: "کچھ غلط ہو گیا۔ دوبارہ کوشش کریں۔",
    farm_status: "کھیت کی حالت",
    status_ok: "سب ٹھیک",
    status_attention: "توجہ درکار",
    last_updated: "آخری ریڈنگ",
    fields_count: "قطعات",
    alerts_count: "الرٹ",
    trend_title: "وقت کے ساتھ مٹی کی نمی",
    thresholds: "الرٹ کی حدیں",
    moisture_min: "نمی اس سے کم ہو تو پانی",
    temp_max: "اس سے زیادہ گرم ہو تو نظر رکھیں",
    humidity_max: "ہوا کی نمی اس سے زیادہ ہو تو نظر رکھیں",
    change_password: "پاس ورڈ بدلیں",
    current_password: "موجودہ پاس ورڈ",
    new_password: "نیا پاس ورڈ",
    moisture_low: "مٹی اس قطعے کی مقرر حد سے زیادہ خشک ہے۔",
    temp_high: "درجہ حرارت اس قطعے کی مقرر حد سے زیادہ ہے۔",
    humidity_high: "ہوا کی نمی اس قطعے کی مقرر حد سے زیادہ ہے۔",
    choose_method: "جانچ کیسے کرنی ہے؟",
    saved: "محفوظ ہو گیا۔",
    imported: "ریڈنگز شامل ہو گئیں۔",
  },
};

const ERRORS = {
  en: {},
  ur: {
    "Username or password is not correct.": "صارف نام یا پاس ورڈ درست نہیں۔",
    "That username is already taken.": "یہ صارف نام پہلے سے موجود ہے۔",
    "Choose a username with at least 3 characters.": "کم از کم ۳ حروف کا صارف نام لکھیں۔",
    "Choose a password with at least 8 characters.": "کم از کم ۸ حروف کا پاس ورڈ لکھیں۔",
    "Soil moisture should be between 0 and 100%.": "مٹی کی نمی ۰ سے ۱۰۰٪ کے درمیان ہونی چاہیے۔",
    "Humidity should be between 0 and 100%.": "ہوا کی نمی ۰ سے ۱۰۰٪ کے درمیان ہونی چاہیے۔",
    "Temperature should be between -20 and 60 °C.": "درجہ حرارت ۲۰- سے ۶۰ سینٹی گریڈ کے درمیان ہونا چاہیے۔",
    "Rainfall should be between 0 and 500 mm.": "بارش ۰ سے ۵۰۰ ملی میٹر کے درمیان ہونی چاہیے۔",
    "Add a soil moisture reading for this field first.": "پہلے اس قطعے کی مٹی کی نمی لکھیں۔",
    "Add a reading for this field first.": "پہلے اس قطعے کی ریڈنگ لکھیں۔",
    "Take or choose a photo first, or use sample photos for a demonstration.": "پہلے تصویر لیں یا چنیں، یا نمونہ تصویر استعمال کریں۔",
    "The demo farm is only available on this computer.": "نمونہ کھیت صرف اسی کمپیوٹر پر کھل سکتا ہے۔",
    "The leaf check is only available for pepper, potato and tomato.": "پتے کی جانچ صرف مرچ، آلو اور ٹماٹر کے لیے دستیاب ہے۔",
    "Please take a clear photo of a single leaf. This photo does not look like a leaf.": "براہ کرم ایک پتے کی صاف تصویر لیں۔ یہ تصویر پتا نہیں لگتی۔",
    "Sign in required": "پہلے داخل ہوں۔",
  },
};

const state = {
  lang: "en",
  user: null,
  home: null,
  view: "home",
  fieldId: null,
  question: null,
  method: null,
  photoUploadId: null,
  sampleId: null,
  lastAnswer: null,
  demoAvailable: false,
  bannerRaw: "",
  bannerIsError: false,
};

const $ = (id) => document.getElementById(id);
const t = (key) => (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
const icon = (name) => ICONS[name] || "";

function translateError(message) {
  return (ERRORS[state.lang] && ERRORS[state.lang][message]) || message || t("error_generic");
}

function displayName(name) {
  const map = {
    "Demo farm": "demo_farm",
    "Sample location, not a real farm": "demo_location",
    "North plot": "north_plot",
    "South plot": "south_plot",
    wheat: "crop_wheat",
    tomato: "crop_tomato",
  };
  return map[name] ? t(map[name]) : name;
}

function friendlyTime(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const locale = state.lang === "ur" ? "ur-PK" : "en-GB";
  const time = date.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" });
  const startOfDay = (item) => new Date(item.getFullYear(), item.getMonth(), item.getDate()).getTime();
  const today = startOfDay(new Date());
  const day = startOfDay(date);
  const oneDay = 24 * 60 * 60 * 1000;
  if (day === today) return `${t("today")}, ${time}`;
  if (day === today - oneDay) return `${t("yesterday")}, ${time}`;
  return `${date.toLocaleDateString(locale, { day: "numeric", month: "short" })}, ${time}`;
}

function selectedField() {
  const fieldId = state.fieldId;
  return ((state.home && state.home.fields) || []).find((field) => String(field.id) === String(fieldId)) || null;
}

function leafCheckAvailable(field) {
  const crop = ((field && field.crop) || "").trim().toLowerCase();
  if (!crop) return false;
  return ["tomato", "potato", "pepper", "chilli", "chili", "capsicum", "ٹماٹر", "آلو", "مرچ"].some((name) => crop.includes(name));
}

function friendlyPrediction(value) {
  const text = String(value || "").replaceAll("_", " ").replaceAll("  ", " ").trim();
  if (state.lang !== "ur") return text;
  return text
    .replace(/Tomato/gi, "ٹماٹر")
    .replace(/Potato/gi, "آلو")
    .replace(/Pepper bell/gi, "شملہ مرچ")
    .replace(/healthy/gi, "صحت مند")
    .replace(/Late blight/gi, "پچھیتا جھلساؤ")
    .replace(/Bacterial spot/gi, "بیکٹیریل دھبے");
}

function questionLabel(question) {
  return t({ water: "q_water", weather: "q_weather", sick: "q_sick", photo: "q_sick", above: "q_above", farm: "q_farm" }[question] || "q_farm");
}

function units() {
  return (state.user && state.user.units) || "metric";
}

function formatMoisture(reading) {
  if (!reading || reading.moisture_percent == null && reading.moisture == null) return "";
  const pct = reading.moisture_percent != null ? reading.moisture_percent : (reading.moisture <= 1 ? reading.moisture * 100 : reading.moisture);
  return `${Number(pct).toFixed(0)}%`;
}

function formatTemp(value) {
  if (value == null) return "";
  if (units() === "imperial") return `${((Number(value) * 9) / 5 + 32).toFixed(1)} °F`;
  return `${Number(value).toFixed(1)} °C`;
}

function formatRain(value) {
  if (value == null) return "";
  if (units() === "imperial") return `${(Number(value) / 25.4).toFixed(2)} in`;
  return `${Number(value).toFixed(1)} mm`;
}

function latestText(reading) {
  if (!reading) return t("no_reading");
  const bits = [];
  if (reading.moisture != null) bits.push(`${t("moisture")} ${formatMoisture(reading)}`);
  if (reading.temperature != null) bits.push(`${t("temperature")} ${formatTemp(reading.temperature)}`);
  if (reading.humidity != null) bits.push(`${t("humidity")} ${Number(reading.humidity).toFixed(0)}%`);
  if (reading.rainfall != null) bits.push(`${t("rainfall")} ${formatRain(reading.rainfall)}`);
  const text = bits.join(" · ") || t("no_reading");
  if (state.lang !== "ur") return text;
  return text.replaceAll("%", "٪").replaceAll(" mm", " ملی میٹر").replaceAll("°C", "سینٹی گریڈ");
}

function fieldStatus(field) {
  const latest = field.latest;
  const thresholds = field.thresholds || {};
  const waterCodes = new Set(["moisture_low", "water_yes"]);
  const alerts = ((state.home && state.home.alerts) || []).filter((item) => {
    if (item.handled || item.field_id !== field.id) return false;
    if (waterCodes.has(item.code) && latest && latest.moisture != null && Number(latest.moisture) >= Number(thresholds.moisture_min || 0.18)) {
      return false;
    }
    if (item.code === "disease_problem_suggestion" && !leafCheckAvailable(field)) return false;
    return true;
  });
  if (alerts.some((item) => item.level === "act")) return "act";
  if (alerts.length) return "watch";
  if (latest && latest.moisture != null && Number(latest.moisture) < Number(thresholds.moisture_min || 0.18)) return "act";
  return "good";
}

function openAlertCount() {
  return ((state.home && state.home.alerts) || []).filter((item) => !item.handled).length;
}

function setHidden(node, hide) {
  if (!node) return;
  node.classList.toggle("hidden", hide);
  node.hidden = hide;
}

function updateNavAlert() {
  const count = openAlertCount();
  document.querySelectorAll("[data-alert-dot]").forEach((dot) => {
    const show = count > 0;
    setHidden(dot, !show);
    if (show) {
      dot.setAttribute("aria-label", t("nav_alert"));
      dot.removeAttribute("aria-hidden");
    } else {
      dot.setAttribute("aria-hidden", "true");
      dot.removeAttribute("aria-label");
    }
  });
}

function applyLanguage() {
  document.documentElement.lang = state.lang;
  document.body.classList.toggle("urdu", state.lang === "ur");
  $("lang-en").classList.toggle("active", state.lang === "en");
  $("lang-ur").classList.toggle("active", state.lang === "ur");
  document.querySelectorAll("[data-i18n]").forEach((node) => { node.textContent = t(node.dataset.i18n); });
  document.querySelectorAll("[data-icon]").forEach((node) => { node.innerHTML = icon(node.dataset.icon); });
  updateNavAlert();
  if (state.bannerRaw) showBanner(translateError(state.bannerRaw), state.bannerIsError, state.bannerRaw);
  try { localStorage.setItem("farm_lang", state.lang); } catch (err) { /* ignore */ }
}

function showBanner(message, isError, raw) {
  state.bannerRaw = raw || message || "";
  state.bannerIsError = Boolean(isError);
  $("banner").textContent = message || "";
  setHidden($("banner"), !message);
  $("banner").classList.toggle("alert-act", Boolean(isError));
}

function setLoading(on) { setHidden($("loading"), !on); }

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) headers["Content-Type"] = "application/json";
  const response = await fetch(path, { credentials: "same-origin", ...options, headers });
  const text = await response.text();
  let body = {};
  try { body = text ? JSON.parse(text) : {}; } catch (err) { body = { detail: text }; }
  if (!response.ok) {
    const detail = body.detail || t("error_generic");
    const error = new Error(translateError(detail));
    error.raw = detail;
    throw error;
  }
  return body;
}

function showOnly(id) {
  ["auth-screen", "setup-screen", "main-screen"].forEach((name) => setHidden($(name), name !== id));
  setHidden($("tabbar"), id !== "main-screen");
  setHidden($("sidebar"), id !== "main-screen");
  if (id !== "main-screen") updateNavAlert();
}

function fieldOptions(selected) {
  return ((state.home && state.home.fields) || []).map((field) => `<option value="${field.id}" ${String(field.id) === String(selected) ? "selected" : ""}>${displayName(field.name)}</option>`).join("");
}

function renderHome() {
  const home = state.home;
  const alerts = (home.alerts || []).filter((item) => !item.handled);
  const questions = [["water", "q_water"], ["weather", "q_weather"], ["sick", "q_sick"], ["above", "q_above"], ["farm", "q_farm"]];
  $("view-home").innerHTML = `
    ${home.sample_data ? `<p class="sample-tag">${t("sample_note")}</p>` : ""}
    <div class="farm-card">
      <h2>${home.farm ? displayName(home.farm.name) : t("app_title")}</h2>
      <p class="farm-help">${home.farm ? displayName(home.farm.location || "") : ""}</p>
      <div class="summary-grid">
        <div><span class="farm-help">${t("fields_count")}</span><strong>${(home.fields || []).length}</strong></div>
        <div><span class="farm-help">${t("alerts_count")}</span><strong>${alerts.length}</strong></div>
        <div><span class="farm-help">${t("farm_status")}</span><strong>${alerts.length ? t("status_attention") : t("status_ok")}</strong></div>
      </div>
    </div>
    <div class="question-grid">
      ${questions.map(([id, key]) => `<button type="button" class="question-btn" data-question="${id}">${icon(id)}<span>${t(key)}</span></button>`).join("")}
    </div>
    <div class="farm-card">
      <h2>${t("alerts")}</h2>
      ${alerts.length ? alerts.map((alert) => `
        <div class="list-card alert-${alert.level}">
          <p>${displayName((alert.message || "").split(":")[0])}: ${t(alert.code) !== alert.code ? t(alert.code) : t("status_attention")}</p>
          <button type="button" data-handle="${alert.id}">${t("mark_handled")}</button>
        </div>`).join("") : `<p class="farm-help">${t("no_alerts")}</p>`}
    </div>
    <div class="field-grid">
      ${(home.fields || []).map((field) => {
        const status = fieldStatus(field);
        return `<button type="button" class="field-card" data-open-field="${field.id}">
          ${icon("fields")}
          <span>
            <strong>${displayName(field.name)}</strong> · ${displayName(field.crop || "")}<br>
            <span class="status-pill status-${status}">${status === "good" ? t("status_ok") : t("status_attention")}</span><br>
            <small>${latestText(field.latest)}</small><br>
            <small>${field.latest ? `${t("last_updated")}: ${friendlyTime(field.latest.ts)}` : t("no_reading")}</small>
          </span>
        </button>`;
      }).join("")}
    </div>`;
}

function renderFields() {
  const fields = (state.home && state.home.fields) || [];
  $("view-fields").innerHTML = `
    <div class="farm-card stack">
      <h2>${t("add_field")}</h2>
      <label>${t("field_name")}<input id="new-field-name" /></label>
      <label>${t("crop")}<input id="new-field-crop" /></label>
      <button type="button" id="add-field-btn" class="big-btn">${t("add_field")}</button>
    </div>
    ${fields.map((field) => `
      <div class="farm-card stack">
        <label>${t("field_name")}<input data-edit-name="${field.id}" value="${field.name}" /></label>
        <label>${t("crop")}<input data-edit-crop="${field.id}" value="${field.crop || ""}" /></label>
        <h3>${t("thresholds")}</h3>
        <label>${t("moisture_min")} (%)<input data-th-moisture="${field.id}" type="number" min="0" max="100" value="${Math.round((field.thresholds && field.thresholds.moisture_min || 0.18) * 100)}" /></label>
        <label>${t("temp_max")} (°C)<input data-th-temp="${field.id}" type="number" value="${field.thresholds && field.thresholds.temp_max || 35}" /></label>
        <label>${t("humidity_max")} (%)<input data-th-humidity="${field.id}" type="number" min="0" max="100" value="${field.thresholds && field.thresholds.humidity_max || 90}" /></label>
        <div class="row">
          <button type="button" data-save-field="${field.id}">${t("save")}</button>
          <button type="button" class="secondary" data-delete-field="${field.id}">${t("remove")}</button>
        </div>
      </div>`).join("") || `<p class="farm-help">${t("empty_fields")}</p>`}`;
}

function neededInputs() {
  if (state.question === "water") return ["moisture"];
  if (state.question === "weather") return ["temperature", "humidity", "rainfall"];
  if (state.question === "farm") return ["moisture", "temperature", "humidity", "rainfall"];
  return [];
}

function renderCheck() {
  if (!state.question) {
    $("view-check").innerHTML = `<div class="question-grid">${[["water","q_water"],["weather","q_weather"],["sick","q_sick"],["above","q_above"],["farm","q_farm"]].map(([id, key]) => `<button type="button" class="question-btn" data-question="${id}">${icon(id)}<span>${t(key)}</span></button>`).join("")}</div>`;
    return;
  }
  const photo = ["sick", "above"].includes(state.question);
  const field = selectedField();
  const leafBlocked = state.question === "sick" && !leafCheckAvailable(field);
  const methods = photo
    ? [["photo", "take_photo"], ["sample", "sample_photo"]]
    : [["last", "last_reading"], ["type", "type_reading"], ["csv", "import_csv"]];
  if (!state.method) state.method = methods[0][0];
  $("view-check").innerHTML = `
    <div class="farm-card stack">
      <button type="button" class="secondary" id="back-question">${questionLabel(state.question)}</button>
      <label>${t("choose_field")}<select id="check-field">${fieldOptions(state.fieldId)}</select></label>
      ${leafBlocked ? `<p class="farm-help">${t("leaf_unavailable")}</p>` : `<p class="farm-help">${t("choose_method")}</p>
      <div class="method-grid">
        ${methods.map(([id, key]) => `<button type="button" class="method-btn ${state.method === id ? "active" : ""}" data-method="${id}">${t(key)}</button>`).join("")}
      </div>`}
      ${!leafBlocked && photo && state.method === "photo" ? `
        <p class="farm-help">${state.question === "sick" ? t("disease_crops") : t("above_help")}</p>
        <label class="big-btn file-btn">${t("take_photo")}<input id="camera-input" type="file" accept="image/*" capture="environment" /></label>
        <label class="big-btn secondary file-btn">${t("choose_photo")}<input id="photo-input" type="file" accept="image/jpeg,image/png,image/webp" /></label>
        <img id="check-preview" class="preview hidden" alt="" />
      ` : ""}
      ${!leafBlocked && photo && state.method === "sample" ? `<div id="sample-photos" class="method-grid"></div><p class="farm-help">${state.question === "sick" ? t("disease_crops") : t("above_help")}</p>` : ""}
      ${!leafBlocked && !photo && state.method === "type" ? neededInputs().map((key) => {
        const unit = key === "moisture" || key === "humidity" ? "%" : key === "temperature" ? (units() === "imperial" ? "°F" : "°C") : (units() === "imperial" ? "in" : "mm");
        return `<label>${t(key === "rainfall" ? "rainfall" : key)} (${unit})<input id="in-${key}" type="number" step="0.1" /></label>`;
      }).join("") : ""}
      ${!leafBlocked && !photo && state.method === "csv" ? `
        <a href="/api/farm/csv-template">${t("download_template")}</a>
        <label class="big-btn secondary file-btn">${t("import_csv")}<input id="csv-input" type="file" accept=".csv,text/csv" /></label>
      ` : ""}
      ${leafBlocked ? "" : `<button type="button" id="run-check-btn" class="big-btn">${t("get_answer")}</button>`}
      <div id="answer-box"></div>
    </div>`;
  if (!leafBlocked && photo && state.method === "sample") loadSamplePhotos();
  if (state.lastAnswer) showAnswer(state.lastAnswer);
}

async function loadSamplePhotos() {
  const fieldId = $("check-field") ? $("check-field").value : state.fieldId;
  const params = new URLSearchParams({ question: state.question });
  if (fieldId) params.set("field_id", fieldId);
  const body = await api(`/api/farm/samples?${params.toString()}`);
  const box = $("sample-photos");
  if (!box) return;
  if (body.leaf_available === false) {
    box.innerHTML = `<p class="farm-help">${t("leaf_unavailable")}</p>`;
    return;
  }
  box.innerHTML = (body.samples || []).map((sample) => `
    <button type="button" class="method-btn" data-sample="${sample.id}">
      ${sample.preview_url ? `<img class="preview" src="${sample.preview_url}" alt="" />` : ""}
      <span>${friendlyPrediction(sample.label)}</span>
    </button>`).join("");
}

function renderHistory() {
  $("view-history").innerHTML = `<div class="farm-card"><p class="farm-help">${t("loading")}</p></div>`;
  api("/api/farm/history").then((body) => {
    const checks = body.checks || [];
    $("view-history").innerHTML = `
      <div class="farm-card stack">
        <label>${t("choose_field")}<select id="history-field">${fieldOptions(state.fieldId)}</select></label>
        <h2>${t("trend_title")}</h2>
        <div class="trend" id="trend-box"></div>
        <p class="farm-help" id="trend-caption"></p>
        <button type="button" id="open-report-btn">${t("report")}</button>
      </div>
      ${checks.length ? checks.map((item) => `
        <div class="list-card">
          <strong>${questionLabel(item.question)}</strong>
          <p class="farm-help">${friendlyTime(item.ts)} · ${item.ran_on === "CLOUD" ? t("ran_online") : t("ran_local")}</p>
          ${item.sample_data ? `<span class="sample-tag">${t("sample_note")}</span>` : ""}
        </div>`).join("") : `<p class="farm-help">${t("history_empty")}</p>`}`;
    drawTrend();
  }).catch((err) => showBanner(err.message, true, err.raw));
}

async function drawTrend() {
  const fieldId = $("history-field") ? $("history-field").value : state.fieldId;
  if (!fieldId) return;
  const detail = await api(`/api/farm/fields/${fieldId}`);
  const readings = (detail.readings || []).filter((item) => item.moisture != null).slice().reverse();
  const box = $("trend-box");
  if (!box) return;
  const values = readings.map((item) => item.moisture_percent != null ? item.moisture_percent : item.moisture * 100);
  const max = Math.max(...values, 1);
  box.innerHTML = values.map((value) => `<span style="height:${Math.max(8, (value / max) * 88)}px" title="${value}%"></span>`).join("");
  if ($("trend-caption") && values.length) {
    $("trend-caption").innerHTML = `<span>${friendlyTime(readings[0].ts)} · ${values[0].toFixed(0)}%</span><span>${friendlyTime(readings[readings.length - 1].ts)} · ${values[values.length - 1].toFixed(0)}%</span>`;
    $("trend-caption").classList.add("trend-labels");
  }
}

function renderSettings() {
  const user = state.user || {};
  $("view-settings").innerHTML = `
    <div class="farm-card stack">
      <label>${t("your_name")}<input id="profile-name" value="${user.display_name || ""}" /></label>
      <label>${t("language")}<select id="profile-lang"><option value="en">English</option><option value="ur">اردو</option></select></label>
      <label>${t("units")}<select id="profile-units"><option value="metric">${t("metric")}</option><option value="imperial">${t("imperial")}</option></select></label>
      <button type="button" id="save-profile-btn" class="big-btn">${t("save")}</button>
      <h2>${t("change_password")}</h2>
      <label>${t("current_password")}<input id="current-password" type="password" /></label>
      <label>${t("new_password")}<input id="new-password" type="password" /></label>
      <button type="button" id="change-password-btn">${t("change_password")}</button>
      <p class="farm-help">${t("device_help")}</p>
      <label>${t("choose_field")}<select id="device-field">${fieldOptions(state.fieldId)}</select></label>
      <button type="button" id="create-device-btn">${t("create_device")}</button>
      <p id="device-token" class="farm-help"></p>
      <button type="button" id="logout-btn" class="secondary">${t("sign_out")}</button>
    </div>`;
  $("profile-lang").value = user.language || state.lang;
  $("profile-units").value = user.units || "metric";
}

function showView(name) {
  state.view = name;
  ["home", "fields", "check", "history", "settings"].forEach((view) => setHidden($(`view-${view}`), view !== name));
  document.querySelectorAll("#tabbar button, .side-nav button").forEach((button) => button.classList.toggle("active", button.dataset.view === name));
  updateNavAlert();
  if (name === "home") renderHome();
  if (name === "fields") renderFields();
  if (name === "check") renderCheck();
  if (name === "history") renderHistory();
  if (name === "settings") renderSettings();
}

async function refreshHome() {
  state.home = await api("/api/farm/home");
  if (!state.fieldId && state.home.fields && state.home.fields[0]) state.fieldId = state.home.fields[0].id;
  updateNavAlert();
}

async function enterApp(payload) {
  state.user = payload.user;
  try {
    const saved = localStorage.getItem("farm_lang");
    if (saved === "ur" || saved === "en") state.lang = saved;
    else if (payload.user && payload.user.language) state.lang = payload.user.language;
  } catch (err) {
    if (payload.user && payload.user.language) state.lang = payload.user.language;
  }
  applyLanguage();
  if (payload.needs_setup) { showOnly("setup-screen"); return; }
  await refreshHome();
  showOnly("main-screen");
  showView("home");
}

function showAnswer(result) {
  state.lastAnswer = result;
  const advice = result.advice || {};
  const facts = advice.facts || {};
  const items = [];
  if (facts.mean_moisture_m3m3 != null) {
    const moistureText = formatMoisture({ moisture: Number(facts.mean_moisture_m3m3) });
    items.push(`${t("avg_moisture")}: ${state.lang === "ur" ? moistureText.replace("%", "٪") : moistureText}`);
  }
  if (facts.mean_c != null) items.push(`${t("temperature")}: ${formatTemp(facts.mean_c)}`);
  if (facts.mean_humidity_pct != null) items.push(`${t("humidity")}: ${Number(facts.mean_humidity_pct).toFixed(0)}%`);
  if (facts.rain_mm_sum != null) items.push(`${t("rainfall")}: ${formatRain(facts.rain_mm_sum)}`);
  if (facts.prediction) items.push(friendlyPrediction(facts.prediction));
  if (facts.vegetation_coverage_pct != null) items.push(`${facts.vegetation_coverage_pct}%`);
  const disease = (advice.code || "").startsWith("disease") || advice.code === "photo_summary";
  $("answer-box").innerHTML = `
    <div class="answer-card ${advice.level || "watch"}">
      <p class="level">${t(advice.level || "watch")}</p>
      <p>${t(advice.code || "no_result")}</p>
      ${disease ? `<p>${t("expert")}</p>` : ""}
      <ul>${items.map((item) => `<li>${item}</li>`).join("")}</ul>
      ${result.sample_data ? `<p class="sample-tag">${t("sample_note")}</p>` : ""}
      <p class="farm-help">${result.ran_on === "CLOUD" ? t("ran_online") : t("ran_local")}</p>
    </div>`;
}

function typedValue(key) {
  const input = $(`in-${key}`);
  if (!input || input.value === "") return null;
  let value = Number(input.value);
  if (key === "temperature" && units() === "imperial") value = ((value - 32) * 5) / 9;
  if (key === "rainfall" && units() === "imperial") value = value * 25.4;
  return value;
}

async function uploadPhoto(file) {
  const form = new FormData();
  form.append("field_id", $("check-field").value);
  form.append("question", state.question);
  form.append("file", file);
  const uploaded = await api("/api/farm/photos", { method: "POST", body: form });
  state.photoUploadId = uploaded.upload_id;
  state.sampleId = null;
  const preview = $("check-preview");
  preview.src = URL.createObjectURL(file);
  setHidden(preview, false);
}

function bind() {
  $("lang-en").addEventListener("click", () => { state.lang = "en"; applyLanguage(); if (state.user) showView(state.view); });
  $("lang-ur").addEventListener("click", () => { state.lang = "ur"; applyLanguage(); if (state.user) showView(state.view); });
  $("show-login-btn").addEventListener("click", () => { setHidden($("login-form"), false); setHidden($("signup-form"), true); });
  $("show-signup-btn").addEventListener("click", () => { setHidden($("signup-form"), false); setHidden($("login-form"), true); });
  $("demo-btn").addEventListener("click", async () => {
    setLoading(true);
    try { await enterApp(await api("/api/auth/demo", { method: "POST", body: "{}" })); }
    catch (err) { $("auth-message").textContent = err.message; }
    finally { setLoading(false); }
  });
  $("login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try { await enterApp(await api("/api/auth/login", { method: "POST", body: JSON.stringify({ username: $("login-username").value, password: $("login-password").value }) })); }
    catch (err) { $("auth-message").textContent = err.message; }
  });
  $("signup-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await enterApp(await api("/api/auth/signup", { method: "POST", body: JSON.stringify({
        username: $("signup-username").value, password: $("signup-password").value, display_name: $("signup-name").value,
      }) }));
    } catch (err) { $("auth-message").textContent = err.message; }
  });
  $("setup-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    try {
      await api("/api/farm", { method: "POST", body: JSON.stringify({ name: $("setup-farm-name").value, location: $("setup-farm-location").value }) });
      await api("/api/farm/fields", { method: "POST", body: JSON.stringify({ name: $("setup-field-name").value, crop: $("setup-crop").value }) });
      await enterApp({ user: state.user, needs_setup: false });
    } catch (err) { $("setup-message").textContent = err.message; }
  });
  document.body.addEventListener("change", (event) => {
    if (event.target.id === "check-field") {
      state.fieldId = Number(event.target.value);
      state.sampleId = null;
      state.photoUploadId = null;
      state.lastAnswer = null;
      renderCheck();
    }
  });
  document.body.addEventListener("click", async (event) => {
    const viewBtn = event.target.closest("[data-view]");
    const question = event.target.closest("[data-question]");
    const method = event.target.closest("[data-method]");
    const sample = event.target.closest("[data-sample]");
    try {
      if (viewBtn) {
        if (viewBtn.dataset.view === "check") { state.question = null; state.method = null; state.lastAnswer = null; }
        showView(viewBtn.dataset.view);
      }
      if (question) { state.question = question.dataset.question; state.method = null; state.photoUploadId = null; state.sampleId = null; state.lastAnswer = null; showView("check"); }
      if (method) { state.method = method.dataset.method; state.lastAnswer = null; showBanner(""); renderCheck(); }
      if (sample) {
        state.sampleId = sample.dataset.sample;
        state.photoUploadId = null;
        document.querySelectorAll("[data-sample]").forEach((button) => button.classList.toggle("active", button.dataset.sample === state.sampleId));
      }
      if (event.target.id === "back-question") { state.question = null; state.method = null; renderCheck(); }
      if (event.target.closest("[data-handle]")) {
        await api(`/api/farm/alerts/${event.target.closest("[data-handle]").dataset.handle}/handled`, { method: "POST", body: "{}" });
        await refreshHome(); renderHome();
      }
      if (event.target.closest("[data-open-field]")) { state.fieldId = event.target.closest("[data-open-field]").dataset.openField; state.question = "water"; showView("check"); }
      if (event.target.id === "add-field-btn") {
        await api("/api/farm/fields", { method: "POST", body: JSON.stringify({ name: $("new-field-name").value, crop: $("new-field-crop").value }) });
        await refreshHome(); renderFields();
      }
      const saveField = event.target.closest("[data-save-field]");
      if (saveField) {
        const id = saveField.dataset.saveField;
        await api(`/api/farm/fields/${id}`, { method: "POST", body: JSON.stringify({
          name: document.querySelector(`[data-edit-name="${id}"]`).value,
          crop: document.querySelector(`[data-edit-crop="${id}"]`).value,
        }) });
        await api(`/api/farm/fields/${id}/thresholds`, { method: "POST", body: JSON.stringify({
          moisture_min: Number(document.querySelector(`[data-th-moisture="${id}"]`).value) / 100,
          temp_max: Number(document.querySelector(`[data-th-temp="${id}"]`).value),
          humidity_max: Number(document.querySelector(`[data-th-humidity="${id}"]`).value),
        }) });
        await refreshHome(); renderFields(); showBanner(t("saved"));
      }
      if (event.target.closest("[data-delete-field]")) {
        await api(`/api/farm/fields/${event.target.closest("[data-delete-field]").dataset.deleteField}/delete`, { method: "POST", body: "{}" });
        await refreshHome(); renderFields();
      }
      if (event.target.id === "run-check-btn") {
        setLoading(true);
        if (state.method === "type") {
          const payload = {
            field_id: Number($("check-field").value),
            moisture: typedValue("moisture"),
            temperature: typedValue("temperature"),
            humidity: typedValue("humidity"),
            rainfall: typedValue("rainfall"),
          };
          if ([payload.moisture, payload.temperature, payload.humidity, payload.rainfall].every((value) => value == null)) {
            throw new Error(t("need_reading"));
          }
          await api("/api/farm/readings", { method: "POST", body: JSON.stringify(payload) });
        }
        if (state.method === "sample" && !state.sampleId) throw new Error(t("pick_sample"));
        const result = await api("/api/farm/checks", { method: "POST", body: JSON.stringify({
          field_id: Number($("check-field").value),
          question: state.question,
          upload_id: state.photoUploadId,
          sample_id: state.sampleId,
          use_sample: state.method === "sample",
          latest_only: state.method === "last" || state.method === "type",
        }) });
        showAnswer(result);
        await refreshHome();
        setLoading(false);
      }
      if (event.target.id === "open-report-btn") window.open(`/api/farm/fields/${$("history-field").value}/report`, "_blank");
      if (event.target.id === "save-profile-btn") {
        const saved = await api("/api/farm/profile", { method: "POST", body: JSON.stringify({
          display_name: $("profile-name").value, language: $("profile-lang").value, units: $("profile-units").value,
        }) });
        state.user = saved.user; state.lang = saved.user.language; applyLanguage(); renderSettings();
      }
      if (event.target.id === "change-password-btn") {
        await api("/api/auth/password", { method: "POST", body: JSON.stringify({ current_password: $("current-password").value, new_password: $("new-password").value }) });
        showBanner(t("saved"));
      }
      if (event.target.id === "create-device-btn") {
        const device = await api("/api/farm/devices", { method: "POST", body: JSON.stringify({ field_id: Number($("device-field").value), name: "Sensor" }) });
        $("device-token").textContent = device.token;
      }
      if (event.target.id === "logout-btn") {
        await api("/api/auth/logout", { method: "POST", body: "{}" });
        state.user = null; state.home = null; updateNavAlert(); showOnly("auth-screen");
      }
    } catch (err) {
      setLoading(false);
      showBanner(err.message, true, err.raw);
    }
  });
  document.body.addEventListener("change", async (event) => {
    try {
      if ((event.target.id === "camera-input" || event.target.id === "photo-input") && event.target.files[0]) await uploadPhoto(event.target.files[0]);
      if (event.target.id === "csv-input" && event.target.files[0]) {
        const form = new FormData();
        form.append("field_id", $("check-field").value);
        form.append("file", event.target.files[0]);
        await api("/api/farm/readings/import", { method: "POST", body: form });
        showBanner(t("imported"));
      }
      if (event.target.id === "history-field") { state.fieldId = event.target.value; drawTrend(); }
      if (event.target.id === "check-field") state.fieldId = event.target.value;
    } catch (err) { showBanner(err.message, true, err.raw); }
  });
}

async function boot() {
  try {
    const saved = localStorage.getItem("farm_lang");
    if (saved === "ur" || saved === "en") state.lang = saved;
  } catch (err) { /* ignore */ }
  applyLanguage();
  bind();
  try {
    const options = await fetch("/api/auth/options").then((response) => response.json());
    state.demoAvailable = Boolean(options.demo_available);
  } catch (err) { state.demoAvailable = false; }
  setHidden($("demo-btn"), !state.demoAvailable);
  updateNavAlert();
  try { await enterApp(await api("/api/auth/me")); }
  catch (err) { showOnly("auth-screen"); }
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
}

boot();
