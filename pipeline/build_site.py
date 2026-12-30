"""Build site/data.js from the texts.
Every quotation is checked against its source; the build stops if one does not appear there.
Usage: .venv/bin/python pipeline/build_site.py"""
import json
import re

from extract import read
from normalize import normalize
from reuse import ROOT, containment, load, tokens

# Dates: Federal Register (EOs); each legislature's bill history page (laws);
# the organization's page or the PDF's own date (models).
# `points` are dated versions; each gets a dot. For laws, the first point is the earliest
# version found that contains the shared language.
ITEMS = [
    dict(id="eo13950", points=[('2020-09-22', 'Signed')],
         lane="federal", label="Executive Order 13950", start="2020-09-22", date="2021-01-20",
         when="Signed Sept 22, 2020; revoked Jan 20, 2021 by EO 13985", src="eo13950",
         url="https://www.federalregister.gov/d/2020-21534"),
    dict(id="id", points=[('2021-04-21', 'Introduced, with the text later enacted')],
         lane="state", label="Idaho H 377", start="2021-04-21", date="2021-04-28",
         when="Introduced Apr 21, 2021; signed Apr 28, 2021", src="ID_H377_2021",
         url="https://legislature.idaho.gov/sessioninfo/2021/legislation/H0377/"),
    dict(id="ok", points=[('2021-04-06', 'List added by Senate committee substitute')],
         lane="state", label="Oklahoma HB 1775", start="2021-02-01", date="2021-05-07",
         when="First reading Feb 1, 2021; approved May 7, 2021", src="OK_HB1775_2021",
         url="http://www.oklegislature.gov/BillInfo.aspx?Bill=hb1775&Session=2100"),
    dict(id="ia", points=[('2021-02-25', 'Introduced as HSB 258, already containing the list')],
         lane="state", label="Iowa HF 802", start="2021-02-25", date="2021-06-08",
         when="Introduced Feb 25, 2021 as HSB 258; signed June 8, 2021", src="IA_HF802_2021",
         url="https://www.legis.iowa.gov/legislation/billTracking/billHistory?billName=HF802&ga=89"),
    dict(id="tx", points=[('2021-03-11', 'Filed, already containing the list'), ('2021-05-11', 'House passes a version adding the slavery clauses'), ('2021-06-15', 'Signed')],
         lane="state", label="Texas HB 3979", start="2021-03-11", date="2021-06-15",
         when="Filed Mar 11, 2021; signed June 15, 2021", src="TX_HB3979_2021",
         url="https://capitol.texas.gov/BillLookup/History.aspx?LegSess=87R&Bill=HB3979"),
    dict(id="fl", points=[('2022-01-11', 'Filed, already containing the list')],
         lane="state", label="Florida HB 7", start="2022-01-11", date="2022-04-22",
         when="Filed Jan 11, 2022; approved Apr 22, 2022", src="FL_HB7_2022",
         url="https://www.flsenate.gov/Session/Bill/2022/7"),
    dict(id="ar", points=[('2021-04-01', 'Earliest draft found, already containing the list')],
         lane="state", label="Arkansas SB 627", start="2021-04-01", date="2021-05-03",
         when="Drafted by Apr 1, 2021; Act 1100 by May 3, 2021", src="AR",
         url="https://arkleg.state.ar.us/Bills/Detail?tbType=&id=sb627&ddBienniumSession=2021%2F2021R"),
    dict(id="nh", points=[('2021-04-07', 'House version with the order’s list'), ('2021-06-03', 'Amended version with a shorter, rewritten list')],
         lane="state", label="New Hampshire HB 2", start="2021-02-25", date="2021-06-25", basis="The June 3 version contains",
         when="Introduced Feb 25, 2021; signed June 25, 2021", src="NH",
         url="https://gc.nh.gov/bill_status/legacy/bs2016/bill_status.aspx?lsr=1082&sy=2021&sortoption=&txtsessionyear=2021&txtbillnumber=HB2"),
    dict(id="tn", points=[('2021-05-25', 'Signed. Earlier amendments not checked')],
         lane="state", label="Tennessee SB 623", start="2021-02-09", date="2021-05-25",
         when="Filed Feb 9, 2021; signed May 25, 2021", src="TN",
         url="https://wapp.capitol.tn.gov/apps/Billinfo/default.aspx?BillNumber=SB0623&ga=112"),
    dict(id="sc", points=[('2021-06-30', 'Became Act 94. Earlier versions not checked')],
         lane="state", label="South Carolina H 4100", start="2021-03-16", date="2021-06-30",
         when="State budget, introduced Mar 16, 2021; Act 94, June 30, 2021", src="SC",
         url="https://www.scstatehouse.gov/billsearch.php?billnumbers=4100&session=124&summary=B"),
    dict(id="sd", points=[('2022-01-05', 'Earliest version found'), ('2022-02-09', 'Committee version adding more of the list')],
         lane="state", label="South Dakota HB 1012", start="2022-01-05", date="2022-03-28",
         when="Posted by Jan 5, 2022; signed Mar 28, 2022", src="SD",
         url="https://sdlegislature.gov/#/Session/Bill/23006"),
    dict(id="ms", points=[('2022-01-12', 'Introduced, already containing the shared passage')],
         lane="state", label="Mississippi SB 2113", start="2022-01-12", date="2022-03-14",
         when="Introduced by Jan 12, 2022; law by Mar 14, 2022", src="MS",
         url="https://billstatus.ls.state.ms.us/2022/pdf/history/SB/SB2113.xml"),
    dict(id="ga", points=[('2022-01-27', 'Earliest version found, already containing the list')],
         lane="state", label="Georgia HB 1084", start="2022-01-27", date="2022-04-28",
         when="Introduced by Feb 1, 2022; signed Apr 28, 2022", src="GA",
         url="https://www.legis.ga.gov/legislation/61477"),
    dict(id="kurtz", points=[("2021-02-16", "First archived copy"), ("2021-04-25", "First archived copy with Texas wording"),
                             ("2021-04-30", "First archived copy with the slavery clauses")],
         lane="org", label="Stanley Kurtz / NAS", date="2021-02-16",
         when="Model bill posted Feb 15, 2021; revised by Apr 25 and again by Apr 30", src="K1",
         url="https://web.archive.org/web/20210216135124/https://www.nas.org/blogs/article/the-partisanship-out-of-civics-act"),
    dict(id="cfra", points=[('2021-06-04', 'Published')],
         lane="org", label="Citizens for Renewing America", date="2021-06-04",
         when="Model school board language, June 4, 2021", src="cfra_2021-06",
         url="https://citizensrenewingamerica.com/issues/model-school-board-language-to-prohibit-critical-race-theory-2/"),
    dict(id="mi", points=[('2021-08-23', 'PDF dated')],
         lane="org", label="Manhattan Institute", date="2021-08-23",
         when="Model legislation, August 2021 (PDF dated Aug 23)", src="manhattan_2021-08",
         url="https://manhattan.institute/article/how-to-regulate-critical-race-theory-in-schools-a-primer-and-model-legislation"),
    dict(id="gw", points=[('2022-01-05', 'PDF dated')],
         lane="org", label="Goldwater Institute", date="2022-01-05",
         when="Model legislation (PDF dated Jan 5, 2022)", src="goldwater_2022-01",
         url="https://www.goldwaterinstitute.org/wp-content/uploads/2022/04/CRT-Racial-Discrimination-Model-Policy.pdf"),
    dict(id="alect", points=[('2022-08-24', 'Finalized')],
         lane="org", label="ALEC: Academic Transparency", date="2022-08-24",
         when="Model policy finalized Aug 24, 2022", src="alec_transp_2022-08",
         url="https://alec.org/model-policy/academic-transparency-act/"),
    dict(id="alech", points=[('2022-12-23', 'Finalized')],
         lane="org", label="ALEC: Honesty in Teaching", date="2022-12-23",
         when="Model policy finalized Dec 23, 2022", src="alec_honesty_2022-12",
         url="https://alec.org/model-policy/honesty-in-teaching-act/"),
]

