"""Saffron Valley Foods - November collections, receivables and the Friday payment run.

Meera opens one link and sees:
  1. every November bank credit: what matched, what needs a person, and why
  2. who owes what as of 30 Nov
  3. the recommended Friday payment run
Replace any input from the sidebar and the page recomputes. No code edits needed.
This app never moves money and never posts to any ledger. It reads files and recommends.
"""
import os
import shutil
import tempfile
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from recon import engine as E

st.set_page_config(page_title="Saffron Valley Foods - Nov money review", layout="wide")

DRAFT = "Draft, based on files received 1 Dec 2026"
ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_INPUTS = os.path.join(ROOT, "inputs")

INPUT_FILES = [
    ("sales_register_tally_export.csv", "Sales register (Tally export)"),
    ("nagpur_invoices.csv", "Nagpur branch invoices (not in Tally)"),
    ("customer_master.csv", "Customer master"),
    ("credit_notes.csv", "Credit notes"),
    ("northstar_bank_current_ac_01-27nov2026.csv", "Northstar bank 1-27 Nov"),
    ("northstar_28_30nov.csv", "Northstar bank 28-30 Nov"),
    ("coastal_statement.csv", "Coastal bank statement (typed from the PDF)"),
    ("vendor_master.csv", "Vendor master"),
    ("ap_open_bills.csv", "Open vendor bills"),
]

FMT = lambda x: f"Rs {x:,.0f}"


@st.cache_data(show_spinner=False)
def compute(files_sig, asof_s, run_s, floor, sb_days):
    """files_sig: tuple of (filename, bytes) for every effective input. Rebuilds a temp
    inputs dir from the signature so any replaced file forces a recompute."""
    tmp = tempfile.mkdtemp(prefix="saffron_")
    for fn, blob in files_sig:
        with open(os.path.join(tmp, fn), "wb") as fh:
            fh.write(blob)
    cfg = E.load_config(os.path.join(ROOT, "config.json"))
    cfg["as_of_date"] = asof_s
    cfg["friday_run_date"] = run_s
    cfg["northstar_floor"] = float(floor)
    cfg["shree_balaji_credit_days"] = int(sb_days)
    asof = E._d(asof_s)
    res = E.run_matching(tmp, cfg)
    matches = sorted(res["results"].values(), key=lambda r: (r["date"], r["ref"]))
    age = E.ageing(res, asof)
    summ = E.ar_summary(res, asof)
    dso_net, nov_sales = E.dso(res, asof, summ["net_open"])
    dso_gross, _ = E.dso(res, asof, summ["gross_open"])
    bridge_rows, bridge_ok, team_repro = E.bridge(res, asof, cfg)
    stop = E.stop_supply(res, asof)
    fr, fs = E.friday_run(tmp, cfg, res)
    bank_problems = res["bank_problems"]
    shutil.rmtree(tmp, ignore_errors=True)
    return dict(matches=matches, ageing=age, summary=summ, dso_net=dso_net, dso_gross=dso_gross,
                nov_sales=nov_sales, bridge=bridge_rows, bridge_ok=bridge_ok, team_repro=team_repro,
                stop=stop, friday=fr, friday_summary=fs, bank_problems=bank_problems,
                inv_flags=res["inv_flags"], unapplied=res["unapplied"])


# ---------------- sidebar: inputs ----------------
st.sidebar.header("Inputs")
st.sidebar.caption("Defaults are the files received on 1 Dec 2026. Upload a replacement to recompute - no code edits.")
uploaded = {}
for fn, label in INPUT_FILES:
    up = st.sidebar.file_uploader(label, type=["csv"], key=fn)
    if up is not None:
        uploaded[fn] = up.getvalue()

files_sig = []
for fn, _ in INPUT_FILES:
    if fn in uploaded:
        files_sig.append((fn, uploaded[fn]))
    else:
        with open(os.path.join(DEFAULT_INPUTS, fn), "rb") as fh:
            files_sig.append((fn, fh.read()))

