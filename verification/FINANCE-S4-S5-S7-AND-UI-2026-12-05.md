# سجل تحقق مؤرَّخ — Finance `S4` + `S5` + `S7` والواجهة الأمامية

**التاريخ:** 2026-12-05
**الفرع:** `release/pilot-sprint1-task2-metadata-fix`
**الأساس الحاكم:** `governance/FINANCE-COMPLETION-AUTHORIZATION-2026-12-05.md` (التصريح الشامل النافذ).
**السابق:** `S2 + S3` منفّذان ومُتحقَّقان — `verification/FINANCE-S2-S3-BILLING-ACCOUNTS-2026-12-05.md` — commit `6006b20` مدفوع.

> هذا السجل يوثّق ما نُفِّذ وتحقّق فعلياً في هذه الشريحة. لا يدّعي اعتماداً خارجياً، ولا يعدّل سجلات سابقة.

---

## 1. القرارات المنفّذة (كما في الصك)

| المعرف | القرار المنفَّذ |
|---|---|
| `F-DP-03` (`S4`) | السعر على **نسخة الحزمة**: `book_packages.price_amount NUMERIC(12,2)` + `currency VARCHAR(10)` (nullable، `NULL` = بلا سعر). `groups.book_package_id` يشير إلى `book_packages.entity_id` (نص، بلا FK — التحقق تطبيقي). Finance ينسخ `book_fee` + `book_package_version_id` عند إنشاء العقد ويضع بند `BOOKS` في **الفاتورة الأولى فقط**. لا تجاوز لسعر الحزمة بالخصم. لا `GroupPriceSet`. |
| `F-DP-04` (`S5`) | بيع الكتب = التزام مالي واحد على عقد التسجيل القائم: كمية `>= 1`، وسعر الوحدة **يُلتقط من الطلب**، ومنتج ساري من **نفس مستوى مجموعة التسجيل** وإلا 422، ولا عقد فعّال → 409، ولا مخزون. `BookSale` + بنوده + فاتورة `INV-{contract8}-B{token12}` ببنود `BOOKS` فقط. |
| `S7` | `refunds.created_by` نص nullable من هوية الـAPI؛ `refunds.reason_code VARCHAR(32)` بقيد `CHECK` على (`DUPLICATE`,`WITHDRAWAL`,`OVERPAYMENT`,`ERROR`,`GOODWILL`,`OTHER`) مع بقاء `reason` إلزامياً؛ `refunds.payment_id` مفعَّل مع سقف الدفعة (≤ مبلغ الدفعة − مرتجعاتها السابقة) وسقف الفاتورة `RT-1`. لا workflow موافقات، ولا حذف/تعديل. |
| `GC-4` / `GC-7` / `GC-11` | سحب `BR-FIN-029` (لا `CashSession`)؛ الإيصال عند الطلب؛ لا دور أمين صندوق — صلاحيات فقط. |

---

## 2. الخلفية — ما أُضيف

### `S4` — سعر الحزمة وإسناد المجموعة
- `book_packages.price_amount` + `currency` (entity/DTO/مخطط/API/ORM).
- `groups.book_package_id` (entity/table/mapper/DTO/commands/handlers/API).
- `validate_book_package` في `GroupHandlers`: الحزمة موجودة، سارية، ومستواها يطابق مستوى المجموعة.
- `financial_contracts.book_fee` + `book_package_version_id` (`ContractCreated` + DTO/schema/API).
- `GroupPackagePriceReadModel` — قارئ قراءة فقط يحلّ النسخة السارية ويستخدم سعرها؛ نسخة سارية بلا سعر = بلا رسم (لا يرث سعر نسخة أقدم). لا كتابة في Books/Group.
- `CreateContractHandler`: يحلّ السعر عند الإنشاء، يتحقق من تطابق العملة، وينسخ السعر + نسخته؛ `_invoice_line_items` و`_first_period_invoice` يضيفان بند `BOOKS` في الفاتورة الأولى فقط.
- `StudentAccountReadModel`: يضم `book_fee` في مجموع العقود غير الشهرية.

