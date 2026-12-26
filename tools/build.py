#!/usr/bin/env python3
"""从母版 index.html 生成：首页（中/荷/英）+ 各栏目独立页面（中/荷/英）+ sitemap.xml。
用法：python3 build.py <母版index.html> <输出目录>
"""
import re, sys, os, json, html

SRC, OUT = sys.argv[1], sys.argv[2]
BASE = "https://chinahenan.nl"
LANGS = {"zh": ("", "zh-CN"), "nl": ("/nl", "nl"), "en": ("/en", "en")}

PAGES = {  # slug: (section id, {lang: (title, description)})
    "": (None, {
        "zh": ("荷兰河南同乡会 · Stichting van Henan in Nederland",
               "荷兰河南同乡会（阿姆斯特丹）——在荷河南乡亲的家园，连接荷兰与河南：活动动态、家在荷兰、河南风采与百家姓寻根、河南旅游线路、河南优品与商务对接。"),
        "nl": ("Stichting van Henan in Nederland · Chinese gemeenschap uit Henan",
               "Stichting van Henan in Nederland (Amsterdam): de gemeenschap van mensen uit Henan in Nederland. Activiteiten, reizen naar Henan, Chinese familienamen en zakendoen met Henan."),
        "en": ("Henan Association in the Netherlands · Stichting van Henan in Nederland",
               "The Henan community association in the Netherlands (Amsterdam): events, travel in Henan, Chinese surname roots, and business links between the Netherlands and Henan."),
    }),
    "netherlands": ("netherlands", {
        "zh": ("家在荷兰：在荷华人生活指南与河南企业进入欧洲 | 荷兰河南同乡会",
               "荷兰概况、鹿特丹港与农业优势、新到荷兰常用官方网站（IND、医保、税务、中国大使馆），以及在荷兰的华人生活。"),
        "nl": ("Wonen in Nederland: gids voor de Chinese gemeenschap uit Henan | Stichting van Henan",
               "Nederland in cijfers, waarom Henan-bedrijven voor Nederland kiezen, handige officiële websites voor nieuwkomers en het leven als Chinees in Nederland."),
        "en": ("Living in the Netherlands: a guide for the Henan community | Henan Association NL",
               "The Netherlands at a glance, why Henan companies choose it as a gateway to Europe, official websites for newcomers, and Chinese life in the Netherlands."),
    }),
    "henan": ("henan", {
        "zh": ("河南风采：中华文明摇篮、百家姓寻根与十八地市 | 荷兰河南同乡会",
               "河南是中华民族的摇篮：78 个中国前百大姓起源于河南，37 个姓氏发源地与来源简介，以及河南十八地市的名优产品和文化旅游。"),
        "nl": ("Henan: bakermat van China, wortels van familienamen en 18 steden | Stichting van Henan",
               "Henan, de wieg van de Chinese beschaving: 78 van de 100 grootste Chinese familienamen komen hier vandaan. Herkomst van familienamen en de 18 steden van Henan."),
        "en": ("About Henan: cradle of Chinese civilisation, surname roots and 18 cities | Henan Association NL",
               "Henan, cradle of Chinese civilisation: 78 of China's top 100 surnames originate here. Surname origins and Henan's 18 cities with their products and sights."),
    }),
    "surnames": ("surnames-all", {
        "zh": ("百家姓寻根：47 个源于河南的姓氏与发源地 | 荷兰河南同乡会",
               "你的姓氏根在河南吗？李、张、陈、黄、林、郑、谢、许、蔡等 47 个姓氏的河南发源地与来源简介，可按姓氏或地名搜索。"),
        "nl": ("Chinese familienamen uit Henan: 47 namen en hun herkomst | Stichting van Henan",
               "Komt uw Chinese familienaam uit Henan? Herkomst van 47 familienamen zoals Li, Zhang, Chen, Huang en Lin, doorzoekbaar op naam of plaats."),
        "en": ("Chinese surnames from Henan: 47 surnames and their origins | Henan Association NL",
               "Does your Chinese surname come from Henan? Origins of 47 surnames such as Li, Zhang, Chen, Huang and Lin, searchable by name or place."),
    }),
    "henan-travel": ("travel", {
        "zh": ("河南旅游攻略：从荷兰出发的河南景点与推荐线路 | 荷兰河南同乡会",
               "从荷兰去河南旅游：殷墟、龙门石窟、少林寺、云台山、老君山、鸡公山等景点，7 天中原文明之旅、南阳山水、寻根拜祖推荐线路。"),
        "nl": ("Reizen naar Henan vanuit Nederland: bezienswaardigheden en routes | Stichting van Henan",
               "Reizen naar Henan: Yinxu, Longmen-grotten, Shaolin, Yuntaishan, Laojunshan en meer, met voorgestelde routes van 4 tot 7 dagen."),
        "en": ("Henan travel guide from the Netherlands: sights and itineraries | Henan Association NL",
               "Travel to Henan: Yinxu, Longmen Grottoes, Shaolin Temple, Mount Yuntai, Mount Laojun and more, with suggested 4–7 day itineraries."),
    }),
    "henan-business": ("business", {
        "zh": ("河南优品与商务对接：培育钻石、中医药、南阳艾、钧瓷、河南美食 | 荷兰河南同乡会",
               "河南名片与中荷商务对接：柘城培育钻石、医圣张仲景与南阳中医药、南阳艾、禹州钧瓷、烩面胡辣汤、蜜雪冰城与双汇。"),
        "nl": ("Zakendoen met Henan: labdiamant, TCM, bijvoet, Jun-porselein | Stichting van Henan",
               "Topproducten uit Henan en zakelijk contact: labdiamant, Chinese geneeskunde, Nanyang-bijvoet, Jun-porselein, de keuken en merken van Henan."),
        "en": ("Business with Henan: lab-grown diamonds, TCM, mugwort, Jun ware | Henan Association NL",
               "Henan's signature industries and business matchmaking: lab-grown diamonds, Chinese medicine, Nanyang mugwort, Jun ware, Henan food and brands."),
    }),
}
HOME_ANCHORS_TO_PAGES = {"netherlands": "netherlands", "henan": "henan", "travel": "henan-travel", "business": "henan-business", "surnames-all": "surnames"}

