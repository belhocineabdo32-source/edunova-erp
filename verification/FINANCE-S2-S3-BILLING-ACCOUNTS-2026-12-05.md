# Finance `S2 + S3` — الحساب العائلي وتخصيص الدفعات — التحقق (2026-12-05)

**الحالة:** `IMPLEMENTED · TESTED (SQLITE + PG SCRATCH) · COMMITTED LOCALLY (not pushed) · LIVE DB NOT MIGRATED`
**النطاق:** `S2 + S3` — Backend فقط، بموجب `governance/FINANCE-S2-S3-AUTHORIZATION-2026-12-05.md`.
**الأساس المعماري:** `ADR-049` (حساب الفوترة العائلي) · `ADR-050` (تخصيص الدفعات) — كلاهما `RATIFIED`، مع `F-DP-01 = D` و`F-DP-02 = C`.
**فحص الأثر السابق للكود:** `governance/FINANCE-S2-S3-PAYMENTS-INVOICE-ID-NULLABLE-IMPACT-CHECK-2026-12-05.md` (11 موضعاً، الخلاصة: لا كسر).
**الحدّ الأعلى:** مذكرة التصريح §2 — لم يُتجاوز أي بند من §8.

---

## 1. ما نُفِّذ

### 1.1 الطبقة الدلالية (Domain)

| الملف | التغيير |
|---|---|
| `app/domains/finance/value_objects/billing_account_status.py` | `OPEN` / `CLOSED` فقط |
| `app/domains/finance/entities/billing_account.py` | `BillingAccount` بلا عمود رصيد (D-4)؛ `close(derived_credit)` يرفض الـ`CLOSED` المسبق والرصيد ≠ 0، ويصدر `BillingAccountClosed` |
| `app/domains/finance/entities/payment_allocation.py` | `PaymentAllocation.create` (`amount > 0`، سبب إلزامي) و`create_reversal` (صف جديد، يرفض عكس العكس) |
| `app/domains/finance/entities/payment.py` | `Payment` بمرسى XOR: `invoice_id` أو `billing_account_id`؛ `record_for_account` يصدر `BillingAccountPaymentRecorded` وليس `PaymentRecorded` |
| `app/domains/finance/entities/invoice.py` | `reverse_allocation` تعيد الرصيد دون تجاوز `amount` ودون حدث فاتورة جديد |
| الأحداث الخمسة | `BillingAccountOpened` · `BillingAccountClosed` · `BillingAccountPaymentRecorded` · `PaymentAllocated` · `PaymentAllocationReversed` (لا إعادة استخدام لحدث الكتالوج القديم) |
| المُعرّفات/الواجهات | `BillingAccountId` · `PaymentAllocationId` + repositories |

### 1.2 الطبقة التطبيقية

| الملف | التغيير |
|---|---|
| `app/application/finance/commands.py` / `queries.py` / `dtos.py` | أوامر/استعلامات/كائنات النقل للحساب والتخصيص |
| `app/application/finance/handlers.py` | 11 handler: إنشاء حساب، إضافة/إزالة عضو، إغلاق، دفعة حساب، اقتراح FIFO، تخصيص، عكس، واستعلامات. `AllocatePaymentHandler` يتحقق من: الحساب `OPEN`، القفل، الفاتورة غير `CANCELLED`، العقد غير `CANCELLED`، تطابق العملة، عضوية `Enrollment.student_id`، `amount ≤ derived_credit`، و`invoice.apply_payment` (يرفض التجاوز ويصدر `InvoiceSettled` عند الصفر). `ReverseAllocationHandler` يرفض عكس العكس والعكس المزدوج |
| `app/schemas/finance.py` | مخططات الحساب والتخصيص؛ `PaymentResponse.billing_account_id` |

### 1.3 التخزين والهجرة

| الملف | التغيير |
|---|---|
| `alembic/versions/d8e4f2a6c1b9_finance_s2_s3_billing_accounts.py` | `down_revision = p2i1n2l3i4n5`؛ إنشاء الجداول الثلاثة + enum + فهارس، ثم `payments`: `billing_account_id` + `invoice_id` nullable + FK + قيد XOR. بلا backfill. downgrade موثَّق `IRREVERSIBLE AFTER FIRST ACCOUNT PAYMENT` |
| `app/infrastructure/persistence/finance/finance_tables.py` | تعريفات Core للجداول الثلاثة + XOR على `payments` |
| `app/infrastructure/persistence/finance/finance_mapper.py` | mappers الحساب/العضو/التخصيص + `Payment` بمرسى XOR |
| `billing_account_repository.py` | `_scoped`، add/update محميّان بـ`tenant_id`/`version`، حساب الرصيد المشتق، قفل صف الحساب |
| `payment_allocation_repository.py` | add-only، `find_reversal_of`، قراءات بالحساب |
| `allocation_proposal_read_model.py` | FIFO (`due_date`، ثم `number`) — قراءة فقط، لا حجز |
| `student_reference_probe.py` | تحقق وجود الطالب وداخل نفس المستأجر عند حدود المرجع |
| `app/models/billing.py` | ORM mirror: `BillingAccount`/`BillingAccountMember`/`PaymentAllocation` + `Payment` (`invoice_id` nullable + `billing_account_id` + `ck_payment_single_anchor`) |

