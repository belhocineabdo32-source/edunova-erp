# Finance — ملف إغلاق النقائص المتبقية (2026-12-05)

**الحالة:** `GOVERNANCE CLOSURE DOSSIER — DOCUMENTATION ONLY — NO CODE / SCHEMA / API / DATA / DEPLOYMENT`
**التاريخ:** 2026-12-05
**الأساس:** تعليم المالك في الجلسة:

> **«أعطيت تصريح في حدود التوثيق والحوكمة لإكمال هذه النقائص بصفة خبير في fullstack developer.»**

**النطاق (سبعة بنود):** `S6` / `PaymentRecordedConsumer` · `TD-07-A G2` · `GroupPriceSet` · `LedgerEntry` · `CashSession` · `PaymentRequest` · بوابة الإنتاج.

**ما لا يفعله هذا الملف:** لا ينفّذ كوداً ولا schema ولا migration ولا API ولا صلاحية ولا بيانات؛ لا يفعّل `PaymentRecordedConsumer`؛ لا يصادق على `TD-07-A G2`؛ لا يوقّع بدل المالك أو المجلس؛ لا ينفّذ بوابة الإنتاج؛ لا يعدّل `ADR-035`/`ADR-049`/`ADR-050`/`R1.6`/`DOMAIN_EVENT_CATALOG` ولا أي سجل سابق (كل التعديلات هنا إضافات مؤرَّخة).

---

## 1. قاعدة التصنيف

«إكمال نقص» ضمن التوثيق والحوكمة لا يعني تنفيذ الكود. كل بند هنا يُغلق بواحد من ثلاثة أنواع، ولا رابع:

| النوع | المعنى | ما يُغلق البند |
|---|---|---|
| `CLOSED — BY EXISTING DECISION` | قرار قائم (سحب/رفض/استبدال) نافذ، والبند ليس نقصاً بل بنداً مسحوباً أو مُستبدلاً | إحالته إلى قراره النافذ بدليل من الشجرة |
| `DEFINED — NOT EXECUTED` | البوابة/الإجراء مُعرَّف بالكامل، لكن تنفيذه يحتاج بيئة/سلطة غير متوفرة | تعريف قابل للتنفيذ + معايير قبول |
| `PREPARED — AWAITING EXTERNAL ACT` | كل ما يمكن إعداده أُعدّ (مراجعة/مذكرة/صك)، ويبقى فعل توقيع أو تصديق من جهة أخرى | حزمة قرار جاهزة للتوقيع |

---

## 2. مصفوفة الحسم

| # | البند | التصنيف | السلطة | ما تبقّى | المرجع |
|---|---|---|---|---|---|
| 1 | `GroupPriceSet` | **`CLOSED — SUPERSEDED`** | `ADR-030 R-7` + قرار `F-DP-03` (لا `GroupPriceSet`) | لا شيء؛ إعادة الفتح تحتاج قرار مجلس + ADR | §3.1 |
| 2 | `LedgerEntry` / دفتر مزدوج | **`CLOSED — REJECTED FOR THIS PHASE`** | `ADR-035 §3/§4/§11` · `ADR-049 D-5` · `ADR-050 A-9` | لا شيء؛ أي محاسبة تحتاج ADR منفصلاً | §3.2 |
| 3 | `CashSession` | **`CLOSED — WITHDRAWN`** | `GC-4` / `P3-D1` (سحب `BR-FIN-012/025–029`) | لا شيء؛ إعادة الفتح قرار مجلس | §3.3 |
| 4 | `PaymentRequest` | **`CLOSED — REJECTED FOR THIS PHASE`** | `ADR-035 §4/§11` · `ADR-050 §9` | لا شيء | §3.4 |
| 5 | بوابة الإنتاج | **`DEFINED — NOT EXECUTED`** | المالك + منفّذ النشر + مدقّق مستقل | بيئة إنتاج محدَّدة + تنفيذ موقَّع | `PRODUCTION-DEPLOYMENT-GATE-DEFINITION-2026-12-05.md` |
| 6 | `S6` / `PaymentRecordedConsumer` | **`PREPARED — AWAITING BOARD + AUTHORIZATION`** | مجلس الهندسة (تصديق `F-DP-06=A`) + المالك (تصريح تنفيذ) | تصديق + قرارات نطاق + `resolver` حقيقي | `FINANCE-S6-ENTITLEMENT-ACTIVATION-BRIEF-2026-12-05.md` |
| 7 | `TD-07-A G2` | **`PREPARED — AWAITING OWNER ACT`** | المالك (سلطة العمارة التنفيذية) | قبول مراجعة `G1` + توقيع `G2` + `G3/G4/G7` | `TD-07-A-G1-TECHNICAL-DESIGN-REVIEW-2026-12-05.md` |