### `S5` — بيع الكتب
- `BookSaleId`, `BookSale`/`BookSaleItem` + `BookSaleRecorded` + repository protocol/SQLAlchemy + mapper + جداول.
- `BookSaleCatalogReadModel` — يقرأ مستوى مجموعة التسجيل والنسخة السارية للمنتج.
- `RecordBookSaleHandler`: 409 بلا عقد فعّال، 422 لمنتج/مستوى غير سليم، سعر الوحدة من الطلب، فاتورة `BOOKS` فقط، `SUM(lines) == invoice.amount`.
- `GetBookSaleByIdHandler` + `ListBookSalesHandler`.
- API: `POST/GET /finance/book-sales` و`GET /finance/book-sales/{id}` مع `_probe_book_sale_owned`.
- كودا الصلاحية `finance.book_sale_create` / `finance.book_sale_view` أُضيفا إلى `seed_identity_roles.py`.

### `S7` — بقايا المرتجعات
- `Refund.reason_code` / `created_by` / `payment_id` (entity + `RefundRecorded` + DTO + commands + schemas + mapper + جداول + `CHECK`).
- `CreateRefundHandler`: يتحقق أن الدفعة على نفس الفاتورة، ويمنع تجاوز (مبلغ الدفعة − مرتجعاتها السابقة)، إضافة إلى `RT-1`.
- API يمرّر `_current_user_id` إلى `CreateRefundCommand`.

---

## 3. الهجرة `e9f5a3c2b1d7` (تراكمية، additive)

`down_revision = d8e4f2a6c1b9`. تخلق:
- `book_packages.price_amount` / `currency`
- `groups.book_package_id` + `ix_groups_book_package_id`
- `financial_contracts.book_fee` / `book_package_version_id` + `ck_contract_book_fee_provenance`
- `refunds.reason_code` / `created_by` + `ck_refund_reason_code`
- `book_sales` / `book_sale_items` (+ CHECKs + FK + الفهارس)

بلا backfill: كل صف قديم يبقى `NULL` في الأعمدة الجديدة.

**Roundtrip على SQLite مؤقت** (`%TEMP%\opencode\edunova_s4s5s7_migration_scratch.db`): `upgrade head` = `e9f5a3c2b1d7` بكل الأعمدة/الجداول، ثم `downgrade -1` عاد إلى `d8e4f2a6c1b9` وحُذفت الجداول/الأعمدة.

**Roundtrip على PostgreSQL مؤقت** (استكمالاً لبند الصك §8 — قاعدة `edunova_s4s5s7_roundtrip` على PostgreSQL 17.10، بُنيت من الصفر ثم أُسقطت):
| الخطوة | النتيجة |
|---|---|
| `CREATE DATABASE` (فارغة) + `alembic upgrade head` | السلسلة الكاملة قابلة لإعادة التشغيل من الصفر → **`e9f5a3c2b1d7` · 87 جدولاً** |
| فحص كائنات S4/S5/S7 بعد الترقية | الأعمدة السبعة حاضرة · `book_sales`/`book_sale_items` موجودان (0 صف) · القيود الستة موجودة |
| `alembic downgrade -1` | **`d8e4f2a6c1b9` · 85 جدولاً** · الأعمدة والجداول والقيود **اختفت كلها** |
| `alembic upgrade head` (ثانية) | عاد **`e9f5a3c2b1d7` · 87 جدولاً** بنفس الأعمدة/القيود |
| الحذف | `DROP DATABASE` — القاعدة المؤقتة أُسقطت، وقاعدة التطوير `edunova` لم تُمَس (بقيت `e9f5a3c2b1d7`، 87 جدولاً، وعدّادات الصفوف 5/5/4/1/0 كما هي) |

