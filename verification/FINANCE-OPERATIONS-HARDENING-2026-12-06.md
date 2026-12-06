# Finance — تشديد العمليات (Outbox / نسخ / استعادة) — تقرير تحقّق — 2026-12-06

**الحالة:** `OPERATIONS HARDENING — IMPLEMENTED & VERIFIED — 2026-12-06`
**الأساس:** تعليم المالك في الجلسة: **«نفّذ»** استجابةً لقائمة النواقص المعروضة (`Finance V1` مكتمل؛ الناقص = بيئة إنتاج · `S6` مؤجَّل · ديون تشغيلية).
**النطاق المنفَّذ:** البند (١) فقط — الديون التشغيلية. **البند (٢) التقارير المالية لم يبدأ** (نطاق جديد يستثنيه خط الأساس الموقَّع `FINANCE-V1-SCOPE-BASELINE` §6 ويحتاج تصريحاً مستقلاً).
**ما لم يُمسّ:** `S6` / `PaymentRecordedConsumer` / `GroupPriceSet` / `TD-07-A` / أي ADR أو سجل موقَّع / قاعدة التطوير `edunova` (لم تُكتب فيها بيانات أثناء التحقق) / بوابة الإنتاج.

---

## 1. ما نُفِّذ

### 1.1 عامل Outbox ببوابة تأجيل صريحة

المشكلة المقاسة: `OutboxProcessor` موجود ومُختبَر، لكن **لا عملية تشغّله** — فكل `PaymentRecorded`/`InvoiceSettled` يبقى `PENDING` بلا نهاية، والمراقبة الوحيدة كانت قراءة يدوية. وتفعيل العامل بلا بوابة كان سيمرّر `PaymentRecorded` إلى المستهلك (أو يرميه بلا مستهلك)، وكلاهما ممنوع: الـ`resolver` ما زال يعيد 8 حرفياً.

| الملف | التغيير |
|---|---|
| `backend/app/infrastructure/messaging/outbox_worker.py` | **جديد** — `OutboxWorker.run_once()` / `run_forever()`؛ يكتشف المستأجرين من الجدول نفسه؛ `DEFERRED_EVENT_TYPES = {PaymentRecorded, AttendanceRecorded}` تبقى `PENDING` ولا تُنشر ولا تُوجَّه؛ **لا يُسجّل أي مستهلك cross-BC** |
| `backend/app/infrastructure/messaging/outbox_processor.py` | `process_batch(tenant_id, exclude_event_types=...)` — استبعاد على مستوى الدفعة (توافق رجعي كامل) + fallback للمستودعات duck-typed |
| `backend/app/domains/shared/outbox/outbox_repository.py` | `get_pending_excluding()` — عقد نطاقي جديد (تنفيذ افتراضي محدود للمستودعات البسيطة) |
| `backend/app/infrastructure/persistence/outbox/outbox_repository.py` | تنفيذ SQL فعلي بـ`NOT IN` — لا تجويع للأحداث غير المؤجَّلة خلف تراكم مؤجَّل |
| `backend/scripts/outbox_worker.py` | **جديد** — CLI: `--once` (cron) أو `--interval` (daemon)؛ exit `1` عند `FAILED` أو خطأ مستأجر |
| `backend/scripts/outbox_status.py` | تصنيف: مؤجَّل متوقع (`exit 0`) مقابل PENDING فعلي/`FAILED` (`exit 1`)؛ إصلاح استعلام كان ينتج SQL غير صالح عند تمرير tenant |

**قاعدة التأجيل (مكتوبة في الكود والوثائق):** لا `configure_cross_bc_router()` في التشغيل؛ لا `mark_published` يدوياً لصفوف مؤجَّلة — التراكم محفوظ لقرار backfill مستقبلي مصرَّح.

### 1.2 نسخ/استعادة مستقلان عن المضيف + تحقق سلامة

المشكلة المقاسة سابقاً: `pg_dump`/`pg_restore` غير مثبّتين على المضيف؛ النسخ كان يدوياً عبر `docker exec`، والملف الوحيد الموثَّق لم يكن له فحص سلامة ولا احتفاظ.

| الملف | التغيير |
|---|---|
| `backend/scripts/backup_db.py` | وضع `native` أو `docker exec` تلقائياً (stdout ثنائي آمن — لا PowerShell `>`)، sha256 sidecar متوافق مع `sha256sum`، فحص أرشيف عبر `pg_restore --list`، تقليم احتفاظ بالعمر، `--label` |
| `backend/scripts/restore_db.py` | فحص sha256 **قبل** أي كتابة، وضع docker عبر stdin، `--target-db`، `--no-clean` |
| `.gitignore` | استثناء `backups/` و`*.dump` و`*.dump.sha256` |

### 1.3 تشغيل pilot

| الملف | التغيير |
|---|---|
| `docker-compose.yml` | خدمة `outbox-worker` تحت profile اختياري (`--profile worker`) — `docker compose up` الافتراضي **لم يتغيّر** |
| `docs/operations/BACKUP_RESTORE_AND_OUTBOX.md` | **جديد** — إجراء النسخ/الاستعادة/التدريب الشهري، جدولة cron وTask Scheduler، تشغيل العامل، معايير التنبيه، وحدود «ما لا يجوز فعله» |
| `docs/operations/DEPLOYMENT_RUNBOOK.md` | تحديث فقرة النسخ (كانت تنص «لا أدوات نسخ في المستودع») + رابط الوثيقة الجديدة |
| `backend/tests/infrastructure/outbox/test_outbox_worker.py` | **جديد** — 6 اختبارات (تفعيل/تأجيل/تعدد مستأجرين/عدم تجويع/فشل نشر/حدود الـrepository) |

