# ADR-050 — تخصيص الدفعات (`PaymentAllocation`)

**الحالة:** `RATIFIED — EFFECTIVE 2026-12-05 — ARCHITECTURE ONLY — NO IMPLEMENTATION AUTHORIZED`
**التاريخ:** 2026-12-05
**التصديق:** تعليم مالك صريح في جلسة العمل 2026-12-05: «أعتمد ADR-050» (منقول في §12)
**الجهة المخوّلة:** Project Owner
**الصك المصدر:** `governance/FINANCE-F-DP-02-OWNER-DECISION-INSTRUMENT-2026-12-05.md` (`F-DP-02 = C`)
**سجل التصديق:** `governance/ADR-050-PAYMENT-ALLOCATION-DRAFT-2026-12-05.md` §12 (تعليم المالك الحرفي: «أعتمد ADR-050»).
**يعدّل:** `ADR-035` (§3 · §4 · §10 · §11) · `ADR-037` (§18.7 · §18.8)
**لا يعدّل:** `ADR-049` · `ADR-040` · `ADR-045` · `ADR-047` · `ADR-048` · `R1.6`
**ملاحظة:** هذه هي **النسخة النافذة**. أصل التصديق محفوظ في `governance/ADR-050-PAYMENT-ALLOCATION-DRAFT-2026-12-05.md`. أي تعديل لاحق يكون بملحق على هذا الملف.

---

## 1. السياق

`ADR-049` مكّن المال من الدخول إلى حساب فوترة بلا فاتورة. لكنه نصّ صراحةً (`D-8`) على أن **التخصيص مؤجَّل** إلى `F-DP-02`، وأن `payment_allocations` مرفوضة حتى حينه:

- `ADR-035 §3` — «Payment requests, credit transfers, …, allocations — island-only fiction».
- `ADR-035 §4` و`§11` — `payment_allocations` في قائمة الرفض وتجميد المفردات.
- `ADR-037 §18.7` — «No `payment_allocations`» … ويبقى حتى `F-DP-02`.
- `ADR-049 §9.1` — «يبقى مرفوضاً: `payment allocation` (حتى `F-DP-02`)».

`F-DP-02 = C` حُسم في 2026-12-05. **لذلك هذا الـADR ضروري:** تنفيذ التخصيص بلا تعديل صريح = خرق حوكمي مباشر.

---

## 2. القرار (مقترح)

| # | القرار |
|---|---|
| `A-1` | يُنشأ كيان `PaymentAllocation` مملوكاً لـFinance. |
| `A-2` | التخصيص **ينقل رصيداً** من حساب إلى فاتورة — لا ينشئ مالاً ولا `Payment`. |
| `A-3` | التخصيص **يخفض `invoice.balance`** بنفس دلالة `Invoice.apply_payment`. |
| `A-4` | التخصيص **لا يمسّ** `invoice_lines` ولا `invoices.amount`. |
| `A-5` | **لا حذف ولا تعديل** صف تخصيص؛ العكس بصف عكسي مُدقَّق. |
| `A-6` | `reason` **إلزامي** على كل تخصيص. |
| `A-7` | الاقتراح آلي (FIFO بـ`due_date`)، والقرار النهائي يدوي. |
| `A-8` | **لا** تخصيص لفاتورة غير عضو، ولا لحساب مغلق، ولا لفاتورة ملغاة. |
| `A-9` | لا قيد مزدوج ولا `LedgerEntry` — `ADR-049 D-5` قائم. |

---

## 3. النموذج

### 3.1 `payment_allocations`

| العمود | النوع | القيود |
|---|---|---|
| `id` | `String(36)` | PK |
| `tenant_id` | `String(36)` | NOT NULL، index |
| `billing_account_id` | `String(36)` | FK → `billing_accounts.id`، NOT NULL، index |
| `invoice_id` | `String(36)` | FK → `invoices.id`، NOT NULL، index |
| `amount` | `Numeric(12,2)` | NOT NULL، `CHECK (amount > 0)` |
| `actor_id` | `String(36)` | NOT NULL |
| `reason` | `String(300)` | NOT NULL |
| `created_at` | `DateTime(timezone=True)` | NOT NULL |
| `reversal_of_id` | `String(36)` | NULL، FK → نفس الجدول |
| `version` | `Integer` | NOT NULL، default 1 |

`INDEX (tenant_id, billing_account_id, created_at)` · `INDEX (tenant_id, invoice_id)`.

**لا عمود `payment_id`:** التخصيص يستهلك **رصيد الحساب** لا دفعة بعينها. الرصيد مشتق أصلاً (`ADR-049 §3.4`)، ونسب التخصيص إلى دفعة محددة يخلق تعقيداً بلا فائدة محاسبية.

### 3.2 دلالة العكس

- صف بـ`reversal_of_id = X` يعني **عكس** التخصيص `X`.
- `amount` يبقى موجباً؛ الدلالة من العلاقة لا من الإشارة.
- `UNIQUE (reversal_of_id)` — لا يُعكس التخصيص أكثر من مرة.

### 3.3 الحساب المشتق بعد التخصيص

```
available_credit(account) =
      Σ account payments
    − Σ account refunds                 (عند تفعيل المسار)
    − Σ allocations (reversal_of_id IS NULL)
    + Σ allocations (reversal_of_id IS NOT NULL)
```

---

## 4. الثوابت

| # | الثابت |
|---|---|
| `A-I-1` | `amount ≤ available_credit(account)` في لحظة التخصيص |
| `A-I-2` | `amount ≤ invoice.balance` في لحظة التخصيص |
| `A-I-3` | العضو موجود في `billing_account_members` (`ADR-049 I-10`) |
| `A-I-4` | الحساب `OPEN` والفاتورة ليست `CANCELLED` |
| `A-I-5` | عملة الحساب = عملة الفاتورة (`ADR-049 I-4`) |
| `A-I-6` | عند `balance = 0` → `invoice.status = PAID` + `InvoiceSettled` |
| `A-I-7` | عند `balance > 0` → `PARTIALLY_PAID` إن كانت `PENDING` |
| `A-I-8` | العكس مسموح فقط إذا `invoice.balance + amount ≤ invoice.amount` |
| `A-I-9` | `Σ invoice_lines.amount = invoices.amount` لا يتغيّر |
| `A-I-10` | كل الصفوف `tenant_id` إلزامي |

**ملاحظة على `A-I-1`:** القيد يُطبَّق تحت قفل على صف الحساب والفاتورة (نمط `version`/`ConcurrencyToken` القائم) لمنع التخصيص المزدوج المتزامن.

---

## 5. دورة الحياة

```
اقتراح FIFO (قراءة فقط، بلا أثر)
      ↓
تخصيص (صف جديد + خفض balance)
      ↓
عكس (صف جديد بـreversal_of_id + رفع balance)
```

- **لا حالة معلّقة**: التخصيص إمّا صف موجود أو لا شيء. لا `DRAFT`.
- **لا تعديل**: تصحيح مبلغ = عكس + تخصيص جديد.

---

## 6. الصلاحيات (مقترحة — غير مُصدَّرة)

| الكود | الغرض |
|---|---|
| `finance.payment_allocate` | إنشاء تخصيص وعكسه |
| `finance.allocation_view` | عرض التخصيصات واقتراحات FIFO |

**لا دور جديد** (`P3-D3`). يُعاد استخدام `finance.billing_account_view` لعرض الرصيد.

---

## 7. الأحداث

| الحدث | الحمولة |
|---|---|
| `PaymentAllocated` | `allocation_id`, `tenant_id`, `billing_account_id`, `invoice_id`, `amount`, `actor_id`, `reason`, `created_at` |
| `PaymentAllocationReversed` | `allocation_id`, `reversal_id`, `tenant_id`, `amount`, `actor_id`, `reason`, `created_at` |

**تحذير تسمية:** `DOMAIN_EVENT_CATALOG:150` يحتوي `PaymentAllocated` قديماً بحمولة `payment_id + payment_request_id`. **لا يُعاد استخدامه ولا يُستشهد به.** الحدث المعتمد هو هذا، ويُسجَّل في `ADR-035 §7` التوسعة.

---

## 8. الهجرة (مقترحة — غير مصرّح)

**إضافية بالكامل:**

1. `CREATE TABLE payment_allocations` + الفهارس + `UNIQUE (reversal_of_id)`.
2. لا تعديل على `invoices` ولا `payments` ولا `invoice_lines`.
3. لا backfill — لا تخصيصات سابقة.

**التراجع:** `DROP TABLE` — لا يفقد إلا التخصيصات نفسها، وهو ما يُوثَّق كـ`IRREVERSIBLE AFTER FIRST ALLOCATION`.

---

## 9. التعديلات الصريحة

### 9.1 `ADR-035`

| الموضع | التعديل |
|---|---|
| §3 | تخرج `PaymentAllocation` من قائمة الرفض؛ يبقى مرفوضاً: `PaymentRequest` · `CreditTransfer` · `LedgerEntry` · `CashSession` |
| §4 | يُضاف `payment_allocations` إلى الكتالوج (Finance-owned) |
| §10 | يُضاف كودا `finance.payment_allocate` و`finance.allocation_view` **بتصريح منفصل** |
| §11 | يُحرَّر `payment allocation` بمعناه الضيق (حساب → فاتورة)؛ يبقى مرفوضاً بمعنى `PaymentRequest`/`CreditTransfer` |
| §7 | تُضاف أحداث §7 أعلاه كتوسعة على الأحداث v1 |

### 9.2 `ADR-037`

| الموضع | التعديل |
|---|---|
| §18.7 | يُرفع حظر «No `payment_allocations`» |
| §18.7 | **يبقى**: لا فاتورة عائلية · لا حقل مالي على Guardian · لا خصم إخوة |
| §18.8 | يُحرَّر تسْمُ `payment_allocations` في Finance فقط |
| §18.10 | اختبار حظر السطح المالي على Guardian **يبقى إلزامياً** |

---

## 10. ما لا يفعله هذا الـADR

- لا `LedgerEntry` ولا قيد مزدوج ولا `CashSession`.
- لا `PaymentRequest` ولا `CreditTransfer`.
- لا فاتورة عائلية ولا خصم إخوة.
- لا تخصيص تلقائي بلا تأكيد (القرار `C`).
- لا كود ولا هجرة ولا صلاحية قبل توقيع مستقل.

---

## 11. ما يبقى للتصميم التقني (لا يحجب التصديق)

1. شكل API الاقتراح (نقطة واحدة `POST /allocations/propose` أم قراءة محسوبة؟).
2. آلية القفل والتزامن (`SELECT … FOR UPDATE` على الحساب والفاتورة).
3. مفتاح idempotency للتخصيص (إن لزم).
4. تقرير التخصيصات (أعمدة، فلاتر).
5. سلوك الاقتراح عند فواتير متساوية `due_date`.

---

## 12. التصديق

| الفعل | الاسم | التاريخ |
|---|---|---|
| ☑ **أعتمد `ADR-050` كما هو** | Project Owner | 2026-12-05 |
| ☐ أعتمد مع تعديل (ملحق) | ______ | ______ |
| ☐ أؤجل | ______ | ______ |

**نص التعليم الحرفي:** «أعتمد ADR-050».

**الأثر:** `ADR-050` نافذ من 2026-12-05. يعدّل `ADR-035 §3/§4/§7/§10/§11` و`ADR-037 §18.7/§18.8` في الحدود المذكورة في §9 فقط.

**لا يصرّح هذا التوقيع بـ:** كود · schema · migration · API · صلاحية · بذر · تنفيذ `S2` أو `S3`.

---

**النهاية. `ADR-050 — RATIFIED 2026-12-05 — AMENDS ADR-035 §3/§4/§7/§10/§11 AND ADR-037 §18.7/§18.8 — NO IMPLEMENTATION AUTHORIZED`**
