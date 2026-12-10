# Cartoon Shorts Kit — 20x Parallel GitHub Actions Render Farm 🎬

مستودع إنتاج الفيديوهات الكرتونية القصيرة (`1080×1920` عمودي، `24 fps`) بأسلوب **Rick's Clips** (شخصيات 2D مرسومة باليد تواجه الكاميرا وتُلقي ظلالاً حقيقية داخل عالم 3D مُضاء بـ **Blender 5.3 Cycles**)، مُجهَّز بالكامل للعمل على **Linux عبر 20 جهاز متوازٍ في GitHub Actions** مع دعم الإشراف الآلي بواسطة **Muse Agent** و **Claude Code**.

---

## ✨ ماذا يقدّم هذا المستودع؟

1. **توافق كامل مع Linux بدون تعديل يدوي (`ci/linux_compat.py`):**
   - تحويل كافة مسارات ويندوز (`C:\cartoon-kit` و `C:/Windows/Fonts`) تلقائياً وربط الخطوط ببدائلها الحرة عبر `fontconfig`.
   - اكتشاف تلقائي لكروت الشاشة في Blender Cycles (`OPTIX` / `CUDA` / `HIP` / `ONEAPI`) مع التحوّل السلس إلى `CPU` على أجهزة GitHub Actions القياسية دون المساس بقفل منع الرعشة (Flicker Lock).
   - دعم Linux لأداة المراقبة `watchdog.py` واستدعاءات رسم الوجوه `paint_faces`.
2. **مزرعة رندر متوازية من 20 جهاز (`.github/workflows/render-20x.yml`):**
   - **المرحلة 1 (`prepare` - جهاز واحد):** تجهيز وتخزين **Blender 5.3** وحزم Python وخامات **Poly Haven CC0** وبناء كاش المشهد والوجوه مرة واحدة فقط مع فحص سريع للأخطاء (Fail-Fast).
   - **المرحلة 2 (`render_shard` - حتى 20 جهاز بالتوازي):** تقسيم الإطارات بالتساوي عبر `ci/plan_shards.py` بحيث يرندر كل جهاز حصته بالتوازي في نفس اللحظة.
   - **المرحلة 3 (`merge_and_gate` - جهاز واحد):** دمج الإطارات، إنتاج ملف الفيديو `.mp4`، إنشاء لوحة المعاينة البصرية `contact_sheet.png`، وتشغيل جميع بوابات الجودة (`freezedetect`, `shimmer.py`, `motion_check.py`) وإصدار تقرير `build_report.json` جاهز لـ **Muse Agent**.
3. **تجميع الفيديو النهائي والصوت (`.github/workflows/assemble-reel.yml`):**
   - دمج جميع المقاطع المعتمدة بدقة `1080×1920` (`24 fps`) + نسخة خفيفة للجوال `720×1280`، مع موازنة الصوت التلقائية (التعليق الصوتي `-14 LUFS` والموسيقى الخلفية `-31 LUFS`).
4. **اختبار تلقائي جاهز من أول رفعة (`.github/workflows/smoke-test.yml`):**
   - يفحص صحة جميع ملفات Python (أكثر من 140 ملف) ويرندر مشهد اختبار حقيقي بـ Blender 5.3 Cycles (`ci/smoke_scene.py`) عبر عدة أجهزة متوازية ويتحقق من كل بوابات الجودة.

---

## 📁 هيكل المستودع (Repository Layout)

```text
.
├── AGENTS.md                              # الدليل التشغيلي الكامل لـ Muse Agent للإشراف على البناء والرندر
├── CLAUDE.md                              # نقطة الدخول السريعة للوكلاء (Claude Code / Muse Agent)
├── .claude/skills/rick-style-short/       # المهارة الكاملة (SKILL.md) + المراجع الخمسة (references/)
├── .github/workflows/
│   ├── smoke-test.yml                     # فحص تلقائي + رندر تجريبي متعدد الأجهزة بـ Blender 5.3
│   ├── render-20x.yml                     # مزرعة الرندر المتوازية (حتى 20 جهاز في نفس الوقت)
│   └── assemble-reel.yml                  # تجميع المقاطع النهائية + مزج الصوت + نسخة الجوال
├── ci/
│   ├── arabic_captions.py                 # حرق كابشن عربي بأسلوب Rick (١-٢ كلمة بيضاء عريضة بحدود سوداء عند 71.7% من الارتفاع)
│   ├── install_blender.sh                 # تثبيت وتخزين Blender 5.3 Linux x64 وحزم Python + دعم تشكيل العربية
│   ├── setup_runner.sh                    # تجهيز الخطوط (بما فيها Noto Sans Arabic Bold) و ffmpeg وتطبيق التوافق مع Linux
│   ├── linux_compat.py                    # معالجة المسارات والخطوط و Cycles GPU/CPU و watchdog
│   ├── plan_shards.py                     # تقسيم الإطارات تلقائياً على 1..20 جهاز
│   ├── run_gates.py                       # دمج الإطارات + ترميز MP4 + كابشن اختياري + فحص الجودة + تقرير JSON لـ Muse Agent
│   └── smoke_scene.py                     # مشهد اختبار حقيقي متكامل يعمل فوراً بدون ملفات خارجية
├── scripts/polyhaven.py                   # أداة البحث وتحميل خامات وسماوات ومجسمات Poly Haven (CC0)
├── kit/                                   # أكواد الحزمة + دعم العربية (arabic_util.py, words.py عربي, lipsync.py عربي)
└── docs/                                  # ملفات البحث والنظام الأصلية (PDF + START_HERE.md)
```