st.sidebar.header("Parameters")
asof = st.sidebar.date_input("Receivables as of", date(2026, 11, 30))
run_date = st.sidebar.date_input("Friday payment run date", date(2026, 12, 4))
floor = st.sidebar.number_input("Northstar minimum balance (salary floor)", value=1_000_000, step=50_000)
sb_days = st.sidebar.selectbox("Shree Balaji credit days (duplicate master record)", [30, 45], index=0,
                               help="Two records share one GSTIN: C01 (30 days) and C13 (45 days, added by sales in Oct). Default 30; see DECISIONS.md.")

data = compute(tuple(files_sig), asof.isoformat(), run_date.isoformat(), floor, sb_days)

# ---------------- header ----------------
st.title("Saffron Valley Foods - November money review")
st.caption(f"**{DRAFT}** · As of {asof:%d %b %Y} · Read-only: this tool never moves money and never posts to Tally or any bank.")
s = data["summary"]
fs = data["friday_summary"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Receivables at 30 Nov (gross)", FMT(s["gross_open"]), help="Sum of open invoice balances")
c2.metric("Unapplied credits", FMT(s["unapplied_credits"]), help="Money received not paying any invoice (Patil duplicate)")
c3.metric("Net receivables", FMT(s["net_open"]))
c4.metric("Overdue", FMT(s["overdue"]), help=f"Past agreed credit terms at {asof:%d %b}")
st.caption(f"All board numbers on this page: {DRAFT}.")

if data["bank_problems"]:
    st.error("Bank statement continuity problems: " + "; ".join(data["bank_problems"]))

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Collections matching", "Who owes what", "Stop supplying", "Friday payment run", "Assumptions"])

# ---------------- tab 1: matching ----------------
with tab1:
    m = data["matches"]
    n_match = sum(1 for r in m if r["status"] in ("MATCHED", "MATCHED_CHECK"))
    n_np = sum(1 for r in m if r["status"] == "NEEDS_PERSON")
    n_ex = sum(1 for r in m if r["status"] == "EXCLUDED")
    c1, c2, c3 = st.columns(3)
    c1.metric("Bank credits in Nov", len(m))
    c2.metric("Matched automatically", f'{n_match} ({n_match/len(m):.0%})')
    c3.metric("Needs a person", n_np, help=f"Plus {n_ex} excluded: bounced cheque, bank interest, GST refund, internal transfer")
    df = pd.DataFrame(m)[["date", "bank", "ref", "description", "amount", "status", "invoices", "applied", "customer", "reason"]]
    df.columns = ["Date", "Bank", "Ref", "Narration", "Amount", "Status", "Invoice(s)", "Applied", "Customer", "Why"]
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button("Download matches.csv", pd.DataFrame(m).to_csv(index=False), "matches.csv", "text/csv")
    with st.expander("What 'needs a person' means here"):
        st.write("Every one of the 4 open items is a real business decision, not a matching failure:")
        for r in m:
            if r["status"] == "NEEDS_PERSON":
                st.markdown(f"- **{r['ref']} ({r['customer']}, {FMT(r['amount'])})** - {r['reason']}")
    if data["unapplied"]:
        with st.expander("Unapplied credits (money in bank, not against any invoice)"):
            st.dataframe(pd.DataFrame(data["unapplied"]), use_container_width=True, hide_index=True)

# ---------------- tab 2: ageing ----------------
with tab2:
    st.subheader(f"Who owes what as of {asof:%d %b %Y}")
    st.caption(DRAFT)
    bycust = pd.DataFrame([{"Customer": k, "Open (Rs)": v} for k, v in s["by_customer"].items()]).sort_values("Open (Rs)", ascending=False)
    st.bar_chart(bycust.set_index("Customer"))
    buckets = pd.DataFrame([{"Bucket": k, "Open (Rs)": v} for k, v in s["by_bucket"].items()])
    st.dataframe(buckets, use_container_width=True, hide_index=True)
    ag = pd.DataFrame(data["ageing"])
    st.dataframe(ag, use_container_width=True, hide_index=True)
    st.download_button("Download ageing.csv", ag.to_csv(index=False), "ageing.csv", "text/csv")

    st.subheader("DSO")
    st.write(f"Simple 30-day DSO on these numbers: **{data['dso_net']:.1f} days** (net receivables / November credit sales of {FMT(data['nov_sales'])} x 30). "
             f"On gross receivables it is {data['dso_gross']:.1f}. The reported 36 days is consistent with a gross, countback-style calc. "
             "Cutting to 25 days by 31 Dec means bringing net receivables down to about Rs 9.8 lakh on the November run-rate, i.e. collecting roughly Rs 2.0 lakh faster than November's pace - see DECISIONS.md for why that is a collections target, not an automation promise.")

    with st.expander("Reconciliation: why the team says ~Rs 15.4 lakh and the reconciled figure is Rs 12.5 lakh"):
        st.write("Meera asked: the team says about Rs 15.4 lakh, she thinks it is more. **It is actually less.** "
                 "The team number is reproducible as Tally-billed minus Northstar receipts, and it double-counts real money:")
        bt = pd.DataFrame([{"Step": a, "Change (Rs)": b, "Running (Rs)": c} for a, b, c in data["bridge"]])
        st.dataframe(bt, use_container_width=True, hide_index=True)
        st.caption(f"Team-style number reproduced at {FMT(data['team_repro'])} ('about Rs 15.4 lakh'). Bridge ties out exactly: {data['bridge_ok']}.")

# ---------------- tab 3: stop supplying ----------------
with tab3:
    st.subheader("Which distributors to stop supplying from Monday")
    st.caption(DRAFT + " · Recommendations for Meera to approve, not automatic actions.")
    st.dataframe(pd.DataFrame(data["stop"])[["customer", "open", "overdue", "max_days", "score", "call", "reasons"]].rename(
        columns={"customer": "Customer", "open": "Open (Rs)", "overdue": "Overdue (Rs)", "max_days": "Worst days overdue",
                 "score": "Risk score", "call": "Recommendation", "reasons": "Why"}),
        use_container_width=True, hide_index=True)
    st.write("**Short version:** credit-hold Metro FreshMart (Rs 3.15L overdue, 34 days on the oldest bill; their Rs 1.05L credit note CN-0042 was approved by Meera on 1 Dec, so the dispute is closed and what remains is slow payment) "
             "and Vidarbha Trading (cheque bounced in Nov, 36 days overdue on the oldest bill). Chase Godavari (took an unearned early-pay discount) "
             "and verify Wardha Kirana (not in the customer master, malformed GSTIN) before the next dispatch. Everyone else is current.")

# ---------------- tab 4: friday run ----------------
with tab4:
    st.subheader(f"Friday payment run - {run_date:%d %b %Y}")
    st.caption(DRAFT + " · A recommended run only. Nothing is paid automatically; a person releases each payment in the bank.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Northstar balance", FMT(fs["northstar_balance"]))
    c2.metric("Salary floor", FMT(fs["floor"]))
    c3.metric("Recommended payments", FMT(fs["recommended_total"]))
    c4.metric("Northstar after run", FMT(fs["northstar_after_run"]),
              delta=f"+{FMT(fs['headroom_after_run'])} above floor", delta_color="off")
    fr = pd.DataFrame(data["friday"])
    st.dataframe(fr, use_container_width=True, hide_index=True)
    st.download_button("Download friday_payment_run.csv", fr.to_csv(index=False), "friday_payment_run.csv", "text/csv")
    st.write("**Held back, deliberately:** Sharma Packaging's second bill (bank-change email came from a look-alike domain - their overdue MSME bill B-506 IS being paid, but only to the bank account already on file, never the emailed new details; the change is verified by phone first), "
             "the duplicate Deccan Logistics bill, Bharat Cartons (no approver), and two bills the open-bills list still shows but the bank already paid.")
    st.write("**Not done, deliberately:** stretching vendors beyond agreed terms. MSME vendors cannot legally be stretched past 45 days, and stretching the rest breaks 'never pay late'. See DECISIONS.md.")

# ---------------- tab 5: assumptions ----------------
with tab5:
    p = os.path.join(ROOT, "DECISIONS.md")
    if os.path.exists(p):
        with open(p) as fh:
            st.markdown(fh.read())
    else:
        st.write("DECISIONS.md ships with the code bundle.")
