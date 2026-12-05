# ADR-049 — حساب الفوترة العائلي (`BillingAccount`) — مسودة للاعتماد

**الحالة:** `RATIFIED — EFFECTIVE 2026-12-05 — ARCHITECTURE ONLY — NO IMPLEMENTATION AUTHORIZED`
**التاريخ:** 2026-12-05
**التصديق:** تعليم مالك صريح في جلسة العمل 2026-12-05: «أعتمد ADR-049» (منقول في §13)
**الجهة المخوّلة:** Project Owner + Architecture Board
**الصك المصدر:** `governance/FINANCE-F-DP-01-OWNER-DECISION-INSTRUMENT-2026-12-05.md` (`F-DP-01 = D`)
**الموقع المقترح بعد الاعتماد:** `docs/architecture/adr/ADR-049-family-billing-account.md`
**يعدّل:** `ADR-035` (§3 · §4 · §10 · §11) · `ADR-037` (§18.7 · §18.8)
**لا يعدّل:** `ADR-040` · `ADR-045` · `ADR-047` · `ADR-048` · `R1.6`
**ملاحظة:** هذا الملف نُقل إلى `docs/architecture/adr/ADR-049-family-billing-account.md` بعد التصديق؛ ويبقى هذا الأصل في `governance/` كسجل إصدار. أي تعديل لاحق يكون بملحق على نسخة `docs/`.

---

## 1. السياق

`F-DP-01` حُسم باتجاه `D`: **العقد يبقى حامل الالتزام، ويُضاف حساب فوترة عائلي أداةً للتحصيل.** السبب وقائعي ومسجّل:

- توجد دفعات عائلية غير محدَّدة الابن/الالتزام (تأكيد المالك 2026-12-05).
- تُقبل دفعة أكبر من المستحق لتبقى رصيداً (تأكيد المالك 2026-12-05).
- الوضع الحالي يمنع الحالتين بنيوياً: `payments.invoice_id NOT NULL` (`models/billing.py:205-207`)، و`amount > balance` مرفوض (`domains/finance/entities/invoice.py:145-148`)، و`refunds.invoice_id NOT NULL` (`models/billing.py:247-249`).
- `ADR-035` رفض `billing_accounts` و`payment_allocations` و`ledger_entries` صراحةً (`ADR-035 §3/§4/§11`).
- `ADR-037 §18.7` يفرض «سطحاً مالياً صفرياً» على نموذج الأطراف، ويحظر `payer_id` و`family_account` و`family_invoice` (`ADR-037:657-674`).
- التوجيه المسجّل للمالك (`backend/governance/FAMILY_LEVEL_FINANCIAL_RESPONSIBILITY_GOVERNANCE_REVIEW.md §5.2`) ينصّ على بقاء الدفعة غير المحدَّدة رصيداً عائلياً عاماً حتى يقرر الإدارة تخصيصها — وهو **غير مُصادق** وغير منفَّذ.

**لذلك هذا الـADR ضروري:** تنفيذ `D` بلا تعديل صريح لهذين الـADRين = خرق حوكمي مباشر.

---

## 2. القرار (مقترح)

| # | القرار |
|---|---|
| `D-1` | يُنشأ كيان `BillingAccount` مملوكاً لـ**Finance**، يستقبل الدفعات غير المنسوبة. |
| `D-2` | **لا فاتورة عائلية.** `invoices.contract_id` يبقى FK واحداً إلى عقد تسجيل واحد. |
| `D-3` | `payments.invoice_id` يصبح **nullable**، ويُضاف `payments.billing_account_id`، بقيد `XOR` صارم. |
| `D-4` | **لا رصيد مخزَّن على الحساب.** الرصيد **مشتق** من صفوف الدفعات/الاستردادات/التخصيصات. |
| `D-5` | **لا `LedgerEntry` ولا قيد مزدوج.** الحساب حساب فرعي مشتق، لا دفتر أستاذ. |
| `D-6` | عضوية الحساب تُربط بـ**الطالب** (`student_id`)، لا بوليّ الأمر. |
| `D-7` | **لا حقل مالي على `guardians` أو `student_guardians`** — الحظر يبقى كما هو. |
| `D-8` | لا تخصيص تلقائي: دفعة الحساب **لا تغيّر** أي `invoice.balance`. التخصيص = `F-DP-02`. |
| `D-9` | **لا دور مالي جديد** (`P3-D3` قائم)؛ تُضاف أكواد صلاحية فقط، وتحتاج تصريحاً منفصلاً. |
| `D-10` | لا `CashSession` ولا صندوق ولا خصم إخوة ولا دفتر أستاذ. |

---

## 3. النموذج

### 3.1 `billing_accounts`

