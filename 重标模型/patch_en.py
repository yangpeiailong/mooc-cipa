import io

p = r"D:\BaiduSyncdisk\成都理工大学重要文件夹\2025论文\2cost importance performanc analysis\重构_v01\重标模型\label_models.py"
s = io.open(p, encoding="utf-8").read()

s = s.replace('CORPUS = os.path.join(BASE, "corpus_v01.jsonl")',
'''CORPUS = os.path.join(BASE, "corpus_v01.jsonl")
CORPUS_EN = os.path.join(BASE, "..", "英文验证", "corpus_en.jsonl")
LANG = "zh"''')

EN = '''
SYSTEM_PROMPT_EN = """You are annotating MOOC course reviews. For each review, decide whether it evaluates any of the following 10 aspects, and give the sentiment for each aspect.

Rules (must follow):
1. If the review only gives an overall verdict with no specific object ("great course", "very helpful", "highly recommend", "not bad"), mark ALL 10 aspects as 0. This is the most important rule; most reviews are like this.
2. One review can hit several aspects. Do not pick a "main" one.
3. If there is no expression close in meaning to an aspect, mark 0. Never infer "all aspects are good" from an overall positive rating.
4. Judge only what the text says. Do not infer implications or complete the reviewer's thought.
5. Values: 1 = positive evaluation, -1 = negative evaluation, 0 = not mentioned.

10 aspects:
A2 Content logic and organisation: order, hierarchy and coherence of the knowledge points. ("jumps around", "well structured")
A3 Content scope and depth: covers the key topics, goes deep enough. ("covers everything", "too shallow", "skipped the hard parts")
A5 Practical relevance: connects to real tasks, jobs or projects. ("real projects", "useful at work", "too theoretical")
A6 Content attractiveness: the content or materials themselves are interesting and keep you going. ("engaging", "fun examples", "so boring I quit")
B2 Resource usability: video smoothness, audio/video quality, subtitles, download, easy to find. Only how usable, not content quality.
C2 Assignment design and feedback: relevance, variety and openness of assignments, plus whether solutions, explanations or graded feedback exist.
D1 Teaching effectiveness: how clearly it is explained, pace, class organisation. Only "how well it is taught", not the instructor's knowledge or attitude.
D2 Innovation and adaptation: new methods or technology (hands-on labs, interactive demos), and whether different learner levels are accommodated.
E1 Instructor expertise: solid subject knowledge, accurate answers to questions.
E2 Instructor responsibility and engagement: conscientious, replies promptly, grades carefully, teaches with enthusiasm.

Output ONLY one JSON object, no explanation, no code fences, all keys present:
{"A2":0,"A3":0,"A5":0,"A6":0,"B2":0,"C2":0,"D1":0,"D2":0,"E1":0,"E2":0}"""

USER_TMPL_EN = "Review: %s"
'''
s = s.replace('USER_TMPL = "评论：%s"', 'USER_TMPL = "评论：%s"\n' + EN)

s = s.replace('return os.path.join(PRED_DIR, "pred_%s_%s.jsonl" % (provider, slug(model)))',
'''suffix = "_en" if LANG == "en" else ""
    return os.path.join(PRED_DIR, "pred_%s_%s%s.jsonl" % (provider, slug(model), suffix))''')

s = s.replace('''    if not os.path.exists(CORPUS):
        sys.exit("缺少语料文件 %s，请先运行 prepare_corpus.py" % CORPUS)''',
'''    path = CORPUS_EN if LANG == "en" else CORPUS
    if not os.path.exists(path):
        sys.exit("缺少语料文件 %s" % path)''')

s = s.replace('    with open(CORPUS, "r", encoding="utf-8") as f:',
              '    with open(path, "r", encoding="utf-8") as f:')

s = s.replace('''            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TMPL % text},''',
'''            {"role": "system", "content": SYSTEM_PROMPT_EN if LANG == "en" else SYSTEM_PROMPT},
            {"role": "user", "content": (USER_TMPL_EN if LANG == "en" else USER_TMPL) % text},''')

s = s.replace('    ap.add_argument("--force", action="store_true", help="忽略已有的运行锁")',
'''    ap.add_argument("--force", action="store_true", help="忽略已有的运行锁")
    ap.add_argument("--lang", default="zh", choices=["zh", "en"], help="语料与提示词语言")''')

io.open(p, "w", encoding="utf-8").write(s)
print("patched ok")