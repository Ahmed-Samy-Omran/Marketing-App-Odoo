# Supermarket App — Odoo 17

## 1. Overview & Goals

هذا الموديول هو المرحلة الأولى من نظام إدارة سوبرماركت على **Odoo 17 Community**. الهدف الحالي هو تحسين تعريف المنتجات وربطها بحدود أمان للمخزون مع الحفاظ على استخدام Odoo القياسي بدل بناء نظام مخزون منفصل.

الـREADME ده هو خريطة المشروع: يشرح الموجود فعليًا، الـCycle الكامل المقترح، ترتيب المراحل، وما الذي يجب أن نتحقق منه قبل الانتقال للمرحلة التالية.

### أهداف المشروع

- منع بيع أو استلام منتج ببيانات تعريف ناقصة، خصوصًا `barcode`.
- اكتشاف انخفاض المخزون مبكرًا باستخدام `min_stock`.
- بناء دورة تشغيل واضحة من تعريف المنتج حتى البيع والتقارير.
- الاعتماد على standard Odoo models مثل `stock.quant` و`stock.move` و`purchase.order` بدل نسخ منطق Odoo.
- إضافة custom code فقط عندما توجد حاجة حقيقية خاصة بالسوبرماركت.

### ما ليس هدفًا الآن

المرحلة الحالية لا تطبق Purchase automation أو Expiry alerts أو POS customization أو QWeb reports. هذه أجزاء في الـTO-BE roadmap وليست موجودة في الكود الحالي.

## 2. Real Problems → Solutions

| المشكلة في المحل | Odoo module | الحل المقترح | الفائدة العملية |
|---|---|---|---|
| المنتج ينفد فجأة | `stock` + `purchase` | Low-stock alert ثم Draft RFQ في مرحلة Purchase | تقليل وقت نفاد المنتج وتقليل المراجعة اليدوية |
| المنتجات تنتهي صلاحيتها | `stock` | Lots/Serials و`expiration_date` وتنبيه قبل الانتهاء | تقليل الهالك والخسارة |
| طابور طويل عند الكاشير | `pos` | Barcode scanning وPOS flow سريع | تقليل زمن كل عملية بيع |
| المالك لا يعرف نتيجة اليوم | `pos` + `account` + QWeb | Daily sales/cash/out-of-stock report | قرار أسرع ومراجعة مالية أوضح |
| الجرد اليدوي يأخذ يومًا كاملًا | `stock` | Scheduled stock counts وinventory adjustments | تقليل وقت الجرد واكتشاف الفروقات |
| باركود ناقص أو مكرر | `product.product` الحالي | Mandatory + unique barcode | منع أخطاء الكاشير قبل التشغيل |

## 3. Current State (AS-IS)

الكود الحالي يخصّص موديلين فقط، ولا يوجد custom model للمخزون أو المشتريات أو POS.

### `product.template` — existing, do not touch

- `min_stock`: `Float`، القيمة الافتراضية `0.0`.
- `max_stock`: `Float`، القيمة الافتراضية `0.0`.
- `_check_stock_thresholds`: يمنع القيم السالبة ويمنع أن يكون `max_stock` أقل من `min_stock`.
- `cron_check_low_stock`: يبحث عن المنتجات من نوع `product` ويقارن `qty_available` مع `min_stock`. عند الانخفاض ينشئ `mail.activity`.

### `product.product` — existing, do not touch

- `barcode`: `Char` ومطلوب.
- SQL constraint باسم `barcode_unique`: يمنع تكرار الباركود.
- Python constraint `_check_barcode_required`: يمنع القيمة الفارغة أو التي تحتوي على spaces فقط.

### Standard Odoo المستخدم حاليًا

- `product`: مصدر `product.template` و`product.product` وواجهات المنتجات.
- `stock`: مصدر `qty_available` ودعم المخزون القياسي.
- `mail`: مصدر `mail.activity` وTodo activity.

### Views وMenus

- Root menu باسم `Supermarket`.
- Menu باسم `Products` يفتح standard product action.
- Tab باسم `Supermarket Limits` داخل `product.template` form view.

### Security

ملف `security/ir.model.access.csv` يعطي `stock.group_stock_user` صلاحيات read/create/write/delete على `product.template` و`product.product`.

### Cron

يوجد Scheduled Action يومي باسم `Supermarket: Check Low Stock Products` يستدعي `model.cron_check_low_stock()`.

