<!--
QwikPOS — User Functional Guide
Rendering note: designed for Markdown → PDF. Page breaks use an HTML divider.
-->

<div align="center">

# QwikPOS Point of Sale
## User Functional Guide

<br/>

| | |
|---|---|
| **Document** | Functional Requirement Document (User Guide) |
| **Audience** | Cashiers, Store Managers, Business Owners & Stakeholders |
| **Version** | 1.0 |
| **Date** | 17 July 2026 |
| **Style** | Plain-language functional reference |

<br/>

*This guide explains, in simple everyday language, every screen and feature of the QwikPOS
point-of-sale system — what it is for, how to use it step by step, the rules the system applies,
and a simple example. No prior technical knowledge is needed.*

</div>

<div style="page-break-after: always;"></div>

---

## About This Guide

### Who Should Read This
This guide is written for everyone who uses or oversees the point-of-sale system — the cashier
at the counter, the store manager, and the business owner. Each feature is explained as a
**screen** you see and use during a normal working day.

### How Each Feature Is Explained
Every feature in this guide follows the same simple layout, so it is easy to find what you need:

| Section | What It Tells You |
|---------|-------------------|
| **Feature Purpose** | Why the feature exists and when to use it |
| **User Workflow** | The exact steps to follow, in order |
| **Validations & Business Rules** | Required entries, limits, and checks the system applies |
| **Example** | A simple real-life scenario |

### A Note on Roles
Some features are used mainly by **cashiers** (selling at the counter), some by **managers**
(oversight, cash control, setup), and some by an **administrator** (initial setup). Where it
matters, the guide tells you which role a feature is intended for.

<div style="page-break-after: always;"></div>

---

## Table of Contents

**Part A — Getting Started**
1. Logging In
2. Opening a Sales Session (Opening Cash)
3. Understanding the Sales Screen

**Part B — Ringing Up a Sale**
4. Finding and Adding Products
5. Scanning Barcodes
6. Selling by Unit or by Case
7. Selling Product Bundles & Combos
8. Adjusting the Cart
9. Selecting a Customer
10. Age Verification
11. Applying Discounts
12. Coupons, Loyalty, Gift Cards & Store Credit

**Part C — Payment & Receipt**
13. Taking Payment
14. Paying by Card (Payment Terminal)
15. Cash Price vs Card Price
16. Opening the Cash Drawer
17. Printing and Reprinting Receipts

**Part D — Special Order Types**
18. Buy Now, Pay Later (On-Account Orders)
19. Reserving an Order (Holding Stock)
20. Holding a Product for a Customer
21. In-House / No-Charge Orders

**Part E — Cash Handling**
22. Cash In / Cash Out
23. Cash Drawer Limit Alert
24. Cash In-Out Statement

**Part F — End of Shift**
25. Daily Sales Report
26. Closing the Session & Cash Reconciliation

**Part G — Product & Stock Management**
27. Adding and Editing Products
28. Setting Up Multiple Barcodes
29. Setting Case / Pack Prices
30. Setting Price Lists
31. Setting Maximum Discount Limits
32. Counting Stock by Barcode
33. Building a Restock List
34. Quick-Adding a Product While Purchasing

**Part H — Orders, Customers & Access**
35. Managing Orders (Active / Inactive)
36. Customer Records (Birthdate & Age)
37. User Roles & What Each Can Do
38. The Restricted Store-Clerk View

**Part I — Reports & Reference**
39. Reports Available to Management
40. Glossary of Terms
41. Quick Button Reference

<div style="page-break-after: always;"></div>

---

# Part A — Getting Started

---

## 1. Logging In

**Feature Purpose**
Signing in identifies who is using the till and makes sure each person only sees the screens
they are allowed to use. It also takes the cashier straight to the selling screen so they can
start work immediately.

**User Workflow**
1. Open the point-of-sale application.
2. Enter your username and password.
3. Select **Log In**.
4. If you are a cashier assigned to a till, you are taken straight to the selling screen (a new
   working session opens automatically, or your existing one continues).

**Validations & Business Rules**
- Both username and password are required.
- If someone else already has this till open, you will see the message *“Another session is
  already opened for this point of sale”* — the same till cannot be run by two people at once.
- Cashiers are sent directly to the selling screen; they do not see back-office screens.

**Example**
Priya starts her shift, enters her login and password, and is taken straight to the selling
screen — ready to serve the first customer without any extra navigation.

---

## 2. Opening a Sales Session (Opening Cash)

**Feature Purpose**
A “session” is your working period at the till. Opening a session records how much cash is in
the drawer at the start, so the money can be checked accurately at the end of the shift.

**User Workflow**
1. When you first open the till, you are asked to confirm the opening cash amount.
2. Count the cash (the “float”) already in the drawer.
3. Enter the amount.
4. Select **Open Session** to begin selling.

