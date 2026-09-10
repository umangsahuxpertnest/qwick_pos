<!--
FUNCTIONAL REQUIREMENT DOCUMENT
Rendering note: this Markdown is designed for Markdown → PDF conversion
(e.g. md-to-pdf / Pandoc / wkhtmltopdf). Page breaks use an HTML divider
that those engines honour. Mermaid blocks render as diagrams in Mermaid-aware
converters; where unsupported they remain readable as text.
-->

<div align="center">

# Functional Requirement Document (FRD)

## Odoo 18 Point of Sale — Retail Liquor Store Customization

### “QwikPOS” Custom POS Platform

<br/>

| | |
|---|---|
| **Project Name** | Odoo 18 POS Customization — Retail Liquor Store (QwikPOS) |
| **Client Name** | AveLiquor (Retail Liquor, Wine, Beer & Spirits) |
| **System** | Odoo 18.0 Community — Point of Sale |
| **Database** | `aveliquor` |
| **Document Type** | Functional Requirement Document (FRD) |
| **Version** | 1.0 |
| **Status** | For Client Review |
| **Prepared By** | Yogashna — Functional Consulting Team |
| **Date** | 17 July 2026 |
| **Classification** | Confidential — Client Deliverable |

<br/>

*This document describes the business and functional behaviour of the customized Odoo 18
Point of Sale solution. It is written strictly from a business and functional perspective.
It does not describe source code, database structures, or technical implementation.*

</div>

<div style="page-break-after: always;"></div>

---

## Table of Contents

| # | Section |
|---|---------|
| 1 | Cover Page |
| 2 | Document Control |
| 3 | Executive Summary |
| 4 | Existing Standard POS Features in Use (Functional Baseline) |
| &nbsp;&nbsp;4.1–4.18 | Login · Sessions & Cash · Catalogue · Search · Cart · Customers · Pricing & Tax · Discounts/Loyalty · Payments · Invoicing · Receipts · Returns · Inventory · Accounting · Reporting · Security · Hardware · Offline |
| 5 | Custom Functional Enhancements |
| &nbsp;&nbsp;5.A | Age & Compliance Verification |
| &nbsp;&nbsp;5.B | Card Payments & Terminals |
| &nbsp;&nbsp;5.C | Case/Pack & Advanced Pricing |
| &nbsp;&nbsp;5.D | Bundles & Combos |
| &nbsp;&nbsp;5.E | Barcode & Product Search |
| &nbsp;&nbsp;5.F | Orders, Credit, Reservations & Holds |
| &nbsp;&nbsp;5.G | Cash Management |
| &nbsp;&nbsp;5.H | Receipts & Printing |
| &nbsp;&nbsp;5.I | Access Control, Login & Till UX |
| 6 | Complete POS Workflow (End-to-End) |
| 7 | Module-wise Functional Details (Summary Matrix) |
| 8 | Business Rules |
| 9 | Validation Rules |
| 10 | User Roles & Permission Matrix |
| 11 | Reports |
| 12 | Configuration |
| 13 | Integration |
| 14 | Edge Cases & Business Scenarios |
| 15 | Test Scenarios (UAT) |
| 16 | Business Benefits |
| 17 | Future Enhancement Suggestions |
| 18 | Glossary |

<div style="page-break-after: always;"></div>

---

## 2. Document Control

### 2.1 Version History

| Version | Date | Author | Description of Change |
|--------:|------|--------|-----------------------|
| 0.1 | 09 Jun 2026 | Functional Team | Initial internal functional draft (superset scope) |
| 1.0 | 17 Jul 2026 | Functional Team | Full FRD rebuilt and verified against the modules **currently installed** in the `aveliquor` database. Compliance, reservation, and pricing behaviour re-validated against actual system behaviour. |

### 2.2 Roles & Responsibilities

| Role | Name / Team | Responsibility |
|------|-------------|----------------|
| **Author** | Functional Consulting Team | Prepare and maintain this FRD |
| **Reviewer (Technical)** | Development Team | Confirm described behaviour matches delivered modules |
| **Reviewer (Business)** | Store Operations Manager | Confirm business rules match store practice |
| **Approver** | Client Project Sponsor | Formal sign-off for delivery / UAT baseline |

### 2.3 Approval

| Approval Stage | Name | Signature | Date |
|----------------|------|-----------|------|
| Prepared By | ______________________ | ______________________ | __________ |
| Reviewed By (Business) | ______________________ | ______________________ | __________ |
| Reviewed By (Technical) | ______________________ | ______________________ | __________ |
| Approved By (Client) | ______________________ | ______________________ | __________ |

### 2.4 Reference Documents

| Ref | Document |
|-----|----------|
| R1 | Liquor Store POS — Functional & Feature Document (internal, v0.1) |
| R2 | QwikPOS Custom Modules Documentation |
| R3 | QwikPOS Brochure |
| R4 | Odoo 18 Point of Sale — Standard Product Documentation |

<div style="page-break-after: always;"></div>

---

## 3. Executive Summary

### 3.1 Purpose of the Project

The client operates a retail liquor business (wine, beer and spirits). The objective of this
project is to convert the **standard Odoo 18 Community Point of Sale** into a purpose-built
retail liquor checkout platform — branded **QwikPOS** — that meets the store’s specific needs
around **age-restricted sales, integrated card payments, unit-versus-case pricing, cash
control, customer credit/holds, and store-level reporting**, while keeping the till fast and
simple for non-technical counter staff.

This FRD documents, in business language, **every customization** that has been delivered on
top of the standard product, clearly separating **Standard Odoo functionality**, the
**customized functionality**, and the **business benefit** of each change.

### 3.2 Business Objectives

| # | Objective | How the Solution Meets It |
|---|-----------|---------------------------|
| 1 | Support **age-restricted sales** compliance | On-screen alcohol/tobacco age-cutoff banner and a driver’s-licence age-check tool at the till |
| 2 | Accept **integrated card payments** | Valor Paytech and PAX terminal integrations (credit/debit/EBT/gift), with tips, voids, refunds and batch settlement |
| 3 | Pass on **card processing fees** transparently | Configurable card surcharge / dual (cash vs card) pricing |
| 4 | Sell liquor **by unit and by case** | Case/pack pricing with a package selection popup at the till |
| 5 | Control **cash and shrinkage** | Cash in/out with drawer thresholds, auditable voids, one-click drawer opening |
| 6 | Support **credit customers, pre-orders and holds** | On-account orders, order reservations, per-product customer holds, eWallet redemption |
| 7 | Keep the till **fast and locked-down** | Direct POS login, a restricted “Normal User” role, quick line editing, custom search |
| 8 | Give management **operational insight** | Layered POS, session, inventory and purchasing reports |

### 3.3 Scope of Customization

The platform is assembled from approximately **78 add-on modules**: a mix of standard Odoo
POS, third-party commercial apps, and store-specific custom modules. This FRD focuses on the
**functional enhancements** that change how the business operates, organized into the
following functional areas:

| Area | Functional Theme |
|------|------------------|
| A | Age & Compliance Verification |
| B | Card Payments & Terminals |
| C | Card Surcharge / Dual Pricing |
| D | Case/Pack & Advanced Pricing |
| E | Bundles & Combos |
| F | Barcode & Product Search |
| G | Orders, Credit, Reservations & Holds |
| H | Cash Management |
| I | Receipts & Printing |
| J | Access Control, Login & Till UX |
| K | Reporting, Inventory & Administration |

### 3.4 Overall Business Benefits

- **Compliance support** — cashiers get an at-a-glance age cutoff and a licence-scan check, reducing the risk of under-age sales.
- **Payment accuracy** — the sale amount is pushed to the card terminal, eliminating mis-keyed amounts and reconciling card results to POS orders.
- **Margin protection** — enforced discount ceilings, cost-based validations, and card surcharge recovery.
- **Faster checkout** — one-tap case pricing, quick line editing, vendor-name search and keyboard shortcuts.
- **Cash security** — drawer thresholds, cash-drop prompts, and a full auditable cash trail per cashier and session.
- **Customer service** — reservations, on-account credit, reprints and store-credit redemption.
- **Operational control** — a locked-down clerk role, direct-to-POS login, and rich management reporting.

### 3.5 Important Scope Clarification (Compliance)

> **This system provides age-verification *support*, not automatic age *enforcement*.**
> The alcohol/tobacco cutoff banner and the driver’s-licence age-check are **advisory tools**
> that display information for the cashier to act on. The system does **not** automatically
> block the sale of an alcohol or tobacco product to an under-age customer, and there is no
> product-level “age-restricted” flag that halts checkout. Enforcement remains a **manual
> cashier responsibility**. This is documented honestly here so the client can decide whether
> automatic hard-blocking is required as a future enhancement (see Section 17).

<div style="page-break-after: always;"></div>

---

## 4. Existing Standard POS Features in Use (Functional Baseline)

The customized solution is built on a mature retail Point-of-Sale foundation. Before any
customization, the platform already delivers a **complete retail checkout capability**, and the
store uses these standard capabilities **as delivered** (no development). This section documents
those standard features **functionally** — what each does for the business and how staff use it —
so this FRD records the *full* working solution, not only the custom additions.

> **Standard vs Custom.** Everything in **Section 4** is out-of-the-box standard behaviour.
> Everything in **Section 5** is store-specific customization. Where a customization builds on a
> standard capability, the Section 5 entry cross-references the relevant baseline feature here
> (e.g. standard single-barcode scanning in §4.5 is extended by multi-barcode in §5.E.1).

### 4.1 User Login & POS Access

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Secure sign-in | Staff enter their username and password | Only authenticated staff reach the workspace permitted by their role | Controls who can operate the register |
| Open the register | An authorized user opens the POS for their assigned till | The point-of-sale screen loads ready to sell | Single, controlled entry point to selling |
| Role-based workspace | Each user sees only what their role allows | Restricted users cannot reach management functions | Separation of duties |

> *Extended by:* Direct POS login (§5.I.2) and the restricted “Normal User” role (§5.I.1).

### 4.2 Session Management & Cash Control

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Open a session | Cashier starts a shift and counts the opening cash float | The session opens and records the starting cash | Clear shift start and cash accountability |
| One active session per till | The till runs a single open session at a time | A second concurrent session on the same till is prevented | Prevents overlapping/confused cash trails |
| Running session totals | Sales accumulate during the shift | Order, tax and payment totals build up live | Real-time shift visibility |
| Close & reconcile | Cashier counts closing cash at shift end | Expected vs counted cash is compared and any difference shown | Cash control and loss detection |
| Cash rounding | — | Cash totals round to the configured smallest denomination | Practical cash handling |

> *Extended by:* Cash In/Out & drawer threshold (§5.G.1), one-click drawer open (§5.G.2), Daily/Z-report button (§5.I.4).

### 4.3 Product Catalogue & Categories

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Product catalogue | Staff select products to sell | Products carry a name, price, tax, image and stock | The core sellable range |
| POS categories | Cashier taps a category to filter products | Products are grouped for fast on-screen selection | Faster product location |
| Product variants | Choose a variant (e.g. size) where defined | The correct variant, price and stock is used | Handles size/pack variations |
| Units of measure | — | Products sell in their defined unit | Consistent quantities and pricing |
| Availability control | Manager flags which products appear at the till | Only “available in POS” products can be sold | Curated register range |

> *Extended by:* Case/pack pricing (§5.C.1), combo bundles (§5.D.1), per-product pricelists (§5.C.3), multi-barcode (§5.E.1).

### 4.4 Product Search & Barcode Entry

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Search box | Cashier types part of a product name or reference | Matching products are listed for selection | Quick lookup without scanning |
| Single-barcode scan | Cashier scans an item’s barcode | The matching product is added to the order | Fast, accurate ringing |
| Category browse | Cashier taps through categories | The product grid filters accordingly | Touch-friendly selection |

> *Extended by:* Multiple barcodes per product (§5.E.1) and vendor/brand-name search (§5.E.4).

### 4.5 Order / Cart Processing

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Add lines | Tap or scan products into the cart | Each product appears as an order line | Builds the sale |
| Adjust line | Change quantity, unit price or discount with the keypad | The line and order totals recalculate | Handles real-world adjustments |
| Order notes | Add a note to a line or order | The note is stored/printed as configured | Captures special instructions |
| Multiple open orders | Park an order and start another; switch between them | Several orders stay open in parallel on the till | Serve several customers/holds at once |
| Remove line / cancel | Remove a line or cancel the whole order | The line/order is removed and totals update | Correct mistakes |

> *Extended by:* Quick ± line editing (§5.I.3) and audited Void Item / Void Sales (§5.C.1).

### 4.6 Customer Management

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Attach a customer | Select a customer for the order | The customer is linked to the sale | Enables invoicing, loyalty, history |
| Create/edit at till | Add or update a customer during a sale | The contact is saved for future use | Fast onboarding of new customers |
| Customer details | Store address, contact and tax details | Details flow to invoices and loyalty | Compliant invoicing and CRM |

> *Extended by:* Birthdate/age & licence capture (§5.A.2–§5.A.3), on-account credit (§5.F.2), per-customer holds (§5.F.4).

### 4.7 Pricing, Pricelists & Taxes

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Pricelists | The applicable price list is selected/auto-applied | The correct price is used per customer, date or quantity | Flexible, consistent pricing |
| Automatic pricing | Cashier adds a product | Its list/pricelist price appears automatically | Speed and accuracy |
| Taxes | — | Sales taxes are computed tax-inclusive or tax-exclusive as configured | Correct tax collection |
| Price & tax display | — | Line price, tax and totals are shown | Transparent pricing |

> *Extended by:* Case/pack pricing (§5.C.1), per-product pricelist editor (§5.C.3), discount ceilings (§5.C.4), card/dual pricing (§5.B.3).

### 4.8 Discounts, Loyalty, Coupons, Gift Cards & eWallet

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Manual discount | Apply a discount to a line or the whole order | The discounted amount is reflected in totals | Ad-hoc price concessions |
| Loyalty programs | Customer earns/redeems loyalty points | Points accrue and can be redeemed at checkout | Repeat business |
| Coupons / promotions | Enter a promo/coupon code | The eligible reward or discount is applied | Runs campaigns |
| Gift cards | Sell and redeem gift cards | Gift value is issued and drawn down on use | Extra revenue & convenience |
| eWallet (store credit) | Apply store credit as payment/discount | The customer’s balance is used | Handles returns/credit balances |