| العمود | النوع | القيود |
|---|---|---|
| `id` | `String(36)` | PK |
| `tenant_id` | `String(36)` | NOT NULL، index |
| `currency` | `String(10)` | NOT NULL، default `DZD` |
| `label` | `String(200)` | NOT NULL — وصف بشري («حساب عائلة …») |
| `status` | enum `billingaccountstatus` | `OPEN` · `CLOSED` |
| `created_at` | `DateTime` | NOT NULL |
| `closed_at` | `DateTime` | NULL |
| `version` | `Integer` | NOT NULL، default 1 |

**لا `guardian_id`. لا `balance`. لا `family_id`.**

### 3.2 `billing_account_members`

| العمود | النوع | القيود |
|---|---|---|
| `id` | `String(36)` | PK |
| `tenant_id` | `String(36)` | NOT NULL |
| `billing_account_id` | `String(36)` | FK → `billing_accounts.id`، NOT NULL |
| `student_id` | `String(36)` | FK → `students.id`، NOT NULL، **مرجع هوية فقط** |
| `created_at` | `DateTime` | NOT NULL |

`UNIQUE (tenant_id, billing_account_id, student_id)`.
Finance **لا يقرأ** حالة الطالب الأكاديمية ولا يكتب في Students BC — نفس نمط `enrollment_id` في `ADR-035 §6`.

**تعدد الحسابات — محسوم (`Q2`، 2026-12-05):** لا قيد على انتماء الطالب لأكثر من حساب. القيد على التخصيص (`F-DP-02`) لا على العضوية. لذلك **لا يُضاف** `UNIQUE (tenant_id, student_id)`.

### 3.3 ربط الدفعة (`XOR`)

```sql
CHECK (
  (invoice_id IS NOT NULL AND billing_account_id IS NULL)
  OR (invoice_id IS NULL AND billing_account_id IS NOT NULL)
)
```

| الحالة | `invoice_id` | `billing_account_id` | الأثر على `invoice.balance` |
|---|---|---|---|
| دفعة فاتورة (الحالي) | موجود | NULL | يُخفَّض (كما اليوم) |
| دفعة حساب (جديد) | NULL | موجود | **لا يُخفَّض** — تبقى ذمّة الفاتورة قائمة |

### 3.4 الرصيد المشتق

```
derived_credit(account) =
      Σ payments.amount   WHERE billing_account_id = account
    − Σ refunds.amount    WHERE billing_account_id = account   (عند تفعيل المسار)
    − Σ allocations.amount WHERE billing_account_id = account   (F-DP-02)
```

- يُحسب عند القراءة، ولا يُخزَّن.
- **لا يُعدّ جزءاً من AR.** ذمّة الفواتير (`SUM(invoice.balance)`) تبقى المقياس الوحيد للذمم.
- الرصيد المشتق **التزام على المنشأة**، لا ذمّة عليها. هذا تمايز محاسبي يجب أن يظهر في أي تقرير.

### 3.5 الاسترداد

`refunds.invoice_id` إلزامي اليوم. استرداد رصيد الحساب يحتاج `refunds.billing_account_id` بنفس قيد `XOR`.

**موقف هذه المسودة:** `CLOSED FOR THIS PHASE` — لا أُعدّل جدول `refunds` في هذه المرحلة (`Q5`، قرار المالك 2026-12-05). استرداد رصيد الحساب **خارج نطاق `ADR-049`** ويحتاج ملحقاً أو `ADR` منفصلاً.

### 3.6 الإيصالات

`ADR-045 T5` يبني الإيصال على فاتورة. دفعة بلا فاتورة **لا تملك اليوم** مستنداً. **القرار (`Q6`، 2026-12-05):** لا مستند آلي لدفعة الحساب في هذه المرحلة؛ تُسجَّل الدفعة ويُطبع إيصال يدوي عند الحاجة — وهو اتفاق `P3-D2` (الإيصال عند الطلب).

### 3.7 التقارير — فصل لا دمج

**القرار (`Q9`، 2026-12-05):** أي عرض عائلي يعرض **بندين منفصلين**:

1. **ذمّة الفواتير:** `SUM(invoices.balance)` للأعضاء — هذه هي AR.
2. **الرصيد المشتق:** `derived_credit` لكل حساب.

**يُمنع** جمعهما في رقم واحد، ويُمنع تسمية مجموعهما «رصيد العائلة». الخلط بينهما ينتج تبايناً مع AR بلا إصلاح صامت.

---

## 4. الثوابت (Invariants)

