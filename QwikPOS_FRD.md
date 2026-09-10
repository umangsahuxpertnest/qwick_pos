<!--
QwikPOS — Functional Requirement Document (FRD)
Plain-language, business-user oriented. Describes only functionality present in the system.
-->

<div align="center">

# QwikPOS Point of Sale
## Functional Requirement Document

<br/>

| | |
|---|---|
| **Document** | Functional Requirement Document (FRD) |
| **Audience** | Business Owners, Store Managers, Cashiers, Trainers & Stakeholders |
| **Version** | 2.0 |
| **Date** | 20 July 2026 |
| **Style** | Plain-language functional specification |

<br/>

*This document describes, in everyday business language, every module, screen and feature of the
QwikPOS point-of-sale system. For each area it explains why the feature exists, how to use it step
by step, what to enter in each field, what each button does, the rules the system enforces, and a
simple worked example. No technical knowledge is required.*

</div>

<div style="page-break-after: always;"></div>

---

## How to Read This Document

Every module in this document follows the same six-part layout, so you can find what you need
quickly and use any section as a standalone training sheet.

| Section | What It Tells You |
|---------|-------------------|
| **Feature Purpose** | Why the feature exists and when to use it |
| **User Workflow** | The exact steps to follow, in order |
| **Fields & Labels** | Every field on the screen and what to enter or choose |
| **Buttons & Actions** | What each button does |
| **Validations & Business Rules** | Required entries, limits, approvals and system checks |
| **Example** | A simple real-life business scenario |

### A Note on Roles

Throughout this document, features are marked with the role that normally uses them:

| Role | Typical Responsibility |
|------|------------------------|
| **Cashier** | Serves customers at the counter — sells, takes payment, handles cash |
| **Store Clerk** | Shop-floor staff on a deliberately restricted view — sell, maintain products, receive stock |
| **Store Manager** | Oversight — sessions, cash control, discounts, reports, refunds |
| **Administrator** | Setup — products, prices, payment devices, users, permissions, system settings |

### A Note on Honesty of Scope

This document describes **only what the system actually does today**. Where a capability is
commonly expected but is *advisory* rather than *enforced* — for example age checking — this is
stated plainly, so that staff training and store policy can allow for it. Section 44 lists these
boundaries in one place.

<div style="page-break-after: always;"></div>

---

## Table of Contents

**Part A — Access & Getting Started**
1. Logging In & Direct-to-Till Access
2. User Profiles, Roles & Access Permissions
3. Opening a Sales Session (Opening Cash)
4. The Sales Screen

**Part B — Sales & Billing**
5. Finding and Adding Products
6. Barcode Scanning & Multiple Barcodes
7. Selling by Unit, Case or Pack
8. Product Bundles & Combo Packs
9. Quick-Pick Items
10. Adjusting the Cart
11. Customer Selection
12. Age Verification

**Part C — Promotions, Discounts & Pricing**
13. Applying Discounts
14. Manager Approval for Overrides & Restricted Actions
15. Price Lists & Promotional Pricing

**Part D — Payment, Receipts & Returns**
16. Taking Payment & Payment Methods
17. Card Payment Terminals
18. Cash Price vs Card Price (Dual Pricing)
19. Loyalty, Coupons, Gift Cards & Store Credit
20. Receipts & Reprinting
21. Returns, Refunds & Exchanges

**Part E — Special Order Types**
22. On-Account Orders (Buy Now, Pay Later)
23. Order Reservation & Product Holds
24. In-House / No-Charge Orders

**Part F — Cash Handling & End of Shift**
25. Cash In / Cash Out
26. Cash Drawer Limit Alert
27. Closing the Session & Cash Reconciliation

**Part G — Product & Inventory Management**
28. Product Management
29. Inventory & Stock Management
30. Stock Counting & Stock-Take
31. Restocking & Purchasing
32. Multi-Location Warehouse Management

**Part H — Configuration & Operations**
33. System Configuration & Settings
34. Hardware Integration
35. Performance & Large Data Loading
36. Multi-Company & Multi-Till Operations
37. Subscription, Trial & Store Onboarding
38. Staff Shift Scheduling

**Part I — Insight, Control & Reference**
39. Analytics, Dashboards & Reporting
40. Security & Audit Logs
41. Notifications & Alerts
42. Offline Operation
43. Data Import
44. Known Boundaries & Limitations
45. Glossary of Terms
46. Quick Button Reference

<div style="page-break-after: always;"></div>

---

# Part A — Access & Getting Started

---

## 1. Logging In & Direct-to-Till Access

**Feature Purpose**

Signing in identifies who is using the till, ensures each person only reaches the screens their job
requires, and records the sale against the right member of staff. Cashiers can be sent straight to
the selling screen so a shift can start with no navigation at all.

**User Workflow**
1. Open the QwikPOS application.
2. Enter your username and password.
3. Select **Log In**.
4. If your account is linked to a specific till, you are taken directly to the selling screen — your
   existing session continues, or a new one opens automatically.
5. When you finish, closing the till signs you out completely rather than returning you to a
   back-office screen.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Email / Username | Your personal login name — never share it |
| Password | Your personal password |
| Point Of Sale *(set by an Administrator on your user record)* | The till this user goes straight to on login. Leave empty for back-office staff |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Log In | Signs you in and routes you to your till or the back office |
| Log Out | Ends your signed-in session |

**Validations & Business Rules**
- Both username and password are required.
- A till cannot be operated by two people at the same time. If a session is already open, the
  message *“Another session is already opened for this point of sale!”* is shown.
- Every login is recorded with the user name, date, time and network address for later review
  (see Section 40).
- Staff assigned to a till never see back-office screens, reducing training needs and mistakes.

**Example**

Priya starts her 9 a.m. shift. She enters her login and password and lands directly on the selling
screen with her drawer session already open — she serves the first customer without touching any
menu.

---

## 2. User Profiles, Roles & Access Permissions

**Feature Purpose**

Ensures every member of staff sees exactly the screens their job needs and nothing more. This
protects pricing, cash and reporting data, keeps the interface simple for new starters, and
supports separation of duties.

**User Workflow**
1. An Administrator opens the user list and selects a person (or creates a new user).
2. Enter the person’s name, login and email.
3. Choose the access profile under **POS Access**.
4. Optionally set **Point Of Sale** so the user goes straight to a till on login.
5. Tick any individual permissions, such as the discount-override right.
6. Save. Access applies the next time the person signs in.

**Fields & Labels**

| Field | What to Enter or Choose |
|-------|--------------------------|
| Name | The staff member’s full name — appears on receipts and reports |
| Login / Email | The username used to sign in — must be unique |
| Password | Initial password for the account |
| POS Access | The access profile. **Normal User** gives the restricted shop-floor view |
| Point Of Sale | The till this user is taken to automatically on login |
| Allow Discount Over Limit | Tick to let this person exceed the maximum discount set on products |
| Company | The company/store the user belongs to |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| New | Creates a new staff user |
| Save | Applies the access profile and permissions |
| Archive | Disables a leaver’s access without deleting their history |

**Roles at a Glance**

| Role | What They Can Reach |
|------|---------------------|
| **Normal User (Store Clerk)** | Point of Sale, Purchase and Product Master only — everything else is hidden |
| **Cashier** | Selling, payment, cash in/out, drawer, holds, reprints |
| **Store Manager** | All cashier duties plus sessions, cash limits, discounts, refunds and reports |
| **Administrator** | Full setup: products, pricing, devices, users, permissions and configuration |

**What the Restricted “Normal User” View Contains**

A Normal User sees only three areas — **Point of Sale**, **Purchase**, and **Product Master**. Within
Product Master they get a deliberately simplified product screen covering Products, Variants and
Categories. They can open and close their own till sessions, and add new products while receiving a
purchase.

**Validations & Business Rules**
- Access profiles are assigned by an Administrator only.
- An Administrator is never locked out by a restricted profile, so recovery is always possible.
- Archiving rather than deleting a user preserves their sales history and audit trail.
- Permissions take effect at next sign-in.

**Example**

A new weekend shelf-stacker who also covers the till is given the **Normal User** profile. They can
ring up sales, update product details and receive deliveries, but they never see accounting,
settings or management reports.

---

## 3. Opening a Sales Session (Opening Cash)

**Feature Purpose**

A “session” is one working period at one till. Recording the cash present at the start gives a
reliable baseline, so at the end of the shift the drawer can be checked accurately and any
difference identified immediately.

**User Workflow**
1. Open the till for the first time in your shift.
2. Physically count the change float already in the drawer.
3. Enter the counted amount in the opening cash field.
4. Select **Open Session** to begin selling.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Opening Cash | The total cash counted in the drawer before trading begins |
| Opening Note | Optional remark, for example “float short — £10 to follow” |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Open Session | Confirms the opening float and opens the till for trading |
| Discard | Cancels without opening the session |

**Validations & Business Rules**
- Only one session may be open per till at any time.
- The opening amount becomes the baseline for the end-of-shift reconciliation.
- The expected closing cash is always: opening float + cash sales + cash in − cash out.

**Example**

The drawer starts each day with £100 in change. Sam counts it, enters **100.00**, and opens the
session. At close, the system expects that £100 plus the day’s cash takings.

---

## 4. The Sales Screen

**Feature Purpose**

The sales screen is where nearly all counter activity happens. Understanding its layout is the
single biggest factor in serving customers quickly.

**Typical Sale at a Glance**

```mermaid
flowchart LR
    A[Find or scan product] --> B[Add to cart]
    B --> C[Adjust quantity]
    C --> D[Select customer if needed]
    D --> E[Apply discount or coupon]
    E --> F[Take payment]
    F --> G[Print receipt]
```

**Main Areas of the Screen**

| Area | What It Shows |
|------|----------------|
| Product area | Search box and product buttons used to add items |
| Cart / order panel | The items in the current sale with quantity, price and any discount |
| Totals | Running subtotal, tax and total due — plus the card total where dual pricing is on |
| Action buttons | Customer, discount, reprint, reports, cash in/out, holds and more |
| Top banner | Store reminders, including the alcohol and tobacco age-cutoff dates |

**Buttons & Actions**

The action buttons available on this screen are fully configurable per till — they can be renamed,
recoloured, given an icon, reordered or hidden entirely (see Section 25). The table below lists the
buttons as supplied by default.

| Button | What It Does |
|--------|--------------|
| Payment | Moves to the payment screen |
| Customer | Attaches a customer to the sale |
| Discount | Applies a discount to the sale |
| Product List | Opens the full product browser |
| Qwik Item | Opens the quick-pick list of fast-moving products |
| Check Age | Opens the age-check tool |
| Reprint Receipt | Prints a copy of an earlier receipt |
| Void Item / Void Sales | Removes a line, or cancels the whole sale |
| Order | Reserves the order and holds its stock |
| Reserve Product / Unreserved Product | Holds or releases stock for a named customer |
| In House | Records items at no charge with a reason |
| Cash In/Out | Records money added to or taken from the drawer |
| Shift Report | Prints the current shift’s sales summary |
| Refund | Starts a return against an earlier sale |
| Enter Code / Reward / eWallet | Coupons, loyalty rewards and stored value |
| Refresh | Reloads product and price data |

**Validations & Business Rules**
- At least one item must be in the cart before payment can be taken.
- The total due, including tax, is always visible.
- The idle “screensaver” is switched off, so the till never blanks mid-transaction.

**Example**

Maria scans three items; they appear in the cart panel, the total updates at the bottom, and she
taps **Payment** when the customer is ready.

<div style="page-break-after: always;"></div>

---

# Part B — Sales & Billing

---

## 5. Finding and Adding Products

**Feature Purpose**

Lets the cashier find the right product in seconds — by name, by supplier or brand, or by category —
so the queue keeps moving.

**User Workflow**
1. Tap the search box at the top of the product area.
2. Type part of the **product name**, or the **supplier / brand name**.
3. Matching products appear.
4. Tap the correct product to add it to the cart.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Search box | Part of a product name, or a supplier/brand name |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Product List | Opens the full browsable product list |
| Qwik Item | Opens the quick-pick list of fast-moving products (Section 9) |
| Refresh | Reloads product and price information |

**Validations & Business Rules**
- The product grid stays empty until you type — this keeps the screen clean and the till responsive.
- Only products marked as available at the till can be sold.
- Searching a supplier or brand name returns every product from that supplier.

**Example**

A customer asks for “anything from Highland Distillers.” The cashier types **Highland** and every
product from that supplier is listed, ready to tap.

---

## 6. Barcode Scanning & Multiple Barcodes

**Feature Purpose**

Scanning is the fastest and most accurate way to add products. A single product may carry several
barcodes — a single bottle, an old carton, a new carton, a full case — and any of them will bring up
the correct product at the correct price.

**User Workflow**

*At the till:*
1. Point the scanner at the barcode and scan.
2. The correct product is added to the cart.
3. If the barcode belongs to a case or pack, the cart is filled with the full pack quantity at the
   pack price.
4. If a barcode is shared by more than one product or pack, a short list appears — tap the correct
   one.

*Setting barcodes up (Manager):*
1. Open the product and go to the **Barcodes** area.
2. Add each barcode on its own line.
3. Link a barcode to a case or pack size where it is a case barcode.
4. Save.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Barcode | The scannable code printed on the item |
| Packaging | The case or pack this barcode represents, if any |
| Contained Qty | How many single units are inside that pack |
| Price | The price charged when this pack barcode is scanned |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Add a line | Adds another barcode to the product |
| Remove | Deletes a barcode line |
| Save | Makes the barcodes live at the till |

**Validations & Business Rules**
- Every barcode line must contain a barcode value.
- The **same barcode may deliberately be used on more than one product or pack**. This is by design
  for stores where suppliers reuse codes; when scanned, the cashier is asked to pick the right one.