**الخلاصة في سطر:** أربعة بنود مغلقة بقرارات نافذة أصلاً، وبوابة إنتاج مُعرَّفة وغير منفَّذة، وبندان جاهزان للتوقيع ولا يمكن «إنهاؤهما» بتوقيع غير موجود.

---

## 3. البنود المغلقة بقرار قائم

### 3.1 `GroupPriceSet` — مسحوب ومُستبدل، وليس نقصاً

**ما كان:** حدث/مفهوم «تسعير المجموعة» من جزيرة قديمة؛ كتالوج الأحداث يعلنه `✓ Implemented` (`governance/DOMAIN_EVENT_CATALOG.md:181`) بلا منتِج.

**القرار النافذ:**
- `ADR-030 R-7` يصنّفه «no-producer» خارج نطاق Group (`docs/architecture/adr/ADR-030-group-domain-modernization.md:33`).
- `BCMP_PROGRAM_CHECKPOINT_002` يسجّله `DEFERRED — 0 references live` (`docs/governance/BCMP_PROGRAM_CHECKPOINT_002.md:141,215`).
- قرار `F-DP-03` (بند 7) ينصّ صراحةً: «لا `GroupPriceSet`، ولا كتابة من Finance في Group/Program، ولا مصدر تسعير ثانٍ» (`governance/FINANCE-COMPLETION-AUTHORIZATION-2026-12-05.md` §3).
- البديل **منفّذ ومُتحقَّق**: السعر على نسخة الحزمة + `groups.book_package_id` + قارئ قراءة فقط، في الهجرة `e9f5a3c2b1d7` (`verification/FINANCE-S4-S5-S7-AND-UI-2026-12-05.md`).

**دليل الشجرة (2026-12-05):** لا يوجد أي رمز تنفيذي لـ`GroupPriceSet`؛ المطابقات الوحيدة تعليقات «non-goal» في نطاق المعلمين (`backend/app/domains/teachers/entities/teacher.py:58`، `backend/app/domains/teachers/__init__.py:25`).

**الحكم:** `CLOSED — SUPERSEDED`. إعادة الفتح تتطلب قرار مجلس + ADR يعدّل `ADR-030`/`ADR-035`، وليست عملاً متبقياً.

### 3.2 `LedgerEntry` / الدفتر المزدوج — مرفوض لهذه المرحلة

**القرار النافذ:**
- `ADR-035 §3`: «`ledger_entries` table does not exist anywhere; no production concept» (`docs/architecture/adr/ADR-035-finance-domain-modernization.md:84`).
- `ADR-035 §4`: `ledger_entries` في قائمة الجداول المرفوضة (`:116`).
- `ADR-035 §11`: `ledger entry` و`general ledger` مفردات مجمَّدة مرفوضة (`:275`).
- `ADR-049 D-5`: «لا `LedgerEntry` ولا قيد مزدوج. الحساب حساب فرعي مشتق، لا دفتر أستاذ» (`docs/architecture/adr/ADR-049-family-billing-account.md:38`).
- `ADR-050 A-9`: «لا قيد مزدوج ولا `LedgerEntry` — `ADR-049 D-5` قائم» (`docs/architecture/adr/ADR-050-payment-allocation.md:40`).

**دليل الشجرة (2026-12-05):** لا كود، ولا جدول `ledger_entries` في قاعدة التطوير `edunova` (`e9f5a3c2b1d7`، 87 جدولاً؛ فحص `to_regclass('public.ledger_entries')` = `None`).

**الحكم:** `CLOSED — REJECTED FOR THIS PHASE`. أي قدرة محاسبية مستقبلية («any future accounting capability requires a separate ADR») تبدأ بـADR جديد، لا بفتح هذا البند.

### 3.3 `CashSession` — مسحوب سياسياً

**القرار النافذ:** `GC-4` عبر `P3-D1`:
- `BR-FIN-012` و`BR-FIN-025…029` أصبحت `WITHDRAWN` لهذه المرحلة؛ **لا `CashSession`** (`governance/FINANCE-P3-POLICY-CLOSURE-OWNER-DECISION-INSTRUMENT-2026-12-05.md:24`).
- `BR-FIN-029` («كل دفعة داخل جلسة») مسحوبة صراحةً، لا مؤجّلة (`governance/FINANCE-V1-SCOPE-BASELINE-2026-12-04.md` §2).
- `ADR-049 D-10`: «لا `CashSession` ولا صندوق…» (`ADR-049:43`).
- `GC-11` / `P3-D3`: لا دور أمين صندوق (`Cashier/Treasurer`) ولا مصفوفة RBAC جديدة.

**دليل الشجرة (2026-12-05):** لا جدول `cash_sessions` ولا `credit_transfers` في `edunova` (`to_regclass` = `None`).