**Validations & Business Rules**
- Only one session can be open per till at a time.
- The opening amount you enter is the baseline used later to check the closing cash.

**Example**
The drawer starts each day with £100 in change. Sam counts it, enters **100.00**, and opens the
session. At the end of the day the system will expect the £100 float plus the day’s cash sales.

---

## 3. Understanding the Sales Screen

**Feature Purpose**
The sales screen is where nearly all counter activity happens. Knowing its layout helps you
work quickly.

**Typical Sale at a Glance**

```mermaid
flowchart LR
    A[Find / scan product] --> B[Add to cart]
    B --> C[Adjust quantity]
    C --> D[Select customer if needed]
    D --> E[Apply discount / coupon if any]
    E --> F[Take payment]
    F --> G[Print receipt]
```

**Main Areas of the Screen**

| Area | What It Shows |
|------|----------------|
| Product area | Search box and product buttons to add items to the sale |
| Cart / order area | The list of items in the current sale, with quantity and price |
| Totals | The running subtotal, tax and total due |
| Action buttons | Extra actions such as customer, discount, reprint, reports, cash in/out |
| Top banner | Store reminders, including the age-check cutoff dates |

**Validations & Business Rules**
- You must add at least one item before you can take payment.
- The screen always shows the current total due, including tax.

**Example**
Maria scans three items; they appear in the cart on the right, the total updates at the bottom,
and she taps **Payment** when the customer is ready to pay.

<div style="page-break-after: always;"></div>

---

# Part B — Ringing Up a Sale

---

## 4. Finding and Adding Products

**Feature Purpose**
Lets the cashier quickly find the right product and add it to the sale — by typing part of the
name, by the supplier/brand name, or by tapping a category.

**User Workflow**
1. Tap the search box at the top of the product area.
2. Type part of the **product name**, or the **supplier / brand name**.
3. Matching products appear.
4. Tap the correct product to add it to the cart.

**Validations & Business Rules**
- The product grid stays empty until you type something to search — this keeps the screen clean
  and fast.
- Searching by a supplier or brand name shows every product from that supplier.

**Example**
A customer asks for “anything from Highland Distillers.” The cashier types **Highland** and the
screen lists every product from that supplier, ready to tap.

---

## 5. Scanning Barcodes

**Feature Purpose**
Scanning is the fastest way to add products. A single product may carry several barcodes (for
example, a single bottle and a full case) — any of them will bring up the correct product.

**User Workflow**
1. Point the scanner at the product’s barcode and scan.
2. The correct product is added to the cart.
3. If the barcode belongs to a **case or pack**, the cart is filled with the full pack quantity
   at the pack price.
4. If a barcode is shared by more than one product or pack, a small list appears — tap the
   correct one.

**Validations & Business Rules**
- Any registered barcode for a product will add that product.
- A pack/case barcode automatically adds the pack quantity at the pack price.
- If a barcode is not recognised, you are offered the option to create a new product for it
  (see Section 27).

**Example**
A single beer bottle and a 24-can case have different barcodes. Scanning the single bottle adds
one unit; scanning the case barcode adds 24 units at the case price — no manual counting.

---

## 6. Selling by Unit or by Case

**Feature Purpose**
Many products are sold both as a single item and as a case or pack at a different price. This
feature lets the cashier choose which price to use — without needing separate products.

**User Workflow**
1. Tap a product that has case/pack options set up.
2. A **“Select the package”** pop-up appears, listing:
   - **Default** – the single-unit price, and
   - Each **case/pack** option with its price (for example, “Case of 12 – 17.00”).
3. Tap **Default** to sell a single unit, or tap a **case/pack** to sell the whole pack.
4. The cart line updates to the chosen quantity and price.

**Validations & Business Rules**
- Only case/pack options that have a price and are marked to appear at the till are shown.
- Choosing a case sets the quantity to the pack size and the price so the line total equals the
  case price exactly.
- To switch a line between single and case after adding it, remove the line and add the product
  again, then choose the other option.

**Example**
A bottle of wine is £6 each or £60 for a case of 12. The cashier taps the wine, chooses
**Case of 12 – 60.00**, and the cart shows 12 bottles totalling £60.

---

## 7. Selling Product Bundles & Combos

**Feature Purpose**
A bundle (or combo) is several products sold together as one item at one price — for example a
gift pack. The cashier rings it up as a single line, and the system automatically accounts for
each item inside it.

**User Workflow**
1. Tap the bundle product (it is marked as a pack).
2. It is added as a single line at the bundle price.
3. The cart and receipt show the bundle followed by the list of items included.

**Validations & Business Rules**
- The bundle is sold at one price, but each item inside it is counted out of stock separately.
- A bundle can only be sold if enough of every item inside it is in stock.

