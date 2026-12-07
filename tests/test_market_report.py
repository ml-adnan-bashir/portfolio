import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import collect_market_report as market

class MarketTests(unittest.TestCase):
    def test_fx_date(self):
        source="<p>USD/ PKR Rates</p><p>As on 07-Dec - 2026</p><p>M2M Revaluation Rate</p><p>276.1234</p>"
        self.assertEqual(market.fx_rate(source,"2026-12-07")["rate"],276.1234)
        self.assertIsNone(market.fx_rate(source,"2026-12-08"))
    def test_numbers(self):
        self.assertEqual(market.num("-$9.50M"),-9500000)
        self.assertEqual(market.num("10,234"),10234)
        self.assertIsNone(market.num("Unavailable"))
    def test_prices(self):
        rows="".join("<tr><td>ABC"+str(i)+"</td><td>10.00</td><td>10.20</td><td>11.00</td><td>9.80</td><td>10.50</td><td>0.50</td><td>5%</td><td>1234</td></tr>" for i in range(100))
        out=market.prices("<table>"+rows+"</table>")
        self.assertEqual(len(out),100)
        self.assertEqual(out[0]["volume"],1234)
        self.assertEqual(out[0]["change"],.5)
    def test_never_use_monthly_or_other_date(self):
        self.assertIsNone(market.investor_flows("<p>Net flows by investor type, Friday, 4 December 2026</p>","2026-12-07"))

    def test_dated_public_index_fallback(self):
        html="<p>As of Dec 7, 2026 3:03 PM</p><table><tr><td>KSE100</td><td>172296.63</td><td>168976.34</td><td>171728.23</td><td>-2061.07</td><td>-1.19%</td></tr></table><table><tr><td>FFC</td><td>Fauji Fertilizer</td><td>100.00</td><td>99.50</td><td>-0.50</td><td>-0.5%</td><td>1</td><td>-3</td><td>1234</td></tr></table>"
        day,close,prev,opening,asof,stocks=market.index_snapshot(html)
        self.assertEqual(day,"2026-12-07")
        self.assertEqual(prev,173789.30)
        self.assertEqual(stocks[0]["symbol"],"FFC")
        self.assertEqual(stocks[0]["volume"],1234)
    def test_company_date_guard(self):
        html="<p>Rs.704.51 -14.53 (-2.02%) As of Mon, Dec 7, 2026 11:38 AM Open 670.26 High 709.00 Low 670.01 Volume 795,757 LDCP 719.04</p>"
        self.assertEqual(market.company_snapshot(html,"MARI","2026-12-07")["close"],704.51)
        self.assertIsNone(market.company_snapshot(html,"MARI","2026-12-08"))
