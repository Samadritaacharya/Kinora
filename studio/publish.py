"""Publish only reviewed source files into the existing public Kinora repository.
Defaults to a preview. Requires Git and authenticated GitHub access for --push.
Never force-pushes, never reads or copies personal assets or runtime directories.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
REMOTE = 'https://github.com/Samadritaacharya/Kinora.git'
SOURCE = (
    '.gitignore', 'ARCHITECTURE.md', 'README.md', 'TESTING.md', 'DEPLOYMENT.md',
    'studio.py', 'pro.py', 'postprocess.py', 'launch.py', 'publish.py',
    'kinora-voice.mjs', 'models.json', 'start-windows.bat', 'start-unix.sh',
    'publish-windows.bat', 'examples/models.local.example.json', 'examples/princess.json',
    'tests/test_pro.py', 'tests/test_studio.py', 'tests/test_publish.py',
    'web/index.html', 'web/pro.html', 'workflows/ltx.json', 'workflows/sdxl.json',
    'workflows/wan.json', 'workflows/wan22-i2v.json', 'workflows/wan22-t2v.json',
)


def git(*args, cwd=None):
    return subprocess.run(['git', *args], cwd=cwd, check=True, text=True, stdout=subprocess.PIPE).stdout


def files(root=ROOT):
    result = []
    for name in SOURCE:
        path = root / name
        if path.is_symlink() or not path.is_file() or root.resolve() not in path.resolve().parents:
            raise RuntimeError('Missing or unsafe source file: ' + name)
        result.append((name, path, hashlib.sha256(path.read_bytes()).hexdigest()))
    return result


def prepare(work, source):
    dest = work / 'studio'
    if dest.exists() and (dest.is_symlink() or not dest.is_dir()):
        raise RuntimeError('Unsafe destination studio path; no files written.')
    # Refuse to overwrite any changed tracked or untracked file. New files are safe.
    for name, path, digest in source:
        target = dest / name
        if target.is_symlink() or any(p.is_symlink() for p in target.parents if p != work.parent):
            raise RuntimeError('Refusing symlink destination: ' + name)
        if target.exists() and (not target.is_file() or hashlib.sha256(target.read_bytes()).hexdigest() != digest):
            raise RuntimeError('Existing studio file differs: ' + name + '. Review and merge manually.')
    for name, path, _ in source:
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copyfile(path, target)
    return ['studio/' + name for name, _, _ in source]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--push', action='store_true', help='Commit reviewed source files and push to public main')
    args = parser.parse_args()
    source = files()
    print('Target: ' + REMOTE + ' / main / studio/', flush=True)
    for name, _, digest in source:
        print(digest[:12] + '  studio/' + name)
    print(f'{len(source)} allowlisted source files. No personal media, generated films, credentials or weights.', flush=True)
    if not args.push:
        print('Preview only. Run python publish.py --push to publish these files.')
        return 0
    if not shutil.which('git'):
        sys.exit('Install Git first: https://git-scm.com/downloads')
    if not git('config', '--get', 'user.name').strip() or not git('config', '--get', 'user.email').strip():
        sys.exit('Configure Git author name and email first. Use a GitHub noreply address for public commits.')
    with tempfile.TemporaryDirectory(prefix='kinora-publish-') as tmp:
        work = Path(tmp) / 'repo'
        git('clone', '--branch', 'main', '--single-branch', REMOTE, str(work))
        if git('status', '--porcelain', cwd=work).strip():
            raise RuntimeError('Unexpected dirty clone.')
        allowed = prepare(work, source)
        git('add', '--', *allowed, cwd=work)
        staged = git('diff', '--cached', '--name-only', cwd=work).splitlines()
        if not set(staged).issubset(allowed):
            raise RuntimeError('Unexpected staged files; no commit made.')
        if not staged:
            print('Source is already published.')
            return 0
        print(git('diff', '--cached', '--stat', cwd=work))
        git('commit', '-m', 'Add Kinora Studio Pro local AI production backend v0.3', cwd=work)
        # Non-fast-forward changes are rejected normally; never use --force.
        git('push', 'origin', 'HEAD:main', cwd=work)
        print('Published commit: ' + git('rev-parse', 'HEAD', cwd=work).strip())
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (RuntimeError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc) + '\nNo force push was attempted. Check GitHub authentication and repository status.')
