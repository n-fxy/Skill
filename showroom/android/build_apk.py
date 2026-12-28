#!/usr/bin/env python3
"""Build the showroom Android app (APK) from ../index.html without Gradle.

Usage:  python3 build_apk.py [OUT.apk] [--keystore PATH] [--version-code N] [--version-name X]

Needs a JDK (javac, keytool) and internet the first time: it downloads Android
build-tools 35 and platform 34 into ~/.cache/showroom-android-sdk and the page's
Google fonts into build/fonts so the app runs offline.
The APK is signed with the keystore (created if missing). Keep that file: an
update installs over the old app, keeping its data, only when signed with the same key.
"""
import argparse
import json, os, re, shutil, subprocess, sys, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_HTML = os.path.join(HERE, '..', 'index.html')
BUILD = os.path.join(HERE, 'build')
SDK = os.path.expanduser('~/.cache/showroom-android-sdk')
REPO = 'https://dl.google.com/android/repository/'
PARTS = {'build-tools': 'build-tools_r35_linux.zip', 'platform': 'platform-34-ext7_r03.zip'}
FONT_CSS = ('https://fonts.googleapis.com/css2?family=Noto+Kufi+Arabic:wght@600;800'
            '&family=Noto+Sans+Arabic:wght@400;600;700&family=Barlow+Condensed:wght@600;700&display=swap')
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
SUBSETS = ('arabic', 'latin', 'latin-ext')
ALIAS, PASS = 'showroom', 'showroom-apk'


def run(*cmd, **kw):
    print('+', ' '.join(str(c) for c in cmd)[:200])
    subprocess.run([str(c) for c in cmd], check=True, **kw)


def fetch(url, binary=True):
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    return data if binary else data.decode('utf-8')


def sdk():
    os.makedirs(SDK, exist_ok=True)
    for name in PARTS.values():
        z = os.path.join(SDK, name)
        if not os.path.exists(z):
            print('download', name)
            open(z + '.part', 'wb').write(fetch(REPO + name))
            os.replace(z + '.part', z)
            with zipfile.ZipFile(z) as f:
                f.extractall(SDK)
    bt = os.path.join(SDK, 'android-15')            # build-tools 35 unpacks here
    for exe in ('aapt2', 'd8', 'zipalign', 'apksigner'):
        os.chmod(os.path.join(bt, exe), 0o755)
    os.chmod(os.path.join(bt, 'lib', 'd8.jar'), 0o644)
    return bt, os.path.join(SDK, 'android-34', 'android.jar')


def fonts(www):
    """Download the page's Google fonts (Arabic and Latin parts) into www/fonts."""
    cache = os.path.join(BUILD, 'fonts')
    os.makedirs(cache, exist_ok=True)
    css_path = os.path.join(cache, 'fonts.css')
    if not os.path.exists(css_path):
        css = fetch(FONT_CSS, binary=False)
        out, seen = [], {}
        for subset, block in re.findall(r'/\* ([\w-]+) \*/\s*(@font-face\s*{[^}]*})', css):
            if subset not in SUBSETS:
                continue
            url = re.search(r'url\((https://[^)]+\.woff2)\)', block).group(1)
            if url not in seen:                     # variable fonts: one file serves several weights
                fam = re.search(r"font-family: '([^']+)'", block).group(1).replace(' ', '')
                wt = re.search(r'font-weight: (\d+)', block).group(1)
                seen[url] = f'{fam}-{wt}-{subset}.woff2'
                open(os.path.join(cache, seen[url]), 'wb').write(fetch(url))
            fn = seen[url]
            out.append(block.replace(url, 'fonts/' + fn))
        open(css_path, 'w').write('\n'.join(out) + '\n')
    os.makedirs(os.path.join(www, 'fonts'), exist_ok=True)
    for fn in os.listdir(cache):
        dst = os.path.join(www, 'fonts.css' if fn == 'fonts.css' else os.path.join('fonts', fn))
        shutil.copy(os.path.join(cache, fn), dst)


def page(www):
    s = open(SRC_HTML, encoding='utf-8').read()
    s, n = re.subn(r'<link rel="preconnect"[^>]*>\s*', '', s)
    s, n1 = re.subn(r'<link href="https://fonts\.googleapis\.com/[^"]*" rel="stylesheet">',
                    '<link href="fonts.css" rel="stylesheet">', s)
    s, n2 = re.subn(r"const FONTS='https://fonts\.googleapis\.com/[^']*';", "const FONTS='fonts.css';", s)
    assert n1 == 1 and n2 == 1, (n1, n2)
    assert 'googleapis' not in s and 'gstatic' not in s
    open(os.path.join(www, 'index.html'), 'w', encoding='utf-8').write(s)


