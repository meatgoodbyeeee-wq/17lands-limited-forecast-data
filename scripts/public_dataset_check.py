#!/usr/bin/env python3
"""Has 17Lands published the Public Dataset (game data) of the set whose frozen forecasts wait for scoring?

HEAD requests only: nothing is downloaded, aggregated or scored here, because the frozen TRK forecasts may be scored
only once, by their own scripts (research/trk_shadow, research/forge_debias, research/top_player/tp3).
A control set whose file has been public for a long time is checked too: if it fails as well, the address or the access
has changed, and "not found" for TRK says nothing about whether the data is out.

Status in live/<code>-public-game-status.json:
  available     the file exists (first_available_at is kept; no more requests after that)
  unavailable   no TRK file is there (403/404) while the control set is
  check_failed  the control set could not be reached either, or another error: not evidence that TRK is missing
"""
import json, os, sys, urllib.error, urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE, CONTROL = 'TRK', 'HOB'
# Address and file names as linked on https://www.17lands.com/public_datasets (2026-12-22). TRK has no plain PremierDraft
# file there, only PremierDraftCombined; what is combined must be looked at (column event_type) before scoring.
URL = 'https://data.17landscapes.com/analysis_data/game_data/game_data_public.{}.{}.csv.gz'
FORMATS = ('PremierDraft', 'PremierDraftCombined')


def head(code, fmt, opener):
    try:
        with opener(urllib.request.Request(URL.format(code, fmt), method='HEAD', headers={'User-Agent': 'Sakiyomi/1.0'}), timeout=60) as r:
            return {'http_status': 200, 'last_modified': r.headers.get('Last-Modified'), 'bytes': r.headers.get('Content-Length')}
    except urllib.error.HTTPError as e:
        return {'http_status': e.code}
    except Exception as e:
        return {'http_status': None, 'error': repr(e)[:200]}


def check(previous, now, opener=urllib.request.urlopen):
    if previous.get('status') == 'available':
        return previous
    stamp = now.isoformat(timespec='seconds')
    files = {f: head(CODE, f, opener) for f in FORMATS}
    control = head(CONTROL, 'PremierDraft', opener)
    found = [f for f in FORMATS if files[f]['http_status'] == 200]
    missing = all(v['http_status'] in (403, 404) for v in files.values())
    status = 'available' if found else 'unavailable' if missing and control['http_status'] == 200 else 'check_failed'
    return {'schema': 1, 'set': CODE, 'dataset_urls': [URL.format(CODE, f) for f in found], 'checked_at': stamp, 'status': status,
            'first_available_at': stamp if found else None, 'files': files, 'control': {'set': CONTROL, **control}}


if __name__ == '__main__':
    out = ROOT / f'live/{CODE.lower()}-public-game-status.json'
    prev = json.loads(out.read_text()) if out.exists() else {}
    res = check(prev, datetime.now(timezone.utc))
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps(res))
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        Path(os.environ['GITHUB_STEP_SUMMARY']).write_text(f"{CODE} public game data: **{res['status']}** (checked {res['checked_at']})\n")