> *Extended by:* Searchable coupon picker (§5.F.8), discount ceilings (§5.C.4), eWallet redemption on zero-total orders (§5.F.5).

### 4.9 Payments & Change

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Multiple tenders | Choose one or more payment methods | Payment lines are recorded per method | Accepts how customers want to pay |
| Split tender | Pay part cash, part card, etc. | The balance updates until fully paid | Flexible settlement |
| Change | Enter cash tendered | Change due is calculated | Correct cash handling |
| Customer account | Charge to a customer’s account | The amount is recorded against the customer | Supports credit/account sales |

> *Extended by:* Valor & PAX card terminals (§5.B.1–§5.B.2), card surcharge (§5.B.3), drawer open on cash (§5.G.2).

### 4.10 Invoicing

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Optional invoice | Request an invoice for a POS sale | A legal customer invoice is generated using the customer’s details | Meets business-customer/compliance needs |
| Tax & address | — | The invoice carries the correct tax treatment and address | Compliant documentation |

> *Extended by:* Bundle invoice itemization options (§5.D.2).

### 4.11 Receipts

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Print receipt | Complete a sale | A receipt with store header, lines, taxes, totals and payment prints | Proof of purchase |
| Email receipt | Send a receipt to the customer | The receipt is emailed | Paperless option |
| Reprint | Reprint a prior receipt | A duplicate is produced | Customer service |

> *Extended by:* Branded receipt layout (§5.H.2), direct/agent printing (§5.H.1), one-tap reprint (§5.F.7), card EMV block on receipt (§5.B).

### 4.12 Returns & Refunds

| Standard Capability | How Staff Use It | Expected System Behaviour | Business Value |
|---------------------|------------------|---------------------------|----------------|
| Refund a sale | Select a prior order/line and refund | A negative (return) transaction is created | Handles returns fairly |
| Refund tender | Choose how the refund is paid | The refund is recorded against the chosen method | Correct money-back handling |
| Restock | — | Returned goods go back into available stock | Accurate inventory |

> *Extended by:* Card refunds/voids via terminals (§5.B.1–§5.B.2).

### 4.13 Inventory / Stock Impact

| Standard Capability | How It Works for the Business | Expected System Behaviour | Business Value |
|---------------------|-------------------------------|---------------------------|----------------|
| Stock deduction | Each completed sale draws stock down | On-hand reduces via the delivery/stock movement | Accurate live stock |
| Real-time availability | — | Available quantities reflect sales and returns | Prevents surprises |
| Returns restock | Refunds add stock back | On-hand increases on a return | Correct valuation |

> *Extended by:* Component deduction for bundles (§5.D.1), reservations/holds (§5.F.3–§5.F.4), scanner counts & restock (§5.E.2–§5.E.3).

### 4.14 Accounting Impact

| Standard Capability | How It Works for the Business | Expected System Behaviour | Business Value |
|---------------------|-------------------------------|---------------------------|----------------|
| Journal postings | Sales generate accounting entries | Sales, tax, payment and receivable entries are posted | Books stay in step with sales |
| Session posting | Closing a session finalizes its accounting | The session’s entries post for reconciliation | End-of-day financial control |

> *Extended by:* Card-surcharge revenue postings (§5.B.3) and cash-journal in/out entries (§5.G.1).

### 4.15 Standard Reporting

| Standard Report | Purpose | Business Usage |
|-----------------|---------|----------------|
| Orders | List and analyze POS orders | Sales review, audit |
| Sessions | Review each shift/session | Cash and shift oversight |
| Sale Details / Daily Summary | Day’s sales totals | Daily close |
| Product/Category sales | What sold and how much | Buying and merchandising |

> *Extended by:* Advanced POS, Z-report, FSN, top-sellers, dashboards and the daily-report button (Section 11, §5.I.4).

### 4.16 Users, Roles & Security

| Standard Capability | How It Works for the Business | Business Value |
|---------------------|-------------------------------|----------------|
| Cashier vs Manager | Cashiers sell; managers get elevated actions | Appropriate access per duty |
| Per-till access | Users are limited to the tills they operate | Controlled operations |
| Restricted actions | Certain actions are limited to managers | Oversight of sensitive tasks |

> *Extended by:* The “Normal User” restricted role (§5.I.1) and the permission matrix (Section 10).

### 4.17 Hardware & Peripherals

| Standard Capability | How It Works for the Business | Business Value |
|---------------------|-------------------------------|----------------|
| Receipt printer | Prints customer receipts | Proof of purchase |
| Customer display | Shows the customer their order/total | Transparency at the counter |
| Barcode scanner | Scans items for fast ringing | Speed and accuracy |
| Weighing scale | Weighs priced-by-weight goods | Correct pricing |
| Cash drawer | Holds cash, opens on cash sales | Cash security |

> *In this deployment* several peripherals (printer, drawer, card terminal) are driven by
> **per-counter agents** rather than an in-store hardware box, so the cloud POS can reach local
> hardware — see §5.G.2, §5.H.1 and §5.B. The standard peripheral framework remains the baseline.

### 4.18 Offline Operation & Synchronization

| Standard Capability | How It Works for the Business | Business Value |
|---------------------|-------------------------------|----------------|
| Keep selling offline | The till keeps working during a short network drop | No lost sales during outages |
| Auto-sync | Orders queue locally and upload when the connection returns | No manual re-entry; data integrity |

> **Note:** Card-terminal actions that require the cloud may pause during an outage; local
> (counter-connected) terminals and the drawer/print agents continue to work on the store LAN
> (see Section 14, Edge Cases).

<div style="page-break-after: always;"></div>

---

## 5. Custom Functional Enhancements

> **How to read this section.** Each customization is documented with a consistent set of
> fields: *Business Requirement, Existing Odoo Behaviour, Limitation in Standard Odoo,
> Customized Solution, Functional Description, User Flow, Business Rules, Validation Rules,
> User Roles, Input Fields, Output, and Impact (Reports / Accounting / Inventory / Customer),
> Error Handling, Assumptions, Dependencies, Acceptance Criteria.* Minor utility modules are
> documented in condensed form. Screen references (“Figure 1”, “Figure 2”, …) are placeholders
> for screenshots to be inserted before final publication.

---

### AREA A — AGE & COMPLIANCE VERIFICATION

---

#### 5.A.1 Alcohol & Tobacco Age-Cutoff Banner

| Field | Detail |
|-------|--------|
| **Feature Name** | Alcohol & Tobacco Age-Cutoff Date Banner (on POS screen) |
| **Business Requirement** | Cashiers must quickly determine whether a customer is old enough to buy alcohol or tobacco without performing date arithmetic in their head. |
| **Existing Odoo Behaviour** | Standard POS has no age awareness and shows no compliance information on screen. |
| **Limitation in Standard Odoo** | The cashier would have to mentally calculate the “born on or before” date for the legal age every time, which is error-prone at a busy till. |
| **Customized Solution** | A permanent banner is displayed in the POS top bar showing two bold reminders: **“Alcohol cutoff: DD/MM/YYYY”** and **“Tobacco cutoff: DD/MM/YYYY”** — the latest birthdate for which a customer is *still* old enough to buy. Cutoffs are computed from a configurable minimum age and refreshed automatically every day. |

**Functional Description.** The store configures a minimum legal age (years + months) separately
for alcohol and for tobacco. The system continuously computes the “cutoff birthdate” = today −
minimum age. Any customer whose ID birthdate is **after** the cutoff is under-age. Two automatic
daily jobs recalculate both dates each evening so the banner is always current; a manager can
also recalculate on demand.

**User Flow (Figure 1).**

```mermaid
flowchart LR
    A[Cashier opens POS] --> B[Cutoff banner visible in top bar]
    B --> C{Selling alcohol / tobacco?}
    C -- No --> D[Continue sale normally]
    C -- Yes --> E[Check customer ID birthdate]
    E --> F{Birthdate after cutoff?}
    F -- Yes: under-age --> G[Cashier refuses the sale]
    F -- No: old enough --> D
```

| Field | Detail |
|-------|--------|
| **Business Rules** | Cutoff = today − configured (years, months), recomputed per POS. Defaults to **21 years, 0 months** if not configured. Alcohol and tobacco can carry different minimum ages. |
| **Validation Rules** | None blocking — invalid configuration silently falls back to the 21-year default. |
| **User Roles** | **Cashier** reads the banner; **Manager/Admin** sets the minimum ages in General Settings. |
| **Input Fields** | *Settings:* Alcohol Cutoff Years/Months, Tobacco Cutoff Years/Months. *Till:* none (display only). |
| **Output** | On-screen navbar banner (two dated lines). Nothing printed on the receipt. |
| **Reports / Accounting / Inventory Impact** | None. |
| **Customer Impact** | Faster, more consistent ID checks at the counter. |
| **Error Handling** | Bad/blank age input defaults silently to 21y0m; no error is shown. |
| **Assumptions** | The cashier physically checks a valid photo ID; the banner is a decision aid, not an enforcement gate. |
| **Dependencies** | POS General Settings; two scheduled daily recompute jobs. |
| **Acceptance Criteria** | (1) Banner shows both cutoff dates on every POS. (2) Changing the configured age updates the cutoff. (3) Dates auto-refresh daily. |

---

#### 5.A.2 Driver’s-Licence Age Check (“Check Age”)

| Field | Detail |
|-------|--------|
| **Feature Name** | Customer Age Verification via Driver’s-Licence Scan |
| **Business Requirement** | Provide a fast way to verify a customer’s age from their driver’s licence, and optionally keep the ID details on file. |
| **Existing Odoo Behaviour** | No ID/age tooling in standard POS. |
| **Limitation in Standard Odoo** | Cashier must read and interpret the licence manually. |
| **Customized Solution** | A **“Check Age”** button opens a popup into which the cashier scans (or pastes) the barcode strip from the customer’s driver’s licence. The system reads the date of birth encoded in the licence, calculates the age, and shows a green “valid” or red “invalid” result. Optionally, a **“Create Customer”** action saves the person as a contact using the licence data. |

**Functional Description.** The check is **manual and advisory**: the cashier chooses to press
“Check Age”; the result is an on-screen toast only. It is **not** triggered by adding alcohol to
the cart and it does **not** stop payment or remove any line.

**User Flow.**
1. Cashier taps **Check Age** on the product screen.
2. A popup appears; the cashier scans the licence barcode into the input box and taps **Check**.
3. System shows **“The Customer is valid”** (green) or **“The Customer Age Is Not Valid”** (red).
4. Optionally the cashier taps **Create Customer** to save the contact (with DOB, licence number and expiry).
5. The sale continues normally regardless of the result.

| Field | Detail |
|-------|--------|
| **Business Rules** | Age is derived from the DOB in the licence data. Threshold is **18 years** as delivered (see Assumptions). “Create Customer” only saves the contact if age ≥ 18; an existing matching name is reused rather than duplicated. |
| **Validation Rules** | Empty licence box → *“Please enter Driving Licence.”* Age ≥ 18 → *“The Customer is valid.”* Age < 18 → *“The Customer Age Is Not Valid.”* |
| **User Roles** | **Cashier** performs the check; **Manager/Admin** enables the “Enable Customer Age” setting. |
| **Input Fields** | Scanned licence data (single text box); **Check** and **Create Customer** buttons. Saved contact stores DOB, Driving Licence Number, Licence Expiry. |
| **Output** | On-screen valid/invalid toast; optional new customer record. Nothing printed on the receipt. |
| **Customer Impact** | Speeds up ID verification; enables ID capture for repeat customers. |
| **Error Handling** | Empty input is blocked with a prompt; no hardware dependency beyond the scanner’s keyboard input. |
| **Assumptions** | ⚠ The delivered threshold is **18**, not the U.S. liquor age of **21**. If 21 is required, this must be adjusted (Section 17). The check does not block the sale. |
| **Dependencies** | “Enable Customer Age” POS setting; a barcode/magstripe reader that outputs the licence string. |
| **Acceptance Criteria** | (1) Scanning a valid over-age licence shows “valid”. (2) An under-age licence shows “invalid”. (3) Create Customer stores the ID fields. |

---

#### 5.A.3 Customer Birthdate & Age (Back Office)

| Field | Detail |
|-------|--------|
| **Feature Name** | Customer Birthdate & Auto-Calculated Age on the contact record |
| **Business Requirement** | Keep each customer’s birthdate on file and see their current age for marketing/loyalty and manual eligibility reference. |
| **Existing Odoo Behaviour** | Standard contacts have no birthdate/age fields for companies-and-individuals in this form position. |
| **Customized Solution** | Adds a **Birthdate** field and a read-only **Age** field to the contact record; Age recalculates automatically. |
| **Business Rules** | Age = whole years since birthdate (adjusted if this year’s birthday has not occurred). No birthdate → age shows 0. |
| **Validation Rules** | None — informational only; not linked to POS checkout. |
| **User Roles** | **Back-office / Manager / Admin.** |
| **Output** | Birthdate and Age on the customer record only. |
| **Assumptions / Note** | This is **separate** from the POS licence check (5.A.2); the two are not linked. |
| **Acceptance Criteria** | Entering a birthdate populates Age correctly and keeps it current. |

<div style="page-break-after: always;"></div>

---

### AREA B — CARD PAYMENTS & TERMINALS

---

#### 5.B.1 Valor Paytech Card Terminal Integration

| Field | Detail |
|-------|--------|
| **Feature Name** | Valor Paytech Integrated Card Payments |
| **Business Requirement** | Accept card payments through the store’s Valor Paytech terminals so amounts are never re-keyed, and so approvals, refunds, tips and end-of-day settlement are tied to POS orders. |
| **Existing Odoo Behaviour** | Standard Odoo POS supports some payment terminals, but not Valor Paytech, and not EBT/gift tender handling out of the box for this hardware. |
| **Limitation in Standard Odoo** | No native Valor driver; manual standalone-terminal entry risks mismatched amounts and unreconciled card transactions. |
| **Customized Solution** | Full integration with Valor terminals (VP/VL/RCKT families). The sale amount is pushed to the terminal; the customer taps/inserts/swipes; the approval or decline flows back into the POS automatically. Supports **credit, debit, EBT Food, EBT Cash, gift card, and cash-on-terminal**, plus **refunds, voids, pre-auth, tips, batch settlement and receipt reprints**, with a full **audit log** of every attempt. |