- An unrecognised barcode offers the option to create a new product for it.

**Example**

A single beer bottle and a 24-can case carry different barcodes. Scanning the bottle adds one unit;
scanning the case barcode adds 24 units at the case price — with no manual counting.

---

## 7. Selling by Unit, Case or Pack

**Feature Purpose**

Many products sell both as a single item and as a case at a different price per unit. This lets the
cashier choose which price applies without maintaining two separate products.

**User Workflow**
1. Tap a product that has case or pack options set up.
2. A **“Select the package”** pop-up appears listing:
   - **Default** — the single-unit price, and
   - each case or pack option with its price, for example “Case of 12 – 17.00”.
3. Tap **Default** for a single unit, or tap a case/pack to sell the whole pack.
4. The cart line updates to the chosen quantity and price.

**Fields & Labels** *(Manager setup, on the product’s Packaging area)*

| Field | What to Enter |
|-------|----------------|
| Packaging | A clear name, for example “Case of 12” |
| Contained Qty | How many single units the pack holds |
| Price | The total price of the whole pack |
| Show in POS | Tick so cashiers can select this pack at the till |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Default | Sells one single unit at the normal price |
| *(Each pack button)* | Sells the whole pack at the pack price |

**Validations & Business Rules**
- Only packs that have a price **and** are marked to show at the till appear in the pop-up.
- Choosing a case sets the quantity to the pack size and adjusts the price so the line total equals
  the case price exactly.
- **To switch a line between single and case after it has been added, remove the line and add the
  product again**, then choose the other option.

**Example**

Wine is £6 a bottle or £60 for a case of 12. The cashier taps the wine, chooses **Case of 12 –
60.00**, and the cart shows 12 bottles totalling exactly £60.

---

## 8. Product Bundles & Combo Packs

**Feature Purpose**

A bundle (or combo pack) is several different products sold together as one item at one price — a
gift pack, a meal deal, a starter kit. The cashier rings it up as a single line and the system
accounts for each component out of stock separately.

**User Workflow**
1. Tap the bundle product — it is marked as a pack.
2. It is added as a single line at the bundle price.
3. The cart and receipt show the bundle followed by the items it contains.

**Fields & Labels** *(Manager setup)*

| Field | What to Enter |
|-------|----------------|
| Is Combo Pack | Tick to mark this product as a bundle |
| Product | Each component product included in the bundle |
| Quantity | How many of that component are in the bundle |
| Product Price | The single selling price of the whole bundle |
| Calculate Combo Pack Price | Totals the components’ selling prices as a suggestion |
| Calculate Combo Pack Cost Price | Totals the components’ cost prices, for margin checking |
| Stock Management For Bundle Product Pack | Controls whether stock is deducted per component |
| Invoice Option For Pack Item | Controls whether components are itemised on an invoice |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Calculate Combo Pack Price | Fills the bundle price from its components |
| Calculate Combo Pack Cost Price | Fills the bundle cost from its components |

**Validations & Business Rules**
- The bundle sells at one price, but each component reduces stock individually.
- A bundle can only be sold when every component has sufficient stock.

**Example**

A “Party Pack” contains 2 bottles of wine and 6 glasses for £45. The cashier taps it once; the
receipt lists the pack and its contents, and stock for both the wine and the glasses reduces.

---

## 9. Quick-Pick Items

**Feature Purpose**

Gives the counter a short, curated list of the fastest-moving products — cigarettes, single cans,
carrier bags — so the most common sales need no searching or scanning at all.

**User Workflow**
1. Tap **Qwik Item**.
2. A picker opens showing only the products flagged as quick-pick items.
3. Tick one or several products.
4. Confirm — every selected product is added to the cart in one go.

**Fields & Labels** *(Manager setup)*

| Field | What to Enter |
|-------|----------------|
| Qwik Items *(on a Product Category or POS Category)* | Tick so every product in that category appears in the quick-pick list |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Qwik Item | Opens the quick-pick picker |
| *(Multi-select)* | Allows several products to be chosen before confirming |

**Validations & Business Rules**
- Only products that are sellable, available at the till, and belong to a category flagged as
  **Qwik Items** appear in the list.
- A sale must be open before items can be added; otherwise a message advises that no active order
  was found.

**Example**

The manager flags the “Counter Impulse” category as a Qwik Item category. Cashiers now add
lighters, chewing gum and carrier bags from a single two-tap list.

---

## 10. Adjusting the Cart

**Feature Purpose**

Lets the cashier correct a sale quickly — change quantities, override a price, remove a line, or
cancel the whole transaction — with every correction recorded for management review.

**User Workflow**
1. Tap the cart line you want to change.
2. Use **+** or **−** to change quantity by one, or use the keypad to type a quantity, price or
   discount.
3. To remove a single item, use **Void Item**.
4. To cancel the whole sale, use **Void Sales**.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Qty | The number of units for the selected line |
| Price | An overridden unit price, where permitted |
| Disc % | A percentage discount for the selected line |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| + / − | Increases or decreases the selected line’s quantity by one |
| Qty | Switches the keypad to quantity entry |
| Price | Switches the keypad to price entry |
| Disc | Switches the keypad to discount entry |
| Void Item | Removes the selected line from the sale |
| Void Sales | Cancels the entire sale |

**Validations & Business Rules**
- Voided items and cancelled sales are recorded and appear on the daily sales figures as
  **Total Void Sale** and **Total Void Sale Item**, so managers can review them.
- Discounts may be capped by the product’s maximum discount (Section 13).
- Where cost-price protection is switched on, a price below cost is refused (Section 14).

**Example**

A customer changes their mind and wants two bottles instead of one. The cashier taps the line and
presses **+** once — the quantity becomes 2 and the total updates.

---

## 11. Customer Selection

**Feature Purpose**

Attaching a customer to a sale is what makes account trading, loyalty rewards, reservations,
holds and named invoices possible, and builds the customer history used for marketing.

**User Workflow**
1. Tap **Customer**.
2. Search for the customer by name.
3. Tap the customer to attach them to the sale — or create a new customer record if they are not
   listed.

**Fields & Labels** *(Customer record)*

| Field | What to Enter |
|-------|----------------|
| Name | The customer’s or business’s full name |
| Email | Used for emailed receipts and marketing |
| Phone / Mobile | Contact number |
| Address | Street, city, postcode and country |
| Birthdate | The customer’s date of birth, for loyalty and birthday offers |
| Age | Calculated automatically from the birthdate — read-only |
| Barcode | An optional loyalty/membership card code that can be scanned |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Customer | Opens the customer search |
| Create | Adds a new customer record |
| Edit | Updates the selected customer’s details |
| Save | Stores the changes and attaches the customer to the sale |

**Validations & Business Rules**
- A customer is optional for an ordinary cash sale.
- A customer **is required** for on-account orders, reservations, product holds and invoices.
- The **Age** field is calculated from the birthdate and cannot be typed directly.
- The birthdate on the customer record is a reference field — it is separate from the age-check
  tool used at the counter (Section 12).

**Example**

A regular trade customer arrives. The cashier taps **Customer**, searches “Green Grocers,” selects
them, and the sale is linked to that account for later invoicing.

---

## 12. Age Verification

**Feature Purpose**

Helps staff sell age-restricted products such as alcohol and tobacco responsibly, by keeping the
qualifying date of birth permanently on screen and providing a licence-scanning tool.

**User Workflow**

*Age-cutoff reminder — always visible:*
1. Two reminders sit at the top of the sales screen: the latest date of birth for which a customer
   is still old enough to buy **alcohol**, and the same for **tobacco**.
2. Compare the date of birth on the customer’s ID to the reminder. If the ID date is **after** the
   date shown, the customer is too young.

*Check Age tool — optional:*
1. Tap **Check Age**.
2. Scan the barcode on the customer’s driving licence into the box.
3. Tap **Check** — the tool reads the date of birth and shows a green **valid** or red **not
   valid** result.
4. Optionally tap **Create Customer** to save the person’s details.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Licence scan box | Scan the barcode on the back of the driving licence |
| Alcohol Cutoff Date *(display only)* | The latest qualifying birth date for alcohol |
| Tobacco Cutoff Date *(display only)* | The latest qualifying birth date for tobacco |

**Configuration Fields** *(Administrator, in Settings)*

| Field | What to Enter |
|-------|----------------|
| Alcohol Cutoff Years | The minimum age in years for alcohol |
| Alcohol Cutoff Month | Any additional months to add to the minimum age |
| Tobacco Cutoff Years | The minimum age in years for tobacco |
| Tobacco Cutoff Month | Any additional months to add to the minimum age |
| Enable Customer Age | Switches the Check Age tool on at the till |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Check Age | Opens the licence-scanning age tool |
| Check | Reads the scanned licence and shows the result |
| Create Customer | Saves the scanned person as a customer record |
| Alcohol Tobacco Cutoff / Calculate Tobacco Cutoff | Recalculates the cutoff dates after a settings change |

**Validations & Business Rules**
- Cutoff dates are calculated from the configured minimum age and refresh automatically every day.
- The licence box must not be empty, or you are prompted to scan a licence.
- **Important — this is an advisory aid, not a hard block.** The system displays the age result but
  does **not** prevent the sale from completing, and there is no product-level “age restricted”
  flag. The cashier remains fully responsible for inspecting the physical ID and refusing an
  under-age sale in line with store policy and the law.
- The Check Age tool and the on-screen cutoff banners are configured separately and may use
  different age thresholds; managers should confirm both are set to the store’s legal requirement.

**Example**

A young-looking customer buys wine. The cashier glances at the “Alcohol cutoff” date in the top
banner, checks the ID, sees the birth date is after that date, and politely declines the sale.

<div style="page-break-after: always;"></div>

---

# Part C — Promotions, Discounts & Pricing

---

## 13. Applying Discounts

**Feature Purpose**

Lets staff reduce a price on a line or across the whole sale — for damaged stock, a goodwill
gesture, a staff discount or a promotion — while protecting margin through configurable limits.

**User Workflow**
1. Tap the line to discount, or choose the whole-order discount action.
2. Tap **Disc** and enter the discount percentage.
3. The line and the sale total update immediately.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Disc % | The percentage to take off |
| Discount Limit (%) *(Manager setup, on a product or product category)* | The highest discount that may be given without authorisation |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Discount | Applies a discount to the whole sale |
| Disc | Switches the keypad to discount entry for the selected line |

**Validations & Business Rules**
- A maximum discount can be set on a product, or on a product category.
- The **product’s** limit is applied first; if the product has none, the **category’s** limit applies.
- Staff without the override right who exceed the limit are blocked with a message such as
  *“You are not allowed to apply discount more than X percent … Please contact your administrator.”*
- Staff whose user record has **Allow Discount Over Limit** ticked may exceed the limit.
- Discount limits are enforced on back-office sales orders. **Store policy should not rely on this
  limit alone to cap discounting at the counter** — see Section 14.

**Example**

Spirits are capped at 10% discount. A cashier attempting 25% is blocked and asked to contact a
manager; the duty manager, who holds the override permission, applies it.

---

## 14. Manager Approval for Overrides & Restricted Actions

**Feature Purpose**

Ensures that actions which affect margin, cash or records — large discounts, price overrides,
selling below cost, cancelling orders, clearing records — are only performed by staff authorised to
perform them.

**How Authorisation Works in This System**

Authorisation is **permission-based rather than prompt-based**. Instead of asking a manager to walk
over and key in an approval code at the till, the system grants or withholds the right on each
person’s user record. A cashier who lacks the right is simply blocked and told to contact a manager;
the manager, who holds the right, performs the action under their own login — which leaves a clean
record of who authorised what.

**Restricted Actions & Their Controls**

| Restricted Action | Control | Who Holds It |
|-------------------|---------|--------------|
| Discount above the product limit | **Allow Discount Over Limit** on the user record | Managers, senior staff |
| Selling below cost price | **Restrict to Sale below Cost** setting on the till | Blocked for everyone when enabled |
| Seeing product cost at the till | **Show Product Cost** setting on the till | Enable only for trusted roles |
| Making an order inactive / removing it from the day’s list | Administrator-only screen | Administrators |
| Approving a shift change request | Approval step reserved to HR managers | Managers |
| Clearing activity logs | Audit Manager permission | Administrators |
| Reaching back-office screens at all | **POS Access** profile | Set per user |

**User Workflow — granting an override right**
1. An Administrator opens the staff member’s user record.
2. Tick **Allow Discount Over Limit** (or assign the appropriate profile).
3. Save. The right applies at the person’s next sign-in.

**User Workflow — a blocked cashier at the till**
1. The cashier attempts the restricted action.
2. A clear message explains the limit and asks them to contact an administrator.
3. A manager signs in, or performs the action from their own account.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Allow Discount Over Limit | Tick to let this person exceed maximum discounts |
| Discount Limit (%) | The cap applied to a product or category |
| Show Product Cost | Tick to display cost price on the till |
| Restrict to Sale below Cost | Tick to prevent any sale priced under cost |

**Validations & Business Rules**
- Rights are assigned by an Administrator only.
- An Administrator is never locked out by a restricted profile.
- Every action is recorded against the signed-in user, so the audit trail shows who did what.
- **Boundary to be aware of:** there is **no on-screen manager PIN prompt** at the counter. Approval
  is achieved by permission and by supervision, not by a challenge dialog. Stores that require a
  physical manager approval step at the moment of the transaction should build that into their
  operating procedure — for example, requiring the manager to complete the transaction themselves.

**Example**