### الوضع التشغيلي الحالي

الكود يمر باختبارات syntax وXML parsing. اختبار Odoo الكامل يحتاج runtime فيه `psycopg2` وPostgreSQL database متاحة؛ عدم وجودهما يمنع تأكيد registry/install test من هذا الجهاز.

## 4. Target State (TO-BE) — phased plan

ترتيب التنفيذ مقصود: نبدأ بالمخزون ثم البيع والشراء والمحاسبة ثم POS. كل مرحلة تستخدم standard Odoo أولًا وتضيف custom code صغيرًا فقط عند الحاجة.

### Phase 1 — Inventory

**User flow**

1. المستخدم ينشئ المنتج في `product.template` ويضيف `barcode` للـvariant.
2. يحدد `min_stock` و`max_stock`.
3. يستلم البضاعة من خلال standard `stock.picking` و`stock.move`.
4. Odoo يحدث `stock.quant` و`qty_available`.
5. الـCron الحالي يستمر في إنشاء low-stock activity.
6. نضيف لاحقًا expiry/lot configuration قبل أي تخصيص جديد.

**Small customization**

استخدام الحقول الحالية كما هي، ثم إضافة expiry alert أو replenishment logic في ملفات منفصلة. لا نعدل constraint الباركود ولا نستبدل الـCron القديم.

**Interview line**

> “بدأنا من standard Odoo Inventory، وحافظنا على المنتج والباركود وحدود المخزون، ثم ربطنا التشغيل بحركات الاستلام والجرد القياسية.”

### Phase 2 — Sales

**User flow**

Quotation → `sale.order` → confirmation → delivery `stock.picking` → `stock.move` يقلل المخزون.

**Small customization**

استخدام standard `sale` بدون إنشاء Sales model جديد. نضيف فقط قواعد أو views خاصة إذا ظهرت حاجة واضحة.

**Interview line**

> “البيع يستخدم Sales القياسي، وكل تأكيد طلب ينتج حركة مخزون قابلة للتتبع.”

### Phase 3 — Purchase

**User flow**

Low stock → مراجعة manager → Draft RFQ → `purchase.order` → Receipt `stock.picking` → تحديث `stock.quant`.

**Small customization**

إضافة reorder action أو Draft RFQ logic جديد مع supplier mapping. يجب أن يكون idempotent حتى لا ينشئ RFQ مكررًا كل يوم.

**Interview line**

> “الشراء يبدأ من احتياج المخزون، ويصل إلى Receipt قياسي مرتبط بالمورد والمنتج.”

### Phase 4 — Accounting

**User flow**

Invoice/vendor bill → `account.move` → payment/reconciliation → daily financial view.

**Small customization**

استخدام Accounting القياسي، ثم إضافة QWeb invoice أو daily report عند ثبات data flow.

**Interview line**

> “كل عملية بيع أو شراء قابلة للترحيل إلى Accounting مع مصدر واضح من المستند الأصلي.”

### Phase 5 — POS

**User flow**

Open `pos.session` → scan mandatory barcode → create `pos.order` → payment → stock update → close session.

**Small customization**

تفعيل POS barcode flow أولًا. أي JavaScript/OWL customization يأتي بعد إثبات أن standard POS لا يغطي الحاجة.

**Interview line**

> “الكاشير يبيع بالباركود من POS، والـsession والتسوية وحركة المخزون تظل داخل standard Odoo.”

## 5. Data Model & Architecture Diagram

العلامات المستخدمة في الرسم:

- **Existing / do not touch**: موجود في المشروع الحالي ولا نغير سلوكه.
- **Standard Odoo / use as-is**: موديل Odoo قياسي نستخدمه من خلال workflow أو view inheritance.
- **New / custom**: منطق أو موديل محتمل في مرحلة مستقبلية فقط.

