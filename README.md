---
title: Saffron Valley Foods - November money review
emoji: 🧾
sdk: streamlit
app_file: app.py
pinned: false
---

# Saffron Valley Foods - November money review

One link that shows Meera (CFO):

1. **Every November bank credit** across both accounts (Northstar + Coastal): what
   matched an invoice, what needs a person, and why - 26 credits, 19 matched
   automatically, 3 needing a decision, 4 excluded (interest, GST refund, bounced
   cheque, internal transfer).
2. **Who owes what as of 30 Nov** - Rs 12,53,390 gross / Rs 11,79,890 net, with the
   full bridge from the team's ~Rs 15.4 lakh, the ageing, DSO, and a scored
   stop-supply list.
3. **The recommended Friday payment run** - who gets paid, who is held and why
   (fraud flag, duplicates, stale bills, short GRN), with a cash check against the
   Rs 10 lakh Northstar salary floor.

Replace any input from the sidebar (or drop a new file into `inputs/`) and every number
recomputes. **No code edits needed. The tool never moves money and never posts to any
ledger** - it reads files and recommends; a person releases payments and imports receipts.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py          # the live page
python run.py                 # regenerate outputs/*.csv from inputs/
```

## Layout

```
app.py                  Streamlit page (the live link)
run.py                  One-command pipeline: inputs/ -> outputs/*.csv
recon/engine.py         Matching, ageing, bridge, DSO, stop-supply, Friday run
config.json             As-of date, run date, salary floor, credit-day defaults
inputs/                 Source files as received 1 Dec 2026 (bank PDF typed to CSV)
outputs/                matches.csv, ageing.csv, friday_payment_run.csv
DECISIONS.md            Every judgment call, pushback and assumption
AI_USE.md               How AI was used
```

## Notes

- All figures are **Draft, based on files received 1 Dec 2026**, including Meera's
  second email of 1 Dec (Metro CN-0042 approved; Sharma Packaging paid to the verified
  account only - see DECISIONS.md, UPDATE section).
- `inputs/coastal_statement.csv` is a faithful transcription of the Coastal PDF
  (`inputs/coastal_bank_collections_nov2026.pdf`); the closing balances tie out.
- The bank API has no spec yet. The file-drop boundary in `inputs/` is the same seam
  the API would feed; swapping it in later is a small change.
