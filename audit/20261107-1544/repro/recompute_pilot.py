import csv, json, sqlite3, statistics, sys, re, unicodedata
from pathlib import Path
import jiwer, sacrebleu
ROOT=Path('/Users/kartik0003/Desktop/OMNICAST')
def norm(t):  # re-implemented independently from the spec (NFKC, casefold, drop P*/S*, keep M*)
    t=unicodedata.normalize('NFKC',t or '').casefold()
    t=''.join(' ' if unicodedata.category(c)[0] in 'PS' else c for c in t); return ' '.join(t.split())
man={r['flores_id']:r for r in csv.DictReader(open(ROOT/'datasets/manifests/phase1_dev.csv'))}
con=sqlite3.connect(ROOT/'storage/omnicast.db'); con.row_factory=sqlite3.Row
pm=json.load(open(ROOT/'review/phase1/pilot_metrics.json')); claimed={(r['project_id']):r for r in pm['per_clip_records']}
out={'hi':[], 'fr':[]}; diffs=[]
for fid,row in man.items():
    for lang in ('hi','fr'):
        pid=f'fleurs_val_{fid}_{lang}'
        segs=con.execute('select * from segments where project_id=? order by idx',(pid,)).fetchall()
        hyp_en=' '.join(s['src_text'] for s in segs); hyp_tgt=' '.join(s['tgt_text'] for s in segs)
        w=jiwer.wer(norm(row['transcript']),norm(hyp_en)); c=sacrebleu.sentence_chrf(hyp_tgt,[row[f'gold_{lang}']]).score
        cers=[]
        for s in segs:
            q=con.execute('select cer from quality_reports where project_id=? and segment_idx=? and version=? order by id desc limit 1',(pid,s['idx'],s['active_version'])).fetchone()
            if q and q['cer'] is not None: cers.append(q['cer'])
        mc=statistics.mean(cers) if cers else None
        cl=claimed.get(pid,{})
        rec={'pid':pid,'wer':w,'chrf':c,'seg_cer':mc,'claimed_wer':cl.get('asr_wer'),'claimed_chrf':cl.get('mt_chrf'),'claimed_cer':cl.get('mean_segment_cer')}
        out[lang].append(rec)
        if cl and (abs(w-cl['asr_wer'])>0.005 or abs(c-cl['mt_chrf'])>0.5 or (mc is not None and abs(mc-cl['mean_segment_cer'])>0.005)): diffs.append(rec)
summ={}
for lang,rs in out.items():
    summ[lang]={'n':len(rs),'wer_mean':round(statistics.mean(r['wer'] for r in rs),4),'chrf_mean':round(statistics.mean(r['chrf'] for r in rs),2),
     'cer_mean':round(statistics.mean(r['seg_cer'] for r in rs if r['seg_cer'] is not None),4),
     'claimed':{k:pm['language_summaries'][lang][k] for k in ('asr_wer_mean','mt_chrf_mean','tts_inloop_cer_mean')}}
ra=con.execute("select count(*) n, sum(accepted) acc from repair_actions").fetchone()
fl=con.execute("select count(*) from quality_reports where project_id like 'fleurs_val_%' and flags_json!='[]'").fetchone()[0]
bt=con.execute("select count(*) from quality_reports where bt_chrf is not null").fetchone()[0]
res={'summary':summ,'per_clip_mismatches_beyond_tolerance':diffs,'repair_actions_total':ra['n'],'repair_actions_accepted':ra['acc'],
     'fleurs_quality_reports_with_any_flag':fl,'quality_reports_with_bt_chrf_not_null':bt}
json.dump(res,open(ROOT/'audit/20261107-1544/repro/recompute_pilot.json','w'),indent=1,ensure_ascii=False); print(json.dumps(res,indent=1,ensure_ascii=False)[:3000])