A customer disputes the price of a damaged case. The cashier tries a 30% discount and is blocked at
the 10% product limit. The duty manager reviews the item, signs in at the till, applies the 30%
discount under their own login, and the sale completes with the approval traceable to them.

---

## 15. Price Lists & Promotional Pricing

**Feature Purpose**

Lets a business run more than one price for the same product — retail versus wholesale, a happy-hour
rate, a member price, a seasonal promotion — and set them all from one screen with full visibility
of every price at once.

**User Workflow**
1. Open the product and go to the **Price Configuration** area.
2. Choose the price list to set.
3. Choose how the price is worked out — a **Fixed Price**, a **Discount**, or a **Formula**.
4. Enter the values, add any validity dates, and select **Change Price**.
5. Review the table showing this product’s price across every price list.
6. At the till, the cashier selects the price list that applies to the customer.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Price Type / Computation | How the price is calculated: **Fixed Price**, **Discount**, or **Formula** |
| Fixed Price | The exact price to charge, when using Fixed Price |
| Price Discount / Discount (%) | The percentage off the base price |
| Base Pricelist / Based on | The price the calculation starts from |
| Based Price | The starting price the formula works from |
| Current Price | The product’s existing price, shown for comparison |
| Extra Fee | A fixed amount added after the calculation |
| Min Quantity | The smallest quantity that qualifies for this price |
| Validity Period | The date range in which this price applies |
| Rounding Method / Round off to | How the calculated price is rounded, e.g. to the nearest 0.05 |
| Min. Margin / Max. Margin | Floor and ceiling that protect profitability |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Change Price | Applies the new price rule to the product |
| Pricelist *(at the till)* | Switches the sale to a different price list |

**Validations & Business Rules**
- If a product already has more than one price rule in the chosen list, a warning appears so the
  duplicate can be corrected before it causes an inconsistent price at the counter.
- Margin floors and ceilings keep formula-driven prices inside acceptable profitability.
- A price with a validity period applies only inside those dates and reverts automatically after.
- Prices are rounded using the configured rounding method.

**Example**

A manager sets the wholesale list to 15% off retail with a minimum quantity of 6 and a minimum
margin of 8%. A trade customer buying a case is served on the wholesale list; a walk-in customer
buying one bottle is served at retail.

**Note on price precision:** where a promotion such as “2 for 19.99” must total exactly, the store’s
price precision setting must allow enough decimal places, otherwise the per-unit rounding can make
the pack total display a penny out.

<div style="page-break-after: always;"></div>

---

# Part D — Payment, Receipts & Returns

---

## 16. Taking Payment & Payment Methods

**Feature Purpose**

Settles the sale. The customer can pay with a single method or split the total across several — part
cash, part card, part gift card — and the system tracks each tender separately for the end-of-day
reconciliation.

**User Workflow**
1. Tap **Payment**.
2. Choose a payment method.
3. Enter the amount for that method, or accept the full outstanding amount.
4. For cash, enter the amount received — the change due is calculated and shown.
5. Repeat for further methods until the balance reaches zero.
6. Select **Validate** to complete the sale.

**Payment Methods Available**

| Method | Used For |
|--------|----------|
| Cash | Notes and coins — drives the drawer and the cash reconciliation |
| Card (terminal) | Card payments sent to the connected terminal (Section 17) |
| Gift Card | Redeeming a pre-paid gift card |
| eWallet / Store Credit | Spending a customer’s stored balance |
| Customer Account | Charging the sale to an account for later settlement |
| EBT Food / EBT Cash | Government benefit tenders, where the terminal supports them |

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Amount | The amount to take on the selected method |
| Tendered | The cash handed over by the customer |
| Change | Calculated automatically — read-only |
| Customer | Required before an account payment can be used |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Payment | Opens the payment screen |
| *(Method buttons)* | Adds a payment line for that tender |
| Numeric keypad | Enters the amount |
| +10 / +20 / +50 | Quick-adds common note values to the tendered amount |
| Delete | Removes the selected payment line |
| Validate | Completes the sale and prints the receipt |
| Back | Returns to the sales screen |

**Validations & Business Rules**
- The sale completes only when the full total is covered.
- A payment may be split across as many methods as needed.
- A customer must be selected before an account payment.
- Where a card surcharge applies, the amount due updates as soon as a card method is chosen
  (Section 18).
- The same surcharge cannot be added twice to one sale.
- When a surcharge-bearing card method is on the order, change is fixed at zero — surcharged card
  payments are taken for the exact amount.
- Leaving the payment screen while a surcharge line exists prompts *“If you go back to product
  screen bank charge line will be removed.”*

**Example**

A £50 sale is settled £30 cash and £20 by card. The cashier enters £30 against cash and £20 against
card; once the balance reaches zero, **Validate** completes the sale.

---

## 17. Card Payment Terminals

**Feature Purpose**

Sends the exact sale amount straight to the connected card terminal so the cashier never keys an
amount by hand, and brings the approval or decline back into the sale automatically — removing
mis-keying, reducing queue time, and printing the card details on the receipt.

**User Workflow**
1. On the payment screen, choose the card payment method and confirm the amount.
2. The amount is sent to the terminal.
3. The customer taps, inserts or swipes their card, adds a tip and signs if prompted.
4. The result — approved or declined — returns automatically to the till.
5. On approval, the card details are printed on the receipt.

**Additional Terminal Functions**

A dedicated terminal menu gives the counter direct access to card-machine functions without leaving
the till:

| Group | Available Actions |
|-------|-------------------|
| Sale | Credit Sale, Debit Sale, Gift Sale, EBT Food Sale, EBT Cash Sale, Cash Sale |
| Refund / Void | Credit Refund, Debit Refund, EBT Food Refund, Cash Refund, Void Transaction |
| Authorisation | Pre-Auth, Ticket / Completion, Tip Adjustment |
| EBT | EBT Food Balance, EBT Cash Balance, EBT Cash Withdrawal |
| Gift Card | Activate, Deactivate, Add Value, Balance |
| Terminal / Batch | Device Status, Settle Batch, Reprint Receipt, Open Report, Close Report, Detail Report, Tip Report |

**Fields & Labels** *(Administrator — terminal setup)*

| Field | What to Enter |
|-------|----------------|
| Terminal Name | A friendly name, e.g. “Front Counter Terminal” |
| Terminal ID (TID) / Merchant ID (MID) | Identifiers supplied by the card processor |
| Environment | **Sandbox** for testing, **Production** for live trading |
| Connection Mode | How the till reaches the terminal — cloud, local network, or direct |
| Device Model | The terminal model in use |
| Used in POS | The tills allowed to use this terminal |
| Status / Last Seen / Last Error | Live health information — read-only |
| Transaction Mode | The default card transaction type |
| Partial Approval Handling | What to do when only part of the amount is approved |
| Prompt Tip on Terminal | Ask the customer for a tip on the terminal screen |
| Capture Signature on Terminal | Take the signature on the terminal |
| Transaction Timeout (s) | How long to wait for the customer before giving up |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Send Payment | Sends the amount to the terminal |
| Cancel | Abandons the in-progress request |
| Device Status | Checks the terminal is online and reachable |
| Settle Batch | Closes the day’s card batch with the processor |
| Reprint Receipt | Reprints the last card slip from the terminal |
| Back to menu | Returns to the terminal function list |

**Validations & Business Rules**
- Refunds and voids are permitted only against payments that were approved.
- If the card is declined or the terminal times out, a clear message is shown and the cashier can
  retry or take another tender. Typical messages include *“Transaction Declined or not Allowed”*,
  *“Communication Error”*, *“Card does not support Debit. Use Credit or switch cards.”* and
  and *“the terminal timed out”*.
- **Partial approvals** are handled according to the store’s configured policy:
  - *Auto-reverse* — the part-approval is reversed and the cashier is told
    *“Insufficient funds — only $X available. Transaction reversed. Please use another payment
    method.”*
  - *Split tender* — the approved part is kept and the cashier is asked to collect the balance.
- In direct-connection mode a transaction in progress cannot be cancelled from the till; the cashier
  is told to cancel or finish it on the terminal keypad.
- Every terminal transaction is logged with its reference, approval code, masked card number, card
  brand, tip and surcharge — giving a full trail for chargeback queries.

**Example**

For a £40 card sale, the cashier taps the card method. £40 is sent to the terminal, the customer
taps their card, “Approved” returns to the till, and the receipt prints with the card brand and
last four digits.

---

## 18. Cash Price vs Card Price (Dual Pricing)

**Feature Purpose**

Where the store passes on card-processing costs, this shows both prices — the lower **cash** price
and the higher **card** price — on the till, on the customer display and at the point of payment, so
customers can see the difference and choose before they pay.

**User Workflow**
1. As items are added, each cart line shows its normal price and its **Card Price**.
2. The order summary shows a **Card Total** alongside the cash total.
3. The customer display shows the same, so the customer sees both prices.
4. When a card payment method is chosen, the card fee is added to the amount due.
5. If the customer pays cash instead, no fee is added.

**Fields & Labels** *(Administrator — in Settings)*

| Field | What to Enter |
|-------|----------------|
| Allow the Card Price Percentage | Tick to switch dual pricing on |
| Card Percentage | The percentage uplift applied to card payments, e.g. 3 |
| Sale Price Without Tax Price | Controls whether the till shows prices with or without tax |
| POS Bank Charges *(on a payment method)* | Tick to apply a surcharge to this method |
| Bank Charge Type | How the surcharge is calculated — **Percentage** |
| Bank Charge Amount | The percentage to apply |
| Bank Charge Product | The service line the surcharge is posted against |

**Buttons & Actions**

No dedicated buttons — the card price and card total display automatically, and the surcharge is
applied when the card method is selected on the payment screen.

**Validations & Business Rules**
- The surcharge applies only to card/bank payment methods, never to cash.
- The same surcharge cannot be applied twice to one sale.
- The surcharge product must exist and be available at the till, or the cashier sees
  *“Bank charge product is not available in pos!”*.
- The surcharge product must be configured **without taxes**, or a warning is shown at setup.
- Selecting the same surcharge method twice shows *“Payment method is already added.”*
- Changing the setting applies it across all tills and all payment methods.

**Example**

A basket is £100 cash or £103 by card at a 3% card fee. Both figures are visible on the till and on
the customer display. The customer chooses cash and pays £100.

---

## 19. Loyalty, Coupons, Gift Cards & Store Credit

**Feature Purpose**

Drives repeat business by letting customers earn and spend loyalty points, redeem promotional
coupons, buy and redeem gift cards, and hold a store-credit balance that can be spent like cash.

**Card & Programme Types**

| Type | What It Does |
|------|--------------|
| **Loyalty Cards** | Customers earn points on purchases and redeem them for rewards |
| **Coupons** | Single-use codes issued for a specific offer |
| **Promotions** | Automatic rules, e.g. “buy 2 get 1 free”, applied without a code |
| **Gift Cards** | Pre-paid value sold to a customer and redeemed later as tender |
| **eWallet / Store Credit** | A stored balance, often created from a return, spendable like cash |
| **Discount Codes** | Codes giving a percentage or fixed amount off |

**User Workflow**

*Setting up a programme (Manager):*
1. Open the Discount & Loyalty area.
2. Create a programme and choose its type from the list above.
3. Set the earning rules, the rewards, validity dates and any spending conditions.
4. Generate coupon or gift-card codes where the programme needs them.
5. Save — the programme is live at the till.

*Applying a loyalty card at the till:*
1. Select the customer, or scan their loyalty card barcode.
2. Points earned on the sale accrue to their card automatically.
3. Tap **Reward** to see and redeem what they are entitled to.

*Applying a coupon:*
1. Tap **Enter Code**.
2. Type in the **Search Coupons** box to find the coupon.
3. Tap **Apply** on the correct row — the code is entered for you.

*Redeeming a gift card or store credit:*
1. On the payment screen, choose the gift-card or eWallet method, or enter the code.
2. The available value is applied to the sale.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Programme Name | A recognisable name, e.g. “Summer 10% Off” |
| Programme Type | Loyalty, Coupon, Promotion, Gift Card, eWallet or Discount Code |
| Points / Reward | What the customer earns and what they can claim |
| Validity | The dates between which the programme runs |
| Coupon Code | The code printed or issued to the customer |
| Points Display | The balance remaining on a card — read-only |
| Customer Barcode | A scannable loyalty/membership code on the customer record |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Enter Code | Opens the code entry and coupon search |
| Search Coupons | Filters the list of available coupons |
| Apply | Enters the selected coupon code into the sale |
| Reward | Shows and claims the rewards the customer is entitled to |
| eWallet | Applies the customer’s stored balance |

**Validations & Business Rules**
- Only coupons that are still valid and hold remaining value are listed.
- A customer must be attached to the sale before loyalty points can be earned or redeemed.
- **Store credit and eWallet balances can be applied even when the sale total has already reached
  zero**, so a customer can settle a purchase entirely from their balance.
- Ordinary promotional discounts are suppressed on a zero-total order, preventing a promotion from
  firing on a sale that costs nothing.
- Gift-card and eWallet redemptions are treated as tender rather than as a taxed discount, so tax is
  calculated correctly.
- If no product on the sale qualifies, the cashier is told *“No product is compatible with this
  promotion.”*

**Example**

A customer has £20 of store credit from a previous return and buys £20 of goods. The cashier applies
the eWallet balance at payment; the balance clears the sale in full and the customer pays nothing
further.

---

## 20. Receipts & Reprinting

**Feature Purpose**

Produces a clear, branded receipt as proof of purchase, and lets the cashier reprint an exact copy
of any earlier receipt when a customer needs another one.

**User Workflow**

*Printing:* A receipt prints automatically when a sale is validated.