**Example**
A “Party Pack” contains 2 bottles of wine and 6 glasses for £45. The cashier taps it once; the
receipt lists the pack and its contents, and stock for both the wine and the glasses reduces
accordingly.

---

## 8. Adjusting the Cart

**Feature Purpose**
Lets the cashier correct a sale quickly — change quantities, remove an item, or clear a mistake.

**User Workflow**
1. Tap the line you want to change.
2. Use the **plus (+)** or **minus (−)** buttons to change the quantity by one, or use the keypad
   to type a quantity, price or discount.
3. To remove an item, use the remove/void action on the line.

**Validations & Business Rules**
- Removing an item or cancelling a sale is recorded so managers can review voided transactions.
- Discounts may be limited by a maximum set for the product (see Section 31).

**Example**
A customer decides they want two bottles instead of one. The cashier taps the line and presses
**+** once — the quantity becomes 2 and the total updates.

---

## 9. Selecting a Customer

**Feature Purpose**
Attaching a customer to a sale is needed for account customers, loyalty rewards, reservations,
and printed invoices.

**User Workflow**
1. Tap the **Customer** button.
2. Search for the customer by name.
3. Tap the customer to attach them to the sale — or add a new customer if they are not listed.

**Validations & Business Rules**
- A customer is optional for a normal cash sale.
- A customer **is required** for account orders, reservations, and invoices.

**Example**
A regular account customer comes in. The cashier taps **Customer**, searches “Green Grocers,”
selects them, and the sale is now linked to that account.

---

## 10. Age Verification

**Feature Purpose**
Helps staff sell age-restricted products (such as alcohol and tobacco) responsibly by making it
easy to check whether a customer is old enough.

**User Workflow**

*Age-cutoff reminder (always visible):*
1. At the top of the sales screen, two reminders are always shown — the latest birth date for
   which a customer is still old enough to buy **alcohol**, and the same for **tobacco**.
2. Compare the date of birth on the customer’s ID to these dates. If the ID date is **after** the
   shown date, the customer is too young.

*Check Age tool (optional):*
1. Tap **Check Age**.
2. Scan the barcode on the customer’s driving licence into the box.
3. Tap **Check** — the system reads the date of birth and shows a green **valid** or red
   **not valid** result.
4. Optionally tap **Create Customer** to save the person’s details.

**Validations & Business Rules**
- The cutoff dates are set from the store’s required minimum age and refresh automatically each
  day.
- The licence box must not be empty, or you will be prompted to scan a licence.
- **Important:** the age result is a helper only. The system displays the result but does **not**
  stop the sale. The cashier remains responsible for checking the physical ID and refusing an
  under-age sale.

**Example**
A young-looking customer buys wine. The cashier glances at the “Alcohol cutoff” date in the top
banner, checks the customer’s ID, sees their birth date is after that date, and politely
declines the sale.

---

## 11. Applying Discounts

**Feature Purpose**
Lets staff reduce a price for a line or the whole sale — for example a manager’s goodwill
gesture or a promotional reduction.

**User Workflow**
1. Tap the line you want to discount (or select the whole-order discount action).
2. Enter the discount percentage.
3. The line and total update automatically.

**Validations & Business Rules**
- A maximum discount may be set for a product or product group. If you try to exceed it and you
  are not authorised, you will see a message such as *“You are not allowed to apply discount more
  than X percent … Please contact your administrator.”*
- Authorised users can exceed the limit.

**Example**
A slightly damaged box is sold at 10% off. The cashier enters **10** in the discount field, and
the price drops accordingly. Trying to enter 50% is blocked because the product’s limit is 15%.

---

## 12. Coupons, Loyalty, Gift Cards & Store Credit

**Feature Purpose**
Lets customers use promotional coupons, earn and spend loyalty points, redeem gift cards, and
pay using store credit (from returns or gift value).

**User Workflow**

*Coupons:*
1. Open the code/coupon pop-up.
2. Type in the **Search Coupons** box to find the right coupon.
3. Tap **Apply** next to the coupon to use it.

*Gift cards / store credit:*
1. On the payment screen, choose the gift-card or store-credit method, or enter the code.
2. The value is applied to the sale.

**Validations & Business Rules**
- Only coupons that are still valid and have value remaining are listed.
- Store credit can be used even when the sale total has already reached zero, so a customer can
  fully pay with their credit balance.

**Example**
A customer has £20 of store credit from a previous return. The cashier applies it at payment,
and the customer pays nothing further for a £20 purchase.

<div style="page-break-after: always;"></div>

---

# Part C — Payment & Receipt

---

## 13. Taking Payment

**Feature Purpose**
Settles the sale. The customer can pay with one method or split the total across several (for
example, part cash and part card).