# Versions other than the enacted laws and the main model texts.
VERSIONS = {
    "K1": "data/origins/archive/kurtz_20210216135124.html",
    "K2": "data/origins/archive/kurtz_20210425111404.html",
    "K3": "data/origins/archive/kurtz_20210430205420.html",
    "TX_filed": "data/versions/raw/TX_HB3979_I.htm",
    "TX_house": "data/versions/raw/TX_HB3979_E.htm",
    "OK_senate": "data/versions/raw/OK_HB1775_4SFLR.pdf",
    "IA_intro": "data/versions/raw/IA_HSB258_1INT.pdf",
    "SC": "data/versions/raw/SC_tap1b.htm",
    "FL_filed": "data/versions/raw/FL_HB7_1FILED.pdf",
}

# Versions held in data/laws.json: key -> (state, session fragment, index).
LAW_VERSIONS = {
    "AR": ("AR", "", -1), "AR_draft": ("AR", "", 0), "NH": ("NH", "", -1), "NH_house": ("NH", "", 1), "TN": ("TN", "", 1),
    "SD": ("SD", "", -1), "SD_intro": ("SD", "", 0), "SD_cmte": ("SD", "", 1), "MS": ("MS", "", -1), "MS_intro": ("MS", "", 0),
    "GA": ("GA", "", -1), "GA_intro": ("GA", "", 0), "TX_SB3": ("TX", "2nd Special", -1),
}