*Reprinting:*
1. Tap **Reprint Receipt**.
2. Find the earlier sale in the list — search by number, date or customer.
3. Select it and print. An exact duplicate is produced.

**What the Receipt Shows**

| Section | Contents |
|---------|----------|
| Header | Store name and full address |
| Transaction band | Date, time, invoice/tracking reference, and number of items |
| Item lines | Column headings **Description** and **Amount**, with quantity and price per line |
| Totals | **Subtotal**, tax, any discount, and **TOTAL** |
| Card slip *(card sales)* | Card type, masked account number, entry method, date-time, reference, authorisation code and verification details |
| Payment lines | Each tender used, labelled by method — a refund line is marked “Return” |
| Footer | Store branding |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Print Receipt | Prints the receipt for the completed sale |
| Reprint Receipt | Finds and reprints an earlier receipt |
| Email Receipt | Sends the receipt to the customer’s email address |
| New Order | Clears the screen ready for the next customer |

**Validations & Business Rules**
- Reprinting never alters the original sale — it produces a copy only.
- Where dual pricing is in use, card payment lines print the card price rather than the cash price,
  so the receipt agrees with the amount charged.
- Where a card surcharge applies, the printed total includes the surcharge.
- The **Reprint Receipt Button** can be switched on or off per till.
- Receipts print through the counter’s local printing service; if that service is not running the
  cashier is told *“The printing request was sent… but it wasn’t able to print”* and can retry
  without losing the sale.

**Example**

A customer loses their receipt and returns an hour later. The cashier taps **Reprint Receipt**,
finds the sale by time, and prints an exact copy for the customer’s expenses claim.

---

## 21. Returns, Refunds & Exchanges

**Feature Purpose**

Handles goods coming back — a faulty item, a change of mind, or a swap for a different size — while
returning the stock to inventory, refunding the customer through the right tender, and keeping a
complete record for management.

**User Workflow**

*Refund against an earlier sale:*
1. Open the orders/receipts list from the sales screen.
2. Find the original sale — search by receipt number, date or customer.
3. Select it and tap **Refund**.
4. Enter the quantity to return in the **To Refund** column for each line being returned.
5. Confirm — the returned lines load into a new sale as negative quantities.
6. Go to **Payment** and issue the refund on the appropriate method.
7. Validate. A refund receipt prints.

*Exchange:*
1. Follow the refund steps above to bring the returned item back.
2. Without completing payment, add the replacement item to the same sale.
3. The screen shows the net difference.
4. Take the balance from the customer, or refund the difference to them.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| To Refund | The quantity of that line being returned |
| Refunded | Shows how much of the line has already been refunded — read-only |
| Payment method | The tender used to give the money back |
| Customer | Required where the refund goes to store credit or an account |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Refund | Starts a return against the selected earlier sale |
| To Refund keypad | Sets the quantity to return |
| Payment | Moves to the refund payment screen |
| Validate | Completes the refund and prints the refund receipt |
| Credit Refund / Debit Refund *(terminal)* | Returns funds to the customer’s card |
| Void Transaction *(terminal)* | Cancels a card transaction taken the same day, before settlement |

**Validations & Business Rules**
- A refund is normally made against the original sale, so the system knows what was sold, at what
  price and with which tax.
- You cannot refund more than was originally sold on a line; already-refunded quantities are shown.
- Returned goods go back into stock automatically.
- Card refunds are permitted only against approved card payments. A card transaction taken the same
  day and not yet settled should be **voided** rather than refunded — this is cleaner and avoids
  processing fees.
- Refunds are recorded separately and reported as **Total Refund order** and **Total Refund Amount**
  on the daily figures, so returns are visible to management.
- A refund can be issued as store credit instead of cash, creating a balance the customer can spend
  later (Section 19).
- Refund receipts mark returned tender lines with “Return” so they are unmistakable.

**Example**

A customer returns one of two bottles bought yesterday. The cashier finds the sale, taps **Refund**,
sets **To Refund** to 1, and refunds £6 to the customer’s card. The bottle returns to stock and the
refund appears on the day’s figures.

<div style="page-break-after: always;"></div>

---

# Part E — Special Order Types

---

## 22. On-Account Orders (Buy Now, Pay Later)

**Feature Purpose**

Lets a trusted or trade customer place an order without paying immediately. The order is saved
against their account and settled when they collect — essential for wholesale, event orders and
regular business customers.

**User Workflow**

*Placing an order on account:*
1. Add the items and select the customer.
2. Go to the payment screen and tap **On Account**.
3. The order is saved to that customer and a confirmation shows the reference and item list.

*Collecting and settling later:*
1. With an empty cart, tap **On Account**.
2. Find the saved order in the list.
3. Enter the quantity to fulfil against each item and confirm.
4. The items load into a live sale — take payment normally.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Customer | The account holder — required |
| Quantity to fulfil | How much of each line the customer is collecting now |
| Reference | The saved order’s reference — generated automatically |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| On Account | Saves the current cart as an unpaid order, or opens the saved-order list |
| Confirm | Loads the chosen quantities into a live sale for payment |
| Cancel | Closes without changing the saved order |

**Validations & Business Rules**
- A customer must be selected.
- The cart must contain at least one item and the total must be greater than zero.
- Negative quantities are not allowed.
- Placing an order on account **does not take payment and does not reduce stock** — stock moves only
  when the order is collected and paid. Where stock must genuinely be set aside, use a reservation
  instead (Section 23).
- Partial collection is supported: a customer may collect some lines now and the rest later.

**Example**

A restaurant owner orders 5 cases for a weekend event. The cashier saves it **On Account**. On
Friday the owner collects, the saved order is recalled, and payment is taken in full.

---

## 23. Order Reservation & Product Holds

**Feature Purpose**

Sets goods aside for a named customer so they cannot be sold to anyone else. Two levels are
provided — reserving a whole order, and holding a quantity of a single product.

**User Workflow**

*Reserving a whole order:*
1. Add the items to the cart.
2. Tap **Reserve Order**.
3. The order is saved and marked reserved, the stock is held, and a fresh sale opens.
4. When the customer returns and pays, the hold is released and the goods handed over.

*Holding a single product:*
1. Tap **Reserve Product**.
2. Choose the customer and the product.
3. Enter the quantity to hold and confirm.

*Releasing or changing a hold:*
1. Tap **Unreserved Product**.
2. Find the hold in the list.
3. Change the quantity or release it, then tap **Apply All**.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Customer | Who the goods are being held for — required |
| Product | The item being held |
| Quantity | How many units to set aside |
| Location | The stock location the hold is taken from |
| Reserved | Shows that an order is currently reserved — read-only |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Reserve Order | Saves the order and holds all of its stock |
| Reserve Product | Holds a quantity of one product for a customer |
| Unreserved Product | Opens the list of current holds |
| Apply All | Saves all changes made to the holds list |

**Validations & Business Rules**
- The cart must contain at least one item before an order can be reserved.
- Reserved stock is genuinely set aside and is not available for other sales.
- Held quantities reduce the available figure, so the product cannot be oversold.
- The quantity held cannot be negative, and you cannot release more than is currently held.
- Cancelling a reserved order returns the stock to normal availability.

**Example**

A customer asks the store to keep 6 bottles of a limited wine until Saturday. The cashier reserves 6
against that customer; the available quantity drops by 6 and no other cashier can sell them.

---

## 24. In-House / No-Charge Orders

**Feature Purpose**

Records goods that leave the shelf but are not sold for money — staff use, customer tastings,
samples, promotional giveaways, breakages and wastage — with a reason, so stock stays accurate and
these movements are visible to management separately from real sales.

**User Workflow**
1. Add the items to the cart.
2. Tap **In House**.
3. Enter a reason in the comment box.
4. Confirm — all prices are set to zero, the order is recorded as In House, and a new sale opens.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| In House Comment | The reason the goods are leaving without payment, e.g. “customer tasting”, “breakage”, “staff sample” |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| In House | Converts the current cart into a no-charge, reason-coded movement |
| Confirm | Saves the movement and opens a new sale |
| Cancel | Returns to the sale without recording anything |

**Validations & Business Rules**
- The cart must contain at least one item.
- All prices are set to zero — no money is taken and no tender is recorded.
- The reason is stored against the movement and is reviewable by managers.
- Stock is reduced, so shelf counts stay accurate.
- In-house movements are reported separately on the daily figures under **In House**, keeping them
  out of the sales performance numbers.

**Example**

A bottle is opened for an in-store tasting. The cashier adds it, taps **In House**, enters
“customer tasting”, and confirms. Stock reduces by one bottle, nothing is charged, and the manager
can see the month’s tasting cost at a glance.

<div style="page-break-after: always;"></div>

---

# Part F — Cash Handling & End of Shift

---

## 25. Cash In / Cash Out

**Feature Purpose**

Records money added to or taken out of the drawer during a shift — topping up change, paying a
delivery driver, banking excess cash — so the drawer always balances and every movement has a
reason attached to it.

**User Workflow**
1. Tap **Cash In/Out** (or open the Actions menu).
2. Choose **Put Money In** to add cash, or **Take Money Out** to remove it.
3. Enter the **amount** and a **reason**.
4. Confirm. A cash slip can be printed for the drawer.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Type | Whether money is going **in** or **out** |
| Amount | The value of cash being moved — must be a valid number |
| Reason | Why the money moved, e.g. “water delivery”, “change float top-up”, “banking” |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Cash In/Out | Opens the cash movement dialog |
| Put Money In | Records cash added to the drawer |
| Take Money Out | Records cash removed from the drawer |
| Confirm | Saves the movement and updates the expected drawer total |
| Cancel | Closes without recording anything |

**Validations & Business Rules**
- The amount must be a valid number and a reason is required — untraceable movements are not
  permitted.
- Every movement adjusts the expected closing cash, so the end-of-shift count stays accurate.
- All movements appear on the daily activity figures as **Cash In** and **Cash Out** for review.

**Example**

The cashier pays £15 for a water delivery from the till. They tap **Take Money Out**, enter **15**
and the reason “water delivery”, and confirm. The expected drawer total drops by £15 so the
end-of-day count still balances.

---

## 26. Cash Drawer Limit Alert

**Feature Purpose**

Reduces the risk of theft and loss by prompting the cashier to move surplus cash to the safe once
the drawer exceeds a set amount — turning a security policy into an automatic reminder rather than
something staff must remember.

**User Workflow**
1. As sales complete, the system watches the drawer total.
2. When the drawer rises above the configured limit, a **Cash Drawer Alert** appears telling the
   cashier how much to move to the safe.
3. Tap **Take Money Out** to record the cash drop, or **Do It Later** to defer.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Cash Threshold *(Manager setup)* | The drawer balance above which the alert appears |
| Cash Withdraw *(Manager setup)* | The largest amount that may be taken out in one movement |
| Amount | The cash being moved to the safe |
| Reason | Why the money is being moved |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Take Money Out | Records the cash drop straight from the alert |
| Do It Later | Dismisses the alert and continues serving |

**Validations & Business Rules**
- The alert appears only when the drawer exceeds the configured threshold.
- The amount taken out cannot exceed the surplus, nor the configured withdrawal limit.
- The alert never blocks serving a customer — it can always be deferred.
- The movement is recorded like any other cash-out, with its reason.

**Example**

The drawer limit is £500. After a busy hour the drawer reaches £620 and the alert advises moving
£120 to the safe. The cashier moves it and records the drop in one tap.

---

## 27. Closing the Session & Cash Reconciliation

**Feature Purpose**

Ends the shift and proves that the cash in the drawer matches what the system expects, so any
shortage or surplus is identified at the moment it happens rather than days later.

**User Workflow**
1. Choose to close the session.
2. Count the cash physically in the drawer.
3. Enter the counted amount.
4. The system compares your count with the expected figure and shows the difference.
5. Add a note explaining any difference.
6. Confirm to close the session. The shift report can be printed, and where configured a session
   report is emailed to management automatically.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Counted Cash | The cash you physically counted in the drawer |
| Expected Cash | What the system calculates should be there — read-only |
| Difference | Counted minus expected — read-only, shown in red when short |
| Closing Note | An explanation for any difference |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Close Session | Starts the closing and counting process |
| Confirm / Validate Closing | Finalises the session |
| Shift Report | Prints the shift’s sales and cash summary |
| View Session Report | Opens the full session report for review |

**Validations & Business Rules**
- Expected cash = opening float + cash sales + cash in − cash out.
- Any difference between the counted and expected figures is recorded and visible to management.
- Once closed, a session cannot be reopened — corrections are made by adjustment, preserving the
  audit trail.
- A session must be closed before the same till can be opened by the next cashier.
- Where session-report recipients are configured, the closed-session report is emailed
  automatically as a PDF the moment the session closes.

**Example**

At close, the system expects £640. Sam counts £638 and enters it. A £2 shortage is shown; Sam notes
“short £2 — suspected change error” and confirms. The manager receives the session report by email
and reviews the note.

<div style="page-break-after: always;"></div>

---

# Part G — Product & Inventory Management

---

## 28. Product Management

**Feature Purpose**

The product record is the foundation of the whole system — it drives what appears at the till, what
price is charged, what scans correctly, what is counted in stock and what is reported on. Getting it
right once saves work everywhere else.

**User Workflow**
1. Open **Product Master** (or the Products list) and choose to create or edit a product.
2. Complete the general details, pricing and availability.
3. Add barcodes, pack sizes and suppliers as needed.
4. Save. The product is immediately available at the till.

**Fields & Labels**

*General*