**الحكم:** `CLOSED — WITHDRAWN`. إعادة فتح الصندوق قرار مجلس مستقبلي، وليس نقصاً تقنياً.

### 3.4 `PaymentRequest` — مرفوض لهذه المرحلة

**القرار النافذ:**
- `ADR-035 §4`: `payment_requests` في الجداول المرفوضة (`:116`).
- `ADR-035 §11`: `payment request` مفردة مجمَّدة مرفوضة (`:275`).
- `ADR-050 §9`: يبقى مرفوضاً: `PaymentRequest` · `CreditTransfer` · `LedgerEntry` · `CashSession` (`ADR-050:157`).
- `DOMAIN_EVENT_CATALOG` يسجّل سبعة أحداث `PaymentRequest*` كـ`✓` (`:143–149`) — وهي جزء من **الكتالوج القديم `STALE`** الذي أثبته `governance/FINANCE-GOVERNANCE-AUDIT-PO08-LEDGER-2026-12-05.md §3`؛ لا يُستشهد به كمصدر سلطة.

**دليل الشجرة (2026-12-05):** لا كود، ولا جدول `payment_requests` في `edunova` (`to_regclass` = `None`).

**الحكم:** `CLOSED — REJECTED FOR THIS PHASE`.

### 3.5 حصيلة الأدلة على قاعدة التطوير (فحص 2026-12-05)

| الجدول | موجود؟ |
|---|---|
| `billing_accounts` · `billing_account_members` · `payment_allocations` | نعم — من `S2/S3` |
| `book_sales` · `book_sale_items` | نعم — من `S5` |
| `payment_requests` · `ledger_entries` · `cash_sessions` · `credit_transfers` | **لا** (`to_regclass` = `None`) |

هذا يطابق التصميم النافذ، ويؤكد أن الأربعة ليست «جداولاً ناقصة» بل **كائنات مرفوضة/مسحوبة**.

---

## 4. `S6` / `PaymentRecordedConsumer`

**التصنيف:** `PREPARED — AWAITING BOARD + AUTHORIZATION`.

المذكرة الكاملة: `governance/FINANCE-S6-ENTITLEMENT-ACTIVATION-BRIEF-2026-12-05.md`.

خلاصتها:
- `F-DP-06 = A` («لا قاعدة 8») **موقَّع مالكياً** لكن **تصديق المجلس ما زال معلّقاً** (`governance/OWNER-DECISION-INSTRUMENT-2026-12-04.md:55`).
- المستهلك موجود ومُختبَر (47 اختباراً في ملفات `I-002` الثلاثة، كلها ناجحة 2026-12-05) لكنه **غير مفعّل تشغيلياً**: لا استدعاء لـ`configure_cross_bc_router()` خارج الاختبارات، ولا عامل `OutboxProcessor` مجدول، و`GroupSessionCountResolver` ما زال `stub` يعيد 8 — أي أن التفعيل الآن **ينفّذ القاعدة المرفوضة**.
- المذكرة تقدّم شروط التفعيل وقرارات النطاق المطلوبة قبل أي كود.

---

## 5. `TD-07-A G2`

**التصنيف:** `PREPARED — AWAITING OWNER ACT`.

المراجعة الكاملة: `governance/TD-07-A-G1-TECHNICAL-DESIGN-REVIEW-2026-12-05.md`.

خلاصتها:
- الأساس `TD-07-A-FINALIZATION.md` ما زال مطابقاً للبصمة المُصادقة (`8b0346e2…98fc`)، و`G0` مغلق.
- فجوة إسناد `PO-08` أُغلقت بإقرار المالك 2026-12-05 (`governance/PO-08-PROVENANCE-OWNER-ATTESTATION-2026-12-05.md`)، ولم ينفتح `G2`.
- المراجعة تحسم **توصيات** `D-07-01…D-07-09` وتحدّد ما يحتاج قرار مالك صريح (`D-07-04/07/08`)، وما يحتاج تحققاً مستقلاً (`G7`)، وما يحتاج تصميم schema (`G3`) و`PD-7/MG-01` (`G4`).
- `G2` يبقى `NOT APPROVED`، و`G5` `NOT AUTHORIZED`، والجاهزية الإجمالية `C — NOT READY`. **لا أثر تشغيلي**: لا يوجد مرشّح تنفيذ لـ`TD-07-A` بعد سحب `GroupPriceSet` واستبداله بـ`S4`.

---

## 6. بوابة الإنتاج

**التصنيف:** `DEFINED — NOT EXECUTED`.

التعريف الكامل: `governance/PRODUCTION-DEPLOYMENT-GATE-DEFINITION-2026-12-05.md`.

