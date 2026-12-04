#!/usr/bin/env python3
"""Codex image gen with reference images. gen.py [ids...]; jobs in jobs.json {id, prompt, refs:[...], aspect}"""
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.dirname(os.path.abspath(__file__)); OUT = f"{ROOT}/gen"
jobs = json.load(open(f"{ROOT}/jobs.json")); only = set(sys.argv[1:])
FACE = "The person in the attached reference photos is the subject; keep the subject's face and likeness exact."
def one(j):
    dst = f"{OUT}/{j['id']}.png"
    for attempt in range(3):
        if os.path.exists(dst): return f"{j['id']} ok"
        t = time.time()
        msg = (f"Use your image generation tool to generate exactly ONE image, {j.get('aspect','landscape 16:9 (widest size available)')}. "
               "Use the attached images as references for the image tool. "
               f"Then copy the exact PNG your image tool just produced (take the path from your own tool result; never pick the newest file in a directory) to {dst} . Do nothing else. Prompt:\n\n{FACE}\n\n{j['prompt']}")
        cmd = ['codex', 'exec', '--skip-git-repo-check', '-m', 'gpt-5.6-luna', '-c', 'model_reasoning_effort=low', '-s', 'workspace-write', '-C', OUT]
        for r in j['refs']: cmd += ['-i', f"{ROOT}/{r}"]
        r = subprocess.run(cmd + ['--', msg], capture_output=True, text=True, timeout=600)
        if os.path.exists(dst): return f"{j['id']} {time.time()-t:.0f}s"
        err = [l for l in (r.stdout + r.stderr).splitlines() if 'rror' in l or 'refus' in l.lower() or "can't" in l.lower()]
        print(f"  retry {j['id']}: {err[-3:]}", flush=True)
    return f"{j['id']} FAILED"
todo = [j for j in jobs if (not only or j['id'] in only)]
with ThreadPoolExecutor(int(os.environ.get('PAR', 4))) as ex:
    for r in ex.map(one, todo): print(r, flush=True)
