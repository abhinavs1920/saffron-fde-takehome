# AI_USE.md

The task said "Use AI as much as you like. Just tell us how." Here is how.

## What AI did

I used an AI assistant (Claude, running as my Instinct agent) heavily, as a pair
programmer and data-entry clerk:

- **Reading the inputs.** Transcribed the Coastal bank PDF into `coastal_statement.csv`
  and read the 4 Nagpur invoice PDFs (NGP-0091 is a scan) into `nagpur_invoices.csv`.
  Every transcribed number was checked against the running bank balance (the statement's
  own closing-balance column ties out, which catches transcription errors).
- **Writing the code.** The matching engine (`recon/engine.py`), the command-line
  pipeline (`run.py`) and the Streamlit page (`app.py`) were drafted by AI and then
  debugged and corrected by me - the first draft had real bugs (a mislabelled cash
  figure, an MSME rule applied with the wrong test), which I found by hand-checking
  every output against the source files before shipping.
- **Drafting the documents.** DECISIONS.md and the README were drafted by AI from the
  verified numbers and edited by me.

## What the human did

- Every judgment call in DECISIONS.md is mine: treating the two Shree Balaji records as
  one customer at 30 days, holding the Sharma Packaging bills, refusing the 60-day
  stretch for MSME vendors, refusing to promise DSO 25, and keeping a human between any
  recommendation and any payment.
- I verified the reconciled receivables figure, the bridge to the team's Rs 15.4 lakh,
  and the Friday run line by line against the bank statements and the invoice register.
- The Loom walkthrough is recorded by me.

## Why I worked this way

The AI is fast at transcription and first-draft code; it is also confidently wrong
sometimes, which is why nothing it produced went into the deliverable without a check
against the source documents. The judgment calls - the part this job is actually about -
stayed with me.