**User Workflow**
1. Tap **Payment**.
2. Choose a payment method (cash, card, gift card, store credit, or account).
3. Enter the amount for that method (or accept the full amount).
4. For cash, enter the amount received — the change due is shown.
5. When the full amount is covered, select **Validate / Finish** to complete the sale.

**Validations & Business Rules**
- The sale is only completed once the full total is covered.
- You can split a payment across more than one method.
- If a card surcharge applies, the total updates when a card method is chosen (see Section 15).

**Example**
A £50 sale is paid £30 cash and £20 by card. The cashier enters £30 against cash and £20 against
card; once the balance reaches zero, the sale is completed.

---

## 14. Paying by Card (Payment Terminal)

**Feature Purpose**
Sends the exact sale amount to the connected card machine so the cashier never has to key the
amount in by hand, and the card result comes straight back into the sale.

**User Workflow**
1. On the payment screen, choose the **card** payment method and confirm the amount.
2. The amount is sent to the card machine.
3. The customer taps, inserts, or swipes their card (and adds a tip or signs if prompted).
4. The result — approved or declined — appears automatically.
5. On approval, the card details are printed on the receipt.

**Validations & Business Rules**
- Refunds and voids are allowed only on payments that were approved.
- If the card is declined or the machine times out, a clear message appears and the cashier can
  try again or use another method.
- If the machine approves only part of the amount, the system either reverses it and asks for
  another payment, or accepts the part and asks for the remaining balance — depending on how the
  store has set it up.

**Example**
For a £40 card sale, the cashier taps the card method; £40 is sent to the machine; the customer
taps their card; “Approved” appears and the receipt prints with the card details.

---

## 15. Cash Price vs Card Price (Card Surcharge)

**Feature Purpose**
Where the store charges a small extra fee for paying by card, this feature shows both prices —
the lower **cash** price and the higher **card** price — and adds the fee automatically when a
card is used.

**User Workflow**
1. As items are added, each line can show its cash price and its card price, and the sale shows a
   card total.
2. When the customer chooses a card payment method, the card fee is added to the amount due.
3. If the customer pays by cash instead, no fee is added.

**Validations & Business Rules**
- The card fee only applies to card/bank payment methods.
- The same fee cannot be added twice to one sale.
- The customer-facing display can show the card price so customers see it before paying.

**Example**
A basket is £100 cash or £103 by card (a 3% card fee). If the customer pays by card, £103 is
charged; if they pay cash, £100 is charged.

---

## 16. Opening the Cash Drawer

**Feature Purpose**
Lets the cashier open the cash drawer when needed — for example to give change or to check the
drawer — without having to ring up a sale. No receipt or paper is printed.

**User Workflow**
1. Tap **Open Cash Drawer**.
2. The drawer opens.
3. If the drawer is set to open automatically on cash payments, it opens by itself whenever a
   cash payment is chosen.

**Validations & Business Rules**
- The drawer opens quietly with no printed slip.
- If the drawer cannot open the first time, a friendly setup message appears (a one-time step);
  it never blocks the cashier from serving.

**Example**
A customer wants change for a note. The cashier taps **Open Cash Drawer**, the drawer opens, and
change is given — no sale required.

---

## 17. Printing and Reprinting Receipts

**Feature Purpose**
Prints a clear, branded receipt for the customer, and lets the cashier reprint an exact copy of
any earlier receipt when a customer needs another one.

**User Workflow**

*Printing:* A receipt prints automatically when a sale is completed.

*Reprinting:*
1. Tap **Reprint Receipt**.
2. Find the earlier sale in the list (search by number, date, or customer).
3. Select it and print — an exact duplicate is produced.

**Validations & Business Rules**
- Reprinting does not change the original sale in any way — it only produces a copy.
- The receipt shows the store details, items, taxes, discounts, total, payment, cashier name, an
  order barcode and a token number.

**Example**
A customer loses their receipt and returns an hour later. The cashier taps **Reprint Receipt**,
finds the sale by time, and prints an exact copy.

<div style="page-break-after: always;"></div>

---

# Part D — Special Order Types

---

## 18. Buy Now, Pay Later (On-Account Orders)

**Feature Purpose**
Lets a trusted or account customer take an order (or place a pre-order) without paying straight
away. The order is saved to their account and settled later.

**User Workflow**

*Placing on account:*
1. Add the items and select the customer.
2. Go to the payment screen and tap **On Account**.
3. The order is saved to that customer, and a confirmation shows the reference and item list.

*Collecting later:*
1. With an empty cart, tap **On Account**.
2. Find the saved order in the list.
3. Enter the quantity to fulfil for each item and confirm — the items load into a live sale for
   normal payment.

**Validations & Business Rules**
- A customer must be selected.
- The cart must contain at least one item, and the total must be more than zero.
- Negative quantities are not allowed.
- Placing an order on account does not take payment or reduce stock until it is later collected
  and paid.

