"""Typologies build, release A (docs/specs/typologies-integration.md): payroll addresses, then the dense business
centres (regions/metros/build_job_centres.py, which takes the payroll removals and Gazetteer land), employment districts,
local centres and the centres' function and position. Names: carry_names.py --prev releases/<v> after a rebuild that
re-numbers items, then naming_briefs.py / apply_names.py for what is left; check_typologies.py before a release.
usage: python3 build_typologies.py --cache DIR [--fetch]   (--fetch: the NCES CCD directories first)"""
import argparse, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def run(*a):
    print('>>', ' '.join(os.path.basename(x) if x.endswith('.py') else x for x in a), flush=True); subprocess.run([sys.executable, *a], check=True)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--cache', required=True); ap.add_argument('--fetch', action='store_true'); a = ap.parse_args()
    S = lambda f: os.path.join(HERE, f); C = ['--cache', a.cache]
    if a.fetch: run(S('fetch_ccd.py'), *C)
    run(S('payroll_adjust.py'), *C)
    run(os.path.join(HERE, '..', 'metros', 'build_job_centres.py'), *C)
    run(S('employment_districts.py'), *C)
    run(S('add_centres.py'), *C)
    run(S('centre_features.py'), *C)
    run(S('classify_centres.py'))
    run(S('centre_change.py'), *C)   # job change 2019-24 per centre and district (task-based review M5)
if __name__ == '__main__':
    main()
