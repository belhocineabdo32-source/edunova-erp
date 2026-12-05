# Finance — فحص أثر `payments.invoice_id → NULL` (2026-12-05)

**المرجع الملزم:** `governance/FINANCE-S2-S3-IMPLEMENTATION-AUTHORIZATION-BRIEF-2026-12-05.md` §4.
**السند المعماري:** `ADR-049` §3.3 (`I-1`/`I-2`) · `ADR-050` §3.1.
**الحالة:** مكتمل — نُفِّذ **قبل** كتابة أي migration. لا يعدّل هذا الفحص أي حكم حوكمي؛ يسجّل ما يمسّه تحويل العمود إلى `NULL`.

---

## 1. التغيير موضوع الفحص

| العنصر | قبل | بعد |
|---|---|---|
| `payments.invoice_id` | `NOT NULL` | `NULL` مسموح |
| `payments.billing_account_id` | غير موجود | عمود `NULL` جديد |
| قيد XOR | لا يوجد | `ck_payment_single_anchor` |
| الدفعات القائمة | `invoice_id NOT NULL` | تحقّق XOR تلقائياً بلا backfill |

---

## 2. جدول المواضع المفحوصة

| # | الموضع | الافتراض قبل الفحص | النتيجة |
|---|---|---|---|
| 1 | `app/infrastructure/persistence/finance/payment_repository.py` | لا يفترض إلزامية `invoice_id` في القراءة العامة | `get_by_id` يقرأ الأعمدة كما هي؛ `list_by_invoice` يفلتر `invoice_id == …` فلا يعيد دفعات الحساب — سلوك صحيح ومقصود. **لا تغيير مطلوب.** |
| 2 | `app/infrastructure/persistence/finance/finance_mapper.py` | `row_to_payment` يقرأ `invoice_id` فقط | أضيف `billing_account_id`؛ `invoice_id` يُمرَّر كـ`None` كما هو. الصفوف القائمة غير متأثرة. **حُدِّث.** |
| 3 | `app/schemas/finance.py` — `PaymentResponse` | `invoice_id: str` إلزامي | صار `str \| None` + `billing_account_id: str \| None`. توسيع استجابة إضافي؛ دفعات الفواتير تبقى تعرض `invoice_id` كما قبل. **حُدِّث.** |
| 4 | `app/api/v1/finance.py` — `_to_payment_response` | يمرّر `invoice_id` فقط | يمرّر الآن `billing_account_id` أيضاً؛ لا تغيير في مسار دفعة الفاتورة (`PaymentCreate` لم يتغيّر). **حُدِّث.** |
| 5 | `app/infrastructure/persistence/finance/student_account_read_model.py` | يحسب المدفوع من صفوف الفواتير | `paid = Σ(invoice.amount − invoice.balance)` — لا يجمع صفوف `payments` إطلاقاً. دفعات الحساب (`invoice_id NULL`) **لا تدخل** AR ولا تُحتسب مرتين (ADR-049 §3.7). **لا تغيير مطلوب.** |
| 6 | `PaymentRecorded` payload | `invoice_id` إلزامي | لا يُنتَج إلا من `Payment.create` (مسار الفاتورة) الذي يرفض `invoice_id` الفارغ؛ دفعة الحساب تُصدر `BillingAccountPaymentRecorded` منفصلاً. العقد القائم لم يتغيّر، والمستهلك `PaymentRecordedConsumer` لم يُمسّ ولم يُفعَّل أي مسار جديد. **لا تغيير مطلوب.** |
| 7 | `app/application/document_engine/data_sources/builtin_sources.py` — `_receipt_data` | يبحث عن الفاتورة عبر `payment["invoice_id"]` ثم يُصدر إيصالاً حتى لو كانت الفاتورة غائبة | دفعة حساب بـ`invoice_id NULL` كانت ستُنتج إيصالاً بلا فاتورة/عملة/طالب — وهذا يخالف `ADR-049 Q6` (لا إيصال آلي لدفعة الحساب). **أُضيف حارس:** رفض `InvalidBindingError` عند `invoice_id IS NULL`. |
| 8 | `builtin_sources.py` — `_payment_list` | يسرد كل دفعات المستأجر | كانت دفعات الحساب ستظهر بصفوف `invoice_id: null` في مصدر مستندات قائم. حفاظاً على سلوك المستندات الحالي حرفياً وبما أن `ADR-049 Q6` لم يعتمد أي مستند لدفعة الحساب، **أُضيف فلتر `invoice_id IS NOT NULL`** — تبقى بيانات الإيصالات/المستندات كما قبل الهجرة تماماً. |
| 9 | مستندات/إيصالات أخرى | — | لا يوجد أي مسار آخر يقرأ `payments.invoice_id` خارج ما سبق (grep على `backend/app`). دفعات الحساب بلا إيصال آلي — مطابق للنطاق. |
| 10 | الاختبارات القائمة | `tests/domains/finance/test_finance_domain.py:322` و`tests/infrastructure/finance/test_finance_repository.py:129` تؤكد `payment.invoice_id` لدفعات الفواتير | سلوك غير متغيّر؛ لا اختبار قائم يفترض `NOT NULL` على مستوى القيد أو يعتمد على رفض `NULL`. **لا تعديل مطلوب.** |
| 11 | `tests/api/business/test_finance_student_accounts_api.py:287` | `invoice_id is None` لصف عقد بلا فواتير | هذا حقل قراءة في `StudentAccountDTO` وليس `payments.invoice_id` — لا علاقة. |

---

## 3. الخلاصة

- **لا كسر للقراءات القائمة:** كل قراءة مالية تعتمد على الفواتير أو على `invoice_id` مُمرَّر صراحةً؛ ولا مسار يقرأ `payments.invoice_id` بافتراض أنه غير فارغ.
- **AR لا يتغيّر:** الرصيد المشتق للحساب ليس بنداً من بنود الذمم المدينة ولا يُجمع مع `SUM(invoices.balance)` (ADR-049 §3.7).
- **العقد الحدثي محفوظ:** `PaymentRecorded` يبقى بمرسى فاتورة إلزامي؛ دفعة الحساب حدث منفصل.
- **المستندات محمية:** لا إيصال ولا سرد مستندي لدفعة الحساب في هذه الشريحة (`ADR-049 Q6`)، بتغييرين محصورين في `builtin_sources.py`.
- **الترحيل آمن:** كل الصفوف القائمة تحقق `(invoice_id IS NOT NULL AND billing_account_id IS NULL)` تلقائياً؛ لا backfill ولا إعادة كتابة.

**النتيجة: الفحص مكتمل — لا مانع من كتابة الـmigration الإضافية.**
