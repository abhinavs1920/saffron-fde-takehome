# Loom walkthrough script (target: UNDER 5 minutes - free Loom caps at 5, transcript ON)

Read it your own way - these are beats, not a recitation. Record your screen with the
live link open: https://saffron-fde-takehome-bvistqkv7wo5jylwjyzd9g.streamlit.app/
Roughly 620 spoken words = about 4:30 at a natural pace. Don't rush; if a section runs
long, drop the bracketed sentence.

**0:00 - Intro (15s)**
"Hi, I'm Abhinav. This is the Saffron Valley Foods take-home: one link that matches
every November bank credit to its invoice, shows who owes what on 30 Nov, and builds
the Friday payment run. It never moves money and never posts to Tally - it recommends,
a person releases. Everything is labelled draft, based on the files received 1 Dec."

**0:15 - Collections matching (60s)**
Open the Collections matching tab.
"26 November credits. 18 matched automatically - Konkan's 1.4 lakh RTGS just says
'SEP NOV BILLS' but splits exactly across three invoices; Nandi's transfer names the
wrong invoice but the payer and amount pin it down. Four credits genuinely need a
person: Godavari took a discount it hadn't earned, Ganesh short-paid 2,000, Patil paid
twice, and Metro withheld 1.05 lakh citing a credit note with no approver - under
Meera's own rule, that money is still owed. [Four more aren't customer money at all:
a bounced cheque, interest, a GST refund, an internal transfer.]"

**1:15 - Who owes what (75s)**
Open Who owes what.
"Receivables at 30 Nov: 13.58 lakh gross, 12.85 net. The team told Meera 15.4 and she
suspected more. It's actually less. This bridge reproduces their number exactly - 15.31
lakh, Tally minus Northstar - then walks every correction to the rupee: a duplicated
voucher, the bounced cheque counted twice, Patil's double payment, Coastal receipts the
team never saw. DSO is 32.8 days. Meera promised the board 25 by year end - I'll be
direct: that's a collections target, not an automation promise. [What this tool gives
the team is the daily chase list to hit it.]"

**2:30 - Stop supplying (25s)**
Open Stop supplying.
"Two credit holds for Monday: Metro - 4.2 lakh overdue and disputing an unapproved
credit note - and Vidarbha, whose cheque bounced. Godavari and Wardha Kirana are
watch-list."

**2:55 - Friday payment run (75s)**
Open Friday payment run.
"Pay 6.64 lakh Friday: Nashik and Deccan are overdue, Rathi gets 69,000 holding 6,000
until the short delivery resolves, Kisan inside its 2% discount window. The floor
holds: 11.96 lakh left against the 10 lakh salary floor. What I deliberately did NOT
do: both Sharma Packaging bills are held - their bank-change email came from a
look-alike domain, sharma-packagng, missing an i. Classic fraud pattern; someone calls
the number already on file before anything moves. [Bharat Cartons has no approver, and
two bills on the open list were already paid per the bank.] And I did not stretch
anyone to 60 days: for MSME vendors that's illegal past 45."

**4:10 - Live + code (35s)**
Sidebar, then GitHub.
"Every input is replaceable - drop in a new statement and every figure recomputes, no
code edits. Python, one engine, run.py regenerates the CSVs, app.py is this page.
DECISIONS.md lists every judgment call, AI_USE.md says exactly where AI helped and
that every number was hand-checked."

**4:45 - Close (10s)**
"Matched money, a receivables number Meera can defend to the board, and a Friday run
that pays on time without breaking the law or the floor. Thanks."

(If Meera writes again before the deadline: add 20-30s on what changed and how you
handled it - and trim a bracketed sentence to stay under 5.)
