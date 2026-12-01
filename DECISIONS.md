# DECISIONS.md - Saffron Valley Foods, November money review

All numbers below: **Draft, based on files received 1 Dec 2026.**

## UPDATE - Meera's second email (1 Dec 2026, 5:50 PM IST)

Two things changed; both are applied and every figure on the page and in the CSVs now
reflects them (original analysis kept below for the audit trail):

1. **Metro's CN-0042 (Rs 1,05,000) is now approved by Meera herself** (her email is the
   approval; "Approved By" in credit_notes.csv records it). Metro's 26 Nov payment of
   Rs 4,20,000 now settles INV-0995 in full. Metro still owes Rs 3,15,000 on INV-1002
   (34 days overdue) and Rs 4,72,500 not yet due - the credit-hold recommendation stands,
   but the reason is now slow payment, not the dispute. Meera may reasonably override
   for a key account; the tool recommends, she decides.
2. **Sharma Packaging goes INTO Friday's run - paid ONLY to the bank account already on
   file.** Meera asked to "use the new bank details their accounts team emailed." Those
   details came from a look-alike domain (sharma-packagng.in, missing an 'i') - that is
   still a live fraud indicator, and a phone call does not launder it. The fraud-safe way
   to pay an escalating MSME vendor: pay to the long-standing account on file (ending
   4410) and verify the change request by calling the number already on file; update the
   master only after that call. So B-506 (Rs 1,64,000, past the MSMED 45-day limit) is
   paid Friday to the verified account; B-514 (Rs 98,000, due 21 Dec) stays held pending
   verification and will pay on its normal run. "If your tool can pay him today": it
   cannot - the tool never moves money, Friday is the vehicle, and the Rs 10L Northstar
   floor still holds (Rs 10,32,051 left after the run, Rs 32,051 of headroom).

New headline numbers: **19 credits auto-matched, 3 need a person, 4 excluded. AR
Rs 12,53,390 gross / Rs 11,79,890 net. Overdue Rs 4,20,630. DSO 30.1 net / 32.0 gross.
Friday run pays Rs 8,28,700.**

## What I built first, and why

The brief said I would not finish everything in 4 hours and that choosing is part of the
task. I built all five of Meera's asks as far as they can responsibly go without moving
money, in this order:

1. **Collections matching (ask 1) first** - it is the foundation. Until every bank credit
   is tied to an invoice, the receivables number, the stop-supply list and DSO are all
   guesses. 26 November credits: 19 matched automatically, 3 need a person's decision,
   4 excluded (not customer money at all). [Counts updated after Meera's second email -
   see the UPDATE section.]
2. **Who owes what (ask 2)** - falls out of matching. Reconciled figure: **Rs 12,53,390
   gross / Rs 11,79,890 net** of the Patil unapplied credit (Rs 13,58,390 / Rs 12,84,890
   before Meera approved CN-0042 - see UPDATE). The team's ~Rs 15.4 lakh
   reproduces exactly as "Tally billed minus Northstar receipts" (Rs 15,31,472) and is
   **overstated, not understated** - it double-counts real money. The full bridge is on
   the live page.
3. **Stop-supply list (ask 3)** - a scored recommendation from the ageing, not a vibe.
4. **Friday payment run (ask 5)** - a recommended run with a cash check against the
   Rs 10L Northstar floor.
5. **DSO (ask 4)** - measured and explained; the 25-day promise is addressed below.

What I deliberately did **not** build:

- **Posting receipts to Tally.** The brief for this exercise forbids posting to any
  ledger, and there is no Tally API in the files. The matching output (matches.csv) is
  exactly the posting file Tally's import would take; the last step is a human pressing
  import. I would want a dry-run against a Tally sandbox before letting anything post
  itself.
- **A live bank-API feed.** The bank has no spec yet ("soon"). The automation boundary is
  a file drop: put the new statement CSV in `inputs/` (or upload it in the sidebar) and
  every number on the page recomputes with no code edits. That is the same seam a bank
  API would feed, so wiring the API later is a small change, not a rebuild.

## Pushback on Meera's asks (she asked for judgment, so here it is)

- **"Confirm DSO 36 to 25 by 31 Dec."** I can't confirm that, and nobody honestly can.
  DSO here measures **30.1 days** (net receivables / Nov credit sales x 30; 32.0 gross -
  the reported 36 is consistent with a gross basis). Hitting 25 means collecting about
  **Rs 2.0 lakh faster** than November's pace. Automation can produce the daily chase
  list, the stop-supply holds and the discount flags - it cannot make Metro or Vidarbha
  pay. What I commit to: the tooling that makes 25 possible. The number itself is a
  collections target for the team, not an automation deliverable.
- **"Pay every approved bill automatically" vs "never move money."** These conflict. I
  produce a recommended run; a person releases each payment in the bank. Auto-pay can
  come later, after a few clean supervised runs and dual approval - not week one.
- **"Stretch everyone else to 60 days."** Partly illegal, partly self-defeating. MSME
  vendors (Nashik, Sharma Packaging, Rathi) cannot be stretched past 45 days from bill
  date - MSMED Act s.15, with s.16 interest at 3x the RBI rate and s.43B(h) tax
  disallowance. Stretching the others past agreed terms breaks "never pay anyone late"
  and burns supplier goodwill for a cosmetic year-end cash number. The run pays on agreed
  terms and takes every early-pay discount (Kisan B-515: 2% saved, Rs 4,800).