| Field | What to Enter |
|-------|----------------|
| Product Name | The name shown at the till and on the receipt |
| Internal Reference | Your own short code for the product |
| Barcode | The primary scannable code |
| Product Category | The internal category used for reporting and discount limits |
| POS Category | The category used to group the product on the till screen |
| Product Type | Whether the item is stocked goods or a service |
| Track Inventory | Tick for items whose stock should be counted |
| Unit of Measure | How the item is sold, e.g. Units, Litres |
| Purchase UoM | How the item is bought, if different |

*Pricing*

| Field | What to Enter |
|-------|----------------|
| Sales Price | The normal retail selling price |
| Cost | What the item costs you — drives margin and below-cost protection |
| Customer Taxes | The tax applied when selling |
| Vendor Taxes | The tax applied when buying |

*Availability*

| Field | What to Enter |
|-------|----------------|
| Sales | Tick if the product can be sold |
| Purchase | Tick if the product can be bought |
| Available in POS | **Tick or the product will not appear at the till** |

*Packaging tab*

| Field | What to Enter |
|-------|----------------|
| Packaging | The pack name, e.g. “Case of 12” |
| Barcode | The barcode printed on the pack |
| Contained Qty | Units inside the pack |
| Unit | The unit of measure |
| Price | The price of the whole pack |

*Vendors tab*

| Field | What to Enter |
|-------|----------------|
| Vendor | The supplier |
| Quantity | The minimum order quantity |
| Price | The supplier’s price |
| Lead Time | Days from order to delivery |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| New | Creates a product |
| Save | Makes the product and its prices live |
| Print *(Stock By Location)* | Prints where this product’s stock sits |
| Reserved | Shows quantities currently held for customers |
| Add New Product *(on a purchase order)* | Creates a product without leaving the purchase |

**Additional Product Information Available**

| Tab | What It Shows |
|-----|----------------|
| Purchase Price History | Every purchase of this item — vendor, order, date, quantity, unit price and subtotal |
| Sales Price History | Every change to the selling price — old price, new price, who changed it and when |
| Stock By Location | Quantity on hand at each location, plus forecast, incoming and outgoing |

**Validations & Business Rules**
- **Available in POS** must be ticked or the product cannot be sold at the till.
- Case and pack sizes drive unit-or-case selling (Section 7).
- Cost price and selling price history are visible only to staff granted that permission.
- Where below-cost protection is enabled, a product cannot be sold under its cost price.
- Products created while receiving a purchase are automatically made sellable and available at the
  till.

**Example**

A manager adds a new gin: name, £22 retail, £14 cost, a bottle barcode, a “Case of 6” at £120, and
the supplier with a 3-day lead time. Cashiers can sell it — by the bottle or the case — immediately.

---

## 29. Inventory & Stock Management

**Feature Purpose**

Keeps an accurate picture of what is on the shelf, what is on order, what is committed to customers
and what needs reordering — so the store neither runs out nor over-buys.

**User Workflow**
1. Open a product and review the **Stock By Location** section for current quantities.
2. Use the Inventory area to receive deliveries and record movements.
3. Run a stock count to verify physical quantities (Section 30).
4. Review reordering needs and place purchases (Section 31).

**Fields & Labels**

| Field | What It Shows |
|-------|----------------|
| Location | Where the stock is held |
| Quantity / Available Qty | Units physically on hand at that location |
| Forecasted Quantity | Expected on-hand after incoming and outgoing movements complete |
| Incoming | Units on order and due in |
| Outgoing | Units committed to go out |
| Reserved | Units held for named customers and not available to sell |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Print | Produces a Stock Details report showing quantities by location |
| Reserved | Opens the list of quantities currently held for customers |
| Reorder | Opens the reordering rules for the product |

**Validations & Business Rules**
- Stock reduces when a sale is validated, and returns to stock when a refund is processed.
- Bundle components are deducted individually, not as a single line.
- Reserved and held quantities reduce the available figure so goods promised to a customer cannot
  be sold twice.
- In-house and no-charge movements reduce stock without recording a sale.
- Sales cannot be made from unavailable products where availability checks are enforced.

**Example**

Before ordering, the buyer opens a slow-moving wine and sees 18 on hand at the shop floor, 6
reserved for a customer and 12 incoming — so no further order is needed this week.

---

## 30. Stock Counting & Stock-Take

**Feature Purpose**

Provides a controlled, auditable stock-take that several staff can carry out simultaneously, with a
formal approval step before any inventory adjustment is made — so counts are accurate, discrepancies
are investigated, and no one can silently change stock figures.

**User Workflow**

*Setting up a count (Manager):*
1. Open **Inventory Count > Documents > Inventory Count** and create a count.
2. Choose the **Warehouse** and **Location** to be counted.
3. Choose the **Type** — **Single Session** for one counter, **Multi Session** for a team.
4. Select the **Approver** who will sign the count off.
5. Optionally tick **Use barcode scanner**.
6. Add the products to be counted, or leave blank to count everything at that location.
7. Tap **Save & Create Session**, then assign the counting staff.

*Counting (Staff):*
1. Open your assigned session and tap **Start**.
2. If scanning, scan the location barcode first, then each product barcode.
3. Enter the counted quantity for each item.
4. Use **Pause** and **Resume** if you need to break off.
5. Tap **Submit** when your section is finished.

*Approval (Approver):*
1. Review the submitted lines — **Qty Diff** and **Price Diff** highlight variances in red and green.
2. **Approve** or **Reject** individual lines, or the whole count.
3. Where a recount is needed, tap **Create Re-Count** or **Create Re-Session**.
4. Use **Check Unscanned** to decide what to do with items never scanned.
5. Tap **Validate**, then **Create Inventory** to post the adjustment.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Warehouse | The warehouse being counted — required |
| Location | The specific location being counted — required |
| Type | **Single Session** or **Multi Session** |
| Approver | Who must sign off the count — required |
| Inventory Count Date | The date the count applies to |
| Use barcode scanner | Tick to count by scanning rather than typing |
| Users | The staff assigned to a counting session |
| Theoretical QTY | What the system believes is there — read-only |
| Counted Qty | What was physically counted |
| Qty Diff | The variance — red when short, green when over |
| Theoretical Price / Counted Price / Price Diff | The value impact of the variance |
| Discrepancy | The percentage variance found |
| User calculation mistake | Flags counts corrected after review |
| Reason | Explanation for a variance |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Save & Create Session | Saves the count and opens session creation |
| Create Session | Assigns staff to count a portion |
| Start / Pause / Resume | Controls a counter’s working time |
| Submit | Sends a completed session for approval |
| Approve count Lines / Reject count Lines | Signs off or rejects counted lines |
| Create Re-Count / Create Re-Session | Orders a fresh count where figures are doubted |
| Check Unscanned | Decides what to do with never-scanned items — **Make It Zero** or **Do Nothing** |
| Validate | Confirms the count is final |
| Create Inventory | Posts the stock adjustment |
| Cancel | Abandons the count |

**Count Status Values**

| Status | Meaning |
|--------|---------|
| Draft | Being set up, not yet counting |
| In Progress | Counting under way |
| To Be Approved | Counting finished, awaiting sign-off |
| Approved | Signed off by the approver |
| Inventory Adjusted | Stock figures updated |
| Rejected / Cancel | Not accepted, or abandoned |

**Validations & Business Rules**
- Warehouse, Location and Approver are all required before a count can start.
- The count date cannot be in the past — *“You cannot select date from past.”*
- A counted quantity cannot be negative — *“Counted QTY cannot be less than zero.”*
- Serial-numbered products cannot be counted with a quantity greater than one.
- The same serial number cannot be counted twice — *“Serial Number … is already scanned by another
  user”* prevents double counting across a team.
- One user cannot run two counting sessions at once.
- Every session must be validated before the whole count can be approved — *“Please validate all
  sessions before approving the Inventory Count.”*
- All lines must be reviewed before approval — pending lines block sign-off.
- A count cannot be deleted once it has progressed beyond draft.
- Counting staff see only the sessions assigned to them.
- Where **Auto Inventory Adjustment** is enabled, validating the count updates stock in real time.

**Example**

A four-person team counts the stockroom on a Sunday. The manager creates a Multi Session count for
the Main Warehouse stockroom, assigns each person a section, and they scan and count in parallel.
Two staff each report a variance on the same whisky; the manager rejects those lines, orders a
recount, and only then posts the adjustment.

---

## 31. Restocking & Purchasing

**Feature Purpose**

Turns a walk round the shelves into a purchase order — staff scan what is running low, and managers
turn the resulting list into orders without re-keying anything.

**User Workflow**

*Building a restock list:*
1. Open **Point of Sale > Product Restock**.
2. Tap the scan button and scan a low-stock item.
3. Enter the quantity needed and confirm.
4. Continue down the aisle. Each scan adds a restock line.
5. A manager reviews the list and marks lines **Done** as they are ordered.

*Purchasing:*
1. Create a purchase order and select the vendor.
2. Add product lines with quantities and prices.
3. Where an item is new, tap **Add New Product** to create it without leaving the order.
4. Confirm the order, then receive the goods when they arrive.
5. Where **Override Price** is ticked, receiving updates the product’s cost automatically.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Product Name | The item to restock |
| Quantity | How many units are needed |
| Sequence | The automatically generated restock reference |
| State | **Draft** while pending, **Done** once actioned |
| Vendor | The supplier being ordered from |
| Current Unit Cost | The product’s existing cost — shown for comparison |
| Override Price | Tick to update the product’s cost from this purchase price on receipt |
| Lead Time | Expected days to delivery |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Scan | Opens the scanner to add a restock line |
| Mark as Done | Marks a restock line as actioned |
| Add New Product | Creates a product directly from the purchase order |
| Duplicate | Copies an existing purchase order as the basis for a new one |
| Print | Prints the purchase order |
| Confirm Order | Commits the order to the supplier |
| Receive | Books the delivery into stock |

**Validations & Business Rules**
- A valid quantity must be entered for each scanned item.
- Restock lines start as **Draft** and move to **Done** when handled, so nothing is missed or
  ordered twice.
- The purchase order must be saved before a new product can be added to it.
- Products created this way are automatically sellable and available at the till.
- Where **Override Price** is used, receiving the goods updates the product cost and can
  recalculate the selling price by the configured mark-up.
- Purchase history is retained per product so cost trends are visible.

**Example**

A staff member walks the aisles on Monday morning, scanning eleven low items and entering the
quantities needed. The manager opens the restock list, raises two purchase orders from it, and marks
the lines Done.

---

## 32. Multi-Location Warehouse Management

**Feature Purpose**

Lets a business track stock across more than one physical place — a shop floor, a stockroom, a
separate warehouse, or several branches — so each location’s true quantity is known and stock can be
counted, held and reported per location.

**User Workflow**

*Seeing stock by location:*
1. Open a product.
2. Review the **Stock By Location** section, which lists every location holding that item.
3. Tap **Print** for a Stock Details report showing the same information.

*Counting a specific location:*
1. Create an inventory count (Section 30).
2. Choose the **Warehouse**, then the **Location** within it.
3. Only that location’s stock is brought into the count.

*Setting up locations (Administrator):*
1. Open the Inventory configuration and define your warehouses and their internal locations.
2. Give each location a **Barcode** so it can be scanned at the start of a count.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Warehouse | The site holding the stock |
| Location | The specific area within that warehouse |
| Barcode *(on a location)* | A scannable code identifying the location during a count |
| Quantity | Units held at that location |
| Forecasted Quantity | Expected on-hand after pending movements |
| Incoming / Outgoing | Units due in and due out at that location |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Print *(Stock By Location)* | Produces a per-location stock report |
| Scan Location | Sets the location being counted during a stock-take |

**Validations & Business Rules**
- A stock count is always scoped to one warehouse and one location, so counts never overlap or
  double-count.
- When scanning during a count, the **location must be scanned first**, and re-scanned whenever the
  counter moves to a different location.
- Counts, sessions and their records are restricted to the company that owns the warehouse, so
  branches cannot see or alter each other’s counts.
- Product holds for customers are taken against a specific location.
- **Scope note:** locations are managed on the inventory side. **The till itself is not
  location-aware** — a till sells from the store’s configured stock, and location is chosen when
  counting, holding and reporting rather than at the point of sale.

**Example**

A store keeps stock on the shop floor and in a cellar. The manager runs separate counts for each,
scanning the cellar’s location barcode before counting there. The product record shows 12 bottles on
the shop floor and 48 in the cellar, so replenishment is planned from the cellar rather than
reordering.

<div style="page-break-after: always;"></div>

---

# Part H — Configuration & Operations

---

## 33. System Configuration & Settings

**Feature Purpose**

Brings the system into line with how the business actually trades — what appears on the till, which
devices are connected, what staff may do, how the store is branded, and which optional features are
switched on. Configuration is done once at setup and adjusted as the business changes.

**User Workflow**
1. An Administrator opens the Settings area.
2. Select the section to configure — general, point of sale, or a specific till.
3. Change the settings required.
4. Save. Most changes apply the next time a till is opened or reloaded.

**Till Settings (per till)**

| Setting | What It Controls |
|---------|------------------|
| Open Cash Drawer Button | Shows the one-tap drawer button on the sales and payment screens |
| Cash Drawer Agent URL | Where the till reaches the counter’s drawer service |
| Auto-open drawer when a Cash payment method is selected | Opens the drawer automatically on cash payments |
| Receipt Printing Service | Uses the counter’s local printing service for receipts |
| Cash Drawer *(printing service)* | Opens the drawer through the receipt printer |
| Payment Terminal | Which card terminal type this payment method uses |
| Reprint Receipt Button | Shows or hides the reprint button |
| Show Product Cost | Displays cost price at the till |
| Restrict to Sale below Cost | Prevents any sale priced under cost |
| Enable Customer Age | Switches the age-check tool on |
| Alcohol Cutoff Date / Tobacco Cutoff Date | The age-cutoff reminders shown on the sales screen |
| Enable Session Report / Allow Posted Session Report | Shows the shift-report buttons at the till |
| Report Type | Whether session reports print as **PDF**, **Receipt**, or **Both** |
| Allow To Display Product Wise Detail | Includes a product breakdown on the session report |
| Allow To Display Payment Detail | Includes a payment breakdown |
| Allow To Display Category Wise Detail | Includes a category breakdown |
| Allow To Display Customer Wise Detail | Includes a customer breakdown |
| Allow To Display Pricelist Wise Detail | Includes a price-list breakdown |
| Enable Keyboard Shortcut | Switches keyboard shortcuts on |
| Qwik Items | Flags a category as a quick-pick category |