# Shared passages: (item, version, date), (item, version, date), quote.
# The quote must appear, after normalization, in BOTH versions. Where a text has the order's
# wording but matches another text more closely, only the closer match is drawn.
ORDER = ("eo13950", "eo13950", "2020-09-22")
LINKS = [
    (ORDER, ("kurtz", "K1", "2021-02-16"), "ascribing character traits, values, moral and ethical codes, privileges, status, or beliefs to a race or sex"),
    (ORDER, ("ia", "IA_intro", "2021-02-25"), "or any other form of psychological distress on account of"),
    (ORDER, ("cfra", "cfra_2021-06", "2021-06-04"), "ascribing character traits, values, moral and ethical codes, privileges, status, or beliefs to a race or sex"),
    (ORDER, ("ar", "AR_draft", "2021-04-01"), "ascribing character traits, values, moral and ethical codes, privileges, status, or beliefs to a race or sex"),
    (ORDER, ("nh", "NH_house", "2021-04-07"), "any individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of his or her race or sex"),
    (ORDER, ("tn", "TN", "2021-05-25"), "bears responsibility for actions committed in the past by other members of the same race or sex"),
    (ORDER, ("ga", "GA_intro", "2022-01-27"), "an individual should be discriminated against or receive adverse treatment solely or partly because of his or her race"),
    (("kurtz", "K3", "2021-04-30"), ("sc", "SC", "2021-06-30"), "fault, blame, or bias should be assigned to a race or sex, or to members of a race or sex because of their race or sex"),
    (("id", "ID_H377_2021", "2021-04-21"), ("ms", "MS_intro", "2022-01-12"), "that individuals should be adversely treated on the basis of their sex, race, ethnicity, religion"),
    (("id", "ID_H377_2021", "2021-04-21"), ("sd", "SD_intro", "2022-01-05"), "to personally affirm, adopt, or adhere to any of the following tenets"),
    (("tx", "TX_HB3979_2021", "2021-06-15"), ("sd", "SD_cmte", "2022-02-09"), "work ethic are racist or sexist or were created by members of a particular race"),
    (("nh", "NH", "2021-06-03"), ("alech", "alec_honesty_2022-12", "2022-12-23"), "race, creed, color, marital status, familial status, mental or physical disability, religion or national origin cannot and should not attempt to treat others equally and"),
    (ORDER, ("gw", "goldwater_2022-01", "2022-01-05"), "or any other form of psychological distress"),
    (("kurtz", "K1", "2021-02-16"), ("tx", "TX_filed", "2021-03-11"), "strive to explore such issues from diverse and contending perspectives"),
    (("tx", "TX_filed", "2021-03-11"), ("ok", "OK_senate", "2021-04-06"), "training, orientation, or therapy that presents any form of race or sex stereotyping or blame on the basis of race or sex"),
    (("tx", "TX_filed", "2021-03-11"), ("kurtz", "K2", "2021-04-25"), "were created by a members of a particular race to oppress members of another race"),
    (("kurtz", "K3", "2021-04-30"), ("tx", "TX_house", "2021-05-11"), "the advent of slavery in the territory that is now the United States constituted the true founding of the United States"),
    (("tx", "TX_HB3979_2021", "2021-06-15"), ("mi", "manhattan_2021-08", "2021-08-23"), "efforts to persuade members of the legislative or executive branch at the federal, state, or local level to take specific actions by direct communication"),
    (("tx", "TX_HB3979_2021", "2021-06-15"), ("fl", "FL_filed", "2022-01-11"), "were created by members of a particular race to oppress members of another race"),
    (("id", "ID_H377_2021", "2021-04-21"), ("cfra", "cfra_2021-06", "2021-06-04"), "shall direct or otherwise compel students to personally affirm, adopt, or adhere to any of the following tenets"),
    (("mi", "manhattan_2021-08", "2021-08-23"), ("alect", "alec_transp_2022-08", "2022-08-24"), "in which an alleged violation of this section occurs may initiate a suit in"),
]

