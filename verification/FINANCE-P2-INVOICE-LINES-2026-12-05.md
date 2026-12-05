# Finance P2 — بنود الفاتورة والخصم المُدقَّق — التحقق (2026-12-05)

**الحالة:** `IMPLEMENTED · TESTED · PG SCRATCH ROUNDTRIP · LOCAL COMMIT (not pushed)`
**النطاق:** `P2` فقط كما صُرِّح في `governance/FINANCE-P2-AUTHORIZATION-2026-12-05.md` — بنود الفاتورة (`FIN-EXP-02`, `BR-FIN-007`) + الخصم الثابت المُدقَّق (`FIN-EXP-05`, `BR-FIN-032`).
**الأساس:** مذكرة القرار `governance/FINANCE-P2-INVOICE-LINES-DECISION-BRIEF-2026-12-04.md` (المدفوعة في `083ffb8`) والتصريح `D1–D4`.
**الحدّ الأعلى:** `governance/FINANCE-V1-SCOPE-BASELINE-2026-12-04.md` — لم يُعدَّل.

---

## 1. القرارات المنفَّذة

| # | القرار | الأثر في الكود |
|---|---|---|
| `D1` | تصريح P2 بالبنود + الخصم الثابت | كل التغييرات أدناه |
| `D2` | السبب + الفاعل على العقد، بلا كيان خصم | `financial_contracts.discount_reason` / `discount_actor_id` |
| `D3` | خمسة أنواع: `TUITION · REGISTRATION · BOOKS · MATERIALS · ACTIVITIES` | `InvoiceLineType` + enum `invoicelinetype` |
| `D4` | بند `TUITION` تجميعي لكل فاتورة قائمة | backfill في الهجرة |

---

## 2. ما نُفِّذ

### 2.1 الطبقة الدلالية (Domain)

| الملف | التغيير |
|---|---|
| `app/domains/finance/value_objects/invoice_line_type.py` | `InvoiceLineType` — خمسة أعضاء فقط، بلا أعضاء إضافية |
| `app/domains/finance/entities/invoice_line.py` | `InvoiceLineItem` (قبل الإسناد) و`InvoiceLine` (صف محفوظ)؛ `amount >= 0` |
| `app/domains/finance/entities/invoice.py` | `Invoice.create(line_items=...)` يفرض `SUM(lines) = amount` ويرفض غير المطابق (`InvalidFinanceResultError`)؛ مسار بلا بنود يحصل تلقائياً على بند `TUITION` واحد = `amount` (دلالات `D4`) |
| `app/domains/finance/entities/financial_contract.py` | حقلا الخصم + رفض عقد بخصم `> 0` بلا سبب |

### 2.2 الطبقة التطبيقية

| الملف | التغيير |
|---|---|
| `app/application/finance/commands.py` | `CreateContractCommand.discount_reason` / `discount_actor_id` |
| `app/application/finance/dtos.py` | `InvoiceLineDTO` + `InvoiceDTO.lines` + حقول الخصم على `ContractDTO` |
| `app/application/finance/handlers.py` | `_invoice_line_items` يوزّع المال: `REGISTRATION` أولاً (إن `> 0`) ثم `TUITION` = الصافي، مقصوصاً ليبقى `SUM = amount`؛ يُستخدم في المسارات الثلاثة (legacy، أول شهر، إصدار دورة). الفاعل يُؤخذ من الهوية لا من العميل |

### 2.3 التخزين والهجرة

| الملف | التغيير |
|---|---|
| `alembic/versions/p2i1n2l3i4n5_finance_p2_invoice_lines.py` | enum + جدول `invoice_lines` + فهرسان + قيد `amount >= 0` + عمودا الخصم + backfill + downgrade كامل |
| `app/infrastructure/persistence/finance/finance_tables.py` | `invoice_lines_table`، enum، عمودا الخصم |
| `app/infrastructure/persistence/finance/invoice_repository.py` | تحميل البنود مع الفاتورة وإدراجها عند الإنشاء |
| `app/infrastructure/persistence/finance/finance_mapper.py` | `invoice_line_to_row` / `row_to_invoice_line` + حقول الخصم |
| `app/models/billing.py` | ORM `InvoiceLine` + `Invoice.lines` (cascade) + عمودا الخصم |

**مراجعة الهجرة:** `down_revision = f1i2n3a4n5c6`، إضافية بالكامل. الـdowngrade يزيل الجدول والفهرسين والعمودين والـenum فقط، ولا يمسّ أي صف قائم.

### 2.4 السطح (API + الواجهة)