**التطبيق على قاعدة التطوير `edunova`:**
| الخطوة | النتيجة |
|---|---|
| النسخة الاحتياطية | JSON كامل خارج المستودع: **85 جدولاً / 2,634 صفاً** عند `d8e4f2a6c1b9` — `C:\Users\abdos\AppData\Local\Temp\opencode\edunova_pre_s4s5s7_20261205.json` (2,081,365 بايت) — SHA-256: `B885B5DCB5BD11CFD4CC988783384731D40EB8924A201CAB01188A797B914565` |
| الترقية | `alembic upgrade head` → `d8e4f2a6c1b9 → e9f5a3c2b1d7` نجحت |
| الجداول | 85 → 87 (`book_sales` / `book_sale_items` موجودة، 0 صف) |
| مطابقة البيانات | 84 جدولاً سابقاً **مطابق صفاً بصف وحقلاً بحقل** للنسخة الاحتياطية (0 اختلاف عند إسقاط الأعمدة الجديدة من المقارنة) |
| الأعمدة الجديدة | `book_packages.price_amount numeric(12,2)` / `currency varchar(10)` · `groups.book_package_id varchar(36)` · `financial_contracts.book_fee numeric(12,2)` / `book_package_version_id varchar(36)` · `refunds.reason_code varchar(32)` / `created_by varchar(36)` — كلها nullable بالنوع الصحيح. (`refunds.payment_id` كان موجوداً قبل الهجرة؛ S7 فعّله في الكود فقط ولم يُضف عموداً.) |
| القيود | `ck_refund_reason_code` (`NULL OR IN (6 tokens)`) · `ck_contract_book_fee_provenance` (`NULL OR (>=0 AND provenance NOT NULL)`) · قيود `book_sales`/`book_sale_items` + FK `fk_book_sale_items_sale` |
| الأرصدة | `payments=4` · `invoices=5` · `invoice_lines=5` · `refunds=1` · `financial_contracts=5` · `book_packages=35` · `groups=8` — كلها بلا تغيير |
| الأعمدة الجديدة | كلها `NULL` في الصفوف القائمة (لا backfill) |

---

## 4. الاختبارات

### الخلفية
- اختبارات API للشريحة: `backend/tests/api/business/test_finance_s4_s5_s7_api.py` — **10 passed** (سعر الحزمة/بند `BOOKS`، حزمة بلا سعر، نسخة سارية بلا سعر لا ترث سعراً قديماً، بيع كتب + فاتورة `BOOKS`، 409، 422، رفض بيع بمجموع صفر 400، رمز/فاعل المرتجع، رفض رمز غير معروف 400، سقف الدفعة 400).
- تحديثات الاختبارات المتأثرة بتقدّم رأس الهجرة ومصفوفة الصلاحيات:
  - 20 تأكيد `single head` من `d8e4f2a6c1b9` إلى `e9f5a3c2b1d7`.
  - `tests/infrastructure/identity/test_seed_identity_roles.py`: المصفوفة القانونية من `202 (98/98/6)` إلى **`206 (100/100/6)`** بسبب كودي بيع الكتب.
  - `tests/api/identity/test_seed_super_admin_enumeration.py`: من 98 إلى 100.
  - استبدال `HTTP_422_UNPROCESSABLE_ENTITY` المهجور بـ`HTTP_422_UNPROCESSABLE_CONTENT` في `_fail` (Finance) — كما هو مطلوب لمسار S5 الجديد.