---

## 🇸🇦 دعم المحتوى العربي بالكامل (كابشن + مزامنة شفاه + صوت + لافتات 3D)

تم تطوير الحزمة لدعم صناعة الفيديوهات القصيرة **باللغة العربية** من الألف إلى الياء:
1. **كابشن عربي محروق بأسلوب Rick's Clips (`ci/arabic_captions.py`):**
   - يعرض **كلمة إلى كلمتين** باللون الأبيض العريض (`Noto Sans Arabic Bold`) مع إطار حبر أسود سميك (`#141018`) وظل خفيف في منتصف الشاشة عند ارتفاع `~71.7%`.
   - يدمج حروف الجر والكلمات القصيرة تلقائياً مع الكلمة التالية (مثل `"في السوق"`, `"من الملح"`, `"ما حدش"`) حتى لا تومض كلمة قصيرة وحدها.
   - يدعم التشكيل وربط الحروف العربية واتجاه RTL بالكامل عبر `libass` (HarfBuzz + FriBidi) مع بديل تلقائي عبر `arabic-reshaper` + `python-bidi`.
2. **توقيت الكلمات العربية تلقائياً من التعليق الصوتي (`kit/cartoon-daily/tools/words.py`):**
   - يكتشف النص العربي في `script.txt` تلقائياً (`language="ar"`) ويطابق توقيت كل كلمة عبر `faster-whisper` مع الحفاظ على النص العربي الأصلي والتشكيل داخل `words.json`.
3. **مزامنة حركة الشفاه مع الحروف العربية (`rig/lipsync.py`):**
   - إغلاق الشفاه مع **`م / ب`**، ملامسة الأسنان للشفة مع **`ف`**، فتح الفم مع **`ا / آ / أ / ع / الفتحة`**، ضم الشفاه مع **`و / الضمة`**، والابتسامة العريضة مع **`ي / الكسرة`**، مع تقسيم تلقائي للكلمات العربية غير المشكولة.
4. **رسم اللافتات العربية داخل عالم 3D (`kit/rick-match/arabic_util.py`):**
   - دالة جاهزة `shape_arabic(...)` و `arabic_font(...)` لرسم نصوص عربية متصلة وسليمة على اللافتات الخشبية واللوحات داخل مشاهد Blender.

---

## 🚀 طريقة التشغيل خطوة بخطوة

### 1. تجربة المزرعة فوراً (اختبار الـ 20 جهاز)
بعد رفع المستودع إلى GitHub:
1. افتح تبويب **Actions** في المستودع.
2. اختر **`Render Short Section (20x Parallel Farm)`** واضغط **Run workflow**.
3. اترك القيم الافتراضية (`story = smoke`, `script = ci/smoke_scene.py`, `frames = 1-40`, `shards = 20`) واضغط تشغيل.
4. خلال دقائق ستجد في المخرجات (Artifacts) ملف **`r1p_smoke_v1-review`** الصغير (~2 ميجا) ويحتوي على:
   - `r1p_smoke_v1.mp4` (الفيديو)
   - `contact_sheet.png` (صورة واحدة تعرض لقطات المقطع مرقّمة للمراجعة السريعة من الجوال)
   - `build_report.json` و `SUMMARY.md` (تقرير بوابات الجودة لـ **Muse Agent**)

### 2. العمل مع Muse Agent لبناء قصة جديدة
وجّه **Muse Agent** لقراءة ملف **[`AGENTS.md`](./AGENTS.md)** و **[`.claude/skills/rick-style-short/SKILL.md`](./.claude/skills/rick-style-short/SKILL.md)**:
- ينشئ الوكيل مجلد القصة الجديدة داخل `kit/rick-match/stories/02-<story-slug>/`.
- يطلق الرندر على 20 جهاز عبر `render-20x.yml` بمعاينة سريعة (`pct=40`, `samples=8`, `shards=20`).
- يحمّل حزمة المراجعة الخفيفة `<clip_name>-review` ويقرأ `build_report.json` و `contact_sheet.png` لمعالجة أي ملاحظة برقم إصدار جديد (`_v2`, `_v3`).
- بعد اعتماد جميع المقاطع، يشغّل `assemble-reel.yml` لإخراج النسخة النهائية الكاملة `1080×1920` ونسخة الجوال `720×1280`.

---

## 📜 الرخص والحقوق (Credits & Licences)

راجع ملف [`.claude/skills/rick-style-short/CREDITS.md`](./.claude/skills/rick-style-short/CREDITS.md):
- الخامات والسماوات والمجسمات من [Poly Haven](https://polyhaven.com) برخصة **CC0** (تُحمّل تلقائياً وتُحفظ في كاش GitHub Actions).
- المؤثرات الصوتية من [Freesound](https://freesound.org) (تحقق من ذكر المصدر لأصوات **CC BY** في وصف الفيديو).
- يُنصح بإبقاء المستودع **خاصاً (Private)** لحماية ملفات مشروعك وقصصك الخاصة.
