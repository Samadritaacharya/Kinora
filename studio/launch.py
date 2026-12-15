"""Start the single-user Kinora server on loopback; open the production lab."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--check', action='store_true', help='Check dependencies only')
    p.add_argument('--no-browser', action='store_true')
    args = p.parse_args()
    if not 1024 <= args.port <= 65535:
        p.error('Choose a port from 1024 to 65535')
    if sys.version_info < (3, 10):
        sys.exit('Python 3.10 or later is required.')
    missing = [name for name in ('ffmpeg', 'ffprobe') if not shutil.which(name)]
    if missing:
        sys.exit('Install FFmpeg and add it to PATH (missing: ' + ', '.join(missing) + '). See README.md.')
    if args.check:
        return subprocess.call([sys.executable, str(ROOT / 'studio.py'), 'doctor'], cwd=ROOT)
    url = f'http://127.0.0.1:{args.port}'
    proc = subprocess.Popen([sys.executable, str(ROOT / 'studio.py'), 'serve', '--port', str(args.port)], cwd=ROOT)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        for _ in range(60):
            if proc.poll() is not None:
                raise RuntimeError(f'Server exited with code {proc.returncode}. Check the terminal or choose another port.')
            try:
                with opener.open(url + '/api/health', timeout=2) as response:
                    info = json.load(response)
                if 'workflows' in info and 'ffprobe' in info:
                    break
            except (OSError, ValueError):
                pass
            time.sleep(.25)
        else:
            raise RuntimeError('Kinora did not start. Check the terminal.')
        print('Production studio: ' + url + '/pro', flush=True)
        print('Timeline editor: ' + url, flush=True)
        print('Keep this terminal open; Ctrl+C stops the studio.', flush=True)
        if not args.no_browser:
            webbrowser.open(url + '/pro')
        return proc.wait()
    except KeyboardInterrupt:
        return 0
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == '__main__':
    sys.exit(main())