# One clause followed through successive versions.
CLAUSE = [
    ("Sept 2020", "Executive Order 13950", "federal", "eo13950", "were created by a particular race to oppress another race"),
    ("Feb 2021", "Kurtz model, first version", "org", "K1", "were created by a particular race to oppress another race"),
    ("Mar 2021", "Texas HB 3979, as filed", "state", "TX_filed", "were created by a members of a particular race to oppress members of another race"),
    ("Apr 2021", "Oklahoma HB 1775, Senate substitute", "state", "OK_senate", "were created by members of a particular race to oppress members of another race"),
    ("Apr 2021", "Kurtz model, revised", "org", "K2", "were created by a members of a particular race to oppress members of another race"),
    ("June 2021", "Texas HB 3979, as signed", "state", "TX_HB3979_2021", "were created by members of a particular race to oppress members of another race"),
]

EO = [
    "one race or sex is inherently superior to another race or sex",
    "the United States is fundamentally racist or sexist",
    "an individual, by virtue of his or her race or sex, is inherently racist, sexist, or oppressive, whether consciously or unconsciously",
    "an individual should be discriminated against or receive adverse treatment solely or partly because of his or her race or sex",
    "members of one race or sex cannot and should not attempt to treat others without respect to race or sex",
    "an individual's moral character is necessarily determined by his or her race or sex",
    "an individual, by virtue of his or her race or sex, bears responsibility for actions committed in the past by other members of the same race or sex",
    "any individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of his or her race or sex",
    "meritocracy or traits such as a hard work ethic are racist or sexist, or were created by a particular race to oppress another race",
]
LAWS = {
    "ia": [
        "That one race or sex is inherently superior to another race or sex.",
        "That the United States of America and the state of Iowa are fundamentally or systemically racist or sexist.",
        "That an individual, solely because of the individual's race or sex, is inherently racist, sexist, or oppressive, whether consciously or unconsciously.",
        "That an individual should be discriminated against or receive adverse treatment solely or partly because of the individual's race or sex.",
        "That members of one race or sex cannot and should not attempt to treat others without respect to race or sex.",
        "That an individual's moral character is necessarily determined by the individual's race or sex.",
        "That an individual, by virtue of the individual's race or sex, bears responsibility for actions committed in the past by other members of the same race or sex.",
        "That any individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of that individual's race or sex.",
        "That meritocracy or traits such as a hard work ethic are racist or sexist, or were created by a particular race to oppress another race.",
    ],
    "ok": [
        "one race or sex is inherently superior to another race or sex,",
        None,
        "an individual, by virtue of his or her race or sex, is inherently racist, sexist or oppressive, whether consciously or unconsciously,",
        "an individual should be discriminated against or receive adverse treatment solely or partly because of his or her race or sex,",
        "members of one race or sex cannot and should not attempt to treat others without respect to race or sex,",
        "an individual's moral character is necessarily determined by his or her race or sex,",
        "an individual, by virtue of his or her race or sex, bears responsibility for actions committed in the past by other members of the same race or sex,",
        "any individual should feel discomfort, guilt, anguish or any other form of psychological distress on account of his or her race or sex, or",
        "meritocracy or traits such as a hard work ethic are racist or sexist or were created by members of a particular race to oppress members of another race.",
    ],
    "tx": [
        "one race or sex is inherently superior to another race or sex;",
        None,
        "an individual, by virtue of the individual's race or sex, is inherently racist, sexist, or oppressive, whether consciously or unconsciously;",
        "an individual should be discriminated against or receive adverse treatment solely or partly because of the individual's race;",
        "members of one race or sex cannot and should not attempt to treat others without respect to race or sex;",
        "an individual's moral character, standing, or worth is necessarily determined by the individual's race or sex;",
        "an individual, by virtue of the individual's race or sex, bears responsibility for actions committed in the past by other members of the same race or sex;",
        "an individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of the individual's race or sex;",
        "meritocracy or traits such as a hard work ethic are racist or sexist or were created by members of a particular race to oppress members of another race;",
    ],
    "fl": [
        "Members of one race, color, sex, or national origin are morally superior to members of another race, color, sex, or national origin.",
        None,
        "An individual, by virtue of his or her race, color, sex, or national origin, is inherently racist, sexist, or oppressive, whether consciously or unconsciously.",
        "An individual, by virtue of his or her race, color, sex, or national origin, should be discriminated against or receive adverse treatment to achieve diversity, equity, or inclusion.",
        "Members of one race, color, sex, or national origin cannot and should not attempt to treat others without respect to race, color, sex, or national origin.",
        "An individual's moral character or status as either privileged or oppressed is necessarily determined by his or her race, color, sex, or national origin.",
        "An individual, by virtue of his or her race, color, sex, or national origin, bears responsibility for, or should be discriminated against or receive adverse treatment because of, actions committed in the past by other members of the same race, color, sex, or national origin.",
        "An individual, by virtue of his or her race, color, sex, or national origin, bears personal responsibility for and must feel guilt, anguish, or other forms of psychological distress because of actions, in which the individual played no part, committed in the past by other members of the same race, color, sex, or national origin.",
        "Such virtues as merit, excellence, hard work, fairness, neutrality, objectivity, and racial colorblindness are racist or sexist, or were created by members of a particular race, color, sex, or national origin to oppress members of another race, color, sex, or national origin.",
    ],
}
IDAHO_CFRA = [
    ('often found in "critical race theory," undermine the objectives outlined in subsection (1) of this section and exacerbate and inflame divisions on the basis of sex, race, ethnicity, religion, color, national origin, or other criteria in ways contrary to the unity of the nation and the well-being of the state of Idaho and its citizens.',
     'often found in "critical race theory," undermine a free society and sound education and otherwise exacerbate and inflame divisions on the basis of sex, race, ethnicity, religion, color, national origin, or other criteria in ways contrary to the unity of the nation, the founding principles of the nation, and the well-being of the citizens of [insert local school board jurisdiction].'),
    ("No public institution of higher education, school district, or public school, including a public charter school, shall direct or otherwise compel students to personally affirm, adopt, or adhere to any of the following tenets:",
     "no school district, or public school, including a public charter school, shall direct or otherwise compel students to personally affirm, adopt, or adhere to any of the following tenets:"),
    ("That any sex, race, ethnicity, religion, color, or national origin is inherently superior or inferior;",
     "That any sex, race, ethnicity, color, or national origin is inherently superior or inferior;"),
    ("That individuals, by virtue of sex, race, ethnicity, religion, color, or national origin, are inherently responsible for actions committed in the past by other members of the same sex, race, ethnicity, religion, color, or national origin.",
     "That an individual, by virtue of the sex, race, ethnicity, religion, color, or national origin attributed to them, are inherently responsible for actions committed in the past by other members of the same (or any other) sex, race, ethnicity, religion, color, or national origin;"),
]