| الملف | التغيير |
|---|---|
| `app/schemas/finance.py` | `InvoiceLineResponse`، `InvoiceResponse.lines[]`، `discount_reason`/`discount_actor_id` على العقد |
| `app/api/v1/finance.py` | حارس 422 عند خصم بلا سبب؛ الفاعل من `current_user` |
| `frontend/src/api/client.ts` | `FinanceInvoiceLine` + `lines[]` + حقول الخصم |
| `frontend/src/screens/ContractForm.tsx` | حقل **Discount reason** إلزامي عند خصم `> 0` + إرساله |
| `frontend/src/screens/InvoiceDetail.tsx` | جدول بنود + مجموع |
| `frontend/src/screens/ContractDetail.tsx` | عرض سبب الخصم |
| `frontend/src/screens/RegistrationWizard.tsx` | حقل سبب الخصم — المسار كان سيُرفض 422 بعد تفعيل القاعدة |

---

## 3. عيب اكتُشف وأُصلح أثناء التحقق

اختبار SQLite كان يمرّ، لكن **roundtrip PostgreSQL scratch** كشف عيباً حقيقياً في الـbackfill:

> `DatatypeMismatch: column "line_type" is of type invoicelinetype but expression is of type character varying`

السبب: `sa.table(...)` عرّف `line_type` كـ`String`، فأرسل `VARCHAR` إلى عمود enum. الأثر: فشل `alembic upgrade` على PostgreSQL عند وجود أي فاتورة قائمة — أي فشل في الإنتاج. أُصلح بإسناد نوع الـenum في PostgreSQL (`_line_type()`) وبـ`DateTime(timezone=True)` للطابع الزمني. SQLite لا يكشف العيب لأن الـenum يُترجم إلى `VARCHAR`؛ لذلك وُجد الاختبار على PostgreSQL.

---

## 4. التحقق الفعلي

| البوابة | النتيجة |
|---|---|
| Full backend suite | **4,934 passed, 4 skipped** (923.44s) — قبل تعديل إسناد الـenum في backfill؛ أُعيد بعده: P2 migration + Finance targeted |
| Finance targeted (domains + application + infrastructure + 4 API) | **224 passed** (66.78s، بعد الإصلاح) |
| هجرة P2 — SQLite roundtrip | **1 passed** (`test_finance_p2_migration.py`) |
| هجرة P2 — PostgreSQL scratch (`edunova_test`) | **OK** — `f1i2n3a4n5c6 → p2i1n2l3i4n5`، backfill بند واحد `TUITION = 950.00`، ترتيب الـenum الخماسي، ثم downgrade يزيل الكل، ثم re-upgrade يعيد البند |
| Full frontend suite | **972 passed, 1 failed** (64 ملفاً) — الفشل الوحيد `Schedule.act08` المعروف مسبقاً (يعتمد على التاريخ: label اليوم `Thu10` يحتوي `u1`؛ غير مرتبط بـP2) |
| Frontend typecheck | **PASS** — `tsc -b --noEmit` |
| Ruff (نطاق P2) | **PASS** — `All checks passed` |
| Mypy (نطاق P2) | 3 أخطاء قائمة مسبقاً في ملفات غير ممسوسة (`enrollment/handlers.py` ×2، `outbox_repository.py` ×1) |
| ESLint | **لا يمكن تشغيله** — الحزمة غير مثبّتة في البيئة (عيب baseline، ليس من P2) |

**اختبارات P2 الجديدة:**

- `tests/domains/finance/test_finance_domain.py` — مجموع البنود، بند تلقائي، رفض عدم المطابقة، إلزام سبب الخصم.
- `tests/application/finance/test_finance_application.py` — توزيع البنود في المسارات الثلاثة، الفاعل من الهوية، الرفض عند غياب السبب.
- `tests/api/business/test_finance_api.py` — `lines[]` في الاستجابة، مجموعها = `amount`، 422 لخصم بلا سبب، حفظ السبب/الفاعل.
- `tests/api/business/test_finance_monthly_billing_api.py` — بنود الدورة الشهرية والتناسب.
- `tests/infrastructure/finance/test_finance_repository.py` — roundtrip بنود عبر المستودع.
- `tests/infrastructure/finance/test_finance_p2_migration.py` — roundtrip الهجرة على SQLite.
- `frontend/src/screens/Finance.test.tsx` — 19 اختباراً: إلزام السبب، إرساله، عرضه، جدول البنود ومجموعها.
- `frontend/src/screens/RegistrationWizard.test.tsx` — منع إنشاء العقد بلا سبب ثم النجاح مع السبب.

---

## 5. الثابت المحاسبي — الدليل

| المسار | البنود | التحقق |
|---|---|---|
| عقد legacy | `TUITION = base − discount` + `REGISTRATION = fee` (إن `> 0`) | مجموع = `amount` |
| عقد شهري — الشهر الأول | `TUITION` متناسب بعد الخصم + `REGISTRATION` مرة واحدة | مجموع = `amount` |
| عقد شهري — دورة تالية | `TUITION = monthly_amount − discount` | مجموع = `amount` |
| فاتورة قديمة | بند `TUITION` واحد = `amount` | backfill + فحص SQL |

لا تغيير على `invoice.amount` / `balance` / الحالة / معادلة العقد / حساب الطالب / الإيصال.

---

## 6. خارج النطاق صراحةً (لم يُنفَّذ)