- **الحزمة الكاملة للخلفية (`python -m pytest tests -q`):** **4,989 passed · 4 skipped · 0 failed** (1,506.63s). المرجع السابق للشريحة: 4,978 passed · 4 skipped · 0 failed.
  - بعد بدء هذه الحزمة عُدِّلت ملفات صغيرة (طول ذيل رقم فاتورة بيع الكتب · حارس مجموع بيع > 0 في الكيان · تحقق إخلاء/تغيير الحزمة عند تغيير مستوى المجموعة · **قارئ سعر الحزمة يقرأ سعر النسخة السارية وحدها** · إضافة اختبارات)، وأُعيد تشغيل الاختبارات المستهدفة لها بعد التعديل: `tests/api/business/test_finance_s4_s5_s7_api.py` = **10 passed** · `tests/domains/finance tests/application/finance` = **118 passed** · `tests/api/business/test_groups_api.py tests/application/group tests/domains/group` = **93 passed**.

### الواجهة الأمامية
- `npx tsc --noEmit` — نظيف.
- `npx vitest run` — **982 passed · 1 failed** من 983.
  - الفشل الوحيد: `src/screens/Schedule.act08.test.tsx` — **فشل مُسبق قائم**، الملف غير معدَّل في هذه الشريحة (تحقق: غير موجود في `git status`).
  - المرجع قبل الشريحة: 972 passed · 1 failed (نفس الاختبار) من 973. الاختبارات الجديدة: 10 (8 لشاشتي بيع الكتب/الحسابات — تشمل رفض البيع بمجموع صفر — + 2 لدالة `contractTotal`).

---

## 5. الواجهة الأمامية — ما أُضيف

- `frontend/src/api/client.ts`: أنواع/طرق `BookSale` و`BillingAccount`/`PaymentAllocation`/`AllocationProposal`، حقول `Group.book_package_id`، سعر الحزمة، `FinanceContract.book_fee`، حقول المرتجع `reason_code`/`created_by`.
- `BookSales.tsx` + مسار `/finance/book-sales` + عنصر تنقل (صلاحية `finance.book_sale_view`) — بيع كتب بسعر وحدة مُلتقط، بلا سعر كتالوج.
- `BillingAccounts.tsx` + مسار `/finance/billing-accounts` + عنصر تنقل — فتح حساب، أعضاء، دفعة على الحساب (لا تحرّك فاتورة)، اقتراح FIFO، تخصيص مؤكَّد بسبب، وعكس مسجَّل (صف جديد).
- `BookPackageForm.tsx` / `BookPackagesList.tsx`: سعر الحزمة وعملتها + عمود السعر.
- `GroupForm.tsx` / `GroupDetail.tsx`: اختيار/عرض الحزمة؛ الإرسال فقط عند التغيير في التعديل، ويُمسح عند تغيير المستوى/البرنامج/المادة.
- `ContractDetail.tsx` / `ContractForm.tsx`: عرض `book_fee` وتوضيح آلية التقاطه.
- `InvoiceDetail.tsx`: `reason_code` + ربط الدفعة + عمود Cause للمرتجع.
- `permissionMessages.ts`: رسائل أكواد S4/S5 وS2/S3.
- `financeFormat.ts` + اختباره: `contractTotal` يضيف `book_fee` وفواتير بيع الكتب المستقلة مرة واحدة.

---

## 6. فحص الدخان على قاعدة التطوير (قراءة فقط)

عبر `TestClient` مع توكن `super_admin`، طلبات `GET` فقط؛ أعداد الصفوف قبل/بعد متطابقة (`unchanged=True`):

| المسار | النتيجة |
|---|---|
| `GET /finance/book-sales` | 200 · 0 صف |
| `GET /finance/book-sales/{غير موجود}` | 404 |
| `GET /book-packages` | 200 · الحقول `price_amount` + `currency` حاضرة |
| `GET /groups` | 200 · الحقل `book_package_id` حاضر |
| `GET /finance/contracts` | 200 · 5 صفوف · الحقل `book_fee` حاضر |
| `GET /finance/student-accounts` | 200 |
| `GET /finance/refunds/{موجود}` | 200 · الحقول `reason_code` + `created_by` + `payment_id` حاضرة |

لم تُكتب أي بيانات مالية: كل الاستعلامات في حالة قراءة وانتهت بـ`ROLLBACK`.