# The "feeling" clause in each law that has, or had, it. Last field: note shown under the quote.
FEELING = [
    ("Sept 2020", "Executive Order 13950", "federal", "eo13950", "any individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of his or her race or sex", ""),
    ("Apr 2021", "New Hampshire HB 2, House version", "state", "NH_house", "any individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of his or her race or sex", "Cut before the bill became law in June."),
    ("May 2021", "Arkansas SB 627", "state", "AR", "any individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of his or her race or sex", "Covers state agencies, not schools."),
    ("May 2021", "Oklahoma HB 1775", "state", "OK_HB1775_2021", "any individual should feel discomfort, guilt, anguish or any other form of psychological distress on account of his or her race or sex", ""),
    ("May 2021", "Tennessee SB 623", "state", "TN", "an individual should feel discomfort, guilt, anguish, or another form of psychological distress solely because of the individual's race or sex", "Repeated in a 2022 law on higher education."),
    ("June 2021", "Iowa HF 802", "state", "IA_HF802_2021", "any individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of that individual's race or sex", ""),
    ("June 2021", "Texas HB 3979", "state", "TX_HB3979_2021", "an individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of the individual's race or sex", "Repealed and replaced by SB 3, below."),
    ("June 2021", "South Carolina H 4100", "state", "SC", "an individual should feel discomfort, guilt, anguish or any other form of psychological distress on account of his race or sex", "A condition on school funding in the state budget."),
    ("Sept 2021", "Texas SB 3", "state", "TX_SB3", "bears responsibility, blame, or guilt for actions committed by other members of the same race or sex", "The feeling clause is gone. Guilt appears in a different clause."),
    ("Mar 2022", "South Dakota HB 1012", "state", "SD", "An individual should feel discomfort, guilt, anguish, or any other form of psychological distress on account of the individual's race, color, religion, ethnicity, or national origin", "Covers higher education."),
    ("Apr 2022", "Florida HB 7", "state", "FL_HB7_2022", "bears personal responsibility for and must feel guilt, anguish, or other forms of psychological distress because of actions, in which the individual played no part, committed in the past by other members of the same race, color, sex, or national origin", ""),
    ("Apr 2022", "Georgia HB 1084", "state", "GA", "An individual, solely by virtue of his or her race, should feel anguish, guilt, or any other form of psychological distress", ""),
]