الخصم النسبي (`BR-FIN-019`)، عتبات الموافقة (`BR-FIN-020`)، الدافع/الحساب العائلي (`F-DP-01`)، التخصيص (`F-DP-02`)، بيع الكتب وأسعار الحزم، جلسات الصندوق، المتأخرات/التذكيرات، `PaymentRecordedConsumer`، `GroupPriceSet`، `TD-07-A G2`، أي صلاحية جديدة، أي عضو حالة جديد، أي مسار جديد غير حقول الاستجابة.

---

## 7. قيود معروفة

1. **البنود للقراءة فقط بعد الإنشاء** — لا واجهة تعديل، ولا تُعاد كتابتها؛ الثابت يُفحص عند الإنشاء فقط.
2. **فاتورة بمبلغ صفر** تنتج `lines = ()` (مجموعها صفر = `amount`)؛ حالة حدّية مقبولة وموثّقة.
3. **البيانات التاريخية** ذات خصم `> 0` تبقى بفاعل/سبب `NULL` — لا تُخترع هوية.
4. **قاعدة التطوير ما زالت على `f1i2n3a4n5c6`** — لم تُطبَّق `p2i1n2l3i4n5` عليها. تشغيل الكود الجديد قبل الهجرة سيفشل عند قراءة البنود. التطبيق يحتاج موافقة تشغيلية منفصلة بعد نسخة احتياطية (انظر §8).
5. **الفحص البصري** يحتاج جلسة المالك؛ المتصفح المدمج بلا جلسة مستخدم.
6. `ESLint` غير متاح في البيئة (baseline).

---

## 8. بوابة النشر — تتطلب قرار المالك

| الخطوة | الأمر | ملاحظة |
|---|---|---|
| 1. تأكيد الحالة | `alembic current` | يجب أن يكون `f1i2n3a4n5c6` قبل الترقية |
| 2. نسخة احتياطية | `pg_dump` للجداول المالية | خارج المستودع |
| 3. الترقية | `alembic upgrade head` | يضيف `p2i1n2l3i4n5` فقط |
| 4. فحص الدخان | فتح فاتورة → جدول بنود ومجموع؛ عقد بخصم بلا سبب → 422 | صلاحيات Finance القائمة |
| 5. التراجع | `alembic downgrade f1i2n3a4n5c6` | يزيل الجدول/العمودين/الـenum فقط |

لم تُطبَّق الهجرة على الإنتاج ولا على قاعدة التطوير؛ لم يُنفَّذ أي إجراء تشغيلي في هذه الشريحة.

---

## 9. حالة العمل

كل ما سبق **غير مُودَع** وقت كتابة هذا السجل؛ يُودَع في التزام واحد بعد مراجعة المالك، ثم يُطلب التصريح بالدفع. لا دفع ولا إعادة كتابة تاريخ.

**النهاية. `P2 IMPLEMENTED — TESTS GREEN (EXCEPT KNOWN PRE-EXISTING) — AWAITING OWNER COMMIT + PUSH + PRODUCTION GATE`**

---

## 10. إغلاق تشغيلي — 2026-12-05 (إضافة لاحقة، النص أعلاه محفوظ)

**الحالة الجديدة:** `PUSHED · DEV DB MIGRATED · VERIFIED`

| الخطوة | النتيجة |
|---|---|
| الاختبارات المستهدفة (إعادة تشغيل) | **206 passed** — `tests/api/business/test_finance_*.py` + `tests/application/finance` + `tests/domains/finance` + `tests/infrastructure/finance` |
| الدفع | `083ffb8..e4b70b4` → `origin/release/pilot-sprint1-task2-metadata-fix` |
| نسخة احتياطية | JSON كامل خارج المستودع: **81 جدولاً / 2,622 صفاً** عند `f1i2n3a4n5c6` (`C:\Users\abdos\AppData\Local\Temp\opencode\edunova_pre_p2_20261205.json`) |
| الهجرة | `f1i2n3a4n5c6 → p2i1n2l3i4n5` على قاعدة التطوير — نجحت |
| التحقق بعد الهجرة | `revision=p2i1n2l3i4n5` · `invoices=5` · `invoice_lines=5` · `sum_mismatches=0` · `invoices_without_lines=0` · `line_types=[TUITION×5]` · `discount_reason`/`discount_actor_id` موجودان |

**ما يُبطله هذا الملحق:** البند §7/4 («قاعدة التطوير ما زالت على `f1i2n3a4n5c6`») والبند §8 («لم تُطبَّق الهجرة»). كل ما عدا ذلك في هذا السجل يبقى كما هو.

**ما لا يزال غير مغطّى:** فحص الدخان البصري يحتاج جلسة المالك؛ بوابة الإنتاج المنفصلة لم تُنفَّذ.

**النهاية (الملحق). `P2 OPERATIONALLY CLOSED — PUSHED — DEV DB AT p2i1n2l3i4n5 — 2026-12-05`**