src = open(SRC, encoding="utf-8").read()


def absolutize(s):
    s = re.sub(r'(["\'(])photos/', r'\1/photos/', s)
    s = s.replace('"logo.png"', '"/logo.png"')
    return s


def url(lang, slug):
    return BASE + LANGS[lang][0] + ("/" + slug + "/" if slug else "/")


def path(lang, slug):
    return LANGS[lang][0] + ("/" + slug + "/" if slug else "/")


def head_meta(doc, lang, slug):
    title, desc = PAGES[slug][1][lang]
    t, d = html.escape(title), html.escape(desc, quote=True)
    doc = re.sub(r"<title>.*?</title>", f"<title>{t}</title>", doc, count=1, flags=re.S)
    doc = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{d}">', doc, count=1)
    doc = re.sub(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="{url(lang, slug)}">', doc, count=1)
    doc = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url(lang, slug)}">', doc, count=1)
    doc = re.sub(r'<meta property="og:title" content="[^"]*">', f'<meta property="og:title" content="{t}">', doc, count=1)
    doc = re.sub(r'<meta property="og:description" content="[^"]*">', f'<meta property="og:description" content="{d}">', doc, count=1)
    alt = "".join(f'<link rel="alternate" hreflang="{LANGS[l][1]}" href="{url(l, slug)}">\n' for l in LANGS)
    alt += f'<link rel="alternate" hreflang="x-default" href="{url("zh", slug)}">\n'
    doc = doc.replace('<link rel="icon"', alt + '<link rel="icon"', 1)
    doc = re.sub(r'<html lang="[^"]*" data-lang="[^"]*"', f'<html lang="{LANGS[lang][1]}" data-lang="{lang}" data-page="{slug}"', doc, count=1)
    return doc


def lang_switch_js(doc):
    # 语言按钮：跳转到对应语言的网址（每个网址固定一种语言，利于搜索引擎收录）
    js = ("const root=document.documentElement,btns=document.querySelectorAll('.lang button');"
          "btns.forEach(b=>{b.setAttribute('aria-pressed',b.dataset.set===root.dataset.lang);b.addEventListener('click',()=>{"
          "const l=b.dataset.set,pg=root.dataset.page||'';const pre={zh:'',nl:'/nl',en:'/en'}[l];"
          "try{localStorage.setItem('lang',l)}catch(e){}location.href=pre+'/'+(pg?pg+'/':'')+location.hash;});});")
    i = doc.index("const root=document.documentElement,btns=")
    j = doc.index("catch(e){}", doc.index("localStorage.getItem('lang')", i)) + len("catch(e){}")
    return doc[:i] + js + doc[j:]


def org_jsonld():
    data = {"@context": "https://schema.org", "@type": "Organization", "name": "Stichting van Henan in Nederland",
            "alternateName": ["荷兰河南同乡会", "Henan Association in the Netherlands"], "url": BASE + "/",
            "logo": BASE + "/logo.png", "email": "info@chinahenan.nl",
            "address": {"@type": "PostalAddress", "addressLocality": "Amsterdam", "addressCountry": "NL"},
            "identifier": {"@type": "PropertyValue", "propertyID": "KvK", "value": "42006273"}}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False) + "</script>\n"