- البوابة الآن **قابلة للتنفيذ** كإجراء: معايير دخول، فحص مسبق، نسخة احتياطية متحقَّقة، `alembic upgrade head` فقط، فحص بعدي، فحص دخان **قراءة فقط**، حزمة أدلة، وسياسة «forward-fix» بعد أول صف مالي.
- لم تُنفّذ لأن **لا بيئة إنتاج محدَّدة** (لا مضيف، لا قاعدة، لا نافذة، لا منفّذ/مدقّق معيَّنان) — وهذا نقص بيئي لا نقص تصميمي.
- تنفيذها يتطلب من المالك: تعريف البيئة، تعيين المنفّذ والمدقّق، وتوفير الاعتماد عبر قناة آمنة (لا أسرار في المستودع).

---

## 7. ما تبقّى فعلاً (وليس توثيقاً)

| البند | ما يحتاجه | من يملكه | ما لا يمكن للتوثيق فعله |
|---|---|---|---|
| تفعيل `S6` | تصديق مجلس على `F-DP-06=A` + تصريح تنفيذ + قرارات نطاق (`resolver`، الدفعات الجزئية، دفعات الحساب) | مجلس + مالك | لا يمكن «تفعيل» مستهلك بكود غير موجود |
| `TD-07-A G2` | قرار مالك على `D-07-04/07/08` + قبول مراجعة `G1` + توقيع `G2` | مالك | لا يمكن توقيع تصميم تقني بالنيابة |
| بوابة الإنتاج | بيئة محدَّدة + منفّذ + مدقّق + نافذة | مالك/عمليات | لا يمكن نشر بلا هدف نشر |
| `edunova_test` | كلمة مرور `TEST_DATABASE_URL` صالحة | مالك/عمليات | لا يمكن استخدام قاعدة لا تُفتح |
| `TD-07-A G3/G4/G7` | schema design + `PD-7/MG-01` + تحقق مستقل | بوابات منفصلة | — |

**ملاحظة إسناد:** فجوة `PO-08` أُغلقت بإقرار المالك 2026-12-05، ولم تعد حاجزاً أمام `TD-07-A`. هذا لا يغيّر أن التصميم التقني نفسه `NOT APPROVED`.

---

## 8. الخلاصة

1. **أربعة من البنود السبعة لم تكن نقائص**: `GroupPriceSet` مُستبدل بـ`S4`، و`LedgerEntry`/`PaymentRequest` مرفوضان بقرار، و`CashSession` مسحوب سياسياً. أُغلقت هنا بتوثيق أدلتها، بلا تعديل أي قرار.
2. **بوابة الإنتاج** صارت معرَّفة وقابلة للتنفيذ؛ حالتها `DEFINED — NOT EXECUTED` بسبب غياب بيئة إنتاج، لا بسبب غياب إجراء.
3. **`S6`** جاهز كقرار: المذكرة تحدد لماذا التفعيل الآن خطأ (قاعدة 8 عبر `stub`)، وما يجب حسمه قبل أي كود.
4. **`TD-07-A G2`** جاهز كقرار: المراجعة تحسم التوصيات وتُبقي التوقيع للمالك، مع تصريح صريح بأنه لا مرشّح تنفيذ حالياً.
5. لا كود، ولا schema، ولا migration، ولا API، ولا صلاحية، ولا بيانات، ولا نشر تغيّر في هذا الملف.

**النهاية. `FINANCE REMAINING GAPS — 4 CLOSED BY EXISTING DECISION · PRODUCTION GATE DEFINED · S6 & TD-07-A G2 DECISION-READY — NO IMPLEMENTATION — 2026-12-05`**

---

## ملحق مؤرَّخ — 2026-12-05 (ratification `AB-01` و`F-DP-06`)

- بعد إصدار هذا الملف في اليوم نفسه، صادق المالك بصفة Architecture Board على **`AB-01 = B` مقيَّداً بـ`C-1…C-7`** وعلى **`F-DP-06 = A` بالبنود `D-1…D-6`** — الصكان الموقَّعان: `governance/AB-01-GROUP-FINANCE-BOUNDARY-RATIFICATION-2026-12-05.md` و`governance/F-DP-06-ENTITLEMENT-SLICE-RATIFICATION-2026-12-05.md`؛ والفهرس المؤرَّخ: `governance/GOVERNANCE-REGISTER-STATUS-ENTRY-2026-12-05.md`.
- أثره على هذا الملف: ما ورد في §4 عن `F-DP-06` («موقَّع مالكياً لكن ratification المجلس معلّق») صار **مُصادَقاً**، والشرط `P1` في مذكرة `S6` صار مستوفى. **`S6` يبقى `CLOSED — DEFERRED BY OWNER (OPTION C)`**، و`P2…P8` تبقى مفتوحة، و`TD-07-A G2` لم يتغيّر.
- لا تعديل على أي بند آخر في هذا الملف.