```mermaid
flowchart LR
    subgraph ASIS[AS-IS — current module]
        PT[Existing / do not touch\nproduct.template\nmin_stock, max_stock\nthreshold constraint]
        PP[Existing / do not touch\nproduct.product\nrequired unique barcode]
        CRON[Existing / do not touch\nDaily ir.cron\ncron_check_low_stock]
        ACT[Standard Odoo\nmail.activity]
        QTY[Standard Odoo\nqty_available]
        PT -->|has variants| PP
        CRON -->|checks| PT
        PT -->|reads| QTY
        CRON -->|creates| ACT
    end

    subgraph TOBE[TO-BE — phased roadmap]
        PICK[Standard Odoo\nstock.picking]
        MOVE[Standard Odoo\nstock.move]
        QUANT[Standard Odoo\nstock.quant]
        LOT[Standard Odoo\nstock.lot / expiry]
        SALE[Standard Odoo\nsale.order]
        PO[Standard Odoo\npurchase.order]
        POSSESSION[Standard Odoo\npos.session]
        POSORDER[Standard Odoo\npos.order]
        ACCOUNT[Standard Odoo\naccount.move]
        REORDER[New / custom\nreorder logic]
        REPORT[New / custom\nQWeb daily report]
        PICK --> MOVE --> QUANT
        LOT --> PICK
        SALE --> PICK
        PO --> PICK
        POSSESSION --> POSORDER --> MOVE
        SALE --> ACCOUNT
        PO --> ACCOUNT
        QUANT --> REORDER
        REORDER --> PO
        POSORDER --> REPORT
        ACCOUNT --> REPORT
    end

    PP -. barcode reused by .-> POSORDER
    PT -. product and thresholds .-> QUANT
    CRON -. preserved before new logic .-> REORDER
```

## 6. Compatibility & Risks

### Compatibility checklist

- لا نعيد تعريف `min_stock` أو `max_stock` بأسماء مختلفة أو بنفس الاسم في custom model آخر.
- لا نزيل `barcode` requirement ولا SQL constraint `barcode_unique`.
- لا نعدل `cron_check_low_stock` أو نوقف `ir_cron_check_low_stock_supermarket`.
- أي view جديد يرث standard view أو view المشروع بـ`xpath`؛ لا نعدل XML الأصلي in place.
- أي new Cron يكون له external id مختلف واسم واضح، ويمنع duplicate activities أو RFQs.
- أي security rule جديدة تكون أضيق من صلاحيات `stock.group_stock_user` أو مبررة بوضوح.
- كل future dependency تضاف إلى `__manifest__.py` قبل استخدام models أو XML IDs منها.

### Risks and mitigations

| الخطر | التأثير | Mitigation |
|---|---|---|
| `barcode` required يكشف منتجات قديمة بلا باركود | فشل update أو إنشاء variant | تنظيف البيانات أولًا وإنشاء migration/check قبل تشغيل المرحلة |
| Cron الحالي ينشئ Activity متكررة يوميًا | ازدحام activities | لا نوقفه في هذه المرحلة؛ عند تحسينه نضيف duplicate guard مع regression test منفصل |
| Reorder logic ينشئ RFQ مكررًا | شراء زائد | ابحث عن RFQ draft مفتوح لنفس المنتج قبل الإنشاء |
| اختلاف أسماء XML IDs بين Community/Enterprise | فشل install | اختبار على Odoo 17 Community clean database |
| إضافة custom POS قبل فهم standard POS | صيانة JavaScript صعبة | نبدأ بالـstandard POS ونؤجل OWL إلى بعد الاختبار |
| تشغيل module بدون PostgreSQL/runtime صحيح | لا يمكن تأكيد install | استخدم بيئة Odoo كاملة قبل release ولا تعتمد على syntax checks وحدها |

## 7. Reports (QWeb)

تنفذ التقارير مع المرحلة التي تنتج بياناتها:

1. بعد Inventory: Picking/Receipt report يتضمن المنتج والكمية والـlot/expiry عند تفعيلها.
2. بعد Accounting: invoice/vendor bill report القياسي مع أي حقول خاصة فعلية.
3. بعد POS: Daily sales and cash report يجمع `pos.order` و`pos.session` وحالات الدفع.
4. يضاف out-of-stock section من `stock.quant` أو من query قياسي قابل لإعادة الإنتاج، وليس من cache غير موثوق.

## 8. Security & Permissions per Module

| المرحلة | الموديلات | المجموعات المقترحة | القاعدة |
|---|---|---|---|
| Current | `product.template`, `product.product` | `stock.group_stock_user` | الحفاظ على الصلاحيات الحالية |
| Inventory | `stock.picking`, `stock.move`, `stock.quant` | Inventory User/Manager | لا نعطي تعديلًا أوسع من standard Odoo |
| Sales | `sale.order` | Sales User/Manager | فصل البيع عن تعديل إعداد المنتج |
| Purchase | `purchase.order` | Purchase User/Manager | RFQ creation للمصرح لهم فقط |
| Accounting | `account.move` | Accounting User/Manager | عدم إعطاء cashier accounting rights |
| POS | `pos.session`, `pos.order` | POS User/Manager | session isolation وclosing controls |