def footer_links(lang):
    names = {"": ("首页", "Home", "Home"), "netherlands": ("家在荷兰", "Nederland", "Netherlands"),
             "henan": ("河南风采", "Henan", "Henan"),
             "surnames": ("百家姓寻根", "Familienamen", "Surnames"),
             "henan-travel": ("河南旅游", "Reizen naar Henan", "Henan travel"),
             "henan-business": ("河南优品", "Zakelijk", "Business")}
    out = []
    for slug, n in names.items():
        out.append(f'<a href="{path(lang, slug)}"><span lang="zh">{n[0]}</span><span lang="nl">{n[1]}</span><span lang="en">{n[2]}</span></a>')
    return '<p class="sitelinks">' + " · ".join(out) + "</p>\n"


def strip_subpage_only(doc):
    return re.sub(r'<section class="[^"]*" id="[^"]*" data-subpage-only>.*?</section>\n?', "", doc, flags=re.S)


def build_home(lang):
    doc = head_meta(src, lang, "")
    doc = strip_subpage_only(doc)
    doc = doc.replace('href="#surnames-all"', f'href="{path(lang, "surnames")}"')
    doc = lang_switch_js(doc)
    doc = doc.replace("</head>", org_jsonld() + "</head>", 1)
    doc = doc.replace('    <p>info@chinahenan.nl · KvK', footer_links(lang) + '    <p>info@chinahenan.nl · KvK', 1)
    return absolutize(doc)


def extract(tag_open_regex, s):
    m = re.search(tag_open_regex, s)
    i = m.start()
    depth, j = 0, i
    for t in re.finditer(r"<(/?)section\b", s[i:]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            j = i + t.end()
            j = s.index(">", j) + 1
            break
    return s[i:j]


def build_sub(lang, slug):
    sec_id = PAGES[slug][0]
    doc = head_meta(src, lang, slug)
    doc = lang_switch_js(doc)
    styles = "".join(re.findall(r"<style>.*?</style>", doc[doc.index("<body"):], flags=re.S))
    head = doc[:doc.index("</head>")] + styles + "\n</head>\n"
    body_open = re.search(r"<body[^>]*>", doc).group(0)
    header = doc[doc.index("<header>"):doc.index("</header>") + len("</header>")]
    pre = LANGS[lang][0]
    header = header.replace('href="#top"', f'href="{pre}/"')

    def fix(m):
        a = m.group(1)
        return f'href="{path(lang, HOME_ANCHORS_TO_PAGES[a])}"' if a in HOME_ANCHORS_TO_PAGES else f'href="{pre}/#{a}"'
    header = re.sub(r'href="#([a-z-]+)"', fix, header)
    section = extract(r'<section class="[^"]*" id="' + sec_id + '"', doc)
    section = section.replace(" data-subpage-only", "")
    section = re.sub(r'href="#(business|travel|netherlands|henan|surnames-all)"', lambda m: f'href="{path(lang, HOME_ANCHORS_TO_PAGES[m.group(1)])}"', section)
    modal = ""
    if 'class="sn"' in section:
        i = doc.index('<div class="snmodal"'); modal = doc[i:doc.index("</div></div></div>", i) + len("</div></div></div>")]
    footer = doc[doc.index("<footer"):doc.index("</footer>") + len("</footer>")]
    footer = footer.replace('    <p>info@chinahenan.nl · KvK', footer_links(lang) + '    <p>info@chinahenan.nl · KvK', 1)
    cta = (f'<section class="band" style="padding-block:36px;text-align:center"><div class="wrap">'
           f'<a class="btn r" href="{pre}/#join"><span lang="zh">加入荷兰河南同乡会</span><span lang="nl">Sluit u aan bij de stichting</span><span lang="en">Join the association</span></a> '
           f'<a class="btn o" style="color:var(--navy)" href="{pre}/"><span lang="zh">返回首页</span><span lang="nl">Naar de homepage</span><span lang="en">Back to home</span></a></div></section>')
    scripts = "".join(re.findall(r"<script>.*?</script>", doc[doc.index("</footer>"):], flags=re.S))
    out = head + body_open + "\n" + header + "\n<main>\n" + section + "\n" + cta + "\n</main>\n" + modal + "\n" + footer + "\n" + scripts + "\n</body>\n</html>\n"
    return absolutize(out)


def write(rel, content):
    p = os.path.join(OUT, rel.lstrip("/"), "index.html") if rel.endswith("/") else os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write(content)


for lang in LANGS:
    write(path(lang, ""), build_home(lang))
    for slug in PAGES:
        if slug:
            write(path(lang, slug), build_sub(lang, slug))

sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for slug in PAGES:
    for lang in LANGS:
        sm.append(f"  <url><loc>{url(lang, slug)}</loc>")
        for l2 in LANGS:
            sm.append(f'    <xhtml:link rel="alternate" hreflang="{LANGS[l2][1]}" href="{url(l2, slug)}"/>')
        sm.append("  </url>")
sm.append("</urlset>")
open(os.path.join(OUT, "sitemap.xml"), "w").write("\n".join(sm) + "\n")
print("built", len(PAGES) * len(LANGS), "pages")