**Functional Description.** Each Valor payment method is mapped to exactly one tender type. A
positive order amount is sent as a sale; a negative amount is automatically treated as a refund.
The POS polls the terminal until it returns a result, then displays approved/declined/timeout and
records the card details. A separate **“Valor Terminal”** menu on the product screen exposes the
full device toolkit (credit/debit/gift/EBT sales and refunds, void, pre-auth, tip adjustment,
EBT/gift balance & activation, device status, settle batch, reprint, and open/close/detail/tip
reports).

**Payment User Flow (Figure 2).**

```mermaid
flowchart TD
    A[Cashier: Payment screen] --> B[Select Valor method, confirm amount]
    B --> C[Amount sent to terminal]
    C --> D[Customer taps / inserts / swipes card]
    D --> E{Terminal result}
    E -- Approved --> F[Payment marked done; card block printed on receipt]
    E -- Declined --> G[Show 'Payment declined'; line set to retry]
    E -- Timeout --> H[Show 'Terminal timed out'; line set to retry]
    E -- Partial approval --> I{Method setting}
    I -- Auto-reverse --> J[Charge auto-voided; ask for another tender]
    I -- Split tender --> K[Accept partial; collect remaining balance]
```

| Field | Detail |
|-------|--------|
| **Configuration Options** | *Global (Settings › POS › Valor Paytech):* Environment (Sandbox/Production), APP ID, APP Key, Channel ID, ISV Certificate ID. *Per terminal device:* friendly name, EPI, TID, MID, per-machine credential overrides, Connection Mode (Valor Connect Cloud / Local Direct TCP / USB Direct Serial), IP+port, serial port+baud, bridge-agent URL, device model, linked company & POS configs. *Per payment method:* which terminal drives it, Valor transaction mode (tender type), partial-approval handling (auto-reverse vs split), tip prompt & editable, receipt handling, poll interval and timeout. |
| **Input Fields** | Payment amount (from order); in the Valor Terminal menu, an amount and a “Terminal Transaction No.” for voids/completions/tip adjustments. |
| **Business Rules** | Amount always sent as positive; sign determines sale vs refund. One method per tender type. Refund/void only allowed on approved transactions that have a Valor transaction ID. Direct (Local TCP/USB) terminals cannot be cancelled or voided remotely — staff must use the terminal keypad. |
| **Validation Rules** | EPI must be 10 digits starting with “2”; EPI unique per company; Local mode requires the terminal’s Local IP; credentials required (per terminal or global). Guarded messages: *“Only approved transactions can be refunded.”*, *“Cannot void — original Valor txn id missing.”* |
| **User Roles** | **Cashier** — sales/refunds and the in-POS terminal menu. **Manager** — settlement, reports, reprints, downloads. **Admin** — global credentials/environment and terminal device records. |
| **Output** | On the receipt, an EMV-style card block (TYPE, masked ACCT#, entry mode, AUTH code, RESULT, card brand, AID, TVR, REF#, Valor Txn ID, TIP). On the payment record: Valor Txn ID, RRN, Approval Code, card brand, masked card, cardholder name. A separate Valor Transaction audit record stores request/response, approved amount (incl. partials), surcharge, tip and status. |
| **Accounting Impact** | Payment posts to the journal on the Valor method, like any POS payment; approved tips are added to the captured amount. The Valor audit log is operational, not an accounting posting. Batch settlement is a terminal operation. |
| **Inventory Impact** | None (payment layer). |
| **Customer Impact** | Faster, accurate card payments; tips and EBT/gift supported; reprints available. |
| **Error Handling** | Declined / timeout → retry. Partial approval → auto-reverse *or* split tender per method setting (direct terminals keep the partial as a captured split). Bridge agent unreachable (Local/USB) → guidance to start the local agent. All terminal errors surface a clear operator message. |
| **Assumptions** | Terminals are provisioned with valid EPI/credentials; for Local/USB modes the counter-PC bridge agent is installed and running. |
| **Dependencies** | Valor Paytech account & terminals; per-counter bridge agent for Local/USB modes; POS payment methods configured. |
| **Acceptance Criteria** | (1) A sale amount pushed to the terminal returns the correct approved/declined state into POS. (2) Refund and void only succeed on eligible transactions. (3) Card details print on the receipt and store on the payment record. (4) Partial approval behaves per the configured setting. |

---

#### 5.B.2 PAX Card Terminal Integration

| Field | Detail |
|-------|--------|
| **Feature Name** | PAX Payment Terminal Integration |
| **Business Requirement** | Provide an **alternative** integrated card terminal (PAX hardware) for stores/lanes using PAX. |
| **Existing Odoo Behaviour** | No native PAX driver of this type in the store’s configuration. |
| **Customized Solution** | Drives a PAX terminal from the POS: sends Sale (or Refund for negative amounts, EBT when flagged), waits for the response, and shows approval or a specific error. Card details are parsed and printed as an EMV block on the receipt. Terminals are defined as reusable “PAX Device” master records. |

| Field | Detail |
|-------|--------|
| **Configuration Options** | *POS › Configuration › Pax Devices (manager-only):* device name, IP, port, protocol (HTTP/HTTPS). *Per payment method:* which PAX terminal it uses. A settings toggle enables/disables the PAX terminal feature. |
| **Business Rules** | Positive amount = Sale; negative = Refund; amount sent in cents. EBT-flagged orders send an EBT tender. HTTP routes via a local counter-PC bridge; HTTPS calls the device directly. A message-integrity check is verified on every response. |
| **Validation Rules** | Non-numeric amount → *“Invalid input: not a number.”* Failed integrity check → *“Redundancy check failed.”* |
| **User Roles** | **Cashier** takes payments; **Manager/Admin** creates device records and assigns terminals to methods. |
| **Output** | Receipt EMV card block (TYPE, masked ACCT#, ENTRY, DATE-TIME, REF#, AUTH, card brand, AID, TVR, IAD, TSI, CVM), an INV number, item count, and QWIK POS branding. Payment line stores card type, transaction number and the response. |
| **Accounting / Inventory Impact** | Posts to the PAX method’s journal like a normal card payment; no inventory impact. |
| **Error Handling** | Status-specific messages: *Aborted, Declined/Not Allowed, Communication Error, Debit Only, Receive Error, Payment Failed*; offline at init → “PAX Terminal not connected”. Failures set the line to retry. |
| **Known Limitation (disclosed)** | The receipt template treats any method whose name contains “pax” or equals “card” as a card payment and (when the surcharge feature is active) prints the summed card price. The **payment-reversal path for PAX is currently non-functional** and should be repaired or the reversal performed on the terminal (see Section 17). |
| **Dependencies** | PAX hardware; counter-PC bridge for HTTP mode; card-surcharge modules for the receipt card block. |
| **Acceptance Criteria** | (1) A PAX sale returns approval/decline into POS. (2) The card block prints correctly. (3) A disconnected terminal is reported at session start. |

---

#### 5.B.3 Card Surcharge / Dual (Cash vs Card) Pricing

| Field | Detail |
|-------|--------|
| **Feature Name** | Card Surcharge & Dual-Pricing Display |
| **Business Requirement** | Recover card-processing fees by charging a card surcharge and advertising a lower **cash** price and higher **card** price. |
| **Existing Odoo Behaviour** | Standard POS has no built-in card surcharge or dual-price display. |
| **Limitation in Standard Odoo** | Card fees would silently erode margin; there is no automatic way to show both prices or add the fee at payment. |
| **Customized Solution** | Two cooperating capabilities: **(a)** a per-payment-method **bank/card surcharge** (a configured percentage added when that method is used, booked to a dedicated tax-free charge product), and **(b)** a **dual-pricing display layer** that shows a per-line “Card Price”, an order “Card Total”, and card totals on the customer-facing display, and that automatically wires the surcharge onto every bank-journal payment method. |

**Functional Description.** When the store enables the card-percentage setting, each product line
shows the cash price plus a computed card price; the order summary shows a card total; and the
customer display shows the card total. When a card/bank payment method is selected at the till,
the percentage surcharge is added to the amount due and posted through the tax-free charge product.

| Field | Detail |
|-------|--------|
| **Configuration Options** | *Global settings:* “Allow the Card Price Percentage”, “Card Percentage”, and a “price without tax” display mode. *Per payment method (bank journal only):* enable surcharge, surcharge type (percentage), surcharge amount, and the (tax-free) charge product. Enabling the global feature auto-flags all bank-journal methods and creates/links a “Bank Charge” product. |
| **Business Rules** | Surcharge = percentage × pre-tax line subtotal, summed across lines. Only bank-journal methods can carry a surcharge; the same surcharge method cannot be added twice; card price = list price × (1 + %). Card price/total lines are shown on screen/customer display but marked no-print. |
| **Validation Rules** | Charge product with taxes → *“Add Product without taxes. !!!”* Adding the surcharge method twice → *“Payment method is already added.”* Leaving the payment screen with a surcharge line → confirm *“If you go back to product screen bank charge line will be remove.”* Missing charge product → *“Bank charge product is not available in pos..!!”* |
| **User Roles** | **Cashier** selects the method; **Admin/Manager** sets the percentage and charge product. |
| **Output** | Receipt total reflects the surcharged total; the order stores a “Bank Charge” amount; the payment record stores the surcharge. |
| **Accounting Impact** | Surcharge posts as revenue via the tax-free charge product on the relevant bank journal. |
| **Customer Impact** | Customers see the card price up-front and pay the surcharge only when paying by card; cash payers pay the lower price. |
| **Error Handling** | Guards prevent double surcharge lines, taxed charge products, and mid-payment back-navigation without confirmation. |
| **Assumptions** | The store’s pricing/signage complies with local dual-pricing/surcharge regulations. |
| **Dependencies** | Bank-journal payment methods; the surcharge engine and dual-pricing layer operate together and are referenced by the PAX receipt. |
| **Naming Note (disclosed)** | Two module folders carry misleading names (one labelled “POS Packaging Price”, one labelled “Hide Odoo Branding”) but functionally implement the surcharge/dual-pricing behaviour described here. This has no business impact but is noted for transparency. |
| **Acceptance Criteria** | (1) Card price/total display when enabled. (2) Selecting a card method adds the correct surcharge. (3) The surcharge posts to accounting via the charge product. |

<div style="page-break-after: always;"></div>

---

### AREA C — CASE/PACK & ADVANCED PRICING

---

#### 5.C.1 Case / Pack Pricing (Sell by Unit or by Case) + Void Management

| Field | Detail |
|-------|--------|
| **Feature Name** | Case/Pack Pricing with Package Selection, plus auditable Void Sales / Void Item |
| **Business Requirement** | Liquor is sold both by the single bottle/can and by the case/6-pack/12-pack at a different (usually discounted) case price — from **one** product, without maintaining duplicate SKUs. Managers also need an auditable record of voided sales/items. |
| **Existing Odoo Behaviour** | Standard POS sells a product at its single unit price; case pricing would require a separate product or a manual price/quantity override; line deletion is not specially logged. |
| **Limitation in Standard Odoo** | No one-tap “sell as a case at the case price”; no structured void audit for shrinkage control. |
| **Customized Solution** | When a cashier taps a product that has packaging defined, a **“Select the package”** popup lists each package as *“Name – price”* plus a **“Default – <single unit price>”** line. Choosing **Default** rings a single unit; choosing a **case** sets the line quantity to the pack size and the unit price to the exact case-price-per-unit so the line subtotal equals the configured case price. Order/line deletion is replaced with logged **“Void Sales”** (whole ticket) and **“Void Item”** (single line) actions; a Split button is also added. |

**User Flow (Figure 3).**

```mermaid
flowchart TD
    A[Cashier taps a product with packaging] --> B[Select the package popup]
    B --> C{Choice}
    C -- Default --> D[Add 1 unit at standard price]
    C -- Case/Pack --> E[Line qty = pack size, unit price = case price / pack size]
    E --> F[Line subtotal = configured case price]
    D --> G[Continue sale]
    F --> G
    G --> H{Need to remove?}
    H -- Single line --> I[Void Item - logged]
    H -- Whole ticket --> J[Void Sales - logged]
```

| Field | Detail |
|-------|--------|
| **Configuration Options** | On the product: define **Packaging** lines (name, contained quantity, sale price). On a pricelist rule: an “Apply On = Product Pack” option targeting a specific package. Product-price decimal precision is raised to **4 digits** so fractional case-unit prices (e.g. 17.00 ÷ 12) remain exact. |
| **Input Fields** | *Cashier:* package selection popup. *Manager:* packaging name/quantity/price; pricelist package rule. |
| **Business Rules** | Only packages priced greater than zero appear (plus Default). Selecting a package forces line qty = pack qty and unit price = pack price ÷ pack qty. Lines merge only when they share the same package. To **switch** a line between unit and case after adding, the cashier voids/removes the line and re-adds the product (there is no in-line toggle). |
| **Validation Rules** | No blocking message on the case/pack flow; dismissing the popup simply adds no line. |
| **User Roles** | **Cashier** selects unit vs case and voids items; **Manager/Admin** defines packaging and pricelist package rules, and reviews Void Sales/Items. |
| **Output** | Order line shows the product with the selected package name, the pack quantity, and the per-unit price whose subtotal matches the case price. |
| **Inventory Impact** | A case does **not** explode into a separate component product — the line quantity is set to the pack size, so stock is reduced by that many base units (a case of 12 deducts 12 units). |
| **Accounting Impact** | Normal POS revenue at the case price. |
| **Customer Impact** | Correct case pricing at a single tap; consistent shelf-to-till pricing. |
| **Error Handling** | Permissive; voids are recorded for later review. |
| **Assumptions** | Packaging (case sizes and prices) is maintained per product; case barcodes are registered (see 5.E.1). |
| **Dependencies** | Product packaging; pricelist; the “Show in POS” visibility switch (5.C.2). |
| **Acceptance Criteria** | (1) Selecting a case sets the correct quantity and case price. (2) The line subtotal equals the configured case price exactly. (3) Void Item/Void Sales are recorded for audit. |

---

#### 5.C.2 Package “Show in POS” Visibility

| Field | Detail |
|-------|--------|
| **Feature Name** | Per-Package “Show in POS” switch |
| **Business Requirement** | A product may carry several packaging definitions (some only for purchasing/receiving); the store wants only the sellable ones offered at the till. |
| **Existing Odoo Behaviour** | Packaging is not curated for the POS package popup. |
| **Customized Solution** | Adds a **“Show in POS”** checkbox on each packaging line; the case/pack popup (5.C.1) lists only packages flagged to show. |
| **Business Rules** | The POS package list is filtered to packages where *Show in POS = true*. |
| **User Roles** | **Manager/Admin** curates visibility; the cashier benefits indirectly. |
| **Output / Impact** | Cleaner package popup; no inventory or accounting impact. |
| **Acceptance Criteria** | Un-flagged packages do not appear in the till popup; flagged ones do. |

---

#### 5.C.3 Per-Product Pricelist Configuration

| Field | Detail |
|-------|--------|
| **Feature Name** | “Price Configuration” tab on the product |
| **Business Requirement** | Let a manager maintain multiple customer/channel price tiers (e.g. wholesale vs retail, promo) for a product from one screen and see each pricelist’s resulting price at a glance. |
| **Existing Odoo Behaviour** | Pricelist rules are maintained in the separate Pricelists area, away from the product. |
| **Limitation in Standard Odoo** | Setting per-product prices across several pricelists requires navigating pricelist rules individually. |
| **Customized Solution** | A **“Price Configuration”** tab on the product where the user picks a pricelist and sets **Fixed price / Discount % / Formula** (based on sale price, cost or another pricelist, with extra fee, rounding, and min/max margin). A **“Change Price”** button writes the rule; a table lists every pricelist rule affecting the product with its resulting price. |
| **Configuration / Input Fields** | Pricelist, Computation type, Fixed Price, Discount %, Formula inputs (Based on, Other Pricelist, Extra Fee, Rounding, Min./Max. Margin). |
| **Business Rules** | “Change Price” creates or updates a single pricelist rule for the product matching the chosen pricelist and computation. |
| **Validation Rules** | If more than one price already exists in the selected pricelist → warning *“The price for this product is specified more than one time in <pricelist>.”* |
| **User Roles** | **Manager/Admin** (pricing setup); not used by cashiers. |
| **Impact** | Pricing only — no inventory/accounting impact; shapes the price later applied at POS/Sales. |
| **Acceptance Criteria** | (1) Setting Fixed/Discount/Formula and pressing Change Price updates that pricelist’s price. (2) The table reflects resulting prices per pricelist. |

---

#### 5.C.4 Maximum Discount Limit

| Field | Detail |
|-------|--------|
| **Feature Name** | Maximum Discount Limit per Product / Category with per-user override |
| **Business Requirement** | Prevent staff from over-discounting margin-sensitive liquor, while allowing authorized users to exceed the cap when justified. |
| **Existing Odoo Behaviour** | Standard discounting has no per-product ceiling. |
| **Customized Solution** | An admin sets a **Discount Limit (%)** on the product (or, as fallback, on its category). If a user who is not exempt enters a discount above the cap, the line is rejected; users flagged **“Allow Discount Over Limit”** are unrestricted. |
| **Business Rules** | Product limit takes priority; category limit is the fallback. |
| **Validation Rules** | *“You are not allowed to apply discount more than <limit> percentage on this <product/category>. Please contact your administrator.”* |
| **User Roles** | **Salesperson/Cashier** is constrained; **Manager/Admin** sets limits and grants overrides. |
| **Scope Note (disclosed)** | As delivered, the enforcement is applied on the **Sales order line** (quotations/sales orders), not directly on the POS order line. If the store needs the ceiling enforced **inside the POS till**, that extension is required (Section 17). |
| **Acceptance Criteria** | (1) A non-exempt user cannot exceed the limit on a sales order. (2) An exempt user can. (3) Product limit overrides category limit. |

<div style="page-break-after: always;"></div>

---

### AREA D — BUNDLES & COMBOS

---

#### 5.D.1 Combo / Bundle Pack Products

| Field | Detail |
|-------|--------|
| **Feature Name** | Combo Pack (single sellable item made of several component products) |
| **Business Requirement** | Sell gift baskets / mixed packs / party bundles as one SKU at one price, while inventory correctly decrements each component. |
| **Existing Odoo Behaviour** | Standard POS sells each product individually; there is no single-line multi-component bundle with component stock tracking. |
| **Customized Solution** | Mark a product as a **Combo Pack** and define its component products and quantities. The bundle is sold/scanned as one line at one price, but stock is tracked and moved at the **component** level. Bundle price/cost can auto-calculate from components; POS, website and invoices can show the component breakdown. |
| **Configuration Options** | “Is Combo Pack” flag; component lines (product + quantity); “Calculate Combo Pack Price” and “Calculate Combo Pack Cost Price” (auto-sum from components; when on, price/cost become read-only). |
| **Business Rules** | Combo packs cannot have variants. Auto-price = Σ(component list price × qty); auto-cost = Σ(component cost × qty). Deliveries/receipts/procurement expand the bundle into component moves. |
| **Validation Rules** | Component quantity must be ≥ 1 → *“Product Quantity must be 1 or greater than one.”* |
| **Inventory Impact** | Bundle availability = the limiting component: minimum over components of ⌊component available ÷ per-pack qty⌋. Selling/shipping/receiving a bundle creates component stock moves. |
| **Output** | Bundle name line followed by an indented list of each component: *“<qty> x <uom> at <price>”*. |
| **User Roles** | **Manager/Admin** defines bundles; **Cashier/Salesperson** sells them. |
| **Acceptance Criteria** | (1) A bundle rings as one line at the bundle price. (2) Component stock decrements correctly. (3) Availability reflects the limiting component. |

---

#### 5.D.2 Advanced Bundle Controls (Invoice Detail & Stock Deduction)

| Field | Detail |
|-------|--------|
| **Feature Name** | Bundle invoice-presentation and stock-deduction options (extends 5.D.1) |
| **Business Requirement** | Control whether invoices show only the bundle line or itemize components, and whether stock deducts components-only or bundle-and-components. |
| **Customized Solution** | Adds settings — separately for **Sales orders** and for **POS** — for: **Invoice Option** (“Only main Bundle” vs “Main Bundle with Pack Items on invoice line”, the latter adding each component as a zero-price line) and **Stock Management** (“Deduct only Bundle Items” vs “Deduct Bundle and Items both”). |
| **Business Rules** | The chosen invoice option controls whether zero-price component lines are added; the stock option controls which entities drive availability/procurement. |
| **Validation Rules** | Updating on-hand quantity for a pack product → *“Can not update the quantity for pack product.”* |
| **User Roles** | **Manager/Admin** sets the options; cashier unaffected at point of sale. |
| **Acceptance Criteria** | (1) Invoice component itemization matches the chosen option. (2) Stock deduction matches the chosen option. |

<div style="page-break-after: always;"></div>

---

### AREA E — BARCODE & PRODUCT SEARCH

---

#### 5.E.1 Multiple Barcodes per Product (Back Office + POS)

| Field | Detail |
|-------|--------|
| **Feature Name** | Multiple Barcodes per Product, resolving at the till and across the system |
| **Business Requirement** | The same item often carries several barcodes (single bottle vs case, old vs new label, distributor vs manufacturer codes). Every one must ring up the right product — and case/pack barcodes should add a whole pack at pack pricing. |
| **Existing Odoo Behaviour** | Standard products have a single barcode. |
| **Limitation in Standard Odoo** | Alternate/case barcodes would not resolve to the product. |
| **Customized Solution** | A **“Barcodes”** tab on each product registers many barcodes (each optionally tied to a pack size). Any registered barcode then finds the product throughout the system (sales, purchases, invoices, deliveries, receipts, inventory) and can be printed on labels. At the till, scanning any barcode adds the correct product; a **pack/case barcode** adds the pack quantity at pack price; an **ambiguous** barcode opens a *“Select the product”* picker. |
| **Configuration Options** | Company setting “Multi Barcode For Product”; per-barcode Package and “Used For” model; a barcode nomenclature rule (“QWIK Barcodes”) that can strip embedded price/weight digits. |
| **Business Rules** | Any registered barcode resolves to its product; a barcode tied to a packaging adds that pack quantity at pack pricing; the main product barcode auto-syncs into the list. |
| **Validation Rules** | Barcode is required on each line. **Duplicate barcodes are allowed by design** (the uniqueness guard is intentionally disabled) so one code can map to multiple products/packs — resolved by the “Select the product” picker. |
| **User Roles** | **Back-office/Inventory Manager/Admin** register barcodes; **Cashier** scans at the till. |
| **Output** | Correct product line (with pack qty/price where applicable); barcodes on the product’s Barcodes tab and on printed labels. |
| **Acceptance Criteria** | (1) Any registered barcode rings up the correct product. (2) A pack barcode adds the pack at pack price. (3) An ambiguous barcode shows the picker. |

---

#### 5.E.2 Barcode Stock-Count & Unknown-Barcode Product Creation

| Field | Detail |
|-------|--------|
| **Feature Name** | Camera/scanner-driven stock counting; POS “create product on unknown barcode”; product Reserved-quantity view |
| **Business Requirement** | Fast, mobile stock counts by scanning (including pack codes); the ability to onboard an unknown item on the spot at the till; visibility of reserved stock. |
| **Customized Solution** | On an inventory count session, **“Scan Barcode”** opens the device camera/scanner; each scan prompts a quantity (pre-filled with pack quantity for pack codes) and adds it to the count sheet (multiple matches show a checkbox picker). At the POS, an unrecognized barcode offers **“Create Product”** for that barcode. A **“Reserved”** quantity is surfaced on the product form. |
| **Business Rules** | Barcodes resolve via the multi-barcode table (with packaging), falling back to the plain product barcode; repeat scans accumulate; theoretical quantity is taken from stock at the session location. |
| **Validation Rules** | *“No products found for the scanned barcode.”* / *“Please enter a valid quantity.”* / *“Product not found — Do you want to add a new product for barcode …”* |
| **User Roles** | **Inventory/stock staff & Manager** (counting); **Cashier** (unknown-barcode create prompt). |
| **Output** | Counted lines on the inventory count session; a “Reserved” figure on the product form. |
| **Acceptance Criteria** | (1) Scanning during a count adds the right product/quantity. (2) An unknown barcode at POS offers product creation. |

---

#### 5.E.3 Barcode Restock / Reorder List

| Field | Detail |
|-------|--------|
| **Feature Name** | Barcode-driven Restock list |
| **Business Requirement** | Let staff walk the shelves/stockroom with a scanner and build a restock/reorder list quickly, rather than searching each product by hand. |
| **Customized Solution** | A barcode-scan button (on the Products view and a new **“Product Restock”** list). Scanning from the Restock list captures a quantity and creates an auto-numbered **draft** restock line (prefix “PR”); scanning from the Products view filters the list to the scanned item(s). A manager later marks lines **Done**. |
| **Business Rules** | Barcode resolves via the multi-barcode table or the product’s own barcode; each confirmed scan creates a dated, sequenced draft line; lines move Draft → Done manually. |
| **Validation Rules** | *“No products found for the scanned barcode.”* / *“Please provide a valid quantity for all selected products.”* / success *“Restock records created.”* |
| **User Roles** | **Stockroom/floor staff** (scanning); **Manager** (review & mark Done). |
| **Output** | Draft/Done restock records (product, quantity, date, sequence). |
| **Acceptance Criteria** | (1) Scanning creates a draft restock line with the entered quantity. (2) Manager can mark it Done. |

---

#### 5.E.4 Vendor-Name Product Search

| Field | Detail |
|-------|--------|
| **Feature Name** | Product search by Vendor / Supplier / Brand name |
| **Business Requirement** | Liquor inventory is commonly organized by distributor/brand; cashiers need to pull up everything from a given supplier quickly. |
| **Existing Odoo Behaviour** | POS search matches product name/reference/barcode, not the vendor. |
| **Customized Solution** | Extends POS search so typing a **vendor/brand name** returns all products supplied by that vendor (in addition to normal name matches); vendor matches are shown first. The product grid stays hidden until a search term is entered (faster, cleaner start screen). |
| **Business Rules** | Products expose their vendor list to the POS; search matches by product or by fuzzy vendor-name match, de-duplicated. |
| **User Roles** | **Cashier.** |
| **Impact** | Search/lookup enhancement only; no receipt/accounting/inventory impact. |
| **Acceptance Criteria** | (1) Typing a vendor name lists that vendor’s products. (2) The grid is empty until a term is typed. |

<div style="page-break-after: always;"></div>

---

### AREA F — ORDERS, CREDIT, RESERVATIONS & HOLDS

> **Business note.** Three distinct “hold it for later” mechanisms exist (5.F.2, 5.F.3, 5.F.4).
> They serve different needs but overlap; the store should choose a **primary** convention per
> scenario to avoid staff confusion (see Section 14 and Section 17).

---

#### 5.F.1 In-House / No-Charge (House Use) Orders

| Field | Detail |
|-------|--------|
| **Feature Name** | In-House Order (zero-value stock movement with reason) |
| **Business Requirement** | Record product that leaves stock but is **not sold for money** — staff/house use, tastings/samples, promotional giveaways, breakage/spillage, comped items — with a reason, kept separate from real sales. |
| **Existing Odoo Behaviour** | Standard POS has no zero-value “house use” state; staff would have to discount to zero and it would sit among normal orders. |
| **Customized Solution** | An **“In House”** button captures a free-text reason, **zeroes all line prices**, validates the order, and files it under a distinct **“In House”** status (draft → paid → done → in_house), with a backend filter to find them. |
| **User Flow** | Add products → tap **In House** → enter reason in the *“Enter The Comment”* popup → Confirm → prices zeroed, status set to In House, *“Order created successfully.”* |
| **Business Rules** | Works only on a draft order; all line prices forced to 0; settled against the “Cash” method at zero amount. The module also **hides the “Select Customer” button** on the POS screen. |
| **Validation Rules** | *“No products in the order. Please add at least one product.”* / *“No cash payment method found. Please configure a cash payment method.”* / *“The current order is finalized or not in draft state.”* |
| **Inventory Impact** | Products are drawn from stock via the normal picking flow — but at **zero value** (a stock write-off/comp record). |
| **Accounting Impact** | No revenue; no money collected. |
| **User Roles** | **Cashier** (button); **Manager/Admin** reviews via the In-House filter. |
| **Acceptance Criteria** | (1) In-House zeroes all prices and sets the In-House status. (2) The reason is stored and visible. (3) Stock is reduced. |

---

#### 5.F.2 Order On Account (Customer Credit / Pre-Order)

| Field | Detail |
|-------|--------|
| **Feature Name** | Order On Account — create/recall an unpaid account order |
| **Business Requirement** | Support account/tab customers and pre-orders — goods reserved on paper and paid for later — with a full order trail per customer. |
| **Existing Odoo Behaviour** | Standard POS expects payment to finalize; there is no native “park to a customer’s account as a sale order” flow from the payment screen. |
| **Customized Solution** | From the payment screen, **“on account”** creates/updates a **draft sale order (quotation)** for the selected customer (flagged “Created From POS”) with no payment taken. Later, an **“On Account”** button on the product screen lists those orders; the cashier selects one, enters the quantity to fulfil per line, and the products + customer load into a live POS order for normal payment. |
| **Business Rules** | Only positive-quantity lines are sent; an existing draft account order for that customer is merged rather than duplicated; only one operation at a time (cart must be clear to open the list). |
| **Validation Rules** | *“Negative Quantity is Not Allowed.”* / *“Please Add Some Order Lines.”* / *“Please select the Customer.”* / *“Process Only one operation at a time.”* |
| **Inventory Impact** | **None** at account-creation time (a draft quotation reserves no stock). Stock moves only when later recalled and paid. |
| **Accounting Impact** | No money collected when placed on account; revenue/payment occurs only on later fulfilment. |
| **User Roles** | **Cashier.** |
| **Output** | Confirmation popup with the Sale Order reference and a product/quantity table; the saved quotation is visible in the backend. |
| **Acceptance Criteria** | (1) “On account” creates a draft SO for the customer. (2) The order can be recalled and fulfilled with chosen quantities. (3) No stock/payment occurs until fulfilment. |

---

#### 5.F.3 Order Reservation (Cart-Level Stock Hold)

| Field | Detail |
|-------|--------|
| **Feature Name** | Reserve Order — hold the whole cart’s stock for later fulfilment |
| **Business Requirement** | When a customer wants specific bottles/cases **set aside** for later pickup, the store must actually **lock that inventory** so it can’t be sold to anyone else. |
| **Existing Odoo Behaviour** | Standard POS does not reserve stock for an unpaid parked order. |
| **Customized Solution** | A **“Reserve Order”** button saves the order, marks it **Reserved**, and generates confirmed/assigned stock moves into a virtual holding location (a genuine stock hold). A **“Refresh”** button reloads the POS screen. On later payment (or In-House), the reservation moves are cancelled and the normal customer picking is created; cancelling a reserved order returns the stock. |
| **Business Rules** | Reserving = Reserved flag + stock moves that make the held quantity unavailable until fulfilled or cancelled. |
| **Validation Rules** | *“No active order found.”* / *“No products in the order.”* / success *“Order reserved successfully.”* |
| **Inventory Impact** | **Genuinely reserves inventory** — held quantities are unavailable to other sales. |
| **Accounting Impact** | No payment at reservation; revenue recognized on later payment. |
| **User Roles** | **Cashier** (button); Inventory/Manager can see reserved orders/moves. |
| **Acceptance Criteria** | (1) Reserve Order marks the order Reserved and reduces availability. (2) Payment releases the hold and creates the delivery. (3) Cancellation returns the stock. |

---

#### 5.F.4 Product Reserve / Unreserve (Per-Product Customer Hold)

| Field | Detail |
|-------|--------|
| **Feature Name** | Reserve / Unreserve a quantity of a product for a named customer |
| **Business Requirement** | Handle “hold X bottles of this for customer Y” requests that are **not** tied to a cart or order, with a per-customer hold ledger that lowers availability so held stock is not oversold. |
| **Customized Solution** | **“Reserve Product”** lets the cashier pick a customer and a product and enter a hold quantity — the hold is recorded and available stock drops. **“Unreserved Product”** shows the holds table (customer, product, qty, dates), where quantities can be edited and released (**“Apply All”**), returning stock to availability. Holds are visible on the product form. |
| **Business Rules** | A reserve creates a hold record and a “POS Reserve Qty” on the product and decreases available stock at the location; unreserving reverses it. The reserve dialog lists only goods/consumable products. |
| **Validation Rules** | *“Quantity cannot be less than 0.”* / editing above the reserved quantity → *“Some entries have invalid quantities. Please fix them before proceeding.”* Success toasts on reserve/unreserve. |
| **Inventory Impact** | Direct stock adjustment — reserving lowers available on-hand; unreserving restores it; a “POS Reserve Qty” is tracked per product. |
| **Accounting Impact** | None (inventory hold only; no sale/payment). |
| **User Roles** | **Cashier** (reserve/unreserve); **Manager/Admin** reviews holds on the product. |
| **Acceptance Criteria** | (1) Reserving reduces available stock and records the hold. (2) Unreserving returns the stock. (3) Over-release is blocked. |

---

#### 5.F.5 eWallet (Store-Credit) Redemption on Zero-Total Orders

| Field | Detail |
|-------|--------|
| **Feature Name** | eWallet redemption fix for zero-total orders |
| **Business Requirement** | Customers holding store credit / eWallet balances (e.g. from returns or gift value) must be able to redeem that credit reliably, including when the order total has already reached zero. |
| **Existing Odoo Behaviour** | Standard loyalty can suppress redemption when the running total hits zero and may offer unrelated discounts on a zero-total order. |
| **Customized Solution** | On a zero-total order, non-eWallet discount rewards are excluded from the claimable list, and eWallet (and gift-card) redemption falls back to the customer’s **actual eWallet balance** so the credit still pays out. |
| **Business Rules** | (1) Zero total → non-eWallet discount rewards hidden. (2) eWallet redeemable amount = customer’s real eWallet point balance when nothing is otherwise discountable. |
| **User Roles** | **Cashier** (applies at checkout); **Admin** sets up eWallet/loyalty programs. |
| **Impact** | Ensures store credit draws down correctly; no new inventory/accounting entities. |
| **Dependencies** | Standard Loyalty / eWallet (pos_loyalty). |
| **Acceptance Criteria** | (1) eWallet credit can be applied on a zero-total order. (2) Unrelated discounts are not offered on a zero-total order. |

---

#### 5.F.6 Active / Inactive Order Management + Unique Order Number

| Field | Detail |
|-------|--------|
| **Feature Name** | Inactive/Active order archiving, non-cash warning, unique order number |
| **Business Requirement** | Keep the main POS order list clean by moving special/erroneous orders into a separate list without deleting them, flag non-cash orders for attention, and give every transaction a distinct reference. |
| **Customized Solution** | In the backend order list, **“Inactive Order”** moves an order into a separate **“InActive Orders”** view (admin-only); **“active Order”** moves it back. Marking a **non-cash** order inactive shows a warning. Every POS order also gets a **“ORDER-##########”** number (10 random digits) assigned automatically. |
| **Business Rules** | Inactive/active actions and the menu are restricted to administrators; the unique number is auto-assigned on creation. |
| **Validation Rules** | Non-cash inactive warning → *“This order is not paid in Cash!!!!”* |
| **User Roles** | **Administrator/Manager** (backend only). |
| **Impact** | Organizational/flagging tool; no ledger or inventory impact. |
| **Acceptance Criteria** | (1) Orders can be moved Inactive/Active by an admin. (2) A unique ORDER- number is assigned. (3) Non-cash orders trigger the warning. |

---

#### 5.F.7 Reprint Receipt

| Field | Detail |
|-------|--------|
| **Feature Name** | Reprint Receipt (duplicate of a prior receipt) |
| **Business Requirement** | Customers routinely need a duplicate receipt (lost slip, expense records, returns) without re-ringing the order. |
| **Existing Odoo Behaviour** | Reprinting is possible via the orders screen but is not surfaced as a one-tap action. |
| **Customized Solution** | A dedicated **“Reprint Receipt”** button opens the paid-orders screen filtered to synced orders; the cashier searches and reprints an **exact duplicate** using the standard print. No new order is created. |
| **Business Rules** | The button appears only when the per-POS “Reprint Receipt” setting is enabled (on by default); the duplicate matches the original format; multiple reprints allowed. |
| **User Roles** | **Cashier**; **Manager/Admin** enables it. |
| **Impact** | No inventory/accounting impact — reprint only. |
| **Acceptance Criteria** | (1) Any prior receipt can be reprinted exactly. (2) No order/payment data changes. |

---

#### 5.F.8 Searchable Coupon Picker

| Field | Detail |
|-------|--------|
| **Feature Name** | Coupon search & one-click apply in the POS code popup |
| **Business Requirement** | Cashiers need to find and apply the right coupon quickly at the register without knowing exact codes. |
| **Customized Solution** | Adds a live **“Search Coupons…”** box and a results table (Coupon Code / Program / **Apply**) to the discount/gift-card code popup; tapping **Apply** fills and applies the code. |
| **Business Rules** | Lists only coupons from a “coupons”-type program that still have redeemable points; exact matches prioritized, otherwise fuzzy search. |
| **User Roles** | **Cashier.** |
| **Dependencies** | Standard Loyalty/Coupons (pos_loyalty). |
| **Acceptance Criteria** | (1) Searching lists matching coupons. (2) Apply fills and applies the code. |

<div style="page-break-after: always;"></div>

---

### AREA G — CASH MANAGEMENT

---

#### 5.G.1 Cash In / Cash Out with Drawer Threshold Control

| Field | Detail |
|-------|--------|
| **Feature Name** | POS Cash In / Cash Out (petty cash + drawer threshold) |
| **Business Requirement** | A high-cash liquor business needs to pay out cash for expenses, add change floats, keep the drawer below a safe limit, and maintain an auditable cash trail per cashier and session. |
| **Existing Odoo Behaviour** | Standard POS has a basic cash in/out; it lacks a reason-logged slip, a printable date-range statement, and a configurable drawer threshold/withdrawal limit. |
| **Customized Solution** | **“Put Money In”** and **“Take Money Out”** capture an **Amount** and **Reason**, post to the session’s cash journal, and print a signed cash slip. A **“Cash In-Out Statement”** prints a date-range summary per cashier (credit/debit totals). A **“Cash Drawer Alert”** warns when the drawer exceeds a configured threshold and prompts a cash drop. |
| **Configuration Options** | POS settings: “Do Cash In Out From POS”, “Print Statement Receipt”, “Cash Threshold” (alert trigger), “Cash Withdraw” (max single withdrawal). Threshold/withdraw appear when “Set Maximum Difference” is on. |
| **Input Fields** | Amount, Reason; Statement: Cashier, Start/End dates. |
| **Business Rules** | Cash In = credit entry; Cash Out = debit entry (both flagged and posted to the cash journal). The alert fires only when total paid exceeds the threshold (>0). A post-alert withdrawal cannot exceed the computed excess nor the configured withdraw limit. Requires a cash register on the session. |
| **Validation Rules** | *“Please enter amount In the Format of Number!”* / *“Please enter reason.”* / *“Please select start date and End Date.”* / *“Enter Amount should not more than Withdrawal amount.”* / *“There is no cash register for this PoS Session.”* Alert body: *“Cash Box amount is [X], Maximum Amount is [Y]. Please put [Z] in Safe box.”* |
| **User Roles** | **Cashier** (day-to-day moves); **Manager** (thresholds/limits, deletions, statement audit). POS Managers can delete cash-in-out records; POS Users cannot. |
| **Output** | Signed cash slip (company, cashier, operation, purpose, amount) and a statement table (Date/Reason/Credit/Debit + totals). |
| **Accounting Impact** | Movements post to the session cash journal and appear in reconciliation. |
| **Acceptance Criteria** | (1) Cash in/out posts with a reason and prints a slip. (2) The threshold alert fires and limits the withdrawal. (3) The statement totals credits/debits for the chosen cashier and dates. |

---

#### 5.G.2 One-Click Open Cash Drawer (Counter-PC Agent)

| Field | Detail |
|-------|--------|
| **Feature Name** | Open Cash Drawer (paperless, via a per-counter agent) |
| **Business Requirement** | Cashiers must open the drawer for change/reconciliation without ringing a sale. Because the POS runs in the cloud but the drawer is at the counter, the server cannot reach the hardware directly. |
| **Existing Odoo Behaviour** | Standard drawer opening relies on IoT Box hardware or printing a no-sale slip. |
| **Limitation in Standard Odoo** | In a cloud/multi-store setup with no IoT Box, there is no clean, paperless way to pop the drawer. |
| **Customized Solution** | An **“Open Cash Drawer”** button talks to a small **cash-drawer agent** on the cashier’s own PC (localhost), which sends the electronic “kick” to the USB receipt printer — **no receipt, no paper**. It can also auto-open on Cash payment. If the agent is not running, the cashier sees a friendly notice with a one-click installer link (the agent auto-starts at login). |
| **Configuration Options** | POS settings / Connected Devices: “Open Cash Drawer Button”, “Cash Drawer Agent URL” (optional; blank = local agent), “Auto-open Drawer on Cash Payment”. |
| **Business Rules** | Button/auto-open appear only when enabled; auto-open triggers only for cash-type methods; a custom URL must point at localhost or it is ignored; the operation never blocks the cashier (failure is a non-blocking notice). |
| **Validation Rules** | Success: *“Cash drawer opened.”* Failure: *“Cash drawer agent not running on this PC. Set it up once to enable the drawer …”* with a **“Set up cash drawer”** button. |
| **User Roles** | **Cashier** (button); **Manager/Admin** (enable/auto-open). |
| **Output** | Physical drawer opens; **nothing is printed** (deliberately paperless). |
| **Assumptions** | Each counter PC runs the agent (Windows); the receipt printer supports a drawer kick. |
| **Acceptance Criteria** | (1) The button opens the drawer with no printout. (2) Auto-open works on Cash payment when enabled. (3) A missing agent shows the setup notice, not an error. |

<div style="page-break-after: always;"></div>

---

### AREA H — RECEIPTS & PRINTING

---

#### 5.H.1 Direct Desktop & POS Printing (Omni Print)

| Field | Detail |
|-------|--------|
| **Feature Name** | Omni Print — direct printing to the counter/office printer (backend + POS) |
| **Business Requirement** | Reliable, fast printing of receipts and invoices to the counter printer in a cloud POS **without** IoT Box hardware, plus drawer control. |
| **Existing Odoo Behaviour** | Cloud Odoo cannot reach a local printer directly; documents are downloaded and printed manually, or require an IoT Box. |
| **Customized Solution** | A small local **print bridge** on the PC receives PDFs/reports and prints them directly. In the **backend**, reports/invoices route to the bridge (a tray icon shows Online/Offline/Unknown; falls back to a normal download on failure). In the **POS**, receipts and invoices print straight to the counter printer, and the same bridge can open the cash drawer. |
| **Configuration Options** | POS settings: “Use Omni Print” (auto-disabled if an IoT Box/other devices are configured) and “Cash Drawer / Open Cash Drawer”. Backend config lives in the desktop bridge app. |
| **Business Rules** | Only PDF and text/label report types are intercepted; others download normally. When a PosBox/other device is configured, Omni Print is turned off automatically. The POS drawer flag binds to the Omni Print drawer setting. |
| **Validation Rules** | *“Document sent to printer”* / *“Multiple documents downloaded as ZIP”* / *“Failed to process document”* / printer-failure dialog *“…it wasn't able to print.”* / *“Unable to connect to the Omni Print…”* |
| **User Roles** | **Cashier** (POS prints); **Back-office/Manager** (backend prints). |
| **Output** | Rendered receipt/invoice on the local printer; drawer opened if enabled. |
| **Acceptance Criteria** | (1) A POS receipt prints to the counter printer via the bridge. (2) Backend invoices print or fall back to download. (3) The tray status reflects the bridge state. |

---

#### 5.H.2 Custom Branded Receipt Layout

| Field | Detail |
|-------|--------|
| **Feature Name** | Custom POS receipt layout |
| **Business Requirement** | A branded, compact thermal receipt tailored to the store (net payable, discounts, token number, and a barcode for order lookup) instead of the generic Odoo receipt. |
| **Customized Solution** | Replaces the standard receipt with a custom layout: store logo/name/mobile; an itemized table (Items / Qty / Price / Amount); Subtotal, per-tax lines, Discount, bold **Net Payable**; payment lines, Total Paid and Change; cashier name; a scannable **order barcode** with the order number; a **Token No.**; and a custom footer. Default date/time and Odoo’s order widget are hidden. |
| **Business Rules** | Lines whose product is named “Discount” are excluded from the item table; quantities show as whole numbers; a designated discount product is treated as a global discount; tax-included vs tax-excluded totals are detected to decide the breakdown shown. |
| **User Roles** | **Cashier** (output only); layout is an admin/developer customization. |
| **Output** | The branded receipt described above. |
| **Assumptions** | Footer text and the branding elements are fixed in the template; changes are a configuration/development task. |
| **Acceptance Criteria** | (1) The receipt shows the branded layout with Net Payable, token and order barcode. (2) Discount handling matches store practice. |

<div style="page-break-after: always;"></div>

---

### AREA I — ACCESS CONTROL, LOGIN & TILL UX

---

#### 5.I.1 Restricted “Normal User” Role

| Field | Detail |
|-------|--------|
| **Feature Name** | “Normal User” locked-down role for store clerks |
| **Business Requirement** | Store clerks should run the register, maintain the product catalogue, and receive stock via purchase orders — but must **not** see or touch accounting, company settings, or other back-office apps. |
| **Existing Odoo Behaviour** | Standard POS User/Manager groups still expose other installed apps in the menu. |
| **Limitation in Standard Odoo** | No single, simple role that hides everything except POS, product maintenance and purchasing. |
| **Customized Solution** | A single **“Normal User”** role. A non-admin user with this role sees only **Point of Sale**, a custom **Product Master**, and **Purchase** (plus the app-switcher home). Everything else (Sales, Inventory, Accounting, Discuss, Calendar, Settings, and anything installed later) is hidden. The role also provides a **simplified product form**, a **“Quick Add Product”** tool on purchase orders, and a **Sessions** menu so clerks can open/close sessions. |
| **Configuration Options** | Assign/unassign the “Normal User” role per user (under a “POS Access” category). |
| **Business Rules** | The restriction applies **only** to non-admin users holding the role; admins and other roles are unaffected. The app-switcher home root is deliberately kept visible (hiding it would break navigation) but adds no extra app card. Quick-Add marks a new product Sellable/Purchasable/Available-in-POS and can link the PO’s vendor. |
| **Validation Rules** | Quick Add without a saved PO → *“Please save the purchase order before adding a new product.”* |
| **User Permissions (whitelist)** | Allowed roots: **Point of Sale**, **Purchase**, **Product Master**, and the app-switcher home. Implied access: internal user, POS User, Purchase User, Product Manager (create/edit products & categories), Product Variant management. A **Sessions** menu (normally manager-only) is exposed to this role. |
| **User Roles** | **Restricted store clerk** uses the limited menus; **Admin/Manager** assigns the role and keeps full access. |
| **Acceptance Criteria** | (1) A Normal User sees only the three allowed apps + home. (2) They can maintain products and receive POs. (3) Admins are never locked out even if they hold the role. |

---

#### 5.I.2 Direct POS Login

| Field | Detail |
|-------|--------|
| **Feature Name** | Direct POS login (auto-redirect cashier into the POS) |
| **Business Requirement** | Cashiers should never see the Odoo backend; the register should behave like a dedicated POS terminal. |
| **Existing Odoo Behaviour** | After login, users land in the backend and must navigate to the POS. |
| **Customized Solution** | On login, a cashier with an assigned POS is taken **straight to their POS screen** (a new session opens or an existing one resumes). On closing the POS, a cashier with an assigned POS is logged out; other users return to the POS menu. Each user is linked to a specific POS on their record. |
| **Business Rules** | Only internal users with an assigned POS are auto-redirected; users with no assigned POS log in normally. |
| **Validation Rules** | If that POS session is already open under another user → *“Another session is already opened for this point of sale!”* |
| **User Roles** | **Cashier** (auto-redirect); **Manager/Admin** assigns the POS per user. |
| **Acceptance Criteria** | (1) A cashier with an assigned POS lands directly in the POS. (2) Closing the POS logs them out. (3) A conflicting open session is reported. |

---

#### 5.I.3 Quick Line Editing (± Quantity, Clear)

| Field | Detail |
|-------|--------|
| **Feature Name** | One-tap ± quantity buttons per order line (and quick clear) |
| **Business Requirement** | Faster corrections at a busy register than using the numeric keypad. |
| **Customized Solution** | Each order line gets green **“+”** and red **“−”** buttons to change quantity by one (the line stays selected). *(A “Clear All” whole-cart button also exists in the module but is currently disabled in the build; only the ± buttons are active.)* |
| **Business Rules** | “+” increases the selected line by 1; “−” decreases by 1. |
| **Validation Rules** | (Clear-All, when enabled) confirm *“Are you sure you want to delete all orders from the cart?”*; empty cart → *“No Items to remove.”* |
| **User Roles** | **Cashier.** |
| **Acceptance Criteria** | (1) ± buttons adjust the selected line’s quantity by one. |

---

#### 5.I.4 Daily Sales Report Button

| Field | Detail |
|-------|--------|
| **Feature Name** | “Daily Sales Report” button on the POS Actions |
| **Business Requirement** | Quick end-of-shift / mid-day sales totals for the cashier or manager directly at the register. |
| **Customized Solution** | A **“Daily Sales Report”** button on the product-screen Actions prints the current session’s Z/shift report (reusing the installed session-report engine) without leaving the order screen. |
| **Business Rules** | Prints the current open session’s report in the format configured by the report engine (PDF / receipt / both). |
| **Validation Rules** | If the underlying report module is unavailable → *“The Shift / Z-Report module is not available.”* |
| **User Roles** | **Cashier and Manager.** |
| **Operational Note** | The Daily-Sale “Connection Lost” issue was resolved by pointing the report at the internal container port (8071). |
| **Acceptance Criteria** | (1) The button prints the current session’s sales report. |

<div style="page-break-after: always;"></div>

---

## 6. Complete POS Workflow (End-to-End)

This section merges all customizations into a single end-to-end business process. **Standard**
steps are shown in plain text; **[C]** marks a customized step.

### 6.1 End-to-End Flow

The complete process is shown in three stages — **Figure 4a** (session open & sale build),
**Figure 4b** (cart, discounts & checkout routing), and **Figure 4c** (payment, fulfilment &
reconciliation). **[C]** in a node marks a customized step.

**Figure 4a — Session Open & Sale Build**

```mermaid
flowchart TD
    L[POS Login - direct to POS C] --> S[Open Session] --> OC[Opening Cash Count]
    OC --> BAN[Age-cutoff banner visible C] --> PS[Product Search - name / vendor C]
    PS --> SCAN[Barcode Scan - multi-barcode C] --> PKG{Product has packaging?}
    PKG -- Yes --> CASE[Select Unit or Case price C] --> CUST[Customer Selection - optional]
    PKG -- No --> CUST
    CUST --> AGE[Optional: Check Age via licence C] --> NEXT[Continue to Figure 4b]
```

**Figure 4b — Cart, Discounts & Checkout Routing**

```mermaid
flowchart TD
    CART[Cart Management - +/- lines C] --> DISC[Discount - limit enforced on SO C]
    DISC --> OFF[Offers / Bundles C] --> COUP[Coupons - searchable picker C]
    COUP --> TAX[Taxes applied] --> ROUTE{Checkout route}
    ROUTE -- Pay now --> PAY[Payment - see Figure 4c]
    ROUTE -- On account --> ACC[Create account order C]
    ROUTE -- Reserve --> RES[Reserve stock C]
    ROUTE -- House use --> INH[In-House zero-value C]
```

**Figure 4c — Payment, Fulfilment & Reconciliation**

```mermaid
flowchart TD
    PAY[Payment] --> CARDQ{Card payment?}
    CARDQ -- Yes --> SUR[Card surcharge added C] --> TERM[Valor / PAX terminal C] --> INV[Optional Invoice]
    CARDQ -- No --> CASHP[Cash / other tender] --> DRAW[Open drawer via agent C] --> INV
    INV --> RCPT[Branded receipt + reprint C] --> STK[Stock update - bundle components C]
    STK --> ACCT[Accounting entry incl. surcharge C] --> CIO[Cash In/Out & threshold C]
    CIO --> CLOSE[Session Closing] --> RECON[Cash Reconciliation + Z-Report C]
```

### 6.2 Step-by-Step Narrative

| # | Step | Standard vs Custom | What Happens |
|---|------|--------------------|--------------|
| 1 | **POS Login** | **[C]** | Cashier logs in and is taken **directly to the assigned POS** (5.I.2). |
| 2 | **Session Opening** | Standard | A POS session opens for the till. |
| 3 | **Cash Opening** | Standard | Opening float is counted and recorded. |
| 4 | **Compliance context** | **[C]** | The **alcohol/tobacco age-cutoff banner** is visible throughout (5.A.1). |
| 5 | **Product Search** | **[C]** | Search by name **or vendor/brand**; grid appears once a term is typed (5.E.4). |
| 6 | **Barcode Scanning** | **[C]** | Any of a product’s **multiple barcodes** resolves it; pack barcodes add a pack at pack price (5.E.1). |
| 7 | **Unit vs Case** | **[C]** | For packaged products, the cashier chooses **Default (unit)** or a **case** price (5.C.1). |
| 8 | **Customer Selection** | Standard/**[C]** | Optional customer; hidden for In-House orders (5.F.1). |
| 9 | **Age Check** | **[C]** | Optional **licence scan** age check — advisory only (5.A.2). |
| 10 | **Cart Management** | **[C]** | Adjust quantities with **± buttons**; void item/sales with audit (5.I.3, 5.C.1). |
| 11 | **Discount** | **[C]** | Discount ceilings enforced (on Sales orders) (5.C.4). |
| 12 | **Offers / Bundles** | **[C]** | **Combo packs** ring as one line, deduct components (5.D.1). |
| 13 | **Coupons** | **[C]** | **Searchable coupon picker** applies codes (5.F.8). |
| 14 | **Taxes** | Standard | Configured taxes apply. |
| 15 | **Checkout route** | **[C]** | Pay now, **On Account**, **Reserve**, or **In-House** (5.F.1–5.F.4). |
| 16 | **Payment** | **[C]** | Card methods add a **surcharge** and drive **Valor/PAX** terminals; **eWallet** redeems on zero-total (5.B, 5.F.5). |
| 17 | **Cash Drawer** | **[C]** | Drawer opens via the **counter-PC agent** (5.G.2). |
| 18 | **Invoice** | Standard/**[C]** | Optional invoice; bundle components optionally itemized (5.D.2). |
| 19 | **Receipt** | **[C]** | **Branded receipt** with card EMV block, token, order barcode (5.H.2, 5.B). |
| 20 | **Reprint** | **[C]** | One-tap **reprint** of any prior receipt (5.F.7). |
| 21 | **Stock Update** | **[C]** | Stock reduces; **bundles deduct components**; reservations release (5.D.1, 5.F.3). |
| 22 | **Accounting Entry** | **[C]** | Journal entries post, including **card surcharge** revenue (5.B.3). |
| 23 | **Cash In/Out** | **[C]** | Mid-session cash moves and **threshold drops** (5.G.1). |
| 24 | **Session Closing** | Standard | Session closes with a closing count. |
| 25 | **Cash Reconciliation** | **[C]** | Reconcile cash; print **Z / Daily Sales report** (5.I.4, Section 11). |

<div style="page-break-after: always;"></div>

---

## 7. Module-wise Functional Details (Summary Matrix)

### 7.1 Custom & Store-Specific Functional Modules

| Functional Module | FRD Ref | What it Delivers |
|-------------------|---------|------------------|
| Age-cutoff banner | 5.A.1 | Alcohol/tobacco “born on or before” dates on screen |
| Licence age check | 5.A.2 | Scan-a-licence advisory age verification |
| Customer birthdate/age | 5.A.3 | Back-office DOB + auto age |
| Valor Paytech | 5.B.1 | Integrated Valor card payments (credit/debit/EBT/gift, tips, void, refund, batch) |
| PAX terminal | 5.B.2 | Alternative integrated card terminal |
| Card surcharge / dual pricing | 5.B.3 | Cash vs card price + card fee recovery |
| Case/Pack pricing + Void | 5.C.1 | Unit or case pricing; auditable voids |
| Package “Show in POS” | 5.C.2 | Curate which packages appear at the till |
| Per-product pricelist | 5.C.3 | Set tiered prices from the product form |
| Max discount limit | 5.C.4 | Discount ceiling per product/category |
| Combo bundles | 5.D.1 | Multi-component single-SKU sale |
| Advanced bundle controls | 5.D.2 | Invoice/stock options for bundles |
| Multi-barcode | 5.E.1 | Many barcodes per product, till + back office |
| Barcode stock count | 5.E.2 | Scanner-driven counts; create-on-unknown-barcode |
| Barcode restock | 5.E.3 | Scanner-built reorder list |
| Vendor-name search | 5.E.4 | Search products by supplier/brand |
| In-House orders | 5.F.1 | Zero-value house-use records |
| On-account orders | 5.F.2 | Credit/pre-order via draft sale order |
| Order reservation | 5.F.3 | Cart-level stock hold |
| Product reserve/unreserve | 5.F.4 | Per-product customer hold ledger |
| eWallet zero-total redeem | 5.F.5 | Store-credit redemption on zero total |
| Active/Inactive orders | 5.F.6 | Archive orders; unique order number |
| Reprint receipt | 5.F.7 | Duplicate receipt |
| Coupon picker | 5.F.8 | Searchable coupon apply |
| Cash In/Out + threshold | 5.G.1 | Petty cash + drawer drop control |
| Open cash drawer | 5.G.2 | Paperless drawer kick via agent |
| Omni Print | 5.H.1 | Direct desktop/POS printing |
| Custom receipt | 5.H.2 | Branded thermal receipt |
| Normal User role | 5.I.1 | Locked-down clerk access |
| Direct POS login | 5.I.2 | Auto-redirect to POS |
| Quick line edit | 5.I.3 | ± quantity buttons |
| Daily Sales button | 5.I.4 | One-tap session report |

### 7.2 Supporting Third-Party & Administration Modules (Part of the Solution)

| Area | Capability |
|------|------------|
| **Reporting** | Advanced POS reports, All-in-one report generator, Z-report/closed-session reports, POS base reports (item/hourly/void), FSN inventory movement, top sale/purchase, dashboards & data analytics |
| **Purchasing & costing** | Last-purchase-price costing, purchase & sale price history, PO duplication, no-RFQ purchasing, vendor product list, POS cost-price display/validation |
| **Inventory** | Multi-user stock count / stock take, product stock details, internal-to-POS category management |
| **Administration** | Database backup to S3, user activity audit, login/IP tracking, OEM/branding & tweaks, PostgreSQL query tool, POS data import, shift/roster management |
| **UX / performance** | POS fast loading, POS theme, keyboard shortcuts, PWA icon, favicon, chatter position, hide-branding assets |

<div style="page-break-after: always;"></div>

---

## 8. Business Rules

The consolidated business rules governing the customized solution.

| # | Business Rule | Area |
|---|---------------|------|
| BR-01 | The **age-cutoff banner** displays “born on or before” dates computed from a configurable minimum age (default 21y), refreshed daily. | Compliance |
| BR-02 | The **licence age check is advisory** — it never blocks a sale; enforcement is a manual cashier responsibility. | Compliance |
| BR-03 | A **customer is optional** for a normal sale; the customer selector is **hidden** for In-House orders. | Orders |
| BR-04 | Each **card payment method maps to exactly one tender type**; sale vs refund is determined by amount sign. | Payments |
| BR-05 | **Refund/void** are permitted only on **approved** card transactions with a valid terminal transaction ID. | Payments |
| BR-06 | **Direct-connected terminals** (Local TCP/USB) cannot be cancelled/voided remotely; use the terminal keypad. | Payments |
| BR-07 | **Card surcharge** applies only to **bank-journal** payment methods and posts via a **tax-free** charge product. | Pricing |
| BR-08 | The **same surcharge method cannot be added twice** to one order. | Pricing |
| BR-09 | Only **packages priced > 0** and flagged **“Show in POS”** appear in the case/pack popup. | Pricing |
| BR-10 | Selecting a **case** sets line qty = pack size and unit price = case price ÷ pack size (exact subtotal). | Pricing |
| BR-11 | Switching a line between unit and case requires **removing and re-adding** the product. | Pricing |
| BR-12 | **Maximum discount** = product limit, else category limit; exceeded only by users flagged “Allow Discount Over Limit” (enforced on **Sales orders**). | Pricing |
| BR-13 | A **combo pack** sells as one line but **deducts component stock**; availability = the limiting component. | Bundles |
| BR-14 | **Combo packs cannot have variants**; component quantity must be ≥ 1. | Bundles |
| BR-15 | **Any registered barcode** resolves to its product; **duplicate barcodes are allowed** and resolved via a picker. | Barcode |
| BR-16 | A **pack/case barcode** adds the pack quantity at pack price. | Barcode |
| BR-17 | **In-House** orders zero all prices, require a reason, and file under the “In House” status. | Orders |
| BR-18 | **On-account** orders create a draft sale order with **no stock hold and no payment** until fulfilment. | Credit |
| BR-19 | **Order reservation** creates a genuine **stock hold**; released on payment or cancellation. | Reservations |
| BR-20 | **Product reserve** directly lowers available stock; over-release is blocked. | Reservations |
| BR-21 | **eWallet** credit can be redeemed on **zero-total** orders; unrelated discounts are hidden there. | Credit |
| BR-22 | Every POS order receives a unique **ORDER-##########** number; **inactive** archiving is admin-only. | Orders |
| BR-23 | Marking a **non-cash** order inactive raises a warning. | Orders |
| BR-24 | **Cash In = credit, Cash Out = debit**, both posted to the session cash journal with a reason. | Cash |
| BR-25 | A **drawer threshold** alert prompts a cash drop; a post-alert withdrawal cannot exceed the excess or the withdraw limit. | Cash |
| BR-26 | The **drawer opens paperlessly** via the counter-PC agent; failure is non-blocking. | Cash |
| BR-27 | **Omni Print is auto-disabled** when an IoT Box / other devices are configured. | Printing |
| BR-28 | A **“Normal User”** sees only Point of Sale, Product Master and Purchase (plus home); admins are never restricted. | Access |
| BR-29 | A cashier with an **assigned POS** is auto-redirected to the POS and logged out on close. | Access |
| BR-30 | Only **one open session per point of sale** is allowed at a time. | Sessions |

<div style="page-break-after: always;"></div>

---

## 9. Validation Rules

Key validations enforced by the customized solution (indicative user-facing messages).

| # | Validation | Trigger | Message / Behaviour |
|---|------------|---------|---------------------|
| V-01 | Licence field required | Age check with empty box | “Please enter Driving Licence.” |
| V-02 | Terminal EPI format | Saving a Valor terminal | EPI must be 10 digits starting with “2”; must be unique per company |
| V-03 | Terminal credentials/IP | Missing config | Blocks with a clear message (set IP or credentials) |
| V-04 | Refund/void eligibility | Non-approved / missing txn id | “Only approved transactions can be refunded/voided.” |
| V-05 | Surcharge product tax-free | Charge product has taxes | “Add Product without taxes. !!!” |
| V-06 | Duplicate surcharge method | Adding it twice | “Payment method is already added.” |
| V-07 | Discount ceiling | Over-limit discount (non-exempt) | “You are not allowed to apply discount more than <limit>% …” |
| V-08 | Bundle component qty | Component qty < 1 | “Product Quantity must be 1 or greater than one.” |
| V-09 | Pack product stock edit | Editing pack on-hand | “Can not update the quantity for pack product.” |
| V-10 | Empty cart (In-House / On-account / Reserve) | No lines | “No products in the order…” / “Please Add Some Order Lines.” |
| V-11 | Customer required (On-account) | No customer | “Please select the Customer.” |
| V-12 | Non-positive / negative qty | On-account fulfilment | “Negative Quantity is Not Allowed.” |
| V-13 | Single operation at a time | Opening a list with a live cart | “Process Only one operation at a time.” |
| V-14 | Over-release (product hold) | Unreserve > reserved | “Some entries have invalid quantities…” |
| V-15 | Cash amount format | Non-numeric cash in/out | “Please enter amount In the Format of Number!” |
| V-16 | Cash reason required | Blank reason | “Please enter reason.” |
| V-17 | Withdrawal limit | Over-excess / over-limit cash out | “Enter Amount should not more than Withdrawal amount.” |
| V-18 | Cash register present | No cash register on session | “There is no cash register for this PoS Session.” |
| V-19 | Session conflict (login) | POS already open elsewhere | “Another session is already opened for this point of sale!” |
| V-20 | Quick-Add needs saved PO | Adding product on unsaved PO | “Please save the purchase order before adding a new product.” |
| V-21 | Unknown barcode | Scanned code not found | Offer “Create Product for barcode …” (POS) / “No products found…” (count/restock) |
| V-22 | Report dependency | Daily Sales with missing engine | “The Shift / Z-Report module is not available.” |

> **General validations inherited from standard Odoo** also apply: required fields on
> customer/product/payment records, closed-session restriction (no new orders on a closed
> session), stock availability at delivery, and journal/payment configuration checks.

<div style="page-break-after: always;"></div>

---

## 10. User Roles & Permission Matrix

### 10.1 Role Definitions

| Role | Description |
|------|-------------|
| **Cashier (POS User)** | Operates the till: sells, takes payments, cash in/out, opens drawer, reserves/holds, prints/reprints. |
| **Store Manager (POS Manager)** | All cashier abilities plus session control, thresholds/limits, voids review, settlement, reports, deletions. |
| **Administrator** | Full configuration: credentials, terminals, pricing, roles, order archiving, backups. |
| **Inventory User** | Stock counts, restock lists, product holds review, inventory reports. |
| **Finance User** | Journals, invoices, accounting reconciliation, cost/price history, surcharge postings. |
| **Normal User (restricted clerk)** | Locked-down: only Point of Sale, Product Master, Purchase (custom role, 5.I.1). |

### 10.2 Permission Matrix

| Capability | Cashier | Manager | Admin | Inventory | Finance | Normal User |
|------------|:------:|:------:|:----:|:--------:|:------:|:----------:|
| Open/close own session | ✔ | ✔ | ✔ | – | – | ✔ |
| Sell & take payment | ✔ | ✔ | ✔ | – | – | ✔ |
| Card terminal sale/refund | ✔ | ✔ | ✔ | – | – | ✔ |
| Configure terminals/credentials | – | – | ✔ | – | – | – |
| Cash In / Cash Out | ✔ | ✔ | ✔ | – | – | ✔ |
| Delete cash-in-out record | – | ✔ | ✔ | – | – | – |
| Open cash drawer | ✔ | ✔ | ✔ | – | – | ✔ |
| Apply discount within limit | ✔ | ✔ | ✔ | – | – | ✔ |
| Exceed discount limit | – | ✔* | ✔ | – | – | – |
| Case/pack pricing at till | ✔ | ✔ | ✔ | – | – | ✔ |
| Configure packaging/pricelists | – | ✔ | ✔ | – | – | ✔ (product) |
| In-House / Reserve / On-account | ✔ | ✔ | ✔ | – | – | ✔ |
| Product reserve/unreserve | ✔ | ✔ | ✔ | ✔ | – | ✔ |
| Reprint receipt | ✔ | ✔ | ✔ | – | – | ✔ |
| Archive (inactive) orders | – | – | ✔ | – | – | – |
| Stock count / restock | – | ✔ | ✔ | ✔ | – | – |
| Reports & dashboards | view | ✔ | ✔ | inv. | fin. | limited |
| Assign roles / settings | – | – | ✔ | – | – | – |

*Manager override is subject to the “Allow Discount Over Limit” flag; ✔ = allowed, – = not
available, “view/limited” = read-only or restricted subset.*

<div style="page-break-after: always;"></div>

---

## 11. Reports

The solution provides layered reporting. For each report: **Purpose · Inputs/Filters · Output · Business Usage.**

| Report | Purpose | Inputs / Filters | Output | Business Usage |
|--------|---------|------------------|--------|----------------|
| **Daily Sales / Z-Report** | End-of-shift sales summary | Current session | Item sales, tax, payments, totals (PDF/receipt) | Cash-up and shift close |
| **Closed / Posted Session Report** | Per-session sales & control | Session, date | Session receipt, sales details, void report | Reconciliation, audit |
| **Ongoing Sessions Report** | Live session monitoring | Active sessions | Current session sales | Mid-day oversight |
| **Top Selling (Products / Categories / Customers)** | Best-sellers | Date range, POS | Ranked lists by qty/value | Buying & promotions |
| **All-in-One Report Generator** | Flexible POS analysis | Orders/details/products/categories/salespersons/payments; date | Dynamic tabular report | Ad-hoc management analysis |
| **Item / Hourly / Void reports** | Detailed POS activity | Session, date | Item sales, hourly sales, voids | Staffing, shrinkage |
| **Cash In-Out Statement** | Cash movement audit | Cashier, start/end date | Credit/debit table with totals | Cash control, theft prevention |
| **FSN Inventory Report** | Fast/Slow/Non-moving classification | Date range, location | FSN classification | Range rationalization, dead stock |
| **Top Sale/Purchase Report** | Top products/customers/suppliers | Date range | Ranked by qty/value | Vendor & customer analysis |
| **Inventory Count Discrepancy** | Stock-take variances | Count session | Theoretical vs counted variance | Loss control, adjustments |
| **Product Stock Details** | Live stock position | Product, location | Available/forecast/incoming/outgoing | Replenishment |
| **Purchase / Sale Price History** | Cost & sale-price trends | Product | Historical price changes | Margin management |
| **Dashboards & Analytics** | Visual KPIs | Configurable | Charts/KPIs | Executive overview |

<div style="page-break-after: always;"></div>

---

## 12. Configuration

Configuration options introduced or extended by the customization.

### 12.1 POS Configuration (per Point of Sale)

| Setting | Purpose |
|---------|---------|
| Enable Customer Age | Shows the “Check Age” licence tool |
| Reprint Receipt | Shows the reprint button |
| Do Cash In Out From POS | Enables cash in/out buttons |
| Print Statement Receipt | Enables the cash statement button |
| Cash Threshold / Cash Withdraw | Drawer-drop alert and withdrawal cap |
| Open Cash Drawer Button / Agent URL / Auto-open on Cash | Drawer control |
| Use Omni Print / Cash Drawer | Direct-print routing and drawer via Omni Print |
| Invoice Pack Configuration (POS) | Bundle invoice itemization & stock deduction |
| Assigned Point of Sale (per user) | Direct POS login target |

### 12.2 Global / Company Settings

| Setting | Purpose |
|---------|---------|
| Valor Paytech (Environment, APP ID/Key, Channel, ISV) | Card terminal credentials |
| Allow Card Price Percentage / Card Percentage | Dual pricing & surcharge |
| Sale Price Without Tax | POS price display mode |
| Alcohol / Tobacco Cutoff (Years, Months) | Age-cutoff banner |
| Multi Barcode For Product | Enables multi-barcode |
| Invoice/Stock Pack Configuration (Sales) | Bundle behaviour for Sales orders |

### 12.3 Master-Data Configuration

| Object | Configurable Elements |
|--------|-----------------------|
| **Product** | Multiple barcodes; packaging (case/pack name, qty, price, Show-in-POS); per-product pricelist prices; discount limit; combo-pack components; case size / card price |
| **Product Category** | Discount limit (fallback) |
| **Payment Method** | Terminal type (Valor/PAX) & device; tender/transaction mode; surcharge %; charge product; tip/receipt/timeout settings |
| **Valor / PAX Device** | Connection mode, IP/port/serial, credentials, model, linked POS/company |
| **User** | “Normal User” role; assigned POS; “Allow Discount Over Limit” |
| **Pricelist** | Package-specific rules (Apply On = Product Pack) |

<div style="page-break-after: always;"></div>

---

## 13. Integration

| Integrated Area | Nature of Integration | Notes |
|-----------------|-----------------------|-------|
| **Inventory** | POS sales, In-House, reservations, bundles and holds all move/adjust stock | Bundles move components; reservations create genuine holds; product holds adjust availability |
| **Accounting** | POS payments (incl. card surcharge) post to configured journals | Surcharge posts via a tax-free charge product; cash in/out posts to the cash journal |
| **Sales** | On-account creates draft **sale orders**; discount limit enforced on sale lines | Recalled into POS for fulfilment |
| **Purchase** | Restock lists, PO duplication, no-RFQ flow, vendor product list, Quick-Add product | Normal User can receive stock via PO |
| **CRM / Customers** | Customer birthdate/age, licence capture, per-customer holds/on-account | Licence capture creates contacts |
| **Loyalty / Gift Cards / eWallet** | Coupon picker, eWallet zero-total redemption | Built on standard Loyalty |
| **Barcode Scanner** | Multi-barcode scanning at till, counts, restock | Supports pack/case codes & QWIK nomenclature |
| **Receipt Printer** | Omni Print direct printing; branded receipt template | No IoT Box required |
| **Customer Display** | Card price / totals shown to customer | Part of dual-pricing layer |
| **Payment Terminal** | Valor Paytech & PAX (cloud / local TCP / USB via counter agent) | EBT/gift/tips/void/refund/settlement |
| **Cash Drawer** | Opened via counter-PC agent or Omni Print | Paperless kick |
| **External Storage** | Database backup to Amazon S3 | Administration/DR |

### 13.1 Hardware / Agent Topology (Figure 5)

```mermaid
flowchart LR
    subgraph Cloud[Cloud - Odoo 18 POS]
      POS[POS Front End]
    end
    subgraph Counter[Store Counter PC]
      AGENT[Local Agents:<br/>Drawer / Print / Terminal bridge]
      PRN[Receipt Printer + Drawer]
      TERMv[Valor Terminal]
      TERMp[PAX Terminal]
    end
    POS -- browser calls localhost --> AGENT
    AGENT --> PRN
    AGENT --> TERMv
    AGENT --> TERMp
    POS -- cloud API --> TERMv
```

<div style="page-break-after: always;"></div>

---

## 14. Edge Cases & Business Scenarios

| # | Scenario | System Behaviour |
|---|----------|------------------|
| E-01 | **Internet failure mid-sale** | POS front end continues for cached data; card terminal calls that need the cloud may fail with a retry message; Local/USB terminal and drawer/print agents keep working on the counter LAN. Orders sync when connectivity returns. |
| E-02 | **Session already open elsewhere** | Direct login is refused: “Another session is already opened for this point of sale!” |
| E-03 | **Product unavailable / out of stock** | Sale proceeds (retail POS); stock goes negative unless blocked by policy; reservations/holds reduce availability to prevent overselling held items. |
| E-04 | **Card payment declined** | “Payment declined”; line set to retry; cashier may re-attempt or switch tender. |
| E-05 | **Card partial approval** | Auto-reverse (charge voided, ask for another tender) **or** split-tender (collect the remainder) per the method setting; direct terminals keep the partial as a captured split. |
| E-06 | **Card terminal timeout** | “Terminal timed out”; line set to retry; verify on the terminal before re-charging. |
| E-07 | **Bridge agent not running** (Local/USB terminal or drawer) | Friendly non-blocking notice with a one-click setup link; the sale is not blocked. |
| E-08 | **Refund after session close** | Refund is processed against a current open session (a new session if needed); the original closed session is not reopened. |
| E-09 | **Duplicate / ambiguous barcode** | A “Select the product” picker lets the cashier choose the correct product/pack. |
| E-10 | **Unknown barcode at POS** | Prompt to create a new product for that barcode. |
| E-11 | **Customer without tax details** | Sale proceeds; invoice may require completing the customer’s tax fields before posting. |
| E-12 | **Cash drawer over threshold** | “Cash Drawer Alert” prompts a cash drop; withdrawal capped at the excess/limit. |
| E-13 | **Cash mismatch at close** | Standard reconciliation shows the difference; the “Set Maximum Difference” control governs tolerance. |
| E-14 | **Receipt reprint** | Any prior receipt reprints exactly; no order/payment changes. |
| E-15 | **Order cancellation (reserved)** | Cancelling a reserved order releases the stock hold and cancels the reservation moves. |
| E-16 | **On-account never collected** | The draft sale order remains open until fulfilled or cancelled by staff. |
| E-17 | **Under-age customer** | The banner/age check **inform** the cashier; the cashier must **manually refuse** — the system does not auto-block (see Section 17). |
| E-18 | **Switching a line from unit to case** | Remove and re-add the product, then choose the case package. |
| E-19 | **Bundle with insufficient component stock** | Bundle availability reflects the limiting component; overselling a component draws stock negative unless blocked by policy. |
| E-20 | **PAX reversal** | The automatic PAX reversal path is currently non-functional; reverse on the terminal keypad (fix planned — Section 17). |

<div style="page-break-after: always;"></div>

---

## 15. Test Scenarios (UAT)

For each: **Scenario · Steps · Expected Result · Acceptance Criteria.**

| # | Scenario | Steps | Expected Result | Acceptance |
|---|----------|-------|-----------------|-----------|
| T-01 | Direct POS login | Log in as a cashier with an assigned POS | Lands directly in the POS session | Pass if no backend is shown |
| T-02 | Age-cutoff banner | Open POS | Alcohol & tobacco cutoff dates shown, current | Dates match configured age |
| T-03 | Licence age check (valid) | Scan an over-age licence | “The Customer is valid” | Correct result; sale not blocked |
| T-04 | Licence age check (under-age) | Scan an under-age licence | “The Customer Age Is Not Valid” | Correct result; cashier decides |
| T-05 | Multi-barcode | Scan an alternate barcode | Correct product added | Any registered barcode resolves |
| T-06 | Pack barcode | Scan a case barcode | Pack qty at pack price | Subtotal = case price |
| T-07 | Case pricing popup | Tap a packaged product, choose case | Line qty = pack size, case price | Exact case subtotal |
| T-08 | Discount ceiling | Enter over-limit discount (non-exempt, SO) | Blocked with message | Limit enforced |
| T-09 | Combo bundle | Sell a combo pack | One line; components deduct stock | Availability = limiting component |
| T-10 | Vendor search | Type a vendor name | Vendor’s products listed | Grid hidden until typed |
| T-11 | Card sale (Valor) | Pay by Valor method | Terminal charges; approval returns; card block prints | Amount matches; details stored |
| T-12 | Card surcharge | Pay by card method | Surcharge added; total updates | Surcharge posts to charge product |
| T-13 | Card refund/void | Refund an approved txn | Processed | Only approved txns refundable |
| T-14 | In-House order | Add items, In-House with reason | Prices zeroed; In-House status | Reason stored; stock reduced |
| T-15 | On-account | Create & recall an account order | Draft SO created; recalled to POS | No stock/payment until fulfilled |
| T-16 | Reserve order | Reserve a cart | Reserved flag; stock held | Availability reduced |
| T-17 | Product hold | Reserve/unreserve a product | Availability drops/restores | Over-release blocked |
| T-18 | eWallet zero-total | Redeem credit on zero total | eWallet applies | Unrelated discounts hidden |
| T-19 | Cash in/out | Put/Take money with reason | Posted; slip prints | Journal entry created |
| T-20 | Drawer threshold | Exceed threshold | Alert prompts drop | Withdrawal capped |
| T-21 | Open drawer | Tap Open Cash Drawer | Drawer opens; no print | Non-blocking if agent down |
| T-22 | Reprint | Reprint a prior receipt | Exact duplicate | No data change |
| T-23 | Normal User access | Log in as Normal User | Only POS, Product Master, Purchase | Others hidden; admin unaffected |
| T-24 | Session conflict | Open a POS already open elsewhere | Refused with message | Single session enforced |
| T-25 | Z / Daily report | Tap Daily Sales Report | Session report prints | Totals correct |

<div style="page-break-after: always;"></div>

---

## 16. Business Benefits

| Benefit | How the Solution Delivers It |
|---------|------------------------------|
| **Time saved** | Direct POS login, one-tap case pricing, vendor search, ± line edits, searchable coupons, one-tap reports and reprints. |
| **Manual work reduced** | Integrated card terminals eliminate re-keying; multi-barcode removes manual lookups; auto-numbered orders and auto-computed cutoffs remove manual math. |
| **Improved accuracy** | Amounts pushed to the terminal; exact case pricing; enforced discount ceilings; auditable voids and cash movements. |
| **Better customer experience** | Faster checkout, dual (cash/card) pricing transparency, reservations/holds, on-account credit, store-credit redemption, reprints. |
| **Better inventory control** | Component-level bundle deduction, genuine reservations/holds, scanner-driven counts and restock, FSN and stock-detail reporting. |
| **Better reporting** | Layered POS, session, cash, inventory and purchasing reports plus dashboards. |
| **Compliance support** | On-screen age cutoffs and licence-scan checks to support age-restricted sales decisions. |
| **Operational control & security** | Locked-down clerk role, drawer thresholds and drops, cash audit trail, order archiving, database backups and user/login auditing. |
| **Increased efficiency** | Fewer errors, faster lanes, cleaner cash handling, and management visibility across the store. |

<div style="page-break-after: always;"></div>

---

## 17. Future Enhancement Suggestions

Prioritized recommendations, including honest remediation of items disclosed in this FRD.

| Priority | Recommendation | Rationale |
|:-------:|----------------|-----------|
| **High** | **Hard age enforcement** — an “age-restricted” product flag that **blocks checkout** unless a passing age check (or manager override) is recorded, and align the licence-check threshold to **21**. | Converts advisory compliance into enforced compliance; reduces legal risk (BR-02, E-17). |
| **High** | **Repair the PAX reversal path.** | Restore automatic card reversal for PAX (E-20). |
| **High** | **Enforce the discount ceiling inside the POS till**, not only on Sales orders. | Closes the gap in BR-12 for cash-and-carry lanes. |
| **Medium** | **Consolidate the three “hold” mechanisms** (on-account / reserve / product hold) into one clear, guided workflow. | Reduces staff confusion and data overlap (Area F note). |
| **Medium** | **Manager PIN authorization** for sensitive actions (voids, price/discount override, refunds, drawer open, session close) with an audit trail. | Restores a controlled override capability. |
| **Medium** | **Rename the mislabeled modules** (surcharge/dual-pricing folders currently named “Packaging Price” / “Hide Odoo Branding”). | Maintainability and clarity. |
| **Medium** | **Enable the “Clear All” cart button** currently disabled in the build. | Restores intended quick-clear UX (5.I.3). |
| **Low** | **Barcode uniqueness policy option** — allow stores to optionally forbid duplicate barcodes. | Some stores prefer strict 1-barcode-per-product (BR-15). |
| **Low** | **Negative-stock guard** for age-restricted / high-value liquor. | Prevents overselling on key SKUs. |
| **Low** | **Automated end-of-day card settlement reminder** tied to session close. | Ensures batches are settled daily. |

<div style="page-break-after: always;"></div>

---

## 18. Glossary

| Term | Meaning |
|------|---------|
| **POS** | Point of Sale — the checkout/register application. |
| **Session** | A cashier’s working period at a till, opened and closed with a cash count. |
| **Tender / Payment Method** | A way to pay (cash, card, EBT, gift, eWallet). |
| **EBT** | Electronic Benefit Transfer — government food/cash benefit card. |
| **Valor Paytech / PAX** | Card payment terminal brands integrated with the POS. |
| **EPI / TID / MID** | Terminal identifiers used to route/authorize card transactions. |
| **Batch Settlement** | End-of-day process that finalizes the terminal’s captured card transactions. |
| **Void** | Cancel a transaction/line before settlement; here, also an audited POS action. |
| **Refund** | Return money for a prior sale. |
| **Partial Approval** | The card approves less than the requested amount (e.g. prepaid/EBT balance). |
| **Surcharge / Dual Pricing** | A card fee added at payment; cash and card prices shown separately. |
| **Case / Pack** | A multi-unit selling quantity (e.g. a case of 12) at its own price. |
| **Packaging** | A named quantity/price definition on a product (unit, 6-pack, case). |
| **Combo / Bundle Pack** | One sellable SKU composed of several component products. |
| **Multi-Barcode** | Several barcodes registered against one product. |
| **On Account** | Placing an order to a customer’s credit without immediate payment. |
| **Reservation / Hold** | Setting aside stock for a customer for later fulfilment. |
| **eWallet** | Store credit balance a customer can spend. |
| **In-House Order** | A zero-value, house-use stock movement with a reason. |
| **Cash In / Cash Out** | Recording cash added to or removed from the drawer mid-session. |
| **Drawer Threshold / Drop** | A cash limit that prompts moving excess cash to a safe. |
| **Z-Report** | End-of-session sales summary used for cash-up. |
| **FSN** | Fast / Slow / Non-moving inventory classification. |
| **Counter-PC Agent / Bridge** | A small program on the counter PC that lets the cloud POS reach local hardware (printer, drawer, terminal). |
| **Omni Print** | The direct-printing bridge used for receipts/invoices without an IoT Box. |
| **IoT Box / PosBox** | Odoo hardware box that connects local POS peripherals. |
| **Normal User** | The custom restricted clerk role (POS + Product Master + Purchase only). |
| **Pricelist** | A set of rules that determine a product’s price for a customer/channel. |
| **Token No.** | A printed order reference/queue number on the receipt. |

---

<div align="center">

*— End of Functional Requirement Document —*

**Document version 1.0 · Prepared for client review · Confidential**

*Screen references (Figure 1–5) are placeholders for screenshots to be inserted before final
publication. This FRD was prepared from a functional review of the modules installed in the
`aveliquor` database and describes business behaviour only.*

</div>



