# سجل تنفيذ الشريحة A — 2026-12-04

**الحالة:** `IMPLEMENTED — VERIFIED — AWAITING PUSH APPROVAL`
**الفرع:** `release/pilot-sprint1-task2-metadata-fix`
**المرجع:** `governance/OWNER-DECISION-INSTRUMENT-2026-12-04.md` (التوقيع) + `governance/OWNER-DECISION-RECORD-2026-12-04-ADDENDUM-1.md` (التوصيات)
**تصريح المالك:** «دفع الصك وأصرّح بالشريحة A» — جلسة العمل 2026-12-04.

---

## 1. النطاق المصرّح به

الشريحة A كما عُرضت على المالك قبل التصريح:

| # | البند | النوع |
|---|---|---|
| A-1 | `X-DP-02` — منع تسجيل الحضور على جلسة مستقبلية | حارس خادمي + واجهة + اختبارات |
| A-2 | `X-DP-06` بند 3 — شاشة `Not Found` للمصادق | توجيه واجهة فقط |
| A-3 | `X-DP-06` بند 4 — رابط `Operational Forms` في التنقل | واجهة فقط |

**ما لم يصرّح به:** `X-DP-06` البنود 1 و2 و5 و6 (رأس ولي الأمر، توحيد التسميات، إزالة خطوة Finance، بيانات الاختبار)، و`X-DP-08` Phase-0 Discovery، وأي كود Finance أو كتب أو جدولة. هذه تبقى خارج التنفيذ.

---

## 2. ما نُفّذ

### A-1 — `X-DP-02`: منع المستقبل

- **الخادم (مصدر الحقيقة):** أُضيفت Invariant 6 إلى `_AttendanceRecordValidator` في `backend/app/application/attendance/handlers.py`: يُرفض تسجيل الحضور إذا كان `session.starts_at.date() > date.today()`، برمز `INVALID_STATE` (HTTP 422) ورسالة «Attendance cannot be recorded for a session in the future». المقارنة **باليوم التقويمي** في منطقة الخادم المحلية، لا بالدقيقة: جلسة اليوم تُقبل حتى لو كان وقتها لاحقاً (السلوك المطلوب: التسجيل أثناء سير الحصة).
- **التغطية:** الحارس في الـValidator المشترك، فيسري على `POST /attendance` و`POST /sessions/{id}/attendance` معاً. حُدّثت تعليقات `attendance.py` و`commands.py` لتعكس ستّ invariants.
- **الواجهة:** `frontend/src/api/sessionTime.ts` أضاف `isFutureSession(session, now?)` (مقارنة `sessionDay` بيوم محلي)، و`AttendanceWorkspace.tsx`:
  - يعرض تنبيهاً `alert-warning` عندما تكون الجلسة مستقبلية.
  - يعطّل أزرار الحالة و«Mark all remaining» و«Save register».
  - يحرس `save()` محلياً برسالة صريحة قبل أي طلب.
- **ما لم يتغيّر:** `ABSENT` و`EXCUSED` كما هما (غير مستهلكين)؛ `SD-017` يبقى مفتوحاً؛ لا تغيير في حدّ الـ100 ولا فلتر خادمي للجلسات.

### A-2 — `X-DP-06` بند 3: المسار المجهول

- أُضيف `frontend/src/screens/NotFound.tsx`: شاشة صادقة تعرض المسار المطلوب ورابطاً إلى `/dashboard`.
- `frontend/src/App.tsx`: أُضيف `<Route path="*" element={<NotFound />} />` داخل التخطيط المحمي (داخل `AppShell`)، فيبقى التنقل متاحاً. غير المصادق يمرّ عبر `RequireAuth` إلى `/login` أولاً.
- **الأثر:** رابط مكسور لم يعد يبدو كأنه نجح بالتحويل الصامت إلى لوحة التحكم.

### A-3 — `X-DP-06` بند 4: Operational Forms

- `frontend/src/components/AppShell.tsx`: أُضيف رابط `Operational Forms` في قسم «Paper» بصلاحية `operational_form.view` (الصلاحية المزروعة والمُنفَّذة خادمياً فعلاً؛ لم تُخترع صلاحية).
- **الأثر:** المسارات الموجودة (`/operational-forms`…) صارت قابلة للوصول من التنقل بدل أن تكون مدفونة.

---

## 3. الأدلة

| البوابة | الأمر | النتيجة |
|---|---|---|
| Frontend — كامل السويت | `npm test` | **956 passed / 62 files** |
| Frontend — أنواع | `npm run typecheck` (`tsc -b --noEmit`) | **exit 0** |
| Backend — الحضور المركّز | `pytest tests/api/business/test_attendance_api.py test_attendance_bulk_api.py test_attendance_actor_rbac.py -q` | **63 passed** |

**ما لم يُشغّل:** السويت الخلفي الكامل (4878) لم يُعد تشغيله في هذه الشريحة؛ التغيير الخلفي محصور في `_AttendanceRecordValidator` وتغطيته، والاختبارات الثلاثة المذكورة هي التي تلمسه. لا ادعاء لبوابة كاملة.

**بيئة الاختبار:** اختبارات الحضور تستخدم SQLite المؤقت الخاص بالوحدة (لا تلمس `edunova` الحيّ ولا `edunova_test`). لم يُشغّل Alembic، ولم تُنشأ migration، ولم تُلمس قاعدة بيانات حيّة.

---

## 4. الاختبارات المضافة

| الملف | الاختبار |
|---|---|
| `backend/tests/api/business/test_attendance_api.py` | `test_future_session_422` — جلسة الغد تُرفض 422 |
| `backend/tests/api/business/test_attendance_api.py` | `test_session_later_today_is_recordable` — جلسة 23:59 اليوم تُقبل 201 |
| `backend/tests/api/business/test_attendance_bulk_api.py` | `test_future_session_writes_nothing` — الدفعة المستقبلية 422 ولا صف مكتوب |
| `frontend/src/api/sessionTime.test.ts` | خمس حالات لـ`isFutureSession`/`sessionDay` |
| `frontend/src/screens/AttendanceWorkspace.test.tsx` | جلسة مستقبلية: تنبيه + تعطيل + صفر POST |
| `frontend/src/components/AppShell.test.tsx` | ظهور/اختفاء رابط Operational Forms حسب الصلاحية |
| `frontend/src/App.routing.test.tsx` | مسار مجهول: `Not Found` للمصادق، و`/login` لغير المصادق |

---

## 5. ما لا يصرّح به هذا السجل

- لا `X-DP-06` البنود 1/2/5/6، ولا `X-DP-08`، ولا `BCMP-013`.
- لا `PaymentRecordedConsumer`، ولا Finance v1.2، ولا `GroupPriceSet`، ولا بيع كتب.
- لا `TD-07-A G2`، ولا payroll، ولا صلاحيات جديدة، ولا schema، ولا migration.
- لا ratification للأسئلة الثمانية لـ`F-DP-03`، ولا `PQ-2`/`PQ-3`/`PQ-9`، ولا `UVR`.

---

## 6. الحالة

`IMPLEMENTED — VERIFIED — AWAITING PUSH APPROVAL`.

الالتزامات محلية ولم تُدفع بعد. لا يُعدّ هذا السجل تصريحاً بأي شريحة تالية.

---

**النهاية. `IMPLEMENTED — AWAITING PUSH APPROVAL` — لا تصريح ضمني بالشريحة B أو بأي بند غير مذكور.**
