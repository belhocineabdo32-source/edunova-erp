# Finance — `S2 + S3` مذكرة تصريح التنفيذ (2026-12-05)

**الحالة:** `DRAFT — AWAITING OWNER IMPLEMENTATION AUTHORIZATION — NO CODE WRITTEN`
**النطاق:** `S2` حساب الفوترة العائلي + `S3` تخصيص الدفعات — **الاثنان معاً**، لأنهما لا يعملان منفردين.
**السند المعماري:** `ADR-049` (`RATIFIED`) · `ADR-050` (`RATIFIED`) · `ADR-035` Amendments A1/A2 · `ADR-037` Amendments A2/A3.
**السند القرار ي:** `F-DP-01 = D` · `F-DP-02 = C` (+`F2-Q1…Q12`).
**ما ليس هذه المذكرة:** ليست تصريحاً. التصريح يبدأ من §7.

---

## 1. لماذا `S2 + S3` معاً

| منفرداً | النتيجة |
|---|---|
| `S2` فقط | حساب يستقبل مالاً ولا يستطيع تخصيصه — ميزة ناقصة تُربك المستخدم |
| `S3` فقط | تخصيص بلا مصدر رصيد — مستحيل تقنياً |
| **معاً** | دورة كاملة: دفع على الحساب ← رصيد ← تخصيص ← سداد ذمّة |

---

## 2. نطاق التنفيذ (Backend فقط)

### 2.1 Schema

| # | التغيير |
|---|---|
| `M-1` | `CREATE TABLE billing_accounts` (+ enum `billingaccountstatus`) |
| `M-2` | `CREATE TABLE billing_account_members` (+ `UNIQUE (tenant_id, billing_account_id, student_id)`) |
| `M-3` | `CREATE TABLE payment_allocations` (+ `UNIQUE (reversal_of_id)`) |
| `M-4` | `ALTER payments`: `invoice_id` → **NULL**، `ADD billing_account_id`، `ADD CONSTRAINT` XOR |
| `M-5` | لا تغيير على `invoices` · `invoice_lines` · `financial_contracts` · `refunds` |

**الترحيل:** إضافي بالكامل. لا backfill. الصفوف القائمة تحقّق `XOR` تلقائياً.

### 2.2 التطبيق

| # | العمل |
|---|---|
| `A-1` | `BillingAccount` aggregate + repository |
| `A-2` | `PaymentAllocation` aggregate + repository |
| `A-3` | `RecordAccountPayment` (يستخدم `Payment` بمرسى الحساب) |
| `A-4` | `ProposeAllocation` (FIFO بـ`due_date`، قراءة فقط) |
| `A-5` | `AllocatePayment` (تخصيص مؤكَّد) + `ReverseAllocation` |
| `A-6` | `CloseBillingAccount` (يرفض إذا `derived_credit ≠ 0`) |
| `A-7` | `DerivedCreditQuery` (مشتق، بلا عمود) |

### 2.3 API

| # | المسار | الصلاحية |
|---|---|---|
| `E-1` | `POST /finance/accounts` | `finance.billing_account_create` |
| `E-2` | `GET /finance/accounts` · `GET /finance/accounts/{id}` | `finance.billing_account_view` |
| `E-3` | `POST /finance/accounts/{id}/members` · `DELETE …/members/{student_id}` | `finance.billing_account_create` |
| `E-4` | `POST /finance/accounts/{id}/close` | `finance.billing_account_close` |
| `E-5` | `POST /finance/accounts/{id}/payments` | `finance.payment_record` (مُعاد استخدامه) |
| `E-6` | `GET /finance/accounts/{id}/allocation-proposal` | `finance.allocation_view` |
| `E-7` | `POST /finance/accounts/{id}/allocations` | `finance.payment_allocate` |
| `E-8` | `POST /finance/allocations/{id}/reverse` | `finance.payment_allocate` |
| `E-9` | `GET /finance/accounts/{id}/allocations` | `finance.allocation_view` |

### 2.4 الصلاحيات (٥ أكواد — بلا دور جديد)

`finance.billing_account_view` · `finance.billing_account_create` · `finance.billing_account_close` · `finance.payment_allocate` · `finance.allocation_view`

### 2.5 الأحداث (٥)

`BillingAccountOpened` · `BillingAccountClosed` · `BillingAccountPaymentRecorded` · `PaymentAllocated` · `PaymentAllocationReversed`

**لا يُفعَّل `PaymentRecordedConsumer`** ولا يُعاد استخدام `PaymentAllocated` القديم من الكتالوج.

---

## 3. اختبارات القبول (الحد الأدنى)