### 1.4 السطح (API)

| المسار | الصلاحية |
|---|---|
| `POST /finance/accounts` | `finance.billing_account_create` |
| `GET /finance/accounts` · `GET /finance/accounts/{id}` | `finance.billing_account_view` |
| `POST /finance/accounts/{id}/members` · `DELETE …/members/{student_id}` | `finance.billing_account_create` |
| `POST /finance/accounts/{id}/close` | `finance.billing_account_close` |
| `POST /finance/accounts/{id}/payments` | `finance.payment_record` (مُعاد استخدامه) |
| `GET /finance/accounts/{id}/allocation-proposal` | `finance.allocation_view` |
| `POST /finance/accounts/{id}/allocations` | `finance.payment_allocate` |
| `POST /finance/allocations/{id}/reverse` | `finance.payment_allocate` |
| `GET /finance/accounts/{id}/allocations` | `finance.allocation_view` |

`_probe_account_owned` / `_probe_allocation_owned` تعيد 404 لغير الموجود و403 عبر المستأجر (نمط ID-008A القائم). الفاعل يُؤخذ من الهوية لا من الجسم.

### 1.5 الصلاحيات

أُضيفت الأكواد الخمسة إلى `OPERATIONAL_CANONICAL_CODES` في `scripts/seed_identity_roles.py` — **بلا دور جديد**. المصفوفة القانونية: **202 صفاً (98/98/6)**؛ Teacher لا يحصل على أيٍّ منها.

---

## 2. عيب اكتُشف وأُصلح أثناء التحقق

اختبار roundtrip على SQLite كشف عيباً في **downgrade**:

> `sqlite3.OperationalError: no such column: billing_account_id` عند إعادة بناء `payments` في وضع batch.

السبب: إسقاط العمود `billing_account_id` لا يحذف نص قيد `ck_payment_single_anchor` ولا الـFK الذي يشير إليه، فيعيد Alembic إنشاء الجدول المؤقت بقيد يشير إلى عمود غير موجود. أُصلح بإسقاط القيدين داخل نفس الـbatch قبل إسقاط العمود. PostgreSQL لا يكشف هذا العيب لأن كل `ALTER` منفصل؛ لذلك وُجد الاختبار على SQLite.

---

## 3. التحقق الفعلي

| البوابة | النتيجة |
|---|---|
| Finance targeted (domains + application + infrastructure + 5 API) | **257 passed** — الأساس 224 + **33 اختباراً جديداً** |
| Full backend suite — تشغيل 2 | **4,958 passed · 20 failed · 4 skipped** (17:08) — الفشل العشرون كلها `*_migration_is_single_head` تشير إلى الرأس السابق `p2i1n2l3i4n5`؛ لا فشل وظيفي |
| بعد تصحيح الرؤوس العشرين | **442 passed** في مجلدات الاختبارات المتأثرة (6:50) |
| Full backend suite — تشغيل 3 (نهائي) | **4,978 passed · 4 skipped · 0 failed** (16:51) |
| هجرة `S2 + S3` — SQLite roundtrip | **2 passed** (`test_finance_s2_s3_migration.py`) |
| هجرة `S2 + S3` — PostgreSQL scratch | **PASS** — `p2i1n2l3i4n5 → d8e4f2a6c1b9`، الجداول + XOR، الصف القديم بلا تغيير، FK الوارد من `refunds.payment_id` سليم، downgrade/re-upgrade، ثم downgrade مرفوض بعد أول دفعة حساب |
| قاعدة `edunova` الحيّة | **لم تُلمس** — قراءة حالة فقط: `p2i1n2l3i4n5` |

**الاختبارات الجديدة (33):**

- `tests/domains/finance/test_billing_account_domain.py` — 12: XOR في المصانع، لا رصيد مخزَّن، إغلاق نهائي/برصيد صفر، التخصيص الموجب،
  أن العكس صف جديد وأن عكس العكس مرفوض.
