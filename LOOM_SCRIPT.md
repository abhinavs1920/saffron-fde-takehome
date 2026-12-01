# Loom walkthrough script (target: about 9 minutes, transcript ON)

Read it your own way - these are beats, not a recitation. Record your screen with the
live link open: https://saffron-fde-takehome-bvistqkv7wo5jylwjyzd9g.streamlit.app/

**0:00 - Intro (30s)**
"Hi, I'm Abhinav. This is the Saffron Valley Foods take-home. One link: it matches every
November bank credit to its invoice, tells Meera who owes what on 30 Nov, and builds the
Friday payment run. It never moves money and never posts to Tally - it recommends, a
person releases. Everything you'll see is labelled draft, based on the files I received
on 1 Dec."

**0:30 - Collections matching (1.5 min)**
Open the Collections matching tab.
"26 credits across the two bank accounts in November. 18 matched automatically. The
interesting ones: Konkan's 1.4 lakh RTGS just says 'SEP NOV BILLS' - it splits exactly
across three invoices. Nandi's transfer names the wrong invoice but the payer and amount
pin it to Sai Krupa's INV-1034 - matched, but flagged for a one-time eyeball. Om Sai got
paid from two UPI handles, one is the store's contact Ramesh Kulkarni.
Four credits genuinely need a person: Godavari took an early-pay discount it hadn't
earned, Ganesh short-paid 2,000, Patil paid the same invoice twice, and Metro withheld
1.05 lakh citing a credit note that has no approver - so under Meera's own rule that
money is still owed. Four more aren't customer money at all: a bounced cheque, bank
interest, a GST refund, and an internal transfer between Meera's own accounts."

**2:00 - Who owes what (2 min)**
Open Who owes what.
"Receivables at 30 Nov: 13.58 lakh gross, 12.85 net of Patil's duplicate payment. The
team told Meera 15.4 and she suspected more. It's actually LESS. This bridge reproduces
the team's number exactly - Tally billed minus Northstar receipts, 15.31 lakh - and then
walks every correction: a duplicated voucher in Tally, the bounced cheque counted twice,
the duplicate Patil payment, the Coastal receipts the team never saw. It ties out to the
rupee. DSO is 32.8 days on these numbers. Meera promised the board 25 by year end. I'll
be direct: that's a collections target, not an automation promise - it needs about 3.1
lakh collected faster. What this tool does is give the team the daily chase list to do
it."

**4:00 - Stop supplying (45s)**
Open Stop supplying.
"Two credit holds I'd put to Meera on Monday: Metro - 4.2 lakh overdue and disputing a
credit note sales never got approved - and Vidarbha, whose cheque bounced in November.
Godavari and Wardha Kirana are watch-list: one took a discount it hadn't earned, the
other isn't even in the customer master and has a malformed GSTIN."

**4:45 - Friday payment run (1.5 min)**
Open Friday payment run.
"Pay 6.64 lakh this Friday: Nashik and Deccan Logistics are overdue, Rathi gets 46 of
50 bags' worth - 69,000 - holding 6,000 until the short delivery is resolved, and Kisan's
new bill inside its 2% discount window, saving 4,800. The floor holds: 11.96 lakh left
in Northstar against the 10 lakh salary floor.
Now what I deliberately did NOT do. Both Sharma Packaging bills are held: their bank
change came from a look-alike email domain - sharma-packagng, missing an i. That is a
classic payment-fraud pattern; someone calls them on the number already on file before
anything moves. Bharat Cartons has no approver. Two bills on the open list were already
paid per the bank - the list is stale. And I did not stretch anyone to 60 days: for the
MSME vendors that's illegal past 45 days, and for the rest it breaks 'never pay late'."

**6:15 - It updates live (1 min)**
Sidebar.
"Meera said the numbers change. Every input is replaceable here - drop a new statement
or register in and every figure on the page recomputes. No code edits. When the bank API
finally lands, it feeds this same seam."

**7:15 - Code and judgment (1.5 min)**
Open the GitHub repo.
"Python, one engine, about 700 lines, no framework. run.py regenerates the three CSVs;
app.py is this page. DECISIONS.md lists every judgment call: the Shree Balaji duplicate
master records treated as one customer at 30 days, the 60-day stretch refused, the DSO
pushback, the fraud hold, and the fact that the submission form said it lists exact CSV
columns - it doesn't, so the columns are self-describing. AI_USE.md says exactly where
AI was used: transcription and first-draft code, with every output hand-checked against
the source files, and all judgment calls mine."

**8:45 - Close (15s)**
"That's the system: matched money, a receivables number Meera can defend to the board,
and a Friday run that pays on time without breaking the law or the floor. Thanks."

(If Meera writes again before the deadline: add 30-60s on what changed and how you handled it.)
