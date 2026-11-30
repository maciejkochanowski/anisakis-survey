"""Opens index.html in a headless browser, reads the numbers it shows and compares them with values
computed here with scipy and statsmodels.

Run from the repository root:  python checks/check_page.py
Needs: pip install scipy statsmodels playwright && python -m playwright install chromium
Exits with code 1 if any shown value differs."""
import asyncio, math, sys
from pathlib import Path
from playwright.async_api import async_playwright
from scipy import stats
from statsmodels.stats.proportion import confint_proportions_2indep
URL = (Path(__file__).resolve().parent.parent / "index.html").as_uri()
def cp(x, n): c = stats.binomtest(x, n).proportion_ci(method="exact"); return c.low, c.high
res = []
def chk(name, shown, expected):
    ok = shown.strip() == expected.strip(); res.append(ok)
    print(("ok  " if ok else "FAIL"), name, "| shown:", shown.strip()[:90], "| expected:", expected[:90])
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await (await b.new_context(viewport={"width": 1280, "height": 900})).new_page()
        await pg.goto(URL); await pg.wait_for_timeout(400)
        big = await pg.inner_text("#sv-big")
        lo, hi = cp(72, 259)
        chk("headline interval", big.split("\n")[-1], f"exact 95% interval {100*lo:.1f} to {100*hi:.1f}")
        # every product row: count and interval text
        rows = await pg.eval_on_selector_all("#sv-chart .urow", "els => els.map(e => [e.querySelector('.uname').childNodes[0].textContent, e.querySelector('.ucount').innerText, e.querySelector('.uval').innerText])")
        bad = 0
        for name, cnt, val in rows:
            x, n = map(int, cnt.split("/")); l, h = cp(x, n)
            exp = f"{100*x/n:.0f}%\n{100*l:.0f} to {100*h:.0f}"
            if val.split() != exp.split(): bad += 1; print("   row mismatch", name, val, exp)
        chk("29 product rows, share and exact interval", f"{len(rows)} rows, {bad} mismatches", "29 rows, 0 mismatches")
        await pg.click('#sv-group [data-v="proc"]'); await pg.wait_for_timeout(700)
        rows = await pg.eval_on_selector_all("#sv-chart .urow", "els => els.map(e => [e.querySelector('.uname').childNodes[0].textContent, e.querySelector('.ucount').innerText, e.querySelector('.uval').innerText])")
        sm = [r for r in rows if r[0] == "Smoked"][0]; l, h = cp(39, 55)
        chk("smoked group", sm[1] + " " + " ".join(sm[2].split()), f"39/55 71% {100*l:.0f} to {100*h:.0f}")
        await pg.click('#sv-group [data-v="product"]'); await pg.click('#sv-measure [data-v="mpn"]'); await pg.wait_for_timeout(700)
        rows = await pg.eval_on_selector_all("#sv-chart .urow", "els => els.map(e => [e.querySelector('.uname').childNodes[0].textContent, e.querySelector('.ucount').innerText, e.querySelector('.uval').innerText])")
        mk = [r for r in rows if r[0] == "Carcass of smoked mackerel"][0]; l, h = cp(9, 10)
        f = lambda q: -math.log1p(-q) / 0.2
        chk("larvae per kg, smoked mackerel 9/10", " ".join(mk[2].split()), f"{f(0.9):.1f} {f(l):.1f} to {f(h):.1f}")
        bk = [r for r in rows if r[0] == "Buckling"][0]; l, h = cp(9, 9)
        chk("larvae per kg, buckling 9/9", " ".join(bk[2].split()), f"{f(l):.1f} or more")
        # planner
        await pg.goto(URL + "#plan"); await pg.wait_for_timeout(400)
        n = 1
        while 1 - (1 - 0.3 * 0.95) ** n < 0.95: n += 1
        P = 1 - (1 - 0.285) ** n
        chk("find it, 30% share", " ".join((await pg.inner_text("#pl-big")).split()), f"{n} units to test 1 plate of the protocol {100*P:.1f}% chance of at least one positive")
        await pg.click('#pl-goal [data-v="estimate"]'); await pg.wait_for_timeout(400)
        chk("measure it, 30% at +-10", (await pg.inner_text("#pl-big")).split()[0], "88")
        await pg.click('#pl-goal [data-v="compare"]'); await pg.wait_for_timeout(600)
        chk("compare it, smoked 39/55 vs 40%", (await pg.inner_text("#pl-big")).split()[0], "32")
        await pg.select_option("#pl-ref", "id:14"); await pg.fill("#pl-p1", "60"); await pg.wait_for_timeout(600)
        say = await pg.inner_text("#pl-say")
        chk("compare it, 3/10 vs 60% cannot be shown", say[say.find("p = "):say.find("p = ") + 8], f"p = {stats.binomtest(3, 10, 0.6).pvalue:.2f}")
        # your results, example lines against smoked 39/55
        await pg.goto(URL + "#results"); await pg.wait_for_timeout(500)
        cells = await pg.eval_on_selector_all("#rs-table tbody tr", "trs => trs.map(t => [...t.children].map(td => td.firstChild ? td.firstChild.textContent.trim() : ''))")
        for nm, n1, x1 in [("Smoked mackerel", 30, 21), ("Smoked herring", 30, 14), ("Smoked sprat", 40, 3), ("Smoked salmon", 25, 0)]:
            r = [c for c in cells if c[0] == nm][0]
            d = x1 / n1 - 39 / 55; ci = confint_proportions_2indep(x1, n1, 39, 55, method="newcomb", compare="diff")
            sp = lambda v: ("−" if round(v * 100) < 0 else "+" if round(v * 100) > 0 else "") + str(abs(round(v * 100)))
            pf = stats.fisher_exact([[x1, n1 - x1], [39, 16]])[1]
            fp = lambda q: "<0.0001" if q < 1e-4 else f"{q:.4f}" if q < 1e-3 else f"{q:.3f}" if q < 0.1 else f"{q:.2f}"
            chk(f"results {nm}: difference and Fisher p", f"{r[4]} | {r[5]}", f"{sp(d)} ({sp(ci[0])} to {sp(ci[1])}) | {fp(pf)}")
        print(f"\n{sum(res)} of {len(res)} displayed values agree")
        await b.close()
asyncio.run(main())
sys.exit(0 if all(res) else 1)