**Company & General Settings**

| Setting | What It Controls |
|---------|------------------|
| Allow the Card Price Percentage / Card Percentage | Dual cash-versus-card pricing (Section 18) |
| Sale Price Without Tax Price | Whether till prices display with or without tax |
| Alcohol/Tobacco Cutoff Years and Months | The legal minimum ages used for the cutoff reminders |
| Multi Barcode For Product | Enables multiple barcodes per product |
| Sync new Product Category With POS Category | Keeps till categories in step with internal categories |
| Auto Sync new Product With POS Category | Automatically places new products in the right till category |
| Cash Threshold / Cash Withdraw | The drawer alert limit and maximum withdrawal |
| No of Records | How many history rows to keep for price history |
| Based On | Which purchase states count towards price history |
| Auto Inventory Adjustment? | Whether validating a count updates stock immediately |
| System Name | The product name shown throughout the system |
| PWA App Name and icons (192×192, 512×512) | Branding when the till is installed on a tablet home screen |
| Company favicon | The browser tab icon |
| Announcement | A short company message shown on the home dashboard |

**Button Customisation (per till)**

Every action button on the sales screen can be tailored to the store’s own language and workflow.

| Field | What to Enter |
|-------|----------------|
| Original Button Name | The system’s name for the button — used to identify it |
| Updated Name | The wording you want staff to see, e.g. rename “Reserve Order” to “Order” |
| Color | The button colour, for visual grouping |
| Button Logo | An icon to display on the button |
| Hide Button | Tick to remove the button from the screen entirely |
| Sequence | Drag to reorder buttons on the screen |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Save | Applies the settings |
| Discard | Abandons unsaved changes |
| Add a line *(button mappings)* | Adds another button to customise |

**Validations & Business Rules**
- Configuration is restricted to Administrators.
- Most till settings take effect the next time the till is opened or reloaded.
- Some settings — including the report-detail options and the category sync switches — are
  **company-wide**, so changing them affects every till in that company even though they appear on
  a per-till screen.
- The printing service and the separate drawer service cannot both be relied on for the drawer;
  where both are configured, the dedicated drawer service takes precedence.
- Turning off dual pricing resets the card percentage to zero.

**Example**

A store renames “Reserve Order” to “Layaway”, colours it amber, hides the Customer button because
its cashiers never use it, and moves the Discount button to the top of the list. Staff training
becomes far simpler because the till speaks the store’s own language.

---

## 34. Hardware Integration

**Feature Purpose**

Connects the till to the physical equipment on the counter — cash drawer, receipt printer, barcode
scanner, customer display and card terminal — so a sale flows from scan to payment to printed
receipt without manual steps.

### 34.1 Cash Drawer

**User Workflow**
1. Tap **Open Cash Drawer** on the sales screen or the payment screen.
2. The drawer opens. No receipt or slip is printed.
3. Where automatic opening is enabled, the drawer opens by itself whenever a cash payment method is
   selected.

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Open Cash Drawer | Opens the drawer without ringing up a sale |
| Set up cash drawer | Runs the one-time setup for this counter |

**Validations & Business Rules**
- The drawer opens silently — nothing is printed and no sale is created.
- On success the cashier sees a brief confirmation, *“Cash drawer opened.”*
- If the counter’s drawer service is not running, a friendly one-time setup prompt appears:
  *“Cash drawer agent not running on this PC. Set it up once to enable the drawer.”* This never
  blocks the cashier from serving customers.
- Setup is performed once per counter PC and starts automatically thereafter.
- The drawer is opened by the receipt printer, so that printer must be installed and set as the
  default printer on the counter PC.

### 34.2 Receipt Printer

**User Workflow**
1. Complete a sale — the receipt prints automatically.
2. Use **Reprint Receipt** to produce a copy of an earlier sale.
3. A small status indicator shows whether the printing service is connected.

**Validations & Business Rules**
- The printing indicator reports one of three states: *“Your print service status is unknown”*,
  *“Your print service is online”*, or *“Your print service is offline.”* Clicking it when offline
  attempts to reconnect.
- If printing fails, the cashier sees *“Printing failed — the printing request was sent… but it
  wasn’t able to print”* and can retry. **The sale is never lost because a receipt failed to
  print.**
- Session and shift reports print on the same receipt printer.

### 34.3 Barcode Scanner

**User Workflow**
1. Scan any barcode on the sales screen — the product is added immediately.
2. Scan during a stock count to record counted quantities.
3. Scan on the restock list to build a reorder list.

**Validations & Business Rules**
- Any registered barcode for a product will add that product.
- A case or pack barcode adds the full pack quantity at the pack price.
- Where one barcode maps to several products or packs, a **“Select the product”** list appears
  showing each option as *product name – Package: pack name* or *product name – Default*.
- An unrecognised barcode offers **“Product not found — do you want to add a new product for
  barcode …?”** with a **Create Product** button that pre-fills the barcode.
- Where suppliers print extra digits, the store can configure a rule to trim characters from the
  front or end of scanned codes before matching.
- Repeated scans of the same item create separate cart lines rather than merging, so each scan is
  visible to the cashier.

### 34.4 Customer Display

**User Workflow**

The customer-facing screen updates automatically as the sale progresses — no cashier action is
needed.

**What the Customer Sees**

| Element | Shown |
|---------|-------|
| Each item | Name, quantity × unit price, line amount, and the **Card** price where dual pricing is on |
| Tax | Total tax on the sale |
| Total | The cash total due |
| Card Total | The total if paying by card, where dual pricing is on |
| Payment lines | Each tender as it is taken |
| Idle message | **“Welcome.”** before a sale, **“Thank you.”** after it completes |

**Validations & Business Rules**
- The display shows the card price before payment, so the customer can see the difference and choose
  their tender.
- Branding panels are hidden so the display shows only the transaction.

### 34.5 Card Payment Terminal
Covered in full in Section 17.

**Example**

A customer brings six items to the counter. The cashier scans each one — the customer watches the
items and the running total appear on the customer display. The customer chooses card, the amount
is sent to the terminal, they tap, the drawer stays shut, and the receipt prints with the card
details. No amount was typed by hand at any point.

---

## 35. Performance & Large Data Loading

**Feature Purpose**

Keeps the till fast in stores with very large product ranges and customer lists. Rather than loading
everything before the first sale can be rung up, the till loads a working set immediately and brings
in the rest quietly in the background — so a store with tens of thousands of products opens in
seconds rather than minutes.

**User Workflow**

*For the cashier:*
1. Open the till — it becomes usable almost immediately.
2. Search and scan as normal; products not yet loaded are fetched on demand.
3. A small **Sync** indicator in the top bar shows whether the till’s data is current — **green**
   when up to date, **red** when something has changed in the back office.
4. Tap the indicator to pull the latest changes without closing and reopening the till.

*For the administrator:*
1. Open **Point of Sale > Configuration > Pos Fast Loading**.
2. Set the **Limit** — how many records load up front.
3. Choose the **Pos Syncing** mode.
4. Optionally add extra product or customer fields to load.
5. Activate the configuration.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Load Pos Data From | The data source used for fast loading |
| Limit | How many records to load initially — the rest load in the background. Default 1000 |
| Pos Syncing | **Real Time Update** (changes push through immediately), **Only notify when Changes Occur** (the indicator turns red and the cashier syncs when convenient), or **Apply changes on reloading** (changes apply only when the till is reopened) |
| All Partner Fields / Additional Partner Fields | Which customer details to load |
| All Products Fields / Additional Product Fields | Which product details to load |
| Product / Price / Customer Last Sync Time | When each was last refreshed — read-only |
| Active | Whether this configuration is in use |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Test Connection | Confirms the data source is reachable |
| Sync Products / Sync Customers / Sync Pricelist | Forces an immediate refresh |
| Active / InActive | Switches this configuration on or off |
| Sync *(at the till)* | Pulls the latest changes into the open till |

**Validations & Business Rules**
- **Only one fast-loading configuration may be active at a time** — *“You can’t have two active
  configs.”*
- A configuration must be activated before it takes effect — *“Please activate config first.”*
- If the data source is unreachable the administrator is told *“server is down”* and the till falls
  back to standard loading.
- The **Sync** indicator appears only in *notify* mode; in *real time* mode changes arrive
  automatically, and in *reload* mode they apply when the till is next opened.
- Products and customers are refreshed automatically in the background every twelve hours.
- A lower **Limit** gives a faster opening time; a higher **Limit** means more is available offline
  before background loading completes.

**Example**

A store with 120,000 products sets the Limit to 1,000. The till opens in a few seconds with the
fast-moving lines loaded, and the remaining catalogue fills in quietly while the first customers are
served. When the manager changes a price mid-morning, the cashier’s Sync indicator turns red; they
tap it between customers and the new price applies without closing the till.

---

## 36. Multi-Company & Multi-Till Operations

**Feature Purpose**

Supports businesses that run more than one till, more than one store, or more than one legal
company from a single system — with each keeping its own sales, cash, stock and reporting, while
management sees the whole picture.

**User Workflow**

*Running multiple tills in one store:*
1. An Administrator creates a till configuration for each physical counter.
2. Each till is given its own name, cash journal, payment methods and device settings.
3. Each cashier is assigned to their till so they land on it at login.
4. Each till opens and closes its own session with its own cash reconciliation.

*Running multiple companies or branches:*
1. Each company is set up with its own details, branding and warehouse.
2. Users are assigned to the companies they may work in.
3. Staff switch between companies where they have permission.
4. Reporting can be run per company or across the group.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Point of Sale name | A clear till name, e.g. “Front Counter”, “Kiosk 2” |
| Company | Which company this till, terminal or warehouse belongs to |
| Cash Journal | Where this till’s cash is recorded — created automatically per till |
| Payment Methods | The tenders accepted at this till |
| Used in POS *(on a card terminal)* | Which tills may use that terminal |
| Allowed Companies *(on a user)* | The companies this person may work in |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| New | Creates an additional till or company |
| Company switcher | Changes which company you are working in |
| Open Session / Close Session | Controls each till independently |

**Validations & Business Rules**
- Each till runs its own session, its own cash drawer and its own reconciliation.
- **A single till cannot be operated by two people at the same time.** If a cashier tries to open a
  till that is already open, they see *“Another session is already opened for this point of sale.”*
  The previous session must be closed first.
- Card terminals are registered per company, and the same terminal identifier cannot be registered
  twice within one company.
- Stock counts, sessions and warehouses are restricted to the company that owns them, so branches
  cannot see or alter each other’s stock records.
- Several settings — including the category-sync switches, multi-barcode switch and price-history
  limits — are set per **company**, not per till.
- Fast-loading (Section 35) allows only one active configuration across the whole system.
- New tills are created with their own cash journal and payment method automatically, and with a
  full set of customisable buttons already configured.

**Example**

A group runs three stores. Each has two tills. A cashier on Store 2’s Kiosk logs in and lands on
that till only; their session, drawer and shift report are entirely separate from the front counter
next to them. Head office runs a sales report across all three stores at week’s end.

---

## 37. Subscription, Trial & Store Onboarding

**Feature Purpose**

Supports the system being provided as a hosted service. Each store or customer runs on its own
private instance with its own data, and the service’s trial period, subscription status and staff
allowance are managed centrally by the provider.

**How Onboarding Works**

A new customer or store is provisioned centrally by the service provider. The provider creates the
customer’s own private instance, installs the required features, and applies their plan. **This is
performed by the provider rather than by store staff, so there is no onboarding screen inside the
till** — the store simply receives a working system with their own login.

**What the Store Sees**

| Situation | What Appears |
|-----------|--------------|
| During a trial | A banner: *“Your Trial Will Expire In N Days”*, with *“Satisfied with the system? Sign up for your unique instance”* and a **Purchase Now** button |
| Trial ended | The banner reads *“Trial Expired”* |
| Subscription lapsed | The system is locked with *“Your Plan Subscription is Expired, please buy subscription for resuming services”*, a *“Your Contract has been expired!”* bar and a **Renew Now** button |
| Staff allowance reached | Adding another staff user is refused: *“User limit exceeds! Can’t create user. Please contact admin.”* |

**Fields & Labels** *(managed by the service provider)*

| Setting | What It Controls |
|---------|------------------|
| Trial enabled | Whether a trial countdown is shown |
| Trial period | How many days the trial runs |
| Purchase link | Where the **Purchase Now** and **Renew Now** buttons lead |
| Contract expired | The master switch that locks the system when a subscription lapses |
| Maximum users | How many staff accounts the plan allows |
| User count enforcement | Whether the staff allowance is enforced |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Purchase Now | Opens the provider’s purchase page from the trial banner |
| Renew Now | Opens the renewal page when a subscription has lapsed |

**Validations & Business Rules**
- Each customer’s data lives in their own separate instance — one store can never see another’s
  sales, stock or customers.
- The trial countdown reduces daily and reads *“Trial Expired”* at zero.
- When a subscription lapses the system is locked until it is renewed. Data is retained.
- Where the staff allowance is enforced, creating a new staff account beyond the limit is refused
  with a clear message directing the manager to the provider.