## 9. Testing Checklist per Module

### Current module

- إنشاء product storable بقيم `min_stock=5`, `max_stock=10` ينجح.
- حفظ قيمة سالبة يفشل بـ`ValidationError`.
- حفظ `max_stock < min_stock` يفشل.
- إنشاء variant بدون barcode يفشل.
- إنشاء منتجين بنفس barcode يفشل.
- تشغيل `cron_check_low_stock` على منتج كميته أقل من `min_stock` ينشئ Activity.
- التحقق أن `Supermarket > Products` يفتح product action وأن `Supermarket Limits` ظاهر.

### Inventory

- Receipt يزيد الكمية في `stock.quant`.
- Internal transfer ينقل الكمية بين locations.
- Lot/expiry يظهر عند التفعيل ولا يكسر المنتج الحالي.
- Stock count يثبت الفرق من خلال standard inventory adjustment.

### Sales and Purchase

- تأكيد Sale Order ينتج delivery قابلًا للتنفيذ.
- تأكيد Purchase Order ينتج receipt.
- انخفاض المخزون لا ينشئ أكثر من Draft RFQ لنفس الاحتياج.

### Accounting and POS

- Invoice/vendor bill مرتبط بالمستند الصحيح.
- POS scan يحدد المنتج بالباركود الإجباري.
- POS session يفتح ويغلق مع payment reconciliation.
- Daily report يطابق مجموع `pos.order` في يوم الاختبار.

## 10. Rollout Order & Definition of Done

### Rollout order

1. **Baseline:** تثبيت module الحالي على clean Odoo 17 database والتحقق من products, barcode, limits, Cron.
2. **Inventory:** standard receipts, moves, locations, lots/expiry, stock counts.
3. **Sales:** standard quotations, orders, delivery.
4. **Purchase:** suppliers, RFQs, POs، ثم reorder automation بعد اختبار عدم التكرار.
5. **Accounting:** invoices, bills, payments, QWeb invoice.
6. **POS:** sessions, barcode scanning, payments، ثم OWL فقط إذا لزم.
7. **Reports:** daily sales/cash/out-of-stock report بعد ثبات مصادر البيانات.

### Definition of Done لكل مرحلة

- لا يوجد تغيير غير موثق في existing behavior.
- كل custom model/field/view/cron/security rule له اسم واختبار وسبب.
- Manual checklist للمرحلة مكتمل على Odoo 17 database.
- Python/XML checks تمر.
- لا توجد duplicate external IDs أو duplicate cron jobs.
- README وdiagram محدثان مع الحالة الفعلية، ولا يصفان TO-BE على أنه implemented.

## 11. Quick Cycle — افهم المشروع في دقيقة

```mermaid
flowchart TD
    A[Define product + unique barcode] --> B[Set min/max stock]
    B --> C[Purchase RFQ / supplier order]
    C --> D[Receive goods: stock.picking]
    D --> E[Stock moves update stock.quant]
    E --> F{qty_available below min_stock?}
    F -- Yes --> G[Low-stock activity / future reorder]
    F -- No --> H[Product available for sale]
    G --> C
    H --> I[POS or Sales order]
    I --> J[Delivery / POS stock move]
    J --> K[Accounting + daily report]
    K --> L[Stock count and expiry review]
    L --> E
```

بالمختصر: **المنتج يتعرّف مرة، الشراء يدخل الكمية، البيع يخرج الكمية، `stock.quant` هو الحقيقة الحالية، والـreports تقيس ما حدث.**

## 12. Developer Notes

- لا يوجد custom stock model في هذه النسخة.
- `stock.quant`, `stock.move`, `purchase.order`, `sale.order`, `account.move`, `pos.session`, و`pos.order` في الـdiagram هي standard Odoo models، ما لم نذكر صراحة `New / custom`.
- ملف `data/ir_cron_data.xml` يحافظ على الـdaily Cron الحالي.
- قبل تشغيل Odoo من جهاز جديد: ثبت dependencies، شغل PostgreSQL، صحح `addons_path` حسب مكان checkout، ثم اعمل update للموديول على test database أولًا.
