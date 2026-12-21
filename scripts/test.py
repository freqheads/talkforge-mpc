#!/usr/bin/env python3
"""Run engine, supported-platform routing, host and skin checks after a native build."""
from pathlib import Path
import subprocess,sys
from dsp_lab.cpp import include_flags
ROOT=Path(__file__).resolve().parents[1]
def run(args,log=None):
    result=subprocess.run(args,cwd=ROOT,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    if log:(ROOT/log).write_text(result.stdout)
    print(result.stdout,end='');result.check_returncode()
(ROOT/'build').mkdir(exist_ok=True)
run(['c++','-std=c++17','-O2','-Wall','-Wextra',*include_flags(),'tests/resynth_test.cpp','-o','build/resynth-test'])
run(['build/resynth-test'])
if sys.platform.startswith('linux'):
    run(['c++','-std=c++17','-O2','-Wall','-Wextra','-Iframework','tests/routing_test.cpp','-o','build/routing-test','-ldl','-pthread','-lrt'])
    run(['build/routing-test','plugins/TalkForge Send/build/native/talkforge-send.so','plugins/TalkForge/build/native/talkforge.so'],'build/routing-test.log')
else:print('SKIP Linux-only Send transport integration on this platform; engine and wrapper checks still run')
ext='dylib' if sys.platform=='darwin' else 'so'
for name,slug,block in [('TalkForge','talkforge','32'),('TalkForge Send','talkforge-send','512')]:
    run(['.sdk-tools/host_sim',f'plugins/{name}/build/native/{slug}.{ext}','test','--seconds','2','--block',block],f'build/{slug}-host-test.log')
run([sys.executable,'tests/skin_test.py'])