| # | الثابت |
|---|---|
| `I-1` | كل دفعة تحمل مرسىً واحداً بالضبط (فاتورة XOR حساب). |
| `I-2` | دفعة الحساب لا تغيّر `invoice.balance` ولا `invoice.status`. |
| `I-3` | `derived_credit` لا يكون سالباً؛ محاولة استرداد/تخصيص تتجاوزه تُرفض. |
| `I-4` | عملة الحساب = عملة الفاتورة عند التخصيص. |
| `I-5` | دفعة الفاتورة تبقى مقيّدة بـ`amount ≤ balance`. |
| `I-6` | الحساب لا يُغلق ورصيده المشتق ≠ 0. |
| `I-7` | لا حقل مالي على أي كيان في Students BC. |
| `I-8` | `SUM(invoice_lines.amount) = invoices.amount` — لا يتغيّر. |
| `I-9` | كل الصفوف `tenant_id` إلزامي (ADR-027). |
| `I-10` | لا تخصيص إلا لعضو في الحساب (`Q3`). |

---

## 5. دورة الحياة

```
BillingAccount:  OPEN ──(close: credit = 0)──► CLOSED   (نهائي، لا delete)
Payment:         يُسجَّل مرة واحدة، لا يُعدَّل؛ التصحيح باسترداد/عكس
```

- **لا إعادة فتح** حساب مغلق (نمط `CANCELLED` النهائي في `ADR-035 §5`).
- **لا حذف** — لا `finance.billing_account_delete`.

---

## 6. الصلاحيات (مقترحة — غير مُصدَّرة)

| الكود | الغرض |
|---|---|
| `finance.billing_account_view` | عرض الحساب والأعضاء والرصيد المشتق |
| `finance.billing_account_create` | إنشاء حساب + إدارة الأعضاء |
| `finance.billing_account_close` | إغلاق حساب برصيد صفر |
| `finance.payment_record` | **يُعاد استخدامه** لتسجيل دفعة الحساب (لا كود جديد) |

**لا دور جديد** — `P3-D3` يبقى سارياً. الأكواد الثلاثة تحتاج تصريحاً منفصلاً قبل البذر.

---

## 7. الأحداث

| الحدث | الحمولة الدنيا |
|---|---|
| `BillingAccountOpened` | `billing_account_id`, `tenant_id`, `currency`, `label` |
| `BillingAccountClosed` | `billing_account_id`, `tenant_id`, `closed_at` |
| `BillingAccountPaymentRecorded` | `payment_id`, `billing_account_id`, `tenant_id`, `amount`, `method` |

**لماذا حدث جديد بدل توسيع `PaymentRecorded`؟** لأن `PaymentRecorded` في الكتالوج المعتمد يحمل `invoice_id` إلزامياً. توسيعه يغيّر عقداً قائماً؛ إضافة حدث مستقل **إضافية** ولا تكسر أي مستهلك. (`PaymentRecordedConsumer` معطّل أصلاً — لا يُفعَّل بموجب هذا الـADR.)

---

## 8. شكل الهجرة (مقترح — غير مصرّح)

**إضافية بالكامل، بلا backfill:**

1. `CREATE TABLE billing_accounts` + `CREATE TABLE billing_account_members` + الفهارس.
2. `ALTER TABLE payments ALTER COLUMN invoice_id DROP NOT NULL` + `ADD COLUMN billing_account_id` + `ADD CONSTRAINT ... CHECK`.
3. `CREATE TYPE billingaccountstatus`.

**السلامة الرجعية:** كل الصفوف القائمة تحقّق `XOR` تلقائياً (`invoice_id` موجود، `billing_account_id` NULL). لا صف يُعاد كتابته.

**التراجع:** ممكن فقط إذا لم توجد صفوف `billing_account_id`؛ وإلا فالتراجع يفقد بيانات. تُوثَّق كـ`IRREVERSIBLE AFTER FIRST ACCOUNT PAYMENT`.

**`refunds`:** لا تُمسّ في هذه الهجرة (§3.5).

---

## 9. التعديلات الصريحة على الـADRين

### 9.1 `ADR-035`

| الموضع | النص القائم | التعديل |
|---|---|---|
| §3 Bounded Context | رفض `BillingAccount` | يُستثنى `BillingAccount` من الرفض؛ Finance يبقى **AR + تحصيل**، لا دفتر أستاذ |
| §4 Catalog | `billing_accounts` جدول مرفوض | يُضاف ككيان معتمد رابع |
| §10 Authorization | 7 أكواد | تُضاف 3 أكواد (§6) — بتصريح منفصل |
| §11 Vocabulary | `billing account` مرفوض | يُحرَّر `billing account` · `account payment` · `account credit`؛ يبقى مرفوضاً: `ledger entry` · `cash session` · `general ledger` · `payment allocation` (حتى `F-DP-02`) |

### 9.2 `ADR-037`