# Enacted laws examined: does the state's law include a version of the feeling clause?
MAP = dict(clause=["AR", "FL", "GA", "IA", "OK", "SC", "SD", "TN", "TX"], none=["ID", "KY", "MS", "ND", "NH"])

WORD = re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?")


def contains(haystack, needle):
    return f" {' '.join(needle)} " in f" {' '.join(haystack)} "


def check(quote, text, where):
    if not contains(text, tokens(quote)):
        raise SystemExit(f"quotation not found in {where}: {quote}")


SMALL = {"a", "an", "and", "as", "by", "for", "in", "is", "are", "of", "or", "such", "that", "the", "to"}


def matched(a, b):
    """Indices of b aligned with a: longest common subsequence, with a bonus for adjacent words."""
    n, m = len(a), len(b)
    hit = [[float("-inf")] * (m + 1) for _ in range(n + 1)]  # best score ending in a match at i, j
    best = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            if a[i - 1] == b[j - 1]:
                hit[i][j] = 1 + max(best[i - 1][j - 1], hit[i - 1][j - 1] + 0.5)
            best[i][j] = max(best[i - 1][j], best[i][j - 1], hit[i][j])
    out, i, j, forced = set(), n, m, False
    while i and j:
        if forced or hit[i][j] == best[i][j]:
            out.add(j - 1)
            forced = hit[i - 1][j - 1] + 0.5 >= best[i - 1][j - 1]
            i, j = i - 1, j - 1
        elif best[i - 1][j] == best[i][j]:
            i -= 1
        else:
            j -= 1
    return out


def mark(source, target):
    """Split target into [text, reused?] runs. Runs made only of small words are not marked."""
    words = list(WORD.finditer(target))
    low = [w.group().lower() for w in words]
    hits = matched([w.group().lower() for w in WORD.finditer(source)], low)
    runs, pos, j = [], 0, 0
    while j < len(words):
        k = j
        while k in hits:
            k += 1
        if k > j and not set(low[j:k]) <= SMALL:
            start, end = words[j].start(), words[k - 1].end()
            if start > pos:
                runs.append([target[pos:start], False])
            runs.append([target[start:end], True])
            pos = end
        j = max(k, j + 1)
    if pos < len(target):
        runs.append([target[pos:], False])
    return runs


