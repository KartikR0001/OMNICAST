"""Auditor reproduction: D1 re-run on repaired segment, TTS seed sensitivity, kill test. Writes only under audit/."""
import sys, json, hashlib, sqlite3, shutil, time, traceback
from pathlib import Path
ROOT = Path('/Users/kartik0003/Desktop/OMNICAST'); sys.path.insert(0, str(ROOT))
OUT = ROOT/'audit/20261107-1544/repro'; res = {}
con = sqlite3.connect(ROOT/'storage/omnicast.db'); con.row_factory = sqlite3.Row
seg = dict(con.execute("select * from segments where project_id='lsl_dev_128104_0001_fr' and idx=4").fetchone())
res['seg4_db'] = {k: seg[k] for k in ('tgt_text','active_version','active_audio_path','start_s','end_s','status')}
from ai.asr.mms_ctc import MMSCTC
from quality.detectors import evaluate_segment
ev = MMSCTC(device='cpu')
sd = ROOT/'storage/segments/lsl_dev_128104_0001_fr'
res['seg4_files'] = sorted(p.name for p in sd.glob('seg_004_v*.wav'))
for v in (1, 2):
    r = evaluate_segment(sd/f'seg_004_v{v}.wav', seg['end_s']-seg['start_s'], seg['tgt_text'], eval_asr=ev, target_lang='fr', version=v)
    res[f'seg4_v{v}_recomputed'] = {'cer': r.cer, 'duration_ratio': r.duration_ratio, 'flags': r.flags, 'eval_transcript': r.eval_transcript}
del ev
# seed sensitivity (MMS-TTS)
from ai.tts.mms_tts import MMSTTS
tts = MMSTTS(device='cpu'); txt = seg['tgt_text']
h = {}
for name, seed in (('s0a',0),('s0b',0),('s101',101)):
    p = OUT/f'tts_seed_{name}.wav'; tts.synthesize(txt, 'fr', None, str(p), seed=seed)
    h[name] = hashlib.sha256(p.read_bytes()).hexdigest()
res['tts_seed_hashes'] = h
res['tts_same_seed_identical'] = h['s0a'] == h['s0b']; res['tts_diff_seed_differs'] = h['s0a'] != h['s101']
# kill test: nonexistent MT model id via config copy
cfg = (ROOT/'config/models.yaml').read_text().replace('facebook/nllb-200-distilled-600M','facebook/this-model-does-not-exist-audit')
cp = OUT/'models_kill.yaml'; cp.write_text(cfg)
from ai.registry import ModelRegistry
from app.db import init_db
from app.worker import create_project_from_file, run_pipeline_job
from app.models import get_project_detail
st = OUT/'kill_storage'; shutil.rmtree(st, ignore_errors=True); init_db(st)
reg = ModelRegistry(config_path=cp)
pr = create_project_from_file(ROOT/'datasets/derived/phase1_dev_wavs/fleurs_en_val_1514.wav','fr',tts_provider='mms_tts',storage_root=st)
try:
    run_pipeline_job(pr['id'], registry=reg, storage_root=st); res['kill_raised'] = False
except Exception as e:
    res['kill_raised'] = True; res['kill_exception'] = f'{type(e).__name__}: {str(e)[:200]}'
d = get_project_detail(pr['id'], st)
res['kill_status'] = {'status': d['status'], 'stage': d['stage'], 'error_reason': (d['error_reason'] or '')[:200]}
res['kill_outputs'] = [str(p.relative_to(st)) for p in st.rglob('*') if p.is_file() and ('exports' in p.parts or 'segments' in p.parts)]
# R12 interface: does registry honour asr.provider swap?
cfg2 = (ROOT/'config/models.yaml').read_text().replace('provider: whisper_mlx','provider: faster_whisper')
cp2 = OUT/'models_asr_swap.yaml'; cp2.write_text(cfg2)
r2 = ModelRegistry(config_path=cp2); a = r2.get_asr(); res['asr_swap_to_faster_whisper_loaded_class'] = type(a).__name__
json.dump(res, open(OUT/'repro_models_result.json','w'), indent=1, ensure_ascii=False); print(json.dumps(res, indent=1, ensure_ascii=False))