**Example**
A restaurant owner orders 5 cases for their weekend event. The cashier saves it **On Account**;
on Friday the owner collects and pays, and the saved order is brought back to complete the sale.

---

## 19. Reserving an Order (Holding Stock)

**Feature Purpose**
Sets aside the items in an order for a customer to collect later, and **holds that stock** so it
cannot be sold to anyone else in the meantime.

**User Workflow**
1. Add the items to the cart.
2. Tap **Reserve Order**.
3. The order is saved and marked reserved, the stock is held, and a fresh sale opens.
4. When the customer returns and pays, the hold is released and the goods are handed over.

**Validations & Business Rules**
- The cart must contain at least one item.
- Reserved stock is genuinely set aside and is not available for other sales until the order is
  paid or cancelled.
- Cancelling a reserved order returns the stock to normal availability.

**Example**
A customer asks the store to keep 3 specific bottles until Saturday. The cashier reserves the
order; those 3 bottles are held and cannot be sold to anyone else until the customer collects.

---

## 20. Holding a Product for a Customer

**Feature Purpose**
Sets aside a quantity of a single product for a named customer — without creating a full order.
Useful for “please keep some of this for me” requests.

**User Workflow**

*To hold:*
1. Tap **Reserve Product**.
2. Choose the customer and the product.
3. Enter the quantity to hold and confirm.

*To release or change:*
1. Tap **Unreserved Product**.
2. Find the hold in the list.
3. Change the quantity or release it, then tap **Apply All**.

**Validations & Business Rules**
- The quantity to hold cannot be less than zero.
- You cannot release more than is currently held.
- Held stock reduces the available quantity so it is not oversold.

**Example**
A regular customer asks the store to keep 6 bottles of a limited wine. The cashier reserves 6
against that customer; available stock drops by 6 until the customer buys or the hold is released.

---

## 21. In-House / No-Charge Orders

**Feature Purpose**
Records products that leave the shelf but are **not sold for money** — for example staff use,
tastings, samples, giveaways, or breakages — with a reason, kept separate from normal sales.

**User Workflow**
1. Add the items to the cart.
2. Tap **In House**.
3. Enter a reason/comment in the pop-up.
4. Confirm — all prices are set to zero, the order is recorded as “In House,” and a new sale
   opens.

**Validations & Business Rules**
- The cart must contain at least one item.
- All prices are set to zero — no money is taken.
- The reason is stored so managers can review in-house movements.

**Example**
A bottle is opened for a customer tasting. The cashier adds it, taps **In House**, enters
“customer tasting,” and confirms — the stock reduces but nothing is charged.

<div style="page-break-after: always;"></div>

---

# Part E — Cash Handling

---

## 22. Cash In / Cash Out

**Feature Purpose**
Records money added to or taken out of the drawer during a shift — for example adding a change
float, or paying a delivery driver in cash — so the drawer always balances and there is a record
of every movement.

**User Workflow**
1. Open the **Actions** menu.
2. Tap **Put Money In** to add cash, or **Take Money Out** to remove cash.
3. Enter the **amount** and a **reason**.
4. Confirm — a small cash slip can be printed.

**Validations & Business Rules**
- The amount must be a valid number and a reason is required.
- These movements are added to the day’s cash record so the closing count stays accurate.

**Example**
The cashier pays a £15 water delivery from the till. They tap **Take Money Out**, enter **15** and
the reason “water delivery,” and confirm — the drawer total now reflects the £15 paid out.

---

## 23. Cash Drawer Limit Alert

**Feature Purpose**
Reminds the cashier to move excess cash to the safe when the drawer holds more than a set amount
— reducing the risk of loss or theft.

**User Workflow**
1. As sales are completed, the system watches the drawer total.
2. When the drawer goes above the set limit, a **Cash Drawer Alert** appears telling you how much
   to move to the safe.
3. Tap **Take Money Out** to record the cash drop, or **Do It Later**.

**Validations & Business Rules**
- The alert only appears when the drawer exceeds the limit set by the manager.
- The amount you take out cannot be more than the excess, or more than the allowed withdrawal
  limit.

**Example**
The drawer limit is £500. After a busy hour it reaches £620. The alert says “Please put 120 in
the safe.” The cashier moves £120 and records it.

---

## 24. Cash In-Out Statement

**Feature Purpose**
Prints a summary of all cash added and removed over a chosen period, for a chosen cashier — a
simple audit of cash movements.

**User Workflow**
1. Tap **Cash In-Out Statement**.
2. Choose the cashier (or all cashiers) and the start and end dates.
3. Print the statement.

**Validations & Business Rules**
- Both start and end dates must be selected.
- The statement lists each movement with its reason, and totals the money in and out.

**Example**
At week’s end the manager prints the statement for cashier “Sam” from Monday to Sunday to review
every cash-out and its reason.

<div style="page-break-after: always;"></div>

---

# Part F — End of Shift

---

## 25. Daily Sales Report

**Feature Purpose**
Gives a quick summary of the day’s sales directly at the till, without opening any back-office
screen — handy for a mid-day check or an end-of-shift total.

**User Workflow**
1. Open the **Actions** menu.
2. Tap **Daily Sales Report**.
3. The current session’s sales summary is produced.

**Validations & Business Rules**
- The report covers the current open session.
- It shows item sales, taxes, payments and totals.

**Example**
Before handing over to the evening cashier, the day cashier taps **Daily Sales Report** to print
the shift’s totals for the manager.

---

## 26. Closing the Session & Cash Reconciliation

**Feature Purpose**
Ends the shift and checks that the cash in the drawer matches what the system expects, so any
difference is found straight away.

**User Workflow**
1. Choose to close the session.
2. Count the cash in the drawer and enter the amount.
3. The system compares your count with the expected amount and shows any difference.
4. Confirm to close the session.

**Validations & Business Rules**
- The expected cash = opening float + cash sales + cash in − cash out.
- Any difference between counted and expected cash is shown for the manager to review.

**Example**
At close, the system expects £640 in cash. Sam counts £638 and enters it; a £2 shortage is shown
and noted for the manager.

<div style="page-break-after: always;"></div>

---

# Part G — Product & Stock Management

*These screens are used mainly by managers to set up and maintain the products the store sells.*

---

## 27. Adding and Editing Products

**Feature Purpose**
Lets a manager create and maintain the products that appear at the till — names, prices, barcodes,
case sizes, and whether the product can be sold.

**User Workflow**
1. Open **Product Master** and choose to add or edit a product.
2. Fill in the product details.
3. Add barcodes, case/pack sizes, and suppliers as needed.
4. Save.

**Validations & Business Rules**
- A product must be marked “Available in POS” to appear at the till.
- Case/pack sizes are used by the unit-or-case selling feature (Section 6).

**Example**
A manager adds a new gin: name, price £22, a bottle barcode, a “Case of 6” at £120, and the
supplier — then saves it so cashiers can sell it immediately.

---

## 28. Setting Up Multiple Barcodes

**Feature Purpose**
Lets a product carry several barcodes — for example a single-bottle code and a case code — so any
of them rings up the correct product at the till.

**User Workflow**
1. Open the product and go to the **Barcodes** area.
2. Add each barcode on its own line.
3. Link a barcode to a case/pack size if it is a case barcode.
4. Save.

**Validations & Business Rules**
- Each barcode line must have a barcode value.
- The same barcode may be used to identify more than one product/pack; when scanned, the cashier
  is asked to pick the right one.

**Example**
A soft-drink comes in old and new packaging with different barcodes. The manager adds both to the
one product, so either carton scans correctly.

---

## 29. Setting Case / Pack Prices

**Feature Purpose**
Defines the case/pack options and prices for a product, and controls which of them appear at the
till — so cashiers can sell by the single unit or by the case.

**User Workflow**
1. Open the product’s **Packaging** area.
2. Add each pack: a name, how many units it contains, and its price.
3. Tick **Show in POS** for the packs cashiers should be able to choose.
4. Save.

**Validations & Business Rules**
- Only packs with a price and “Show in POS” ticked appear at the till.
- The case price is used exactly — the till quantity and price are set so the line total equals
  the case price.

**Example**
For a beer sold at £2 a can, the manager adds “Case of 24” at £40 and ticks **Show in POS**, so
cashiers can choose a single can or the case.

---

## 30. Setting Price Lists

**Feature Purpose**
Lets a manager set different prices for different customer types or situations (for example a
wholesale price and a retail price) from the product screen, and see each price at a glance.

**User Workflow**
1. Open the product and go to the **Price Configuration** area.
2. Choose the price list to set.
3. Choose how the price is worked out — a **fixed price**, a **discount**, or a **formula**.
4. Enter the values and select **Change Price**.
5. Review the list of prices for the product across all price lists.

**Validations & Business Rules**
- If a product already has more than one price in the chosen list, a warning is shown so the
  duplicate can be corrected.

**Example**
A manager sets the wholesale list to give 15% off the retail price for a product, then reviews the
table showing both the retail and wholesale prices side by side.

---

## 31. Setting Maximum Discount Limits

**Feature Purpose**
Protects margins by capping how much discount can be given on a product (or product group), while
letting authorised staff override when needed.

**User Workflow**
1. Open the product (or product category).
2. Enter the **Discount Limit (%)**.
3. Save.
4. To let specific staff exceed limits, tick **Allow Discount Over Limit** on their user account.

