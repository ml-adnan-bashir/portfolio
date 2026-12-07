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
