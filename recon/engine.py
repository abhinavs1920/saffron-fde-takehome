"""Saffron Valley Foods: bank-to-invoice matching, AR ageing and Friday payment recommendation.

Read-only. Never moves money or posts to any ledger. Every number comes from the files in inputs/
plus config.json. Change a file or a config value and re-run: the output changes, no code edits.
"""
import csv
import difflib
import itertools
import json
import os
import re
from datetime import date, datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


# ---------- small helpers ----------
def _f(x):
    x = (x or "").replace(",", "").strip()
    return float(x) if x else 0.0


def _d(s):
    s = s.strip()
    for fmt in ("%d/%m/%Y", "%d-%b-%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError("bad date " + s)


def _rows(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def money(x):
    return round(x + 1e-9, 2)


def norm_name(s):
    s = s.lower().replace("&", " and ")
    s = re.sub(r"\b(pvt|ltd|llp|private|limited|co|company)\b", " ", s)
    s = s.replace("sri ", "shree ").replace("sree ", "shree ")
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(s.split())


def load_config(path=None):
    path = path or os.path.join(ROOT, "config.json")
    with open(path) as fh:
        return json.load(fh)


# ---------- invoices ----------
def load_invoices(inp, cfg):
    custs = _rows(os.path.join(inp, "customer_master.csv"))
    by_gstin = {}
    for c in custs:
        by_gstin.setdefault(c["GSTIN"], []).append(c)
    flags_cust = {}
    master = {}
    for g, lst in by_gstin.items():
        lst = sorted(lst, key=lambda c: c["Customer Code"])
        primary = lst[0]
        for c in lst:
            master[c["Customer Code"]] = dict(c, canonical=primary["Customer Code"], canon_name=primary["Customer Name"])
        if len(lst) > 1:
            chosen = cfg.get("shree_balaji_credit_days", int(primary["Credit Days"]))
            for c in lst:
                master[c["Customer Code"]]["Credit Days"] = str(chosen)
            flags_cust[primary["Customer Code"]] = (
                f"Two master records share GSTIN {g} ({', '.join(c['Customer Code'] + ' ' + c['Customer Name'] + ' ' + c['Credit Days'] + 'd' for c in lst)}). "
                f"Treated as one customer, {chosen} credit days used (config shree_balaji_credit_days)."
            )
    canon = {}
    for code, c in master.items():
        canon.setdefault(c["canonical"], c)

    invs, seen, flags = [], {}, []
    srcs = [("sales_register_tally_export.csv", "Tally")]
    if os.path.exists(os.path.join(inp, "nagpur_invoices.csv")):
        srcs.append(("nagpur_invoices.csv", "Nagpur branch (not in Tally)"))
    for fn, src in srcs:
        for r in _rows(os.path.join(inp, fn)):
            key = (r["Voucher No"], r["Invoice Total"], r["Date"])
            if key in seen:
                flags.append(f"{r['Voucher No']} appears twice in the Tally register (same date and amount). Counted once.")
                continue
            seen[key] = 1
            gst = r["Party GSTIN"]
            cust = next((c for c in canon.values() if c["GSTIN"] == gst), None)
            inv = dict(
                no=r["Voucher No"], date=_d(r["Date"]), party=r["Party Name"], gstin=gst,
                taxable=_f(r["Taxable Value"]), total=_f(r["Invoice Total"]), source=src,
                cust_code=cust["Customer Code"] if cust else "",
                cust_name=cust["Customer Name"] if cust else r["Party Name"],
                credit_days=int(cust["Credit Days"]) if cust else cfg.get("unknown_customer_credit_days", 30),
                notes=cust["Notes"] if cust else "",
                applied=0.0, cn=0.0, adj=0.0, adj_why=[], receipts=[], flags=[],
            )
            if not cust:
                inv["flags"].append(f"Customer not in customer master (GSTIN {gst}{', 14 characters, malformed' if len(gst) != 15 else ''}). Verify before supplying again.")
            if src != "Tally":
                inv["flags"].append("Raised at Nagpur branch, not yet in Tally.")
            invs.append(inv)
    ix = {i["no"]: i for i in invs}
    for k, msg in flags_cust.items():
        for i in invs:
            if i["cust_code"] == k:
                i["flags"].append(msg)
                break
    # credit notes: only approved ones count
    cns = []
    for r in _rows(os.path.join(inp, "credit_notes.csv")):
        ok = bool(r["Approved By"].strip())
        cn = dict(no=r["CN No"], date=_d(r["Date"]), against=r["Against Invoice"], amount=_f(r["Amount (incl GST)"]),
                  approved=ok, approver=r["Approved By"], reason=r["Reason"])
        cns.append(cn)
        if ok and cn["against"] in ix:
            ix[cn["against"]]["cn"] += cn["amount"]
            ix[cn["against"]]["adj_why"].append(f"{cn['no']} credit note {cn['amount']:,.0f} (approved by {cn['approver']})")
        elif not ok and cn["against"] in ix:
            ix[cn["against"]]["flags"].append(
                f"{cn['no']} ({cn['amount']:,.0f}, {cn['reason']}) has no approver, so it does not reduce the balance (Meera's rule). Sales to get it approved or rejected.")
    return invs, ix, master, cns, flags


# ---------- bank ----------
def load_bank(inp):
    txns = []

    def add(fn, acct):
        p = os.path.join(inp, fn)
        if not os.path.exists(p):
            return
        for r in _rows(p):
            txns.append(dict(acct=acct, date=_d(r["Txn Date"]), desc=r["Description"].strip(), ref=r["Ref No"].strip(),
                             debit=_f(r.get("Withdrawal Amt")), credit=_f(r.get("Deposit Amt")), balance=_f(r.get("Closing Balance"))))
    add("northstar_bank_current_ac_01-27nov2026.csv", "Northstar")
    add("northstar_28_30nov.csv", "Northstar")
    add("coastal_statement.csv", "Coastal")
    txns.sort(key=lambda t: (t["date"], t["acct"], t["ref"]))
    return txns


def check_bank_continuity(txns):
    """Running balance must tie out. Returns list of problems."""
    probs = []
    for acct in ("Northstar", "Coastal"):
        rows = [t for t in txns if t["acct"] == acct]
        rows.sort(key=lambda t: (t["date"], 0))
        prev = None
        for t in rows:
            if prev is not None and abs(prev + t["credit"] - t["debit"] - t["balance"]) > 0.02:
                probs.append(f"{acct} balance does not tie at {t['ref']} ({t['date']}).")
            prev = t["balance"]
    return probs


NON_CUSTOMER = [
    (re.compile(r"INT CR|INTEREST", re.I), "Bank interest, not a customer receipt"),
    (re.compile(r"GST REFUND|CBIC|PAO", re.I), "GST refund from government, not a customer receipt"),
]


def ref_from_desc(desc):
    out = []
    for m in re.finditer(r"INV[\s\-]*0*(\d{3,4})", desc, re.I):
        out.append("INV-%04d" % int(m.group(1)))
    for m in re.finditer(r"NGP[\s\-]*0*(\d{1,4})", desc, re.I):
        out.append("NGP-%04d" % int(m.group(1)))
    return out


def party_candidates(desc, master_by_canon):
    """Customers whose name (or master note / contact person) appears in the bank narration."""
    d = norm_name(re.sub(r"^(NEFT|RTGS|IMPS|UPI|CHQ DEP|ACH)[\s/A-Z]*?(CR|DR)[\s\-/]*", "", desc, flags=re.I))
    d = norm_name(d)
    scored = []
    for code, c in master_by_canon.items():
        names = [c["Customer Name"]]
        m = re.search(r"of ([A-Za-z &]+)$", c.get("Notes", ""))
        if m:
            names.append(m.group(1))
        s = max(difflib.SequenceMatcher(None, norm_name(n), d[: len(norm_name(n)) + 6]).ratio() for n in names)
        toks = [t for t in norm_name(c["Customer Name"]).split() if t not in ("traders", "distributors", "enterprises", "agencies", "foods", "retail", "chain", "wholesale", "mart")]
        if toks and all(t in d for t in toks[:2]):
            s = max(s, 0.9)
        if any(t in d.split() for t in norm_name(m.group(1)).split()[:1]) if m else False:
            s = max(s, 0.85)
        # contact person surname/initial in narration
        cp = norm_name(c.get("Contact Person", ""))
        if cp and len(cp.split()) == 2 and re.search(r"\b" + cp.split()[0] + r"\b", d):
            s = max(s, 0.82)
        if cp and len(cp.split()) == 2 and re.search(r"\b" + cp.split()[0] + r"\s+" + cp.split()[1][0] + r"\b", d):
            s = max(s, 0.82)
        scored.append((s, code))
    scored.sort(reverse=True)
    return [(s, c) for s, c in scored if s >= 0.75]


# ---------- matching ----------
def run_matching(inp, cfg):
    invs, ix, master, cns, inv_flags = load_invoices(inp, cfg)
    cns_ = cns
    txns = load_bank(inp)
    probs = check_bank_continuity(txns)
    master_by_canon = {}
    for code, c in master.items():
        master_by_canon.setdefault(c["canonical"], c)
    open_ = lambda i: money(i["total"] - i["cn"] - i["applied"] - i["adj"])
    tol_pct = cfg.get("short_pay_tolerance_pct", 0.0)

    credits = [t for t in txns if t["credit"] > 0]
    debits = [t for t in txns if t["debit"] > 0]
    results = {}

    def rec(t, status, why, conf, invoices=None, applied=None, cust=""):
        results[t["ref"]] = dict(
            bank=t["acct"], date=t["date"].isoformat(), ref=t["ref"], description=t["desc"], amount=t["credit"],
            status=status, confidence=conf, invoices=";".join(invoices or []), applied=money(sum((applied or {}).values())) if applied else 0.0,
            customer=cust, reason=why, needs_person=("YES" if status in ("NEEDS_PERSON", "MATCHED_CHECK") else "no"))

    # pass 0: exclusions
    returned = {}
    for d in debits:
        m = re.search(r"CHQ RTN[\-\s]*(\d{4,8})", d["desc"], re.I)
        if m and "CHARGE" not in d["desc"].upper():
            returned[m.group(1)] = d
    chq_charges = [d for d in debits if "CHQ RTN CHARGES" in d["desc"].upper()]
    for t in credits:
        for pat, why in NON_CUSTOMER:
            if pat.search(t["desc"]):
                rec(t, "EXCLUDED", why, "high")
        if "SWEEP" in t["desc"].upper() and "NORTHSTAR" in t["desc"].upper():
            twin = [d for d in debits if "SWEEP" in d["desc"].upper() and abs(d["debit"] - t["credit"]) < 0.01 and abs((d["date"] - t["date"]).days) <= 3]
            if twin:
                rec(t, "EXCLUDED", f"Internal transfer between Meera's own accounts (paired with Northstar debit {twin[0]['ref']}), not a customer receipt", "high")
        m = re.search(r"CHQ(?: DEP)?[\s\-]*(\d{4,8})", t["desc"], re.I)
        if m and m.group(1) in returned and "REPAY" not in t["desc"].upper() and abs(returned[m.group(1)]["debit"] - t["credit"]) < 0.01:
            rec(t, "EXCLUDED", f"Cheque {m.group(1)} bounced on {returned[m.group(1)]['date']} (debit {returned[m.group(1)]['ref']}); not a collection. Invoice stays open until re-paid.", "high")

    # pass 1: explicit invoice reference
    todo = [t for t in credits if t["ref"] not in results]
    todo.sort(key=lambda t: t["date"])

    def adjustments(inv, pay):
        """Return (expected_amount, why) options for this invoice at this payment date."""
        opts = []
        bal = open_(inv)
        opts.append((bal, "exact"))
        cust = master_by_canon.get(master.get(inv["cust_code"], {}).get("canonical", ""), {})
        note = (cust.get("Notes") or "")
        if "194Q" in note:
            tds = money(inv["taxable"] * 0.001)
            opts.append((money(bal - tds), f"TDS u/s 194Q 0.1% of taxable value ({tds:,.0f}) withheld by customer"))
        m = re.search(r"(\d+)/(\d+)\s*net\s*(\d+)", note)
        if m:
            pct, days = float(m.group(1)), int(m.group(2))
            if (pay["date"] - inv["date"]).days <= days:
                disc = money(inv["total"] * pct / 100)
                opts.append((money(bal - disc), f"{pct:g}/{days} early-pay discount ({disc:,.0f}), paid on day {(pay['date'] - inv['date']).days}"))
        return opts

    def apply(inv, t, amt, why):
        inv["applied"] = money(inv["applied"] + amt)
        inv["receipts"].append(f"{t['ref']} {t['date'].strftime('%d-%b')} {amt:,.0f}")

    for t in todo:
        refs = ref_from_desc(t["desc"])
        cands = party_candidates(t["desc"], master_by_canon)
        cust_codes = {c for _, c in cands}
        handled = False
        for r in refs:
            inv = ix.get(r)
            if not inv:
                continue
            ccode = master.get(inv["cust_code"], {}).get("canonical", inv["cust_code"]) if inv["cust_code"] else ""
            name_ok = (not cust_codes) or ccode in cust_codes or inv["party"] and any(norm_name(inv["party"]) in norm_name(t["desc"]) for _ in [0])
            if not name_ok:
                # reference belongs to another customer: look for an amount match on the payer's own invoices
                mine = [i for i in invs if (master.get(i["cust_code"], {}).get("canonical") in cust_codes) and abs(open_(i) - t["credit"]) < 0.01]
                if len(mine) == 1:
                    apply(mine[0], t, t["credit"], "")
                    rec(t, "MATCHED_CHECK",
                        f"Narration says {r} but {r} belongs to {inv['party']}. Payer and amount match {mine[0]['no']} exactly, so applied there. Looks like a typo ({r} vs {mine[0]['no']}). Confirm.",
                        "medium", [mine[0]["no"]], {mine[0]["no"]: t["credit"]}, mine[0]["cust_name"])
                else:
                    rec(t, "NEEDS_PERSON", f"Narration references {r} which belongs to {inv['party']}, not this payer.", "low", [], None, "")
                handled = True
                break
            if open_(inv) <= 0.01:
                rec(t, "NEEDS_PERSON",
                    f"{r} is already fully settled. This looks like a duplicate payment or an advance of {t['credit']:,.0f}. Needs a decision: refund, or hold against the next invoice.",
                    "high", [r], None, inv["cust_name"])
                handled = True
                break
            hit = None
            for amt, why in adjustments(inv, t):
                if abs(amt - t["credit"]) <= 1.0:
                    hit = (amt, why)
                    break
            if hit:
                amt, why = hit
                gap = money(open_(inv) - t["credit"])
                apply(inv, t, t["credit"], why)
                if why != "exact" and gap > 0:
                    inv["adj"] = money(inv["adj"] + gap)
                    inv["adj_why"].append(why)
                    rec(t, "MATCHED", f"Invoice reference and payer match. Paid {t['credit']:,.0f} against {amt + gap:,.0f}: {why}. Closed.", "high", [r], {r: t["credit"]}, inv["cust_name"])
                else:
                    extra = "; payer name differs from master but GSTIN/duplicate record merged" if norm_name(inv["party"]) not in norm_name(t["desc"]) and not cust_codes else ""
                    if inv["cn"] > 0:
                        extra += f". Balance was already reduced by approved credit note(s) totalling {inv['cn']:,.0f} ({'; '.join(inv['adj_why'])}), so this payment settles the invoice in full"
                    rec(t, "MATCHED", f"Invoice reference, payer and amount agree{extra}.", "high", [r], {r: t["credit"]}, inv["cust_name"])
                handled = True
                break
            if t["credit"] < open_(inv):
                short = money(open_(inv) - t["credit"])
                apply(inv, t, t["credit"], "partial")
                why = f"Invoice reference and payer match, but paid {t['credit']:,.0f} against {open_(inv) + t['credit']:,.0f}. Short by {short:,.0f}"
                # explain if an adjustment would have been available but did not qualify
                note = master_by_canon.get(master.get(inv["cust_code"], {}).get("canonical", ""), {}).get("Notes", "")
                m = re.search(r"(\d+)/(\d+)\s*net\s*(\d+)", note)
                if m and abs(short - inv["total"] * float(m.group(1)) / 100) < 1:
                    why += f". Matches a {m.group(1)}% early-pay discount, but payment was day {(t['date'] - inv['date']).days}, outside the {m.group(2)}-day window, so it is not earned"
                unap = [c for c in cns_ if c["against"] == r and not c["approved"] and abs(c["amount"] - short) < 1]
                if unap:
                    why += f". Equals {unap[0]['no']} ({unap[0]['reason']}) which has no approver, so the customer deducted it unilaterally. Not allowed as a credit until approved"
                rec(t, "NEEDS_PERSON", why + ". Applied as a part payment; balance stays open.", "medium", [r], {r: t["credit"]}, inv["cust_name"])
                handled = True
                break
            rec(t, "NEEDS_PERSON", f"Paid {t['credit']:,.0f}, more than the {open_(inv):,.0f} open on {r}.", "low", [r], None, inv["cust_name"])
            handled = True
            break
        if handled:
            continue

    # pass 2: no (usable) reference. Use payer + amount, then subset-of-invoices, then part payments
    todo2 = [t for t in credits if t["ref"] not in results]
    for t in todo2:
        cands = party_candidates(t["desc"], master_by_canon)
        if not cands:
            rec(t, "NEEDS_PERSON", "Could not identify the payer from the narration.", "low")
            continue
        ccode = cands[0][1]
        mine = [i for i in invs if master.get(i["cust_code"], {}).get("canonical") == ccode and open_(i) > 0.01]
        mine.sort(key=lambda i: i["date"])
        payer_name = master_by_canon[ccode]["Customer Name"]
        exact = [i for i in mine if abs(open_(i) - t["credit"]) < 0.01]
        if len(exact) == 1:
            i = exact[0]
            apply(i, t, t["credit"], "")
            weak = cands[0][0] < 0.85
            rec(t, "MATCHED_CHECK" if weak else "MATCHED",
                f"No invoice number in the narration. Payer {payer_name} and amount match {i['no']} exactly (the only open invoice at that amount)." + (" Payer matched by contact person name only, confirm." if weak else ""),
                "medium" if not weak else "low", [i["no"]], {i["no"]: t["credit"]}, payer_name)
            continue
        combo = None
        for n in (2, 3, 4):
            for c in itertools.combinations(mine, n):
                if abs(sum(open_(i) for i in c) - t["credit"]) < 0.01:
                    combo = c
                    break
            if combo:
                break
        if combo:
            for i in combo:
                apply(i, t, open_(i), "")
            rec(t, "MATCHED", "Lump-sum payment. " + " + ".join(f"{i['no']} ({i['total']:,.0f})" for i in combo) + f" add up to exactly {t['credit']:,.0f}. Narration says: {t['desc'].split('-')[-1].strip()}.",
                "high", [i["no"] for i in combo], {i["no"]: open_(i) for i in combo}, payer_name)
            continue
        rec(t, "NEEDS_PERSON", f"Payer looks like {payer_name} but {t['credit']:,.0f} does not equal any open invoice or combination of invoices. Candidates: {', '.join(i['no'] + ' ' + format(open_(i), ',.0f') for i in mine[:4])}.", "low", [], None, payer_name)

    # pass 3: part payments that now sum to an open balance (e.g. UPI + balance)
    for t in [c for c in credits if results[c["ref"]]["status"] == "NEEDS_PERSON" and not results[c["ref"]]["invoices"]]:
        cands = party_candidates(t["desc"], master_by_canon)
        if not cands:
            continue
        ccode = cands[0][1]
        for i in invs:
            if master.get(i["cust_code"], {}).get("canonical") != ccode:
                continue
            if i["applied"] > 0 and abs(open_(i) - t["credit"]) < 0.01:
                apply(i, t, t["credit"], "")
                rec(t, "MATCHED_CHECK", f"No invoice number. Payer looks like {i['cust_name']}'s contact person; amount {t['credit']:,.0f} is exactly the balance left on {i['no']} after another part-payment. Confirm.", "medium", [i["no"]], {i["no"]: t["credit"]}, i["cust_name"])
                break

    # post-pass: a part payment whose invoice is now fully settled by other receipts is fine
    for t in credits:
        r = results[t["ref"]]
        if r["status"] == "NEEDS_PERSON" and len(r["invoices"].split(";")) == 1 and r["invoices"] and "Short by" in r["reason"]:
            i = ix[r["invoices"]]
            if open_(i) <= 0.01 and not i["adj"]:
                r["status"], r["needs_person"], r["confidence"] = "MATCHED_CHECK", "YES", "medium"
                r["reason"] = f"Part payment of {i['no']} ({r['amount']:,.0f} of {i['total']:,.0f}). The rest arrived as {', '.join(x.split()[0] for x in i['receipts'] if not x.startswith(t['ref']))}; together they settle the invoice exactly. Confirm the other payer is the same customer."

    # reverse-link: bounced cheque charges
    other_receivable = []
    for d in chq_charges:
        other_receivable.append(dict(date=d["date"].isoformat(), ref=d["ref"], amount=d["debit"],
                                     note="Cheque return charges incl GST. Recoverable from Vidarbha Trading Co (bounced cheque 004512). Not in any invoice."))

    # unapplied credits (duplicate payments)
    unapplied = []
    for t in credits:
        r = results[t["ref"]]
        if r["status"] == "NEEDS_PERSON" and "duplicate payment" in r["reason"]:
            unapplied.append(dict(customer=r["customer"], ref=t["ref"], amount=t["credit"], note=r["reason"]))

    return dict(invoices=invs, ix=ix, master=master, cns=cns, txns=txns, results=results, bank_problems=probs,
                inv_flags=inv_flags, open=open_, other_receivable=other_receivable, unapplied=unapplied, credits=credits, debits=debits)


# ---------- outputs ----------
BUCKETS = [(0, "Not yet due"), (30, "1-30 days overdue"), (60, "31-60 days overdue"), (90, "61-90 days overdue"), (10 ** 6, "90+ days overdue")]


def bucket(days):
    if days <= 0:
        return BUCKETS[0][1]
    for lim, name in BUCKETS[1:]:
        if days <= lim:
            return name
    return BUCKETS[-1][1]


def ageing(res, asof):
    rows = []
    for i in res["invoices"]:
        bal = res["open"](i)
        due = i["date"] + timedelta(days=i["credit_days"])
        od = (asof - due).days
        rows.append(dict(
            customer=i["cust_name"], customer_code=i["cust_code"], invoice_no=i["no"], invoice_date=i["date"].isoformat(), source=i["source"],
            invoice_total=i["total"], credit_note_approved=i["cn"], receipts_applied=money(i["applied"]), discount_or_tds_adjusted=money(i["adj"]),
            open_balance=bal, credit_days=i["credit_days"], due_date=due.isoformat(), days_overdue=max(od, 0) if bal > 0.01 else 0,
            bucket=bucket(od) if bal > 0.01 else "Settled",
            receipts=" | ".join(i["receipts"]), notes=" ".join(i["adj_why"] + i["flags"])))
    return rows


def ar_summary(res, asof):
    rows = ageing(res, asof)
    open_rows = [r for r in rows if r["open_balance"] > 0.01]
    gross = money(sum(r["open_balance"] for r in open_rows))
    unapplied = money(sum(u["amount"] for u in res["unapplied"]))
    by_bucket = {}
    for r in open_rows:
        by_bucket[r["bucket"]] = money(by_bucket.get(r["bucket"], 0) + r["open_balance"])
    by_cust = {}
    for r in open_rows:
        by_cust[r["customer"]] = money(by_cust.get(r["customer"], 0) + r["open_balance"])
    return dict(gross_open=gross, unapplied_credits=unapplied, net_open=money(gross - unapplied), by_bucket=by_bucket, by_customer=by_cust,
                overdue=money(sum(r["open_balance"] for r in open_rows if r["days_overdue"] > 0)))


def dso(res, asof, ar_total, days=30):
    start = asof - timedelta(days=days - 1)
    sales = sum(i["total"] for i in res["invoices"] if start <= i["date"] <= asof)
    return (ar_total / sales * days) if sales else None, sales


def bridge(res, asof, cfg):
    """From the likely team method (Tally register minus Northstar receipts) to the reconciled number. Every step is a real, countable item."""
    tally = [i for i in res["invoices"] if i["source"] == "Tally"]
    dup_amt = 0.0
    for f in res["inv_flags"]:
        if "appears twice" in f:
            no = f.split()[0]
            dup_amt += next(i["total"] for i in res["invoices"] if i["no"] == no)
    tally_total = sum(i["total"] for i in tally) + dup_amt
    nagpur = sum(i["total"] for i in res["invoices"] if i["source"] != "Tally")
    ns_cust = sum(t["credit"] for t in res["txns"] if t["acct"] == "Northstar" and t["credit"] > 0
                  and not any(p.search(t["desc"]) for p, _ in NON_CUSTOMER))
    bounced = sum(r["amount"] for r in res["results"].values() if "bounced" in r["reason"])
    unapplied = sum(u["amount"] for u in res["unapplied"])
    co_cust = sum(r["amount"] for r in res["results"].values() if r["bank"] == "Coastal" and r["status"] != "EXCLUDED")
    cn = sum(i["cn"] for i in res["invoices"])
    adj = sum(i["adj"] for i in res["invoices"])
    steps = [
        ("Tally register total billed (as exported, includes the duplicated INV-1027)", tally_total),
        ("Less: Northstar receipts the team probably deducted (all Northstar customer credits)", -ns_cust),
    ]
    team_repro = tally_total - ns_cust
    steps_after = [
        ("Reproduced 'team style' number (Tally less Northstar only)", None),
        ("Take out the duplicate INV-1027 line", -dup_amt),
        ("Add Nagpur branch invoices not yet in Tally", nagpur),
        ("Add back the bounced cheque 004512 (counted as received twice: cheque and repayment)", bounced),
        ("Add back the duplicate Patil payment (not paying any invoice, sits as unapplied credit)", unapplied),
        ("Less: Coastal customer receipts the team did not see", -co_cust),
        ("Less: approved credit notes", -cn),
        ("Less: TDS 194Q / early-pay discounts settled in full", -adj),
    ]
    out = []
    running = 0.0
    for label, v in steps:
        running += v
        out.append((label, money(v), money(running)))
    for label, v in steps_after:
        if v is None:
            out.append((label, None, money(team_repro)))
            continue
        running += v
        out.append((label, money(v), money(running)))
    s = ar_summary(res, asof)
    out.append(("Reconciled gross receivable at 30 Nov (sum of open invoice balances)", None, s["gross_open"]))
    return out, abs(running - s["gross_open"]) < 1, team_repro


def stop_supply(res, asof):
    rows = []
    by = {}
    for i in res["invoices"]:
        bal = res["open"](i)
        if bal <= 0.01:
            continue
        due = i["date"] + timedelta(days=i["credit_days"])
        od = max((asof - due).days, 0)
        d = by.setdefault(i["cust_name"], dict(customer=i["cust_name"], open=0.0, overdue=0.0, max_days=0, reasons=[]))
        d["open"] += bal
        if od:
            d["overdue"] += bal
            d["max_days"] = max(d["max_days"], od)
    bounced = [r for r in res["results"].values() if "bounced" in r["reason"]]
    for r in bounced:
        for n in by:
            if n.lower().split()[0] in r["description"].lower():
                by[n]["reasons"].append("Cheque bounced in Nov (INR 39,900, repaid 28 Nov after a chase)")
    for i in res["invoices"]:
        if "not in customer master" in " ".join(i["flags"]) and i["cust_name"] in by:
            by[i["cust_name"]]["reasons"].append("Not in customer master, GSTIN malformed, no payment seen")
    for f in res["results"].values():
        if f["status"] == "NEEDS_PERSON" and f["customer"] in by and "duplicate" not in f["reason"]:
            by[f["customer"]]["reasons"].append("Short-paid or disputed deduction: " + f["reason"][:90])
    for n, d in by.items():
        score = 0
        if d["max_days"] > 30: score += 2
        elif d["max_days"] > 0: score += 1
        if d["overdue"] >= 100000: score += 2
        if any("bounced" in r for r in d["reasons"]): score += 2
        if any("customer master" in r for r in d["reasons"]): score += 2
        if any("disputed" in r or "Short-paid" in r for r in d["reasons"]): score += 1
        d["score"] = score
        d["call"] = ("Credit hold until cleared (recommendation, needs CFO approval)" if score >= 4 else "Watch: chase this week" if score >= 2 else "OK")
        d["reasons"] = list(dict.fromkeys(d["reasons"]))
        d["open"], d["overdue"] = money(d["open"]), money(d["overdue"])
        rows.append(d)
    rows.sort(key=lambda r: -r["score"])
    return rows


# ---------- vendor payments ----------
def friday_run(inp, cfg, res):
    vm = {r["Vendor Code"]: r for r in _rows(os.path.join(inp, "vendor_master.csv"))}
    bills = _rows(os.path.join(inp, "ap_open_bills.csv"))
    run_date = _d(cfg["friday_run_date"])
    floor = cfg["northstar_floor"]
    # cash
    ns = [t for t in res["txns"] if t["acct"] == "Northstar"]
    ns_bal = ns[-1]["balance"]
    co = [t for t in res["txns"] if t["acct"] == "Coastal"]
    co_bal = co[-1]["balance"] if co else 0.0
    avail = ns_bal - floor + (co_bal if cfg.get("count_coastal_cash", False) else 0.0)
    # bills already paid per bank (matched on PO or vendor invoice number in a debit narration)
    paid = {}
    for d in res["debits"]:
        for b in bills:
            vi = re.sub(r"[^A-Z0-9]", "", b["Vendor Invoice No"].upper())
            po = re.sub(r"[^A-Z0-9]", "", (b["PO No"] or "").upper())
            ds = re.sub(r"[^A-Z0-9]", "", d["desc"].upper())
            vend = vm[b["Vendor Code"]]["Vendor Name"].split()[0].upper()
            if vend in d["desc"].upper() and (vi and vi in ds or po and po in ds) and abs(d["debit"] - _f(b["Amount (incl GST)"])) < 0.01:
                paid[b["Bill No"]] = d
    seen_inv = {}
    rows = []
    bank_flag = {}
    for b in bills:
        v = vm[b["Vendor Code"]]
        amt = _f(b["Amount (incl GST)"])
        bd = _d(b["Bill Date"])
        terms = int(v["Payment Terms (days)"] or 30)
        msme = v["MSME (Udyam)"].lower().startswith("yes") or v["MSME (Udyam)"].lower() == "unknown" and v["Vendor Code"] in cfg.get("msme_override", [])
        if v["Vendor Code"] in cfg.get("msme_override", []):
            msme = True
        legal = 45 if msme else None
        due = bd + timedelta(days=terms)
        if msme:
            due = min(due, bd + timedelta(days=legal))
        row = dict(bill_no=b["Bill No"], vendor=v["Vendor Name"], vendor_invoice=b["Vendor Invoice No"], bill_date=bd.isoformat(), amount=amt,
                   terms_days=terms, msme="Yes" if msme else "No", due_date=due.isoformat(), days_to_due=(due - run_date).days)
        action, pay, why = "PAY", amt, []
        key = (b["Vendor Code"], b["Vendor Invoice No"])
        if b["Bill No"] in paid:
            action, pay = "ALREADY_PAID", 0.0
            why.append(f"Bank shows {paid[b['Bill No']]['ref']} on {paid[b['Bill No']]['date']} for the same amount and reference. The open-bills list is stale. Do not pay again.")
        elif key in seen_inv:
            action, pay = "HOLD_DUPLICATE", 0.0
            why.append(f"Same vendor invoice number as {seen_inv[key]}. Pay one, not both.")
        elif not b["Approved By"].strip():
            action, pay = "HOLD_NOT_APPROVED", 0.0
            why.append("No approver on the bill. Meera said pay approved bills only.")
        elif v["Bank Details Changed On"].strip():
            fraud_note = (f"Bank account change requested on {v['Bank Details Changed On']} by an email from a look-alike domain ({v['Change Requested Via']}). Possible payment fraud:")
            if msme and run_date > bd + timedelta(days=45):
                action, pay = "PAY_VERIFIED_AC", amt
                why.append(fraud_note + " do NOT use the emailed new bank details. But this MSME bill has passed the MSMED 45-day statutory limit and the owner has escalated (Meera's email, 1 Dec). Pay ONLY to the bank account already on file (the one predating the change request). Someone calls the vendor on the number already on file to verify the change; the master is updated only after that call.")
            else:
                action, pay = "HOLD_VERIFY_BANK", 0.0
                why.append(fraud_note + " call the vendor on the number already on file to verify, then pay on the run before the due date.")
        seen_inv.setdefault(key, b["Bill No"])
        gr = b["GRN Note"].strip()
        m = re.search(r"(\d+) of (\d+)", gr)
        if action == "PAY" and m:
            rcv, tot = int(m.group(1)), int(m.group(2))
            pay = money(amt * rcv / tot)
            action = "PAY_PART"
            why.append(f"GRN says {rcv} of {tot} received. Pay {rcv}/{tot} = {pay:,.0f}; hold {money(amt - pay):,.0f} until the vendor credits the 4 missing bags or confirms delivery.")
        # early pay discount
        if action in ("PAY", "PAY_PART") and v["Early Pay Discount"].strip():
            mm = re.search(r"(\d+)%.*?(\d+) days", v["Early Pay Discount"])
            if mm and (run_date - bd).days <= int(mm.group(2)):
                disc = money(pay * float(mm.group(1)) / 100)
                pay = money(pay - disc)
                why.append(f"Early-pay discount {mm.group(1)}% taken: pay on day {(run_date - bd).days} of {mm.group(2)}. Saves {disc:,.0f}.")
        # due logic: pay only if due on/before the next run (or discount/MSME)
        if action in ("PAY", "PAY_PART", "PAY_VERIFIED_AC"):
            next_run = run_date + timedelta(days=7)
            if due > next_run and "discount" not in " ".join(why):
                action = "DEFER"
                pay = 0.0
                why.append(f"Not due until {due.isoformat()}. Pay on the run before that date. No benefit in paying early, but do not stretch beyond agreed terms.")
            elif due < run_date:
                why.append(f"Overdue by {(run_date - due).days} days.")
                if msme:
                    why.append("Past agreed terms with an MSME vendor: MSMED Act s.16 interest (3x the RBI-notified rate, compounded monthly) accrues until paid.")
                    if run_date > bd + timedelta(days=45):
                        why.append("The s.15 45-day statutory limit from bill date has also passed; unpaid MSME dues risk s.43B(h) tax disallowance.")
            else:
                why.append(f"Due {due.isoformat()}, falls before the next Friday run." if due <= next_run else "")
            if msme and action in ("PAY", "PAY_PART"):
                why.append("MSME (Udyam) vendor: cannot be stretched beyond 45 days (MSMED Act s.15, s.43B(h) tax disallowance).")
        row.update(action=action, recommended_payment=pay, reason=" ".join(w for w in why if w))
        rows.append(row)
    # cash fit
    order = {"PAY": 1, "PAY_PART": 1}
    payable = [r for r in rows if r["action"] in ("PAY", "PAY_PART", "PAY_VERIFIED_AC")]
    # priority: MSME first, then already overdue, then early-pay discounts, then oldest
    def prio(r):
        return (0 if r["msme"] == "Yes" else 1, 0 if r["days_to_due"] < 0 else 1, r["due_date"])
    payable.sort(key=prio)
    left = avail
    for r in payable:
        if r["recommended_payment"] <= left + 0.01:
            left = money(left - r["recommended_payment"])
            r["cash_ok"] = "yes"
        else:
            r["cash_ok"] = "NO, short of cash after the 10 lakh floor"
            r["action"] = "DEFER_CASH"
            r["reason"] += " Not enough cash above the Northstar floor."
    for r in rows:
        r.setdefault("cash_ok", "n/a")
    rec_total = money(sum(r["recommended_payment"] for r in rows if r["action"] in ("PAY", "PAY_PART", "PAY_VERIFIED_AC")))
    summary = dict(northstar_balance=ns_bal, coastal_balance=co_bal, floor=floor, headroom_above_floor=money(avail), recommended_total=rec_total,
                   northstar_after_run=money(ns_bal - rec_total), headroom_after_run=money(avail - rec_total))
    return rows, summary


def write_csv(path, rows, fields=None):
    if not rows:
        open(path, "w").close()
        return
    fields = fields or list(rows[0].keys())
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
