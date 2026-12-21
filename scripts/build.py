#!/usr/bin/env python3
"""Build both plugins. --native provides a local developer build, not an MPC install."""
from pathlib import Path
import argparse,json,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]
def run(*args):subprocess.run([sys.executable,*map(str,args)],cwd=ROOT,check=True)
def assemble_preview(project):
    m=json.loads((project/'plugin.json').read_text())
    dest=project/'build'/f'{m["manufacturer"]} - VST - {m["name"]}'
    dest.mkdir(exist_ok=True)
    shutil.copyfile(project/'plugin.json',dest/'plugin.json')
    shutil.copytree(project/'skins',dest/'Plugin Skins',dirs_exist_ok=True)
    (dest/'NATIVE-PREVIEW-ONLY.txt').write_text('No ARM libraries in this preview folder. Do not install on MPC. Run scripts/build.py without --native for an MPC package.\n')
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--native',action='store_true');ap.add_argument('--toolchain',default='zig',choices=['zig','gcc']);args=ap.parse_args()
    run('scripts/define_parameters.py');run('scripts/generate_skins.py')
    for name in ['TalkForge','TalkForge Send']:
        project=ROOT/'plugins'/name
        command=['tools/build.py',str(project),'--toolchain',args.toolchain]
        if args.native:command+=['--target','native']
        run('-m','dsp_lab.cpp',ROOT,*command[1:])
        if args.native:assemble_preview(project)
        else:
            marker=project/'build'/f'FreqHeads - VST - {name}'/'NATIVE-PREVIEW-ONLY.txt';marker.unlink(missing_ok=True)
        run('tools/preview_ui.py',str(project))
    run('tests/skin_test.py')
if __name__=='__main__':main()