def missing_inputs():
    """Source files the build reads that are not in the repository."""
    laws = json.loads((ROOT / "data/laws.json").read_text())
    keys = {i["src"] for i in ITEMS} | {v for link in LINKS for _, v, _ in link[:2]} | {c[3] for c in CLAUSE}
    missing = [f"{k}.txt (in data/origins/text/ or data/pilot/text/)" for k in sorted(keys - VERSIONS.keys() - LAW_VERSIONS.keys())
               if not any((ROOT / d / f"{k}.txt").exists() for d in ("data/origins/text", "data/pilot/text"))]
    missing += sorted(f for f in VERSIONS.values() if not (ROOT / f).exists())
    if n := sum(not (ROOT / r["file"]).exists() for r in laws):
        missing.append(f"{n} LegiScan bill texts in data/legiscan/texts/ (run pipeline/collect.py)")
    return missing


def main():
    if missing := missing_inputs():
        raise SystemExit("Missing source files (see README, 'Rebuilding the data'):\n  " + "\n  ".join(missing))
    texts = {**load("data/origins/text"), **load("data/pilot/text")}
    texts.update({k: tokens(read(ROOT / f)) for k, f in VERSIONS.items()})
    laws = json.loads((ROOT / "data/laws.json").read_text())
    for k, (state, session, i) in LAW_VERSIONS.items():
        row = [r for r in laws if r["state"] == state and session in r["session"]][i]
        texts[k] = tokens(read(ROOT / row["file"]))
    by_id = {i["id"]: i for i in ITEMS}
    eo = texts["eo13950"]
    for i in ITEMS:
        tok = texts[i.pop("src")]
        i["_tok"] = tok
        i["exact"] = round(containment(eo, tok))
        i["normalized"] = round(containment(normalize(eo), normalize(tok)))

    for a, b, q in LINKS:
        for _, version, _ in (a, b):
            if not contains(normalize(texts[version]), normalize(tokens(q))):
                raise SystemExit(f"link {a[0]}-{b[0]}: passage not found in {version}: {q}")
    clause = []
    for when, label, lane, version, q in CLAUSE:
        check(q, texts[version], version)
        clause.append(dict(when=when, label=label, lane=lane, runs=mark(CLAUSE[0][4], q)))
    feeling = []
    for when, label, lane, version, q, note in FEELING:
        check(q, texts[version], label)
        feeling.append(dict(when=when, label=label, lane=lane, note=note, runs=[[q, False]] if lane == "federal" else mark(FEELING[0][4], q)))
    for q in EO:
        check(q, eo, "eo13950")

    diffs = []
    for law, clauses in LAWS.items():
        rows = []
        for src, c in zip(EO, clauses, strict=True):
            if c:
                check(c, by_id[law]["_tok"], law)
            rows.append(dict(left=src, right=mark(src, c) if c else None))
        diffs.append(dict(id=law, left="Executive Order 13950", right=by_id[law]["label"], lane="federal", rows=rows))
    rows = []
    for a, b in IDAHO_CFRA:
        check(a, by_id["id"]["_tok"], "id")
        check(b, by_id["cfra"]["_tok"], "cfra")
        rows.append(dict(left=a, right=mark(a, b)))
    diffs.append(dict(id="cfra", left="Idaho H 377 (April 2021)", right="Citizens for Renewing America (June 2021)",
                      lane="state", rows=rows))

    for i in ITEMS:
        del i["_tok"]
    ITEMS.sort(key=lambda i: i["points"][0][0])
    out = dict(items=ITEMS, links=[dict(a=a[0], da=a[2], b=b[0], db=b[2], quote=q) for a, b, q in sorted(LINKS, key=lambda l: (l[1][2], l[0][2]))],
               clause=clause, feeling=feeling, map=MAP, diffs=diffs)
    (ROOT / "site").mkdir(exist_ok=True)
    (ROOT / "site/data.js").write_text(
        "// Generated by pipeline/build_site.py. Do not edit.\nconst DATA = " + json.dumps(out, indent=1) + ";\n")
    print(f"site/data.js: {len(ITEMS)} texts, {len(LINKS)} links, {sum(len(d['rows']) for d in diffs)} clause pairs, all quotations verified")


if __name__ == "__main__":
    main()