- `tests/api/business/test_finance_billing_accounts_api.py` — 19: السطح والعزل، XOR على التخزين، دفعة الحساب لا تغيّر الفاتورة، سقفا الرصيد، السداد + الحدثان، العكس، حراس العضوية/الفاتورة الملغاة/العملة، الإغلاق النهائي، ترتيب FIFO، والقراءة فقط للاقتراح.
- `tests/infrastructure/finance/test_finance_s2_s3_migration.py` — 2: roundtrip SQLite + عدم رجعية الـdowngrade بعد أول دفعة حساب.

**تحديث الرؤوس:** 20 اختبار `*_migration_is_single_head` كانت تثبّت الرأس السابق `p2i1n2l3i4n5`؛ حُدِّثت كلها إلى `d8e4f2a6c1b9`. لا تغيير في منطق الاختبار — فقط قيمة الرأس.

### 3.1 `T-1` — ملاحظة تفسيرية

لا يوجد مسار عام يقبل `invoice_id`/`billing_account_id` من العميل؛ الدفعة تُبنى داخل الـhandler بمرسى واحد. لذلك «422» في المذكرة محقَّق دفاعياً على مستويين: مصانع الـdomain ترفض غياب المرسى، وقيد `ck_payment_single_anchor` يرفض الحالتين على مستوى التخزين (مُختبَر فعلياً). لا يمكن إنتاج دفعة بلا مرسى عبر الـAPI.

---

## 4. خارج النطاق — لم يُنفَّذ

لا frontend · لا استرداد من رصيد الحساب · لا إيصال آلي · لا `LedgerEntry`/`CashSession`/`PaymentRequest` · لا بيع كتب/`v1.2`/`S4…S7` · لا تفعيل `PaymentRecordedConsumer` ولا `TD-07-A G2` · لا تغيير على `invoices`/`invoice_lines`/`financial_contracts`/`refunds` · لا تعديل على `DOMAIN_EVENT_CATALOG` القديم.

---

## 5. قيود معروفة

1. **قاعدة `edunova` الحيّة ما زالت على `p2i1n2l3i4n5`** — تشغيل الكود الجديد قبل الهجرة يفشل عند أول قراءة للحسابات/العمود الجديد. التطبيق يحتاج موافقة تشغيلية منفصلة بعد نسخة احتياطية.
2. **`refunds` بلا تغيير** — دفعة الحساب لا تظهر في قائمة دفعات الفاتورة، والإيصال يرفضها بـ`InvalidBindingError` (ADR-049 Q6).
3. **`StudentAccountDTO.invoice_id`** لم يتغيّر — إشارات الاختبارات القائمة إليه ليست إلى `payments.invoice_id`.
4. **الرصيد المشتق** بلا عمود وبلا قفل عند القراءة؛ العمليات الكاتبة تقفل صف الحساب، والقراءة قد ترى لحظة انتقال — سلوك مقبول وموثَّق في ADR-049.
5. **لا بوابة إنتاج** — لا بيئة إنتاج محددة في هذه الشريحة.

---

## 6. بوابة التطبيق على قاعدة التطوير (لم تُنفَّذ)

| الخطوة | الأمر | الحالة |
|---|---|---|
| 1. تأكيد الحالة | `alembic current` = `p2i1n2l3i4n5` | ✅ مقروء |
| 2. نسخة احتياطية JSON | 82 جدولاً (كما في P2) قبل الهجرة | ⏸ بانتظار الموافقة التشغيلية |
| 3. الترقية | `alembic upgrade head` → `d8e4f2a6c1b9` | ⏸ |
| 4. التحقق | الجداول الثلاثة · XOR · صفوف الدفعات بلا تغيير | ⏸ |
| 5. التراجع | `alembic downgrade p2i1n2l3i4n5` — يفشل بعد أول دفعة حساب (مقصود) | موثَّق |

**سبب التوقف:** قاعدة `edunova` هي القاعدة الحيّة في هذه البيئة، والتعليمات تقضي بعدم لمسها دون تصريح تشغيلي. الهجرة نفسها متحقَّقة على SQLite وPostgreSQL scratch.

**النتيجة الكاملة للاختبارات الخلفية:** **4,978 passed · 4 skipped · 0 failed** (16:51).

**النهاية. `S2 + S3 IMPLEMENTED — BACKEND ONLY — 33 NEW TESTS GREEN — FULL BACKEND 4,978 PASSED / 0 FAILED — PG SCRATCH ROUNDTRIP PASS — COMMITTED LOCALLY (NOT PUSHED) — LIVE DB UNTOUCHED — AWAITING OPERATIONAL GATE`**