def keystore(path):
    if os.path.exists(path):
        return
    run('keytool', '-genkeypair', '-keystore', path, '-storepass', PASS, '-keypass', PASS,
        '-alias', ALIAS, '-keyalg', 'RSA', '-keysize', '2048', '-validity', '10000',
        '-dname', 'CN=Showroom, O=Showroom, C=IQ')


def google_config(path, gen):
    """Config.java with the Google sign-in client, or empty values (sign-in then says it is not set up)."""
    cid = secret = ''
    if os.path.isfile(path):
        with open(path, encoding='utf-8') as f:
            j = json.load(f)
        j = j.get('installed') or j.get('web') or j
        cid, secret = j.get('client_id', ''), j.get('client_secret', '')
        if not re.fullmatch(r'[A-Za-z0-9._-]+\.apps\.googleusercontent\.com', cid) or not re.fullmatch(r'[A-Za-z0-9_-]*', secret):
            sys.exit('google client json: unexpected client_id / client_secret')
        print('Google sign-in client:', cid.split('-')[0] + '-…')
    else:
        print('No', path, '- Google sign-in will say it is not set up')
    d = os.path.join(gen, 'com', 'showroom', 'zakho')
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, 'Config.java'), 'w', encoding='utf-8') as f:
        f.write('package com.showroom.zakho;\n\n/** Made by build_apk.py. */\nfinal class Config {\n'
                f'    static final String GOOGLE_ID = "{cid}";\n    static final String GOOGLE_SECRET = "{secret}";\n}}\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out', nargs='?', default=os.path.join(BUILD, 'showroom.apk'))
    ap.add_argument('--keystore', default=os.path.join(HERE, 'showroom.keystore'))
    ap.add_argument('--version-code', default='6')
    ap.add_argument('--version-name', default='1.5')
    ap.add_argument('--google', default=os.path.join(HERE, 'google-client.json'),
                    help="the OAuth client (Desktop app) JSON downloaded from Google Cloud; kept out of git")
    a = ap.parse_args()
    bt, jar = sdk()
    work = os.path.join(BUILD, 'work')
    shutil.rmtree(work, ignore_errors=True)
    www = os.path.join(work, 'assets', 'www')
    os.makedirs(www)
    page(www)
    fonts(www)
    # resources + manifest
    run(os.path.join(bt, 'aapt2'), 'compile', '--dir', os.path.join(HERE, 'res'), '-o', os.path.join(work, 'res.zip'))
    gen = os.path.join(work, 'gen')
    run(os.path.join(bt, 'aapt2'), 'link', '-o', os.path.join(work, 'base.apk'), '-I', jar,
        '--manifest', os.path.join(HERE, 'AndroidManifest.xml'), '-A', os.path.join(work, 'assets'),
        '--min-sdk-version', '24', '--target-sdk-version', '34',
        '--version-code', a.version_code, '--version-name', a.version_name,
        '--java', gen, os.path.join(work, 'res.zip'))
    google_config(a.google, gen)
    # java -> dex
    srcs = [os.path.join(d, f) for root in (os.path.join(HERE, 'src'), gen)
            for d, _, fs in os.walk(root) for f in fs if f.endswith('.java')]
    classes = os.path.join(work, 'classes')
    os.makedirs(classes)
    run('javac', '-source', '8', '-target', '8', '-Xlint:-options', '-encoding', 'UTF-8',
        '-bootclasspath', jar, '-d', classes, *srcs)
    cls = [os.path.join(d, f) for d, _, fs in os.walk(classes) for f in fs if f.endswith('.class')]
    run(os.path.join(bt, 'd8'), '--release', '--min-api', '24', '--lib', jar, '--output', work, *cls)
    # assemble, align, sign
    shutil.copy(os.path.join(work, 'base.apk'), os.path.join(work, 'unsigned.apk'))
    with zipfile.ZipFile(os.path.join(work, 'unsigned.apk'), 'a', zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(work, 'classes.dex'), 'classes.dex')
    run(os.path.join(bt, 'zipalign'), '-f', '-p', '4', os.path.join(work, 'unsigned.apk'), os.path.join(work, 'aligned.apk'))
    keystore(a.keystore)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    run(os.path.join(bt, 'apksigner'), 'sign', '--ks', a.keystore, '--ks-pass', 'pass:' + PASS,
        '--ks-key-alias', ALIAS, '--key-pass', 'pass:' + PASS, '--out', a.out, os.path.join(work, 'aligned.apk'))
    run(os.path.join(bt, 'apksigner'), 'verify', a.out)
    print('APK:', a.out, os.path.getsize(a.out), 'bytes')


if __name__ == '__main__':
    sys.exit(main())