- Trading data is unaffected by trial or subscription status — renewing restores access to
  everything.

**Example**

A new liquor store signs up for a 30-day trial. The provider creates their instance and they begin
trading the same day. A banner counts down the remaining days. On day 26 the owner clicks
**Purchase Now**, buys a plan, and the banner disappears — with all their trading history intact.

---

## 38. Staff Shift Scheduling

**Feature Purpose**

Plans who works when, publishes the rota to staff, and manages shift-swap requests through a formal
approval process — so cover is planned in advance and changes are agreed rather than assumed.

**User Workflow**

*Creating a rota (Manager):*
1. Open **Employees > Shift Scheduling > Shifts** and define each shift pattern.
2. Open **Employee Shift Allocations** and allocate staff to shifts, or use
   **Create Bulk Shift Allocations** to roster a whole team over a date range at once.
3. Review the rota in the calendar view.
4. Tap **Process** to publish the allocation. Staff are emailed automatically.

*Requesting a change (Staff):*
1. Open **Shift Change Request** and create a request.
2. Choose the allocation, the type of change and the replacement shift.
3. Submit for approval.

*Approving (Manager):*
1. Review the request.
2. Tap **Confirm**, then **Approval**.
3. The rota updates and the employee is notified by email.

**Fields & Labels**

*Shift definition*

| Field | What to Enter |
|-------|----------------|
| Name | The shift name, e.g. “Early”, “Late” |
| Date From / Date To | The period this shift pattern covers |
| Working Hours | The hours worked |
| Time From / Time To | Start and finish times |
| Overtime Threshold | When hours start counting as overtime |
| Late Threshold | How late an arrival may be before it is flagged |
| Responsible | The manager accountable for this shift |
| Priority | **Normal** or **Urgent** |

*Shift allocation*

| Field | What to Enter |
|-------|----------------|
| Employee | The staff member being rostered |
| Shift | The shift pattern being assigned |
| Date From / Date To | The period being rostered |
| Workdays / Weekends | The specific days within the period |
| State | **Draft**, **Done** or **Cancel** |

*Shift change request*

| Field | What to Enter |
|-------|----------------|
| Employee | Who is requesting the change |
| Allocation | The rota entry being changed |
| Type | **Weekoff** or **Working Days** |
| Shift | The replacement shift |
| Description | The reason for the request |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Process | Publishes a draft allocation and emails the employee |
| Close | Cancels a draft allocation |
| Confirm | Moves a change request to In Progress |
| Approval | Approves the change and updates the rota — managers only |
| Cancel | Rejects the request |
| Create | Generates bulk allocations for a team |
| Print | Produces the rota report as a spreadsheet |

**Validations & Business Rules**
- Overlapping shifts of the same type are refused — *“Shift allocation are already defined for these
  dates.”*
- Duplicate entries for the same employee, date and shift are prevented.
- **Bulk rostering automatically skips approved leave and public holidays**, so staff are never
  rostered on a day they are off.
- Confirming a request and approving it are separate steps held by different roles, so a member of
  staff cannot approve their own change.
- Employees are emailed automatically when their allocation is published and when a change is
  approved.
- The rota can be viewed as a list or a monthly calendar, colour-coded by shift.

**Example**

The manager rosters six staff across a four-week period in one bulk action; the system skips two
staff members’ booked holiday automatically. A cashier requests to swap her Saturday late shift; the
manager confirms and approves it, and both the rota and the cashier’s email update.

<div style="page-break-after: always;"></div>

---

# Part I — Insight, Control & Reference

---

## 39. Analytics, Dashboards & Reporting

**Feature Purpose**

Turns trading data into decisions — what sold, when it sold, who sold it, what it cost, what made
money and what is sitting on the shelf. Reports are available both at the till for the cashier’s own
shift and in the back office for management analysis.

**User Workflow**

*At the till:*
1. Open the actions menu.
2. Tap **Daily Sales Report** for the current session, or **Shift Report** to select a date and a
   closed session.
3. Choose to print as a receipt or a PDF where both are offered.

*In the back office:*
1. Open **Point of Sale > Reporting** (or the Analytics area for dashboards).
2. Select the report.
3. Enter the date range and any filters.
4. Tap **Apply** or **Search** to view on screen.
5. Export or print using the buttons on the report.

### Reports Available

| Report | What It Shows | Typical Use |
|--------|----------------|-------------|
| **Daily Sales Report** *(till)* | The current session’s sales, taxes, payments and totals | Shift handover and cash-up |
| **Shift / Session Report** | A single shift’s sales and cash, with optional breakdowns by product, payment, category, customer and price list | Reconciliation and audit |
| **Posted Session Report** | Opening and closing balance, difference, sales, discount, tax, returns and gross total for closed sessions | End-of-day control |
| **Daily Sale Report** *(back office)* | Sales, products, tax, cash and card totals, voids, refunds and in-house movements for a date range | Daily management review |
| **Daily Activity Report** | Per session: start, stop, opening, cash sale, cash in, cash out, closing, expected cash, cash difference, bank and credit sales | Cash control and exception spotting |
| **Journal Report** | Line-level detail: till, cashier, session, order, date, product, amount before tax, tax, total, quantity and tender split | Detailed investigation |
| **Hourly Report** | Sales and quantity by hour of day | Staffing and opening-hours decisions |
| **Monthly / Weekly Movement Report** | Sales and stock movement per item by week or month, with vendor and on-hand | Range planning |
| **Sale Profit Report** | Two periods compared — sales, cost, mark-up and the percentage change in each | Margin management |
| **Monthly Tax Report** | Exempted sales, taxable sales, collected tax and total sales per tax | Tax returns |
| **Top Selling** | Best-selling products, categories or customers over a date range | Buying and promotions |
| **Top Report** | Top products by quantity or value, top customers and top vendors | Supplier and customer review |
| **Inventory Report** | Category, product, on-hand, unit cost, total cost, pack/case/unit prices and vendor | Stock valuation |
| **FSN Advance Inventory Report** | Classifies every product as **Fast**, **Slow** or **Non-moving** using opening, closing and average stock against sales | Dead-stock and range decisions |
| **Vendor Purchase Report** | Purchase history by vendor with order, dates, quantity, cost and receipt date | Supplier performance |
| **Stock Details** | On-hand, forecast, incoming and outgoing by location | Replenishment |
| **Purchase / Sales Price History** | How a product’s cost and selling price changed over time, and who changed it | Margin and price governance |
| **Count Report / Adjustment Report / Valuation Report / User Statistics** | Stock-count results, adjustments made, valuation movement and per-counter accuracy | Stock-take control |
| **Ongoing Sessions** | Live view of tills currently trading, with department sales and payments | Mid-day oversight |

### Dashboards

**User Workflow**
1. Open **Analytics > Dashboard**.
2. Choose a dashboard.
3. Set the date range using the quick options or a custom range.
4. Read the charts; drill into any block for the underlying list.

**Fields & Labels**

| Field | What to Enter |
|-------|----------------|
| Select Dashboard | Which dashboard to display |
| Filter Date Range — Date From / Date To | The period to analyse |
| Filter Date Format | A quick period: **Today**, **Yesterday**, **This Week**, **This Month**, **This Year**, **Month to Date**, **Year to Date**, **Last Week**, **Last Month**, **Last Year**, or **Custom Range** |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Apply / Search | Runs the report with the chosen filters |
| Print (PDF) | Produces a printable version |
| Print Excel / Export Excel | Downloads the figures as a spreadsheet |
| Copy / CSV | Copies or downloads the data for further analysis |
| Add Analysis | Adds a chart to a dashboard |
| Edit Layout / Auto Arrange / Save Layout | Rearranges the dashboard |
| Capture Dashboard | Saves the dashboard as an image |
| Share Dashboard | Shares a dashboard with colleagues |
| View List | Shows the records behind a chart |

**Validations & Business Rules**
- Reports reflect completed sales and recorded cash movements only.
- Most reports require a **start date and an end date**; where a date is missing you are prompted,
  for example *“Error: Start date is required.”*
- End date must be later than start date — *“The End Date must be greater than the Start Date.”*
- Some reports cap the range to protect performance: the movement report is limited to **12 weeks**
  and the hourly report to **12 days**. Longer periods must be run in instalments.
- The Top Report requires a **Limit** greater than zero.
- The Posted Session Report requires at least one closed session to be selected.
- Where a report finds nothing, it says so rather than printing an empty page.
- Closed-session reports can be emailed automatically to a list of recipients.

**Example**

Each Monday the manager runs **Top Selling** for the previous week to plan reordering, then the
**FSN Advance Inventory Report** to identify non-moving lines for clearance, and finally the **Sale
Profit Report** comparing this month with last to check margins are holding.

---

## 40. Security & Audit Logs

**Feature Purpose**

Provides accountability. Every login is recorded, key record changes are logged against the person
who made them, and access to sensitive screens is controlled — so questions like “who changed this
price?” or “who was on the till when this happened?” can be answered.

**User Workflow**

*Reviewing login history:*
1. Open **Settings > Users & Companies > Login Details**.
2. Review the list of sign-ins.

*Reviewing activity:*
1. Open **User Audit > User Audit Logs**.
2. Search by reference or record type, or group by user, record type or action.
3. Open an entry for its full detail.

*Configuring what is logged (Administrator):*
1. Open **User Audit > Configuration**.
2. Create a rule, name it, and tick the actions to log — **Read**, **Write**, **Create**, **Delete**.
3. Select the record types the rule covers.
4. Save.

**Fields & Labels**

*Login Details*

| Field | What It Shows |
|-------|----------------|
| User Name | Who signed in |
| Login Date And Time | When they signed in |
| IP Address | The network address they signed in from |

*Audit Log*

| Field | What It Shows |
|-------|----------------|
| Reference | The log entry’s unique reference |
| User | Who performed the action |
| Object | The type of record affected |
| Record ID | Which record was affected |
| Type | **Read**, **Write**, **Create** or **Delete** |
| Date | When it happened |

*Audit configuration*

| Field | What to Enter |
|-------|----------------|
| Name | A name for the logging rule |
| Read / Write / Create / Delete | Which actions to log |
| Model | Which record types the rule applies to |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Group By | Groups the log by user, record type or action |
| Clear Logs | Removes log entries — Audit Managers only |
| Archive | Disables a leaver’s account without losing their history |

**Other Security Controls**

| Control | What It Provides |
|---------|------------------|
| Access profiles | Restrict each role to the screens their job requires (Section 2) |
| Discount override permission | Prevents unauthorised discounting (Section 14) |
| Below-cost protection | Prevents loss-making sales |
| Cost visibility permission | Hides cost and margin from staff who should not see it |
| Session ownership | Each session is tied to the cashier who opened it |
| Void and refund recording | Cancelled sales, voided items and refunds are all recorded and reported |
| Automated off-site backups | A daily backup of the system is taken and stored securely off-site |

**Validations & Business Rules**
- Every successful login is recorded with the user, date, time and network address.
- Ordinary users can see only their **own** audit entries; Audit Managers can see everyone’s.
- Log clearing is restricted to Audit Managers.
- Every sale, refund, void and cash movement is attributed to the signed-in user.
- Archiving a leaver preserves the audit trail; deleting is avoided for this reason.
- **Boundary to be aware of:** the activity log records actions taken through the back-office
  screens. Actions performed at the till, through data imports, or by automated processes are
  recorded through the sales, cash and session records rather than through this log. For till
  activity, use the session, void and refund reports described in Section 39. The activity log
  should therefore be treated as a **back-office change trail**, complemented by the sales and cash
  reports for counter activity.

**Example**

A price looks wrong on Monday morning. The manager opens the product’s **Sales Price History**, sees
the change was made on Saturday, and cross-checks the **Login Details** and audit log to confirm who
was signed in at that time.

---

## 41. Notifications & Alerts

**Feature Purpose**

Keeps staff informed at the moment it matters — warning of a full drawer, confirming an action
worked, flagging a device that is not responding, and pushing shift and session information to the
people who need it, without anyone having to go and look.

**Alerts at the Till**

| Alert | When It Appears | What to Do |
|-------|-----------------|------------|
| **Cash Drawer Alert** | The drawer exceeds the configured limit | Move the surplus to the safe and record it, or defer |
| *“Cash drawer opened.”* | The drawer opened successfully | Nothing — confirmation only |
| *“Cash drawer agent not running on this PC.”* | The counter’s drawer service is not running | Tap **Set up cash drawer** once |
| *“Printing failed.”* | The receipt could not print | Check the printer and retry — the sale is safe |
| Print service status | The printing service goes offline | Click the indicator to reconnect |
| **Sync indicator** | Product or price data changed in the back office | Tap to pull the changes into the open till |
| *“Another session is already opened.”* | The till is in use | Close the other session first |
| Discount limit message | A cashier exceeds the maximum discount | Ask a manager to authorise |
| *“Select the product”* | A scanned barcode matches several products | Choose the correct one |
| *“Product not found”* | An unrecognised barcode is scanned | Create the product, or cancel |
| Terminal messages | A card is declined, times out, or is partly approved | Follow the on-screen instruction (Section 17) |
| **Trial / subscription banner** | A trial is running or a subscription has lapsed | Renew via the button shown |

**Automated Notifications**

| Notification | Who Receives It | When |
|--------------|-----------------|------|
| Session report by email | The configured recipient list | Automatically whenever a session is closed |
| Shift allocation notice | The rostered employee | When their shift allocation is published |
| Shift change approval | The requesting employee | When a manager approves their request |
| Stock count assignment | The assigned counters | When a count is created from a planner |
| Import result summary | The person importing | When a data import finishes |

