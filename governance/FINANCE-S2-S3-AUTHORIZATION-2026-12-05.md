# صك تصريح تنفيذ `S2 + S3` — الحساب العائلي وتخصيص الدفعات (Backend فقط)

**الحالة:** `AUTHORIZED — PROJECT OWNER — 2026-12-05`
**النوع:** تصريح تنفيذ شريحة `S2 + S3` — وثيقة حاكمة، ليست كوداً.
**الأساس:** `governance/FINANCE-S2-S3-IMPLEMENTATION-AUTHORIZATION-BRIEF-2026-12-05.md` (§7 النص المطلوب) + `ADR-049` و`ADR-050` (`RATIFIED`) + `F-DP-01 = D` / `F-DP-02 = C`.
**فحص الأثر السابق للكود:** `governance/FINANCE-S2-S3-PAYMENTS-INVOICE-ID-NULLABLE-IMPACT-CHECK-2026-12-05.md`.

---

## 1. الوقائع

- في 2026-12-05 صرّح المالك بصيغة §7 المطابقة حرفياً:

  > **«أصرّح بتنفيذ S2 + S3 — Backend فقط»**

- التصريح صادر من الجهة المخوّلة (`Project Owner`) في الجلسة. **لا يدّعي هذا الصك توقيع جهة ثالثة.**
- لم يُكتب أي كود `S2 + S3` قبل هذا الصك.

## 2. داخل النطاق (كما في مذكرة التصريح §2)

| البند | المحتوى |
|---|---|
| `M-1` | `billing_accounts` + enum `billingaccountstatus` (`OPEN` / `CLOSED`) |
| `M-2` | `billing_account_members` + `UNIQUE (tenant_id, billing_account_id, student_id)` |
| `M-3` | `payment_allocations` + `UNIQUE (reversal_of_id)` |
| `M-4` | `payments`: `invoice_id → NULL`، `billing_account_id`، قيد XOR `ck_payment_single_anchor` |
| `M-5` | **لا تغيير** على `invoices` · `invoice_lines` · `financial_contracts` · `refunds` |
| `A-1…A-7` | `BillingAccount` · `PaymentAllocation` · `RecordAccountPayment` · `ProposeAllocation` (FIFO، قراءة فقط) · `AllocatePayment` + `ReverseAllocation` · `CloseBillingAccount` · رصيد مشتق بلا عمود |
| `E-1…E-9` | 11 مسار `/finance/accounts…` + `/finance/allocations/{id}/reverse` |
| الصلاحيات | خمسة أكواد فقط، **بلا دور جديد** |
| الأحداث | `BillingAccountOpened` · `BillingAccountClosed` · `BillingAccountPaymentRecorded` · `PaymentAllocated` · `PaymentAllocationReversed` |

## 3. خارج النطاق صراحةً (كما في المذكرة §8)

لا frontend · لا استرداد من رصيد الحساب · لا إيصال آلي لدفعة الحساب · لا `LedgerEntry` ولا `CashSession` ولا `PaymentRequest` · لا بيع كتب ولا `v1.2` ولا `S4…S7` · لا تفعيل `PaymentRecordedConsumer` ولا `TD-07-A G2` · لا إعادة استخدام حدث `PaymentAllocated` القديم من الكتالوج · لا تغيير على أي عدّاد/قاعدة مالية قائمة.

## 4. قيود التنفيذ

- الرصيد **مشتق** ولا يُخزَّن؛ ولا يُجمع مع `SUM(invoices.balance)` (ADR-049 §3.7).
- الدفعة تحمل مرسى واحداً فقط: فاتورة أو حساب (XOR على الـaggregate والـDB).
- تخصيص الحساب لا يتجاوز الرصيد المشتق ولا رصيد الفاتورة؛ العكس صف جديد مؤرَّخ لا يعدّل الأصل.
- الاختبارات على SQLite مؤقتة أو قواعد مسوّدة فقط (`edunova_test` / scratch)؛ **لم تُلمس قاعدة `edunova` الحيّة**.
- تطبيق الهجرة على قاعدة التطوير/الإنتاج يحتاج موافقة تشغيلية منفصلة بعد نسخة احتياطية.
- عند التعارض بين هذا الصك والكود، يُوقف التنفيذ ويُطلب قرار.

## 5. معايير القبول

مطابقة §3 في المذكرة (`T-1…T-12`)، لا انحدار في الاختبارات المالية القائمة، roundtrip على SQLite وPostgreSQL scratch، وسجل تحقق مؤرَّخ.

**النهاية. `S2 + S3 AUTHORIZED — BACKEND ONLY — 2026-12-05`**