| # | الاختبار |
|---|---|
| `T-1` | `XOR`: دفعة بلا مرسى → 422؛ دفعة بمرسيين → 422 |
| `T-2` | دفعة على الحساب **لا تغيّر** `invoice.balance` |
| `T-3` | `Σ allocations ≤ available_credit` (رفض التجاوز) |
| `T-4` | `amount ≤ invoice.balance` (رفض التجاوز) |
| `T-5` | عند صفر الرصيد → `PAID` + `InvoiceSettled` |
| `T-6` | العكس يرفع `balance` ولا يتجاوز `invoice.amount` |
| `T-7` | لا تخصيص لغير عضو · لحساب مغلق · لفاتورة ملغاة |
| `T-8` | اختلاف العملة → رفض |
| `T-9` | الإغلاق برصيد ≠ 0 → رفض |
| `T-10` | اقتراح FIFO يعيد الترتيب الصحيح |
| `T-11` | الهجرة: SQLite + PG scratch roundtrip |
| `T-12` | الاختبارات المالية القائمة تبقى خضراء (لا انحدار) |

---

## 4. فحص أثر إلزامي قبل الكود

تغيير `payments.invoice_id` إلى `nullable` يمسّ كل قراءة تفترض وجوده:

| الموضع | ما يُفحص |
|---|---|
| repository + schemas | هل يفترض `invoice_id` إلزامياً؟ |
| تقارير الفواتير | هل تعرض دفعات الحساب خطأً؟ |
| `PaymentRecorded` payload | `invoice_id` قد يصبح `NULL` — أي مستهلك؟ (لا مستهلك فعّال اليوم) |
| مستندات/إيصالات | دفعة الحساب بلا مستند (`ADR-049 Q6`) |
| اختبارات قائمة | أي اختبار يفترض `NOT NULL`؟ |

**نتيجة الفحص تُسجَّل قبل كتابة أي migration.**

---

## 5. التشغيل

```
1. نسخة احتياطية JSON كاملة (كما في P2)
2. alembic upgrade head على قاعدة التطوير
3. تحقق: الجداول الثلاثة + XOR + لا تغيير في صفوف قائمة
4. اختبارات S2+S3 المستهدفة
5. الاختبارات المالية الكاملة (لا انحدار)
```

**الإنتاج:** لا — لا توجد بيئة إنتاج محددة، و`Finance V1` بوابة إنتاجه منفصلة.

---

## 6. المخاطر

| الخطر | التخفيف |
|---|---|
| `invoice_id NULL` يكسر قراءات قائمة | فحص §4 + اختبارات انحدار كاملة |
| رصيد مشتق خاطئ بسبب تزامن | قفل على الحساب/الفاتورة تحت `version` |
| خلط رصيد الحساب مع AR في التقارير | `ADR-049 §3.7` — بندان منفصلان |
| كتالوج الأحداث القديم يُساء استخدامه | §2.5 صريح + تحديث الكتالوج لاحقاً |
| تضخّم النطاق | لا frontend، لا إيصال آلي، لا استرداد حساب، لا كتب |

---

## 7. صيغة التصريح المطلوبة

> **`أصرّح بتنفيذ S2 + S3`**

أو بحدود أضيق:

> **`أصرّح بتنفيذ S2 + S3 — Backend فقط`**

**بدون هذه الصيغة:** لا migration، لا schema، لا API، لا صلاحية، لا كود. تبقى المذكرة وثيقةً فقط.

---

## 8. ما لا يشمله التصريح

- لا frontend (يحتاج شريحة UX منفصلة).
- لا استرداد من رصيد الحساب (`ADR-049 Q5`).
- لا إيصال آلي لدفعة الحساب (`ADR-049 Q6`).
- لا `LedgerEntry` ولا `CashSession` ولا `PaymentRequest`.
- لا بيع كتب ولا `v1.2` ولا `S4…S7`.
- لا `PaymentRecordedConsumer` ولا `TD-07-A G2`.

---

**النهاية. `S2+S3 — AUTHORIZED 2026-12-05 (Backend only) — IMPLEMENTED — see §9`**

---

## 9. ملحق (2026-12-05) — بعد التصريح والتنفيذ

- **التصريح:** صدر من المالك بالصيغة الحرفية §7 — `governance/FINANCE-S2-S3-AUTHORIZATION-2026-12-05.md`.
- **التنفيذ والتحقق:** `verification/FINANCE-S2-S3-BILLING-ACCOUNTS-2026-12-05.md` — 33 اختباراً جديداً، المالية المستهدفة 257، والخلفية الكاملة 4,978 passed / 4 skipped / 0 failed، مع roundtrip على SQLite وPostgreSQL scratch.
- **ما لم يُنفَّذ:** بوابة التطبيق على القاعدة الحيّة (نسخة احتياطية + `upgrade head`) تبقى بانتظار تصريح تشغيلي منفصل.
- النص الأصلي أعلاه محفوظ كما هو؛ هذا الملحق يحدّث حالته فقط.