| الموضع | النص القائم | التعديل |
|---|---|---|
| §18.7 | «No payer field … not on any Finance table» | يُستثنى **`BillingAccount` وحده**؛ يبقى الحظر على كل كيان في Students BC |
| §18.7 | «No family invoice» | **يبقى** — لا فاتورة عائلية |
| §18.7 | «No `payment_allocations`» | **يبقى** حتى `F-DP-02` |
| §18.8 | `family_account` · `payer_id` مرفوضة | يبقى رفضها على Guardians؛ يُحرَّر فقط `billing_account*` داخل Finance |
| §18.7/§18.10 | اختبار منع السطح المالي على Guardian | **يبقى إلزامياً** بلا تغيير |

**قاعدة التفسير:** هذا الـADR يحرّر **تسماً واحداً في سياق واحد** (Finance)، ولا يفتح الباب لتفسير موسّع.

---

## 10. ما لا يفعله هذا الـADR

- لا `LedgerEntry` ولا قيد مزدوج ولا دفتر أستاذ ولا صندوق.
- لا فاتورة عائلية ولا تعديل على `invoices.contract_id`.
- لا تخصيص (`F-DP-02`) ولا خصم إخوة ولا خصم نسبة.
- لا حقل مالي على ولي الأمر.
- لا استرداد من رصيد الحساب (§3.5).
- لا إيصال لدفعة الحساب (§3.6).
- لا كود ولا هجرة ولا صلاحية قبل توقيع مستقل.

---

## 11. الأسئلة الحاجزة — مُجابة (2026-12-05)

اعتمد المالك التوصيات العشر في 2026-12-05. لم تبقَ أسئلة حاجزة **للتصديق**؛ وتبقى مواضع تنفيذية تُحسم في `F-DP-02` أو في التصميم التقني.

| # | السؤال | القرار المعتمد |
|---|---|---|
| `Q1` | عضو الحساب | **الطالب** (`student_id`) |
| `Q2` | تعدد الحسابات | **مسموح** — لا قيد على الطالب |
| `Q3` | الدفع عن غير عضو | **ممنوع** — العضوية شرط للتخصيص (`F-DP-02`) |
| `Q4` | من يُنشئ/يُغلق | أكواد `finance.billing_account_create` / `_close` — **بلا دور جديد** |
| `Q5` | استرداد رصيد الحساب | **خارج النطاق** — مرحلة لاحقة |
| `Q6` | إيصال دفعة الحساب | **لا مستند آلي** — إيصال يدوي عند الطلب |
| `Q7` | الإغلاق برصيد > 0 | **ممنوع** — تخصيص أو استرداد أولاً |
| `Q8` | اختلاف العملة | **ممنوع** — تطابق إلزامي |
| `Q9` | تقرير العائلة | **بندان منفصلان** — لا دمج مع AR |
| `Q10` | الاختبارات | **نعم** — ضمن اختبارات المال المستهدفة |

**ما يبقى مفتوحاً بعد هذه الإجابات:** آلية التخصيص نفسها (`F-DP-02`) · مسار استرداد الحساب · مستند دفعة الحساب · بذر الصلاحيات (تصريح منفصل). لا شيء منها يحجب تصديق هذا الـADR.

---

## 12. الأثر

| البعد | الأثر |
|---|---|
| `ADR-035` | تعديل 4 مواضع — **لا إعادة كتابة** |
| `ADR-037` | تعديل تسماً واحداً في سياق واحد |
| `Finance V1` | **لا يتغيّر**؛ `V1` مكتمل حوكمياً ويبقى كذلك |
| `S2` | يصبح مؤهَّلاً بعد التصديق |
| `S3` | يبقى محجوباً بـ`F-DP-02` |
| AR | لا تغيير؛ رصيد الحساب **ليس** AR |
| اختبارات | لا تُمسّ القائمة؛ تُضاف اختبارات `XOR` والرصيد المشتق ودخولها في اختبارات المال المستهدفة (`Q10`) |

---

## 13. التصديق

| الفعل | الاسم | التاريخ |
|---|---|---|
| ☑ **أعتمد `ADR-049` كما هو** | Project Owner | 2026-12-05 |
| ☐ أعتمد مع تعديل (ملحق) | ______ | ______ |
| ☐ أؤجل | ______ | ______ |

**نص التعليم الحرفي:** «أعتمد ADR-049».

**الأثر:** `ADR-049` نافذ من 2026-12-05 كقرار معماري. يعدّل `ADR-035 §3/§4/§10/§11` و`ADR-037 §18.7/§18.8` في الحدود المذكورة في §9 فقط.

**لا يصرّح هذا التوقيع بـ:** كود · schema · migration · API · صلاحية · بذر · فتح `F-DP-02` · فتح `S2` تنفيذياً.

**حالة الأسئلة:** `Q1…Q10` معتمدة من المالك 2026-12-05 (§11).

---

**النهاية. `ADR-049 — RATIFIED 2026-12-05 — AMENDS ADR-035 §3/§4/§10/§11 AND ADR-037 §18.7/§18.8 — NO IMPLEMENTATION AUTHORIZED`**
