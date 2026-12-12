#!/usr/bin/env python3
"""Writes docs/clips.js: the clips of the Pawan YouTube channel (youtube.com/@PawanGrop) for the website's
«کلیپ و دەرس» section, newest first.

    python3 android/tools/build_clips.py

From the channel's public pages: its uploads playlist (every video: id, title as written on YouTube, length; the
page lists up to 100), its Shorts tab (which of them are Shorts, shown upright on the site) and its feed (the
date of the latest 15). What an earlier run found is kept (a date, a Short), so the dates fill in run after run.
The site makes the title (without its hashtags) and the part of the site from the title itself (docs/assets/app.js,
ytTitle and ytCat), and functions/yt.js gives it the newest uploads while it is open, so a new clip is on the site
before this is run again. Clips added by hand go in docs/content.js.
"""
import json
import pathlib
import re
import urllib.request

CHANNEL = 'UCov_SAgk6dacgsyehprNcYA'
HANDLE = 'https://www.youtube.com/@PawanGrop'
OUT = pathlib.Path(__file__).resolve().parents[2] / 'docs/clips.js'
UA = {'User-Agent': 'Mozilla/5.0 (pawan site build)', 'Accept-Language': 'en'}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read().decode('utf-8')


def initial_data(html):
    return json.loads(re.search(r'var ytInitialData = (\{.*?\});</script>', html).group(1))


def find(o, key, out):
    if isinstance(o, dict):
        if key in o:
            out.append(o[key])
            return out
        for v in o.values():
            find(v, key, out)
    elif isinstance(o, list):
        for v in o:
            find(v, key, out)
    return out


def uploads():
    data = initial_data(get(f'https://www.youtube.com/playlist?list=UU{CHANNEL[2:]}'))
    out = []
    for v in find(data, 'lockupViewModel', []):
        if v.get('contentType') != 'LOCKUP_CONTENT_TYPE_VIDEO':
            continue
        title = v['metadata']['lockupMetadataViewModel']['title']['content']
        length = ''
        for ov in v['contentImage']['thumbnailViewModel'].get('overlays', []):
            for b in ov.get('thumbnailBottomOverlayViewModel', {}).get('badges', []):
                length = b['thumbnailBadgeViewModel'].get('text', '')
        out.append({'id': v['contentId'], 't': title, 'len': length if re.fullmatch(r'[\d:]+', length) else ''})
    return out


def shorts():
    return set(re.findall(r'"reelWatchEndpoint":\{"videoId":"([\w-]{11})"', get(f'{HANDLE}/shorts')))


def feed():
    xml = get(f'https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL}')
    out = {}
    for e in re.findall(r'<entry>(.*?)</entry>', xml, re.S):
        vid = re.search(r'<yt:videoId>([\w-]{11})<', e).group(1)
        link = re.search(r'<link rel="alternate" href="([^"]+)"', e).group(1)
        out[vid] = {'d': re.search(r'<published>(\d{4}-\d\d-\d\d)', e).group(1), 's': '/shorts/' in link}
    return out


def before():
    if not OUT.exists():
        return {}
    m = re.search(r'window\.YOUTUBE = (\{.*\});', OUT.read_text(), re.S)
    return {c['id']: c for c in json.loads(m.group(1))['clips']} if m else {}


def main():
    old, short, fed = before(), shorts(), feed()
    clips = uploads()
    for c in clips:
        o, f = old.get(c['id'], {}), fed.get(c['id'], {})
        c['d'] = f.get('d') or o.get('d', '')
        c['s'] = 1 if c['id'] in short or f.get('s') or o.get('s') else 0
    OUT.write_text(
        '// The clips of the Pawan YouTube channel, newest first: made by android/tools/build_clips.py (do not edit\n'
        '// here; clips of your own go in content.js). id, t: the title as on YouTube, len, d: date (when known),\n'
        '// s: 1 for a Short.\n'
        'window.YOUTUBE = {"channel": ' + json.dumps(HANDLE) + ', "clips": [\n' +
        ',\n'.join(json.dumps(c, ensure_ascii=False) for c in clips) + '\n]};\n')
    print(f'{len(clips)} clips, {sum(c["s"] for c in clips)} Shorts, {sum(1 for c in clips if c["d"])} with a date')


if __name__ == '__main__':
    main()
