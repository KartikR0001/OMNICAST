import csv, random, re, sys
rows = list(csv.DictReader(open('research/literature_review.csv')))
print("n_rows", len(rows)); print("columns", list(rows[0].keys()))
scope_txt = "".join(open(p).read() for p in ['research/PHASE0_VERDICT.md','research/research_gap.md','research/related_work.md','research/literature_review/guide_papers_analysis.md','review/phase1/report_content/1_2_literature.md','review/phase1/report_content/1_3_gaps.md']).lower()
extra = ['vox-evaluator','laci','audirector','llasa','whisperx','longspeech','multiact','zest','seamless','nllb','massively multilingual','fleurs','isometric','lost in normalization','careless whisper']
def in_scope(r):
    t = r['paper_title'].lower()
    first = r['authors'].split(';')[0].strip().split(' ')[-1].lower() if r['authors'] else ''
    key = re.sub(r'[^a-z0-9 ]','',t)[:35]
    return any(e in t for e in extra) or (key and key in re.sub(r'[^a-z0-9 \n]','',scope_txt)) or (len(first)>3 and f"{first} et al" in scope_txt) or (len(first)>3 and f"{first} &" in scope_txt)
scope = [i for i,r in enumerate(rows) if in_scope(r)]
frame = [i for i in range(len(rows)) if i not in scope]
rng = random.Random(20261107)
sample = sorted(rng.sample(frame, 30))
print("scope_rows_matched", len(scope)); print("frame_size", len(frame))
with open(sys.argv[1],'w',newline='') as f:
    w = csv.writer(f); w.writerow(['csv_row_index(0-based, excl header)','in_sample','paper_title','authors','year','venue','doi','official_link'])
    for i,r in enumerate(rows):
        w.writerow([i, 'SCOPE' if i in scope else ('SAMPLE' if i in sample else ''), r['paper_title'], r['authors'][:120], r['year'], r['venue'], r['doi'], r['official_link']])
import collections
print("verification_status", collections.Counter(r['verification_status'] for r in rows))
print("peer_reviewed", collections.Counter(r['peer_reviewed'] for r in rows))
print("years", collections.Counter(r['year'] for r in rows))
titles = [re.sub(r'[^a-z0-9]','',r['paper_title'].lower()) for r in rows]
print("dup_titles", [t for t,c in collections.Counter(titles).items() if c>1])