- **"Ignore the credit notes file" vs "only ones with an Approved By count."** I applied
  her later, more specific rule: approved credit notes count, unapproved ones don't.
  Consequence at build time: Metro's CN-0042 (Rs 1,05,000, no approver) did **not** reduce
  what Metro owed. Meera approved it in her second email, so it now counts - the input
  file records her as the approver and every figure recomputed.
- **"The form lists the exact columns."** It doesn't - the submission form lists only the
  file names. I used self-describing columns: matches.csv is one row per bank credit,
  ageing.csv one row per invoice, friday_payment_run.csv one row per open bill.

## Data problems found (each one is handled in code, not by hand)

1. **INV-1027 appears twice in the Tally export** (same date, amount, party). Counted
   once. Someone should delete the duplicate voucher in Tally.
2. **Bounced cheque 004512** (Vidarbha, Rs 39,900): deposited 7 Nov, returned 9 Nov with
   Rs 590 charges, repaid 28 Nov. The naive method counts it as received twice and still
   owes. Handled: excluded at deposit, matched at repayment. The Rs 590 charge should be
   recovered from Vidarbha - it is not in the invoice set.
3. **Patil & Sons paid INV-1012 twice** (Rs 73,500 on 6 Nov and 20 Nov). The second sits
   as an unapplied credit. Decision needed: refund or hold against the next invoice.
   (Net receivables are shown after it.)
4. **Metro short-paid INV-0995 by Rs 1,05,000**, citing a then-unapproved credit note.
   Under Meera's rule they still owed it at build time. Superseded by her approval on
   1 Dec - the invoice is now settled in full; Rs 3,15,000 on INV-1002 is the remaining
   overdue exposure.
5. **Godavari took a 2% early-pay discount it had not earned** on INV-1018 (paid day 24
   of "2/10 net 30") - Rs 1,680 still owed. On INV-1038 the discount was earned (day 7);
   settled in full.
6. **Shree Balaji has two customer-master records sharing one GSTIN** (C01, 30 days, and
   C13 "Sri Balaji Traders Pvt Ltd", 45 days, added by sales in Oct, same contact). I
   treat them as one customer and use **30 days** (the original terms; the new record
   looks like a terms stretch smuggled in as a duplicate). Switchable in the sidebar.
7. **Sharma Packaging bank-account change came from a look-alike domain**
   (sharma-packagng.in, note the missing 'i'). Initially both Sharma bills were HELD.
   After Meera's second email (owner escalating, B-506 past the MSMED 45-day limit):
   B-506 is paid Friday **to the account already on file, never the emailed details**,
   with phone verification before any master update; B-514 stays held until verified.
   Paying to the long-standing account is the fraud-safe way to pay: a real vendor is
   not harmed, a fraudster gets nothing.
8. **Stale open-bills list:** B-503 (Nashik, Rs 2,86,000) was paid 15 Nov and B-512
   (Kisan, Rs 1,90,000) on 28 Nov per the bank statement. Do not pay again; purchase
   should clean the list.
9. **Duplicate vendor bill:** B-508 and B-509 are the same Deccan Logistics invoice
   DL/1187. Pay one.
10. **Rathi Chillies short GRN** (46 of 50 bags): pay 46/50 = Rs 69,000, hold Rs 6,000
    until the 4 bags are credited or delivered. Micro-MSME, already past terms - do not
    sit on the whole bill.
11. **Narration typos matched on evidence, flagged for a person:** Nandi's 25 Nov IMPS
    says "INV1043" but pays Sai Krupa's INV-1034 (payer and amount agree exactly);
    Om Sai's invoice was paid from two UPI handles (Ramesh Kulkarni is the Om Sai
    contact); Kaveri Holdings LLP paid Kaveri Mart LLP's bill (group company per the
    master). Konkan's Rs 1,40,000 RTGS "SEP NOV BILLS" splits exactly across INV-1007,
    1008 and 1033.
12. **Not customer money:** quarterly sweep interest (Rs 18,432), the GST refund
    (Rs 23,640), and the Rs 2,00,000 Coastal credit (internal sweep from Northstar -
    the two accounts are Meera's own; it nets to zero across the pair). All excluded.
13. **TDS u/s 194Q** (Deccan, 0.1%): treated as settled in full with the TDS noted as a
    tax asset, not customer arrears.
14. **Wardha Kirana Stores** (NGP-0090, Rs 21,000, unpaid): not in the customer master
    and its GSTIN on the invoice is malformed (14 characters). Verify before the next
    dispatch.
15. **Ganesh short-paid NGP-0089 by Rs 2,000.** Small, but it is open until someone
    clears it.

## Assumptions written down (per Meera's instruction)

- "As of 30 Nov" uses value dates on the statements provided.
- Credit days come from the customer master; unknown customers (Wardha) default to 30.
- The Friday run date is 4 Dec 2026; the salary floor is Rs 10,00,000 in Northstar.
- Coastal cash is not counted toward the payment-run budget (configurable).
- Early-pay discounts are taken only when the run date is inside the discount window.
- Receipts with a payer+amount exact match but a wrong or missing invoice reference are
  matched and flagged `MATCHED_CHECK` - a person eyeballs them once, they don't block.