**Validations & Business Rules**
- The product’s limit is used first; if none is set, the product group’s limit applies.
- Staff without the override permission cannot exceed the limit and are shown a message asking
  them to contact their administrator.

**Example**
Spirits are capped at 10% discount. A cashier trying to give 25% is blocked; the duty manager,
who has the override permission, can approve it.

---

## 32. Counting Stock by Barcode

**Feature Purpose**
Speeds up stock-taking by letting staff scan items and enter the counted quantity, rather than
searching for each product by hand.

**User Workflow**
1. Start a stock-count session.
2. Tap **Scan Barcode** and scan an item.
3. Enter the counted quantity (pack quantity is filled in for case barcodes).
4. Continue scanning; each count is added to the sheet.

**Validations & Business Rules**
- A valid quantity must be entered for each scanned item.
- If a barcode matches several products, you choose the correct ones from a list.

**Example**
During a stocktake, staff walk the aisles scanning items and entering counts, building the count
sheet quickly without typing product names.

---

## 33. Building a Restock List

**Feature Purpose**
Lets staff walk the shelves with a scanner and quickly build a list of items that need
reordering.

**User Workflow**
1. Open the **Product Restock** list and tap the scan button.
2. Scan a low item and enter the quantity needed.
3. A restock line is created; continue scanning.
4. A manager later reviews the list and marks lines as **Done**.

**Validations & Business Rules**
- A valid quantity must be entered for each item.
- Restock lines start as “Draft” and move to “Done” when handled.

**Example**
A staff member notices several near-empty shelves, scans each product, enters the quantity to
reorder, and the manager processes the finished list.

---

## 34. Quick-Adding a Product While Purchasing

**Feature Purpose**
Lets store staff create a brand-new product on the spot while entering a purchase, so incoming
goods can be received without leaving the purchase screen.

**User Workflow**
1. On a saved purchase, tap **Add New Product**.
2. Enter the new product’s details.
3. Confirm — the product is created and added to the purchase.

**Validations & Business Rules**
- The purchase must be saved before a new product can be added.
- New products are automatically made sellable and available at the till.

**Example**
A delivery includes a new snack line. The buyer taps **Add New Product**, enters its details, and
receives it into stock in one step.

<div style="page-break-after: always;"></div>

---

# Part H — Orders, Customers & Access

---

## 35. Managing Orders (Active / Inactive)

**Feature Purpose**
Keeps the order list tidy by letting a manager move special or unwanted orders out of the main
list without deleting them, and gives every sale a unique reference number.

**User Workflow**
1. Open the list of orders.
2. Select an order and tap **Inactive Order** to move it to the separate “Inactive Orders” list.
3. To bring it back, open the **Inactive Orders** list and tap **Active Order**.

**Validations & Business Rules**
- This screen is for managers/administrators only.
- If an order being made inactive was **not** paid in cash, a warning appears first.
- Every order automatically receives a unique reference number (shown as “ORDER-” followed by
  digits).

**Example**
A test order created by mistake is moved to the Inactive list so it does not clutter the day’s
sales, but it is kept on record.

---

## 36. Customer Records (Birthdate & Age)

**Feature Purpose**
Keeps useful customer information on file, including a birth date and an automatically calculated
age — helpful for loyalty and as a reference.

**User Workflow**
1. Open a customer record.
2. Enter the customer’s **Birthdate**.
3. The **Age** is calculated and shown automatically.

**Validations & Business Rules**
- The age updates automatically from the birth date.
- This is a reference field only; it is separate from the age-check tool at the till.

**Example**
A loyalty customer’s birth date is added so the store can send a birthday offer; their current
age shows automatically on the record.

---

## 37. User Roles & What Each Can Do

**Feature Purpose**
Makes sure each person can only reach the screens appropriate to their job — cashiers sell,
managers oversee, administrators set up.

**Roles at a Glance**

| Role | What They Do |
|------|--------------|
| **Cashier** | Serves customers: sells, takes payment, cash in/out, opens the drawer, reserves/holds, reprints receipts |
| **Store Manager** | Everything a cashier does, plus session control, cash limits, reviewing voids, reports and refunds |
| **Administrator** | Full setup: products, prices, payment terminals, user roles, and order management |
| **Store Clerk (restricted)** | A locked-down view for shop-floor staff — see Section 38 |

**Validations & Business Rules**
- Some actions (such as deleting cash records or managing orders) are limited to managers or
  administrators.
- Roles are assigned by an administrator.

**Example**
A new part-time cashier is given the **Cashier** role, so they can sell and take payments but
cannot change prices or see management reports.

---

## 38. The Restricted Store-Clerk View

**Feature Purpose**
Gives shop-floor staff a simple, focused view with only what they need — selling, maintaining
products, and receiving stock — while hiding everything else.

**User Workflow**
1. An administrator assigns the **Store Clerk** role to the user.
2. When that user logs in, they see only three areas: **Point of Sale**, **Product Master**, and
   **Purchase**.
