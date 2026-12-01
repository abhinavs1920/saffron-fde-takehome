"""One command: python run.py [inputs_dir] [outputs_dir]. Reads inputs/, writes outputs/*.csv. Never writes to any ledger or bank."""
import os, sys
from datetime import date
from recon import engine as E

def main(inp=None, out=None):
    root = os.path.dirname(os.path.abspath(__file__))
    inp = inp or os.path.join(root, "inputs"); out = out or os.path.join(root, "outputs")
    os.makedirs(out, exist_ok=True)
    cfg = E.load_config(os.path.join(root, "config.json"))
    asof = E._d(cfg["as_of_date"])
    res = E.run_matching(inp, cfg)
    m = sorted(res["results"].values(), key=lambda r: (r["date"], r["ref"]))
    E.write_csv(os.path.join(out, "matches.csv"), m)
    ag = E.ageing(res, asof)
    E.write_csv(os.path.join(out, "ageing.csv"), ag)
    fr, fs = E.friday_run(inp, cfg, res)
    E.write_csv(os.path.join(out, "friday_payment_run.csv"), fr)
    return res, m, ag, fr, fs, cfg, asof

if __name__ == "__main__":
    res, m, ag, fr, fs, cfg, asof = main(*sys.argv[1:3])
    for r in m: print(r["date"], r["ref"], f'{r["amount"]:>10,.0f}', r["status"], r["invoices"], "|", r["reason"][:110])
    print(E.ar_summary(res, asof)); print(fs)
    print("bank problems:", res["bank_problems"])