**Fields & Labels** *(session report recipients)*

| Field | What to Enter |
|-------|----------------|
| Recipient Name | Who the report goes to, e.g. “Store Manager” |
| Email | Their email address |
| Active | Untick to stop sending without deleting the entry |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| Take Money Out | Acts on the drawer alert immediately |
| Do It Later | Defers the drawer alert |
| Set up cash drawer | Runs the one-time counter setup |
| Sync | Pulls the latest data into the till |
| OK | Acknowledges an information message |

**Validations & Business Rules**
- Alerts are designed never to block a sale — the cashier can always continue serving.
- The drawer alert reappears while the drawer remains over its limit.
- Session report emails are sent only to recipients marked Active.
- Notifications are informational; they do not replace the reports in Section 39.
- **Boundary to be aware of:** notifications are delivered on screen and by email. There is no
  built-in SMS or mobile push alerting, and no configurable low-stock email alert — low stock is
  managed through the restock list and reordering rules (Section 31).

**Example**

Mid-afternoon the drawer passes £500 and the alert advises moving £120 to the safe. The cashier taps
**Take Money Out**, records the drop, and carries on serving. When the shift closes, the session
report is emailed to the store manager automatically.

---

## 42. Offline Operation

**Feature Purpose**

Protects trading when the internet connection drops. The till is designed to keep serving customers
through short interruptions rather than stopping the queue.

**How It Behaves**

| Situation | What Happens |
|-----------|--------------|
| Connection drops briefly while the till is open | Selling continues. Products, prices and customers already loaded remain available, and sales are held on the till |
| Connection returns | Held sales are sent to the back office automatically and appear in reports |
| The till is closed and reopened while offline | The till needs a connection to start a new session |
| A card payment is attempted while offline (cloud-connected terminal) | The terminal cannot be reached; take cash, or use a terminal connected directly to the counter |
| A card terminal connected directly to the counter | Continues to work, as it does not depend on the internet |
| Cash drawer and receipt printer | Continue to work — both are driven by services running on the counter PC itself |
| Coupon, loyalty or gift-card validation while offline | Requires a connection to confirm balances |

**Validations & Business Rules**
- Sales taken during an interruption are not lost; they are transmitted once the connection returns.
- **Do not close the till or the browser while sales are waiting to be sent** — allow the connection
  to return first so nothing is held back.
- Because the drawer and printer are driven locally, cash trading and receipt printing survive an
  internet outage.
- Offline resilience covers short interruptions. It is **not a substitute for a reliable
  connection**, and extended outages should be managed by store procedure — for example switching
  to cash-only trading.
- Stock figures, loyalty balances and reports are only as current as the last successful
  connection.

**Example**

The broadband drops for four minutes during a lunchtime rush. The cashier keeps scanning and taking
cash; the drawer opens and receipts print as normal. When the connection returns, the six sales
taken meanwhile appear in the back office and on the day’s figures.

---

## 43. Data Import

**Feature Purpose**

Brings existing information into the system in bulk — historical sales when migrating from another
system, or product and customer lists — without anyone re-keying it.

**User Workflow**
1. Open **Point of Sale > Import POS Order**.
2. Tap **CSV file** or **Excel file** under **Download Sample** to get a correctly formatted
   template.
3. Fill the template with your data.
4. Choose the **Import File Type**, and how products and customers should be matched.
5. Upload the file.
6. Tap **Apply**.
7. Review the results summary and correct any rows it reports.

**Fields & Labels**

| Field | What to Choose |
|-------|----------------|
| Import File Type | **CSV File** or **Excel File** |
| Product By | How products are matched: **Name**, **Internal Reference** or **Barcode** |
| Create Customer? | Tick to create customers that are not already on file |
| Customer By | How customers are matched: **Name**, **Reference** or **ID** |
| POS Order Number | **Auto** to let the system number the orders, or **As per sheet** to keep your own numbers |
| File | The completed template to upload |

**Template Columns**

| Column | What to Enter |
|--------|----------------|
| POS | The till the sale belongs to |
| Session Name | The session it was part of |
| Customer | The customer’s name or reference |
| Order Date | When the sale took place |
| User | The cashier |
| Product | The product name, reference or barcode |
| Description | The line description |
| Ordered Qty | The quantity sold |
| Unit of Measure | How it was sold |
| Unit Price | The price per unit |
| Taxes | The tax applied |

**Buttons & Actions**

| Button | What It Does |
|--------|--------------|
| CSV file / Excel file | Downloads a correctly formatted sample template |
| Apply | Runs the import |
| Cancel | Abandons the import |
| OK | Closes the results summary |

**Validations & Business Rules**
- A file must be selected before importing.
- Rows sharing the same till, session, customer, cashier and date are combined into a single sale
  with multiple lines.
- Rows that cannot be matched are **skipped and reported individually**, not silently dropped —
  for example *“Row No 14 – Product not found”*, *“Row No 22 – Session not found”*,
  *“Row No 31 – Tax not found”*.
- Valid rows still import even when others fail, so a single bad row does not stop the whole file.
- A summary confirms how many records imported successfully.
- Importing is restricted to authorised users.

**Example**

A store moving from an older system exports two years of sales to a spreadsheet, maps it into the
sample template, and imports it. The summary reports 4,812 orders imported and lists nine rows whose
products were not found — the manager adds those products and re-imports just those rows.

<div style="page-break-after: always;"></div>

---

## 44. Known Boundaries & Limitations

**Feature Purpose**

Sets accurate expectations. Every system has edges, and knowing them lets a business design its
procedures around them rather than discovering them during a busy trading day. Each item below is a
statement of how the system behaves today, with the recommended operating practice.

| Area | The Boundary | Recommended Practice |
|------|--------------|----------------------|
| **Age verification** | The age tools are **advisory**. Cutoff dates are displayed and a licence can be scanned, but the system does **not block** an under-age sale, and there is no product-level “age restricted” flag | Train staff that the physical ID check is the control. Confirm both the cutoff setting and the licence-check tool are set to the same legal age |
| **Manager approval** | Authorisation is **permission-based**, not a PIN prompt at the counter. There is no challenge dialog asking a manager to approve a specific transaction | Where a physical approval step is required, have the manager complete the transaction under their own login |
| **Discount limits** | Maximum discount limits are enforced reliably on back-office sales orders | Do not rely on the limit alone at the counter. Combine it with the discount-override permission and review the discount figures on the daily reports |
| **Case / pack switching** | A cart line cannot be switched between single and case once added | Void the line and add the product again, choosing the other option |
| **Duplicate barcodes** | The same barcode may deliberately map to several products or packs | This is by design for stores whose suppliers reuse codes. The cashier is always asked to choose |
| **Activity logging** | The audit log covers back-office screens. Till activity, imports and automated processes are recorded through sales, cash and session records instead | Use the audit log for back-office changes and the session, void and refund reports for counter activity |
| **Location awareness at the till** | The till sells from the store’s configured stock. Warehouse and location apply to counting, holding and reporting | Manage location-level accuracy through stock counts rather than expecting the till to pick a location |
| **Offline trading** | Short interruptions are handled; extended outages are not | Have a documented cash-only procedure for prolonged outages. Do not close the till while sales are waiting to send |
| **Card payments offline** | A cloud-connected terminal needs internet; a directly connected terminal does not | Where outages are common, consider a directly connected terminal |
| **Alerting channels** | Notifications are on-screen and by email only. There is no SMS or mobile push, and no low-stock email alert | Use the restock list, reordering rules and the FSN report for stock alerting |
| **Store onboarding** | New stores are provisioned centrally by the service provider; there is no self-service signup screen inside the system | Route new-store requests through the provider |
| **Price precision** | Multi-buy promotions such as “2 for 19.99” need sufficient price decimal precision or the pack total can display a penny out | Confirm the price precision setting before configuring multi-buy pricing |
| **Single active fast-loading configuration** | Only one fast-loading configuration may be active across the whole system | Plan this centrally rather than per store |

---

## 45. Glossary of Terms

| Term | Simple Meaning |
|------|----------------|
| **Session / Shift** | A cashier’s working period at one till, from opening to closing |
| **Float** | The cash placed in the drawer at the start of a shift for giving change |
| **Cart / Order** | The list of items in the current sale |
| **Line** | A single item row within a sale |
| **Void** | Removing an item, or cancelling a sale, with a record kept |
| **Unit** | A single item, for example one bottle |
| **Case / Pack** | A multi-item selling quantity with its own price |
| **Bundle / Combo Pack** | Several different products sold together as one item at one price |
| **Quick-Pick / Qwik Item** | A short curated list of the fastest-moving products |
| **Barcode** | The scannable code that identifies a product or pack |
| **Payment Method / Tender** | A way to pay: cash, card, gift card, store credit, account or EBT |
| **Split Tender** | Settling one sale using more than one payment method |
| **Card Surcharge / Dual Pricing** | A higher price shown and charged when paying by card |
| **Loyalty Card** | A customer card that accrues points for redemption against rewards |
| **Coupon** | A single-use code giving a specific offer |
| **Gift Card** | Pre-paid value sold to a customer and redeemed later as tender |
| **eWallet / Store Credit** | A stored customer balance that can be spent like cash |
| **On Account** | Taking an order now and paying for it later |
| **Reservation / Hold** | Setting stock aside for a named customer to collect later |
| **In-House Order** | Goods taken at no charge, recorded with a reason |
| **Cash In / Cash Out** | Recording cash added to or removed from the drawer during a shift |
| **Cash Drop** | Moving surplus cash from the drawer to the safe |
| **Reconciliation** | Checking the counted cash against what the system expects at close |
| **Expected Cash** | Opening float + cash sales + cash in − cash out |
| **Refund** | Returning money to a customer against an earlier sale |
| **Void Transaction** | Cancelling a card payment on the same day, before settlement |
| **Settlement / Batch** | Closing the day’s card transactions with the card processor |
| **Partial Approval** | The card approves only part of the requested amount |
| **Stock Count / Stock-Take** | A physical count of stock, checked against system figures |
| **Theoretical Qty** | What the system believes is on hand before counting |
| **Discrepancy / Variance** | The difference between counted and expected stock |
| **FSN** | Fast, Slow and Non-moving — a classification of how quickly stock sells |
| **Mark-Up (MU)** | The difference between cost and selling price, as a measure of margin |
| **Price List** | A set of prices for a particular customer type or situation |
| **Lead Time** | Days between ordering from a supplier and receiving the goods |
| **Restock List** | A scanned list of items needing reorder |
| **Warehouse / Location** | The site, and the specific area within it, where stock is held |
| **Session Report / Z-Report** | The summary of a shift’s sales and cash |
| **Receipt** | The printed proof of a purchase |

---

## 46. Quick Button Reference

A one-page reminder of the buttons used most often at the counter. Button names can be renamed per
till (Section 33), so your store’s wording may differ.

| Button | What It Does | Where |
|--------|--------------|-------|
| Payment | Go to the payment screen | Sales screen |
| Customer | Attach a customer to the sale | Sales screen |
| Product List | Browse the full product list | Sales screen |
| Qwik Item | Add fast-moving products from a quick list | Sales screen |
| Check Age | Check a customer’s age from their licence | Sales screen |
| + / − | Increase or decrease a line’s quantity | On a cart line |
| Qty / Price / Disc | Switch the keypad to quantity, price or discount | Sales screen |
| Void Item / Void Sales | Remove an item, or cancel the sale | Sales screen |
| Discount | Apply a discount to the sale | Sales screen |
| Enter Code | Enter or search for a coupon code | Sales screen |
| Reward | Claim a customer’s loyalty rewards | Sales screen |
| eWallet | Apply a customer’s stored balance | Sales / payment screen |
| In House | Record items at no charge with a reason | Sales screen |
| Reserve Order | Hold an order and its stock for later | Sales screen |
| Reserve Product / Unreserved Product | Hold or release stock for a customer | Sales screen |
| On Account | Save an unpaid order, or collect a saved one | Sales / payment screen |
| Refund | Start a return against an earlier sale | Orders list |
| To Refund | Set the quantity being returned | Refund screen |
| Open Cash Drawer | Open the drawer with no printout | Sales / payment screen |
| Cash In/Out | Record cash added or removed | Sales screen |
| Put Money In / Take Money Out | Add or remove cash with a reason | Cash dialog |
| Daily Sales Report | Print the current shift’s summary | Sales screen |
| Shift Report | Print a selected closed session’s summary | Sales screen |
| Reprint Receipt | Print a copy of an earlier receipt | Sales screen |
| Send Payment | Send the amount to the card terminal | Payment screen |
| Card Terminal | Open the card terminal function menu | Sales screen |
| Validate | Complete the sale | Payment screen |
| Sync | Pull the latest product and price changes | Top bar |
| Refresh | Reload product and price data | Sales screen |

**Keyboard Shortcuts**

Where keyboard shortcuts are enabled, the following keys are available on the product screen. A
shortcut list can be displayed on screen for reference.

| Key | Action |
|-----|--------|
| P | Go to the payment screen |
| Q | Switch the keypad to quantity |
| D | Switch the keypad to discount |
| R | Switch the keypad to price |
| F | Search products |
| ↑ / ↓ | Move up and down the cart lines |
| C | Go to the customer screen |
| G | Go to the orders screen |
| V | Validate the order *(payment screen)* |
| N | Start the next order *(receipt screen)* |
| Esc | Go back to the previous screen |

<div style="page-break-after: always;"></div>

---

<div align="center">

*— End of QwikPOS Functional Requirement Document —*

**Version 2.0 · 20 July 2026**

*Written in plain business language for clients, stakeholders, training and user documentation.*

</div>