---

## 2. نتائج التحقق (مقاسة في هذه الجلسة)

### 2.1 الاختبارات الآلية

| الحزمة | النتيجة |
|---|---|
| `tests/infrastructure/outbox/test_outbox_worker.py` | **6 passed** |
| `tests/infrastructure/outbox` (كامل، بلا انحدار؛ يتضمن مستهلكي I-002/I-003) | **188 passed** |
| مسارات Finance (domain + application + infrastructure + 5 ملفات API) | **249 passed** |
| Finance + outbox معاً (تشغيل موجَّه) | **437 passed** |
| **الحزمة الخلفية الكاملة** | **4,997 passed · 4 skipped · 0 failed** (43m47s) |
| ruff على كل الملفات المتغيرة | **PASS** |

### 2.2 عامل Outbox على قاعدة scratch حقيقية

قاعدة `edunova_worker_check` جديدة → `alembic upgrade head` → `e9f5a3c2b1d7` / **87 جدولاً**، ثم 3 أحداث مزروعة:

| الحدث | الحالة بعد `--once` |
|---|---|
| `InvoiceSettled` (غير مؤجَّل) | **PUBLISHED** |
| `PaymentRecorded` (مؤجَّل — `S6`) | **PENDING** (بلا مساس) |
| `AttendanceRecorded` (مؤجَّل — I-003) | **PENDING** (بلا مساس) |

الملخص: `tenants=1 published=1 failed=0 deferred_pending=2 errors=0` — exit `0`.
ثم أُضيف `PaymentAllocated` PENDING: المراقب أعاد **exit 1** («actionable»)، وبعد دورة العامل عاد **exit 0**. القاعدة أُسقطت بعد التحقق.

### 2.3 نسخة + استعادة (تدريب كامل)

| الخطوة | النتيجة |
|---|---|
| نسخة (وضع docker، قاعدة `edunova`) | `405,043` بايت · `SHA-256 f464af10…78bc` · **569 TOC entry** · sidecar كُتب |
| استعادة إلى `edunova_restore_check` | فحص sha256 قبل الكتابة **OK** · `pg_restore` exit `0` |
| تطابق العدّادات (المصدر ↔ المستعاد) | contracts 5 · invoices 5 · payments 4 · refunds 1 · students 25 · groups 8 · enrollments 27 · users 9 · outbox 0 — **متطابقة** |
| `alembic_version` | `e9f5a3c2b1d7` في الاثنين |
| التنظيف | قاعدتا `edunova_restore_check` و`edunova_worker_check` أُسقطتا؛ `edunova` لم تُمسّ (`outbox_entries = 0`) |

### 2.4 قاعدة الاختبار `edunova_test`

كان البند مسجَّلاً كمعطَّل (كلمة مرور غير صالحة). القياس الآن: الاتصال عبر `TEST_DATABASE_URL` ناجح (`current_database=edunova_test`, `current_user=edunova`)، والحزمتان أعلاه نُفِّذتا عليها فعلياً — **البند مغلق بالدليل**.

---

## 3. حدود صريحة

- **`S6` لم يُفعَّل:** لا مستهلك، لا `resolver`، لا `session_count`، لا `lesson_entitlements` جديدة؛ `DEFERRED_EVENT_TYPES` ثابتة ومغطاة باختبار.
- **لا تقارير مالية:** البند (٢) في توصية الجلسة لم يُنفَّذ — خارج نطاق خط الأساس ويحتاج تصريحاً.
- **لا إنتاج:** البوابة ما زالت `DEFINED — NOT EXECUTED` (لا بيئة/منفّذ/مدقّق).
- **لا schema/migration:** لم تُضف أي هجرة؛ الجداول المستخدمة قائمة (`outbox_entries`).
- **لا أسرار في المستودع:** الأوامر تقرأ `DATABASE_URL` من البيئة/`.env` ولا تطبع كلمة المرور.

---

## 4. الملفات

```
backend/app/infrastructure/messaging/outbox_worker.py          (new)
backend/app/infrastructure/messaging/outbox_processor.py       (modified)
backend/app/domains/shared/outbox/outbox_repository.py         (modified)
backend/app/infrastructure/persistence/outbox/outbox_repository.py (modified)
backend/scripts/outbox_worker.py                               (new)
backend/scripts/outbox_status.py                               (modified)
backend/scripts/backup_db.py                                   (rewritten)
backend/scripts/restore_db.py                                  (rewritten)
backend/tests/infrastructure/outbox/test_outbox_worker.py      (new)
docker-compose.yml                                             (profile worker)
docs/operations/BACKUP_RESTORE_AND_OUTBOX.md                   (new)
docs/operations/DEPLOYMENT_RUNBOOK.md                          (updated)
.gitignore                                                     (dump archives)
```

**النهاية. `OPERATIONS HARDENING — OUTBOX WORKER GATED (S6 STILL CLOSED) — BACKUP/RESTORE HOST-INDEPENDENT WITH SHA-256 — MONITORING WITH EXIT CODES — SCRATCH VERIFIED — NO PRODUCTION — 2026-12-06`**