### 6.1 ضبط مصفوفة الصلاحيات على قاعدة التطوير (2026-12-05)

قاعدة التطوير كانت تحمل المصفوفة القديمة **190 صفاً (92/92/6)**. شُغِّل الـseed التقاربي المعتمد `python -m scripts.seed_identity_roles` — **لا دور جديد، أكواد صلاحيات فقط** — فصار **206 صفاً (100/100/6)** وهو نفس المجموع المُختبَر.

- مقارنة كاملة مع النسخة الاحتياطية (`edunova_pre_s4s5s7_20261205.json`): **أُضيف 16 صفاً، حُذف 0**.
- الإضافات لكل من `super_admin` و`School Admin`: `finance.allocation_view` · `finance.payment_allocate` · `finance.billing_account_view` · `finance.billing_account_create` · `finance.billing_account_close` · `finance.book_sale_view` · `finance.book_sale_create` · `teachers.compensation.view` (الكود الأخير كان قديماً في المصفوفة القانونية ولم يكن على قاعدة التطوير؛ لم يُخترع في هذه الشريحة).
- `Teacher` بقي 6 بلا أي كود مالي. لم يُنشأ دور جديد، ولم يُمنح أي دور غير `super_admin`/`School Admin` أكواداً مالية.

---

## 7. خارج النطاق — لم يُنفَّذ

- `S6`/الاستحقاق و`PaymentRecordedConsumer` (يبقى معطّلاً) — يخصّ Schedule/Entitlement لا Finance.
- `TD-07-A G2` · `GroupPriceSet` · `LedgerEntry`/دفتر مزدوج · `CashSession` · `PaymentRequest` · تحويل الرصيد/الرصيد الدائن · تقارير مالية جديدة.
- لا إعادة كتابة `ADR-040`/`ADR-037`/`R1.6`، ولا تعديل على `DOMAIN_EVENT_CATALOG` القديم.
- بوابة الإنتاج: لا بيئة إنتاج محدَّدة.

## 8. قيود معروفة

1. `groups.book_package_id` بلا FK (يجمّع إصدارات الحزمة) — التحقق تطبيقي في `GroupHandlers`.
2. تراجع الهجرة على قاعدة التطوير مُتعذِّر عمداً بعد أول بيع كتب/دفعة حساب (بلا حذف مال)؛ الـroundtrip مُتحقَّق على SQLite مؤقت وPostgreSQL مؤقت (قاعدة منفصلة أُسقطت بعد الفحص).
3. `edunova_test` ما زالت غير قابلة للاستخدام (كلمة مرور `TEST_DATABASE_URL` غير صالحة) — لم تُمَس.
4. فشل `Schedule.act08` في الواجهة فشل مُسبق قائم خارج نطاق هذه الشريحة.
5. `F-DP-04/4` يذكر «مستوى البرنامج when group has no level»؛ لا يوجد في النموذج **مستوى واحد للبرنامج** (المستويات تُقرأ عبر المنهج)، لذلك مجموعة بلا مستوى تُرفض بـ422 صريح بدل تخمين مستوى. لا تسعير بلا مستوى.
6. السعر يُقرأ من **النسخة السارية وقت التعاقد** (لا من نسخة أقدم مسعّرة): نسخة سارية بلا سعر = `book_fee` فارغ وبلا بند `BOOKS`، ولا يُفرض سعر قديم بصمت. هذا مطابق لـ`F-DP-03 §3/4` ومغطّى باختبار مستقل.

**النهاية. `S4 + S5 + S7 + UI IMPLEMENTED — MIGRATION e9f5a3c2b1d7 APPLIED TO DEV DB — SQLITE+PG SCRATCH ROUNDTRIP OK — SMOKE READ-ONLY PASSED — FRONTEND 982 PASSED / 1 PRE-EXISTING FAILURE — 2026-12-05`**