3. They can open and close their own till sessions and add products while purchasing.

**Validations & Business Rules**
- Only these three areas are visible to a store clerk; management and financial areas are hidden.
- Administrators and managers are never restricted, even if they hold this role.

**Example**
A shelf-stacker who also covers the till is given the Store Clerk view, so they can sell and
update products but never see accounts or settings.

<div style="page-break-after: always;"></div>

---

# Part I — Reports & Reference

---

## 39. Reports Available to Management

**Feature Purpose**
Gives managers clear information to run the store — what sold, how each shift performed, how much
cash moved, and what stock needs attention.

**Reports at a Glance**

| Report | What It Shows | Typical Use |
|--------|----------------|-------------|
| Daily Sales / Shift Summary | The day’s or shift’s sales, taxes, payments and totals | Cash-up and shift close |
| Session Report | Sales and cash for a single shift | Reconciliation and audit |
| Top Sellers | Best-selling products, categories and customers | Buying and promotions |
| Sales Analysis | Flexible view of sales by product, category, salesperson or payment | Management review |
| Cash In-Out Statement | All cash added/removed over a period | Cash control |
| Fast / Slow / Non-Moving Stock | Which products sell quickly, slowly, or not at all | Range and dead-stock decisions |
| Stock Details | Current, incoming and outgoing quantities | Replenishment |
| Price History | How a product’s cost and selling price changed over time | Margin management |
| Stock-Count Discrepancy | Differences found during a stock count | Loss control and adjustments |

**User Workflow**
1. Open the reports area (or use the **Daily Sales Report** button at the till).
2. Choose the report and, where asked, the dates or filters.
3. View or print the report.

**Validations & Business Rules**
- Reports reflect completed sales and recorded cash movements.
- Some reports are limited to managers and administrators.

**Example**
Each Monday the manager runs Top Sellers for the previous week to decide what to reorder and
which lines to promote.

<div style="page-break-after: always;"></div>

---

## 40. Glossary of Terms

| Term | Simple Meaning |
|------|----------------|
| **Session / Shift** | A cashier’s working period at the till, from opening to closing |
| **Float** | The cash placed in the drawer at the start of a shift for giving change |
| **Cart / Order** | The list of items in the current sale |
| **Line** | A single item row within a sale |
| **Void** | Removing an item, or cancelling a sale, with a record kept |
| **Unit** | A single item (e.g. one bottle) |
| **Case / Pack** | A multi-item selling quantity (e.g. a case of 12) at its own price |
| **Bundle / Combo** | Several products sold together as one item at one price |
| **Barcode** | The scannable code that identifies a product |
| **Payment Method** | A way to pay: cash, card, gift card, store credit, or account |
| **Card Surcharge** | A small extra fee added when paying by card |
| **Store Credit** | A balance a customer can spend, often from a return or gift |
| **On Account** | Taking an order now and paying for it later |
| **Reservation / Hold** | Setting stock aside for a customer to collect later |
| **In-House Order** | Products taken with no charge (e.g. tasting, breakage), recorded with a reason |
| **Cash In / Cash Out** | Recording cash added to or removed from the drawer during a shift |
| **Reconciliation** | Checking the counted cash against what the system expects at close |
| **Token Number** | A short reference number printed on the receipt |
| **Receipt** | The printed proof of a purchase |

<div style="page-break-after: always;"></div>

---

## 41. Quick Button Reference

A one-page reminder of the main buttons cashiers use.

| Button | What It Does | Where |
|--------|--------------|-------|
| Payment | Go to the payment screen | Sales screen |
| Customer | Attach a customer to the sale | Sales screen |
| Check Age | Check a customer’s age from their licence | Sales screen |
| + / − | Increase or decrease a line’s quantity | On a cart line |
| Void Item / Void Sales | Remove an item or cancel the sale | Sales screen |
| In House | Record items at no charge with a reason | Sales screen |
| Reserve Order | Hold an order and its stock for later | Sales screen |
| Reserve Product / Unreserved Product | Hold or release stock of a product for a customer | Sales screen |
| On Account | Save an unpaid order, or collect a saved one | Sales / payment screen |
| Open Cash Drawer | Open the drawer with no printout | Sales / payment screen |
| Put Money In / Take Money Out | Record cash added or removed | Actions menu |
| Cash In-Out Statement | Print a cash-movement summary | Actions menu |
| Daily Sales Report | Print the current shift’s sales summary | Actions menu |
| Reprint Receipt | Print a copy of an earlier receipt | Sales screen |
| Send Payment | Send the amount to the card machine | Payment screen |

---

<div align="center">

*— End of QwikPOS User Functional Guide —*

**Version 1.0 · Written in plain language for everyday users**

</div>

