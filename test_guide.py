import pathlib
import unittest
from html.parser import HTMLParser
from urllib.parse import urljoin

ROOT = pathlib.Path(__file__).resolve().parent
LANGS = {"en":"en","pt":"pt-BR","es":"es","fr":"fr","de":"de"}
BASE = "https://ziontechgroup.com/zion-ai-finops/"

class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.nodes = []
        self.feed(html)
    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag,dict(attrs)))

def canonical(locale):
    return BASE + ("" if locale == "en" else locale + "/")

class FinOpsGuide(unittest.TestCase):
    def test_all_locales(self):
        for locale, lang in LANGS.items():
            with self.subTest(locale=locale):
                path = ROOT / ("index.html" if locale == "en" else locale + "/index.html")
                html = path.read_text(encoding="utf-8")
                doc = Page(html)
                nodes = doc.nodes
                ids = [a["id"] for _,a in nodes if "id" in a]
                links = [a["href"] for t,a in nodes if t == "a" and "href" in a]
                self.assertEqual(len(ids),len(set(ids)))
                self.assertEqual(sum(t == "main" for t,_ in nodes),1)
                self.assertEqual(sum(t == "h1" for t,_ in nodes),1)
                self.assertIn("cost-per-accepted", ids)
                self.assertTrue(any(t=="html" and a.get("lang")==lang for t,a in nodes))
                self.assertTrue(any(t=="link" and a.get("rel")=="canonical" and a.get("href")==canonical(locale) for t,a in nodes))
                alts = {a.get("hreflang"):a.get("href") for t,a in nodes if t=="link" and a.get("rel")=="alternate"}
                self.assertEqual(alts,{**{v:canonical(k) for k,v in LANGS.items()},"x-default":BASE})
                nav = {a.get("hreflang"):urljoin(canonical(locale),a.get("href","")) for t,a in nodes if t=="a" and a.get("hreflang") in LANGS.values() and a.get("lang") and a.get("id")!="model-cost-link"}
                self.assertEqual(nav,{v:canonical(k) for k,v in LANGS.items()})
                self.assertEqual(sum(t=="a" and a.get("aria-current")=="page" for t,a in nodes),1)
                for target in (f"/{locale}/discovery/#dq",f"/{locale}/zion-ai-observability/#task-example",f"/{locale}/ai-governance-checklist/"):
                    self.assertIn(target,links)
                target = "https://ziontechgroup.com/ai-model-cost-calculator/" + ("" if locale == "en" else "?lang=" + ("pt-br" if locale == "pt" else locale))
                self.assertEqual([a for t,a in nodes if t=="a" and a.get("id")=="model-cost-link"],
                                 [{"class":"button alt","id":"model-cost-link","href":target,"lang":lang,"hreflang":lang}])
                readme = (ROOT / "README.md").read_text(encoding="utf-8")
                self.assertIn(target,readme)
                self.assertNotIn("40–70%",readme)
                self.assertIn("#main",links)
                self.assertIn("a:focus-visible",html)
                self.assertFalse(any(t in {"script","iframe","form"} for t,_ in nodes))
                self.assertNotIn("40–70%",html)
                self.assertIn("50 ÷ 90",html)
                self.assertIn("40 ÷ 72",html)
                self.assertTrue("0.56" in html or "0,56" in html)
    def test_fictional_arithmetic(self):
        self.assertAlmostEqual(50/90,40/72)
        self.assertAlmostEqual((50-40)/50,.20)
        self.assertEqual((90/100,72/100),(.9,.72))

if __name__ == "__main__":
    unittest.main()
