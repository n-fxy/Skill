"""Build icon map: Android component -> glyph (Simple Icons / Material Symbols / monogram)."""
import re, json, os, sys, collections, unicodedata, keyword
D = sys.argv[1]   # data dir
OUT = sys.argv[2] # output json

txt = open(D + '/arcticons_appfilter.xml', encoding='utf-8').read()
entries = collections.OrderedDict()
title = None
for line in txt.splitlines():
    m = re.search(r'<!--\s*(.*?)\s*-->', line)
    if m:
        title = m.group(1).lstrip('#').strip(); continue
    m = re.search(r'component="ComponentInfo\{([^}/]+/[^}]+)\}"\s+drawable="([^"]+)"', line)
    if m:
        e = entries.setdefault(m.group(2), {'titles': [], 'comps': [], 'ctitles': []})
        if title and title not in e['titles']: e['titles'].append(title)
        e['comps'].append(m.group(1)); e['ctitles'].append(title or '')

si = json.load(open(D + '/si/package/data/simple-icons.json'))
def norm(s):
    s = unicodedata.normalize('NFD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace('+', 'plus').replace('&', 'and').replace('.', 'dot')
    return re.sub(r'[^a-z0-9]', '', s)
by_slug = {}; by_title = {}
for ic in si:
    by_slug[ic['slug']] = ic
    by_title.setdefault(norm(ic['title']), ic)
    for a in (ic.get('aliases') or {}).get('aka', []):
        by_title.setdefault(norm(a), ic)

# ---------- manual tables ----------
SI = {  # drawable -> simple-icons slug
 'twitter':'x','facebook_messenger':'messenger','google_mail':'gmail','google_play_store':'googleplay',
 'ps_app':'playstation','instagram_threads':'threads','pubg_mobile':'pubg','vlc':'vlcmediaplayer',
 'calendar_google_31':'googlecalendar','claude':'claude','google_gemini':'googlegemini','google_bard':'googlegemini',
 'smartthings':'smartthings','samsungpaymini':'samsungpay','whatsapp_business':'whatsapp','facebook_lite':'facebook',
 'youtube_kids':'youtube','youtube_revanced':'youtube','youtube_morphe':'youtube','google_messages':'googlemessages',
 'firefox_nightly':'firefox','firefox_beta':'firefox','fennec':'firefox','ironfox':'firefox',
 'google_chrome_beta':'googlechrome','google_chrome_dev':'googlechrome','google_chrome_canary':'googlechrome',
 'exteragram':'telegram','telegram_alt_1':'telegram','telegram_alt_2':'telegram','telegram_alt_3':'telegram',
 'telegram_plus':'telegram','nekogramx':'telegram','ayugram':'telegram','mdgram':'telegram','cherrygram':'telegram',
 'nagram':'telegram','bgram':'telegram','mercurygram':'telegram','telegraher':'telegram',
 'google_lens':'googlelens','google_pay':'googlepay','google_wallet':'googlepay','google_assistant':'googleassistant',
 'google_home':'googlehome','google_tv':'googletv','google_earth':'googleearth','google_keep':'googlekeep',
 'google_drive':'googledrive','google_docs':'googledocs','google_sheets':'googlesheets','google_slides':'googleslides',
 'google_meet':'googlemeet','google_chat':'googlechat','google_translate':'googletranslate','google_photos':'googlephotos',
 'google_maps':'googlemaps','google_authenticator':'googleauthenticator','google_play_games':'googleplay',
 'google_news':'googlenews','google_newsstand':'googlenews','google_classroom':'googleclassroom','google_one':'googleone',
 'google_play_books':'googleplay','google_tasks':'googletasks','google_fi':'googlefi','google_cloud':'googlecloud',
 'youtube_music':'youtubemusic','spotify':'spotify','metrolist':'youtubemusic','archivetune':'youtubemusic',
 'samsung_notes':'samsung', 'meta_ai':'metaai','perplexity':'perplexity','deepseek':'deepseek',
 'qwen':'qwen','instagram_lite':'instagram','mistral':'mistralai','libretube':'youtube','discord':'discord',
}
for i in [2,3,4,5,6,7,8,9,10]: SI['discord_alt_%d' % i] = 'discord'

MS = {  # drawable -> material symbol (rounded, filled)
 'phone':'call','phone_alt_1':'call','google_phone':'call','fossify_phone':'call','voicemail':'voicemail',
 'messages':'sms','fossify_messages':'sms','qksms':'sms','textra':'sms','chat':'chat','ai_chat':'smart_toy','ai':'smart_toy',
 'camera':'photo_camera','camera_pro':'photo_camera','google_camera':'photo_camera','samsung_camera':'photo_camera',
 'simplecamera':'photo_camera','fossify_camera':'photo_camera','adobe_photoshop_camera':'photo_camera',
 'gallery':'photo_library','simplegallery':'photo_library','fossify_gallery':'photo_library','google_gallery_go':'photo_library',
 'clock':'schedule','fossify_clock':'schedule','digital_clock':'schedule','alarm_clock':'alarm',
 'calculator':'calculate','fossify_calculator':'calculate','maple_calculator':'calculate','microsoft_math':'calculate',
 'calendar_31':'calendar_month','simple_calendar':'calendar_month','fossify_calendar':'calendar_month',
 'folder':'folder','simplefilemanager':'folder','fossify_filemanager':'folder','google_files':'folder',
 'contacts':'contacts','samsung_contacts':'contacts','google_contacts':'contacts','fossify_contacts':'contacts',
 'notes':'sticky_note_2','simplenotes':'sticky_note_2','fossify_notes':'sticky_note_2','diary':'book_2',
 'settings':'settings','settings_alt_1':'settings','google_settings':'settings','microgsettings':'settings',
 'browser':'public','samsung_browser':'public','microsoft_bing':'search','samsung_finder':'search',
 'music':'music_note','simplemusicplayer':'music_note','fossify_musicplayer':'music_note','music_alt_1':'music_note',
 'music_alt_3':'music_note','poweramp':'music_note','namida':'music_note','echo_music':'music_note',
 'equalizer':'equalizer','poweramp_equalizer':'equalizer','dolby':'equalizer','podcasts':'podcasts','pocket_casts':'podcasts',
 'google_podcasts':'podcasts','weather':'partly_cloudy_day','google_weather':'partly_cloudy_day','radio':'radio',
 'recorder':'mic','gravadordevoz':'mic','fossify_voicerecorder':'mic','screen_recorder':'screen_record',
 'downloads':'download','video_downloader':'download','music_downloader':'download','instagram_downloader':'download',
 'tiktok_downloader':'download','whatsapp_downloader':'download','pinterest_downloader':'download',
 'translate':'translate','microsoft_translator':'translate','dictionary':'translate','mail':'mail',
 'compass':'explore','wifi':'wifi','bluetooth':'bluetooth','qr':'qr_code_scanner',
 'keyboard':'keyboard','simple_keyboard':'keyboard','fossify_keyboard':'keyboard','google_keyboard':'keyboard',
 'mediaplayer':'play_circle','video':'play_circle','mx':'play_circle','mi_video':'play_circle','tv':'tv',
 'wallet':'account_balance_wallet','bank_1':'account_balance','lock':'lock','shield':'shield',
 'authenticator':'key','microsoft_authenticator':'key','fingerprint':'fingerprint','cleaner':'cleaning_services',
 'speaker_cleaner':'cleaning_services','sim':'sim_card','documents':'description','office':'description',
 'wpsoffice':'description','pdf_file':'picture_as_pdf','adobe_acrobat':'picture_as_pdf','pdf_scan':'document_scanner',
 'adobe_scan':'document_scanner','book':'menu_book','quran':'auto_stories','bible':'auto_stories',
 'muslim_pro':'mosque','games':'sports_esports','games_2':'sports_esports','game_booster':'rocket_launch',
 'chess':'chess','sudoku':'grid_on','opensudoku':'grid_on','crosswords':'grid_on','solitaire':'playing_cards',
 'poker':'playing_cards','microsoft_solitaire':'playing_cards','smartwatch':'watch','google_watch':'watch',
 'taxi':'local_taxi','bus':'directions_bus','transit':'train','where_is_my_train':'train','map':'map','openmaps':'map',
 'coffee':'coffee','pizza':'local_pizza','android':'android','android_alt_2':'android','widget':'widgets',
 'stickers':'add_reaction','heart':'favorite','photoeditor':'brush','fonts':'match_case','school':'school',
 'shopping':'shopping_bag','cloud':'cloud','microsoft_onedrive':'cloud','terminal':'terminal',
 'battery':'battery_full','battery_alt':'battery_full','notifications':'notifications','tasks':'task_alt',
 'microsoft_todo':'task_alt','sync':'sync','volume':'volume_up','always_visible_volume_button':'volume_up',
 'simpleflashlight':'flashlight_on','material_flashlight':'flashlight_on','truck':'local_shipping','bike':'pedal_bike',
 'basketball':'sports_basketball','piano':'piano','currency_bitcoin':'currency_bitcoin','uninstaller':'delete',
 'themes':'palette','galaxy_themes':'palette','app_market':'storefront','galaxystore':'storefront','ruler':'straighten',
 'feedback':'feedback','user_manual':'help','augmented_reality':'view_in_ar','wallpapers':'wallpaper',
 'racing_car':'directions_car','car_parking':'local_parking','car_parking_alt':'local_parking',
 'block_puzzle':'extension','word_search':'search','samsung_health':'monitor_heart','google_fit':'monitor_heart',
 'launcher':'home','simplelauncher':'home','fossify_launcher':'home','microsoft_launcher':'home',
 'english':'translate','guitar':'music_note','guitartuna':'music_note','vpn':'vpn_key','flight':'flight',
 'google_find_device':'smartphone_camera' if False else 'location_on','google_family_link':'family_restroom',
 'google_digital_wellbeing':'hourglass','emoji_soccer_ball':'sports_soccer','golf':'sports_golf',
 'google_voice':'call','google_journal':'book_2','google_notebooklm':'menu_book','movie':'movie','emoji_newspaper':'newspaper',
}

MONO = {  # drawable -> (text, title)
 'openai_chatgpt':('GPT','ChatGPT'),'xbox':('XBOX','Xbox'),'linkedin':('in','LinkedIn'),'amazon':('a','Amazon'),
 'microsoft_edge':('e','Edge'),'microsoft_edge_beta':('e','Edge Beta'),'microsoft_edge_dev':('e','Edge Dev'),
 'microsoft_edge_canary':('e','Edge Canary'),'microsoft_outlook':('O','Outlook'),'microsoft_teams':('T','Teams'),
 'microsoft_word':('W','Word'),'microsoft_excel':('X','Excel'),'microsoft_powerpoint':('P','PowerPoint'),
 'microsoft_onenote':('N','OneNote'),'microsoft_copilot':('Co','Copilot'),'microsoft_yourphone':('Ph','Phone Link'),
 'skype':('S','Skype'),'imo':('imo','imo'),'capcut':('CC','CapCut'),'canva':('Ca','Canva'),
 'minecraft':('MC','Minecraft'),'clash_of_clans':('CoC','Clash of Clans'),'free_fire':('FF','Free Fire'),
 'free_fire_max':('FF','Free Fire MAX'),'mobile_legends_bang_bang':('ML','Mobile Legends'),
 'call_of_duty':('COD','Call of Duty'),'snapseed':('Sn','Snapseed'),'adobe_lightroom':('Lr','Lightroom'),
 'adobe_photoshop':('Ps','Photoshop'),'adobe_photoshop_fix':('Ps','Photoshop Fix'),'adobe_photoshop_mix':('Ps','Photoshop Mix'),
 'adobe_express':('Ae','Adobe Express'),'shein':('S','SHEIN'),'temu':('T','Temu'),'careem':('C','Careem'),
 'bolt':('B','Bolt'),'gta_sa':('SA','GTA San Andreas'),'gta_vc':('VC','GTA Vice City'),'_2048':('2048','2048'),
 'brawlstars':('BS','Brawl Stars'),'_8_ball_pool':('8','8 Ball Pool'),'genshin_impact':('GI','Genshin Impact'),
 'geometry_dash':('GD','Geometry Dash'),'angry_birds':('AB','Angry Birds'),'roblox':None,'nova_launcher':('N','Nova Launcher'),
 'lawnchair':('L','Lawnchair'),'amazon_shopping':('a','Amazon'),'microsoft_365':('365','Microsoft 365'),'magisk':('M','Magisk'),'utorrent':('µT','µTorrent'),'plex':None,
}
for ch in 'abcdefghijklmnopqrstuvwxyz':
    MONO['letter_uppercase_square_' + ch] = (ch.upper(), 'Letter ' + ch.upper())
    MONO['letter_lowercase_square_' + ch] = (ch, 'Letter ' + ch)
MONO = {k: v for k, v in MONO.items() if v}
# auto matches whose brand is a different company / project than the app
AUTO_BLOCK = {'fawry','nvm','pi','rocket','bit','boost','chai','fizz','leaflet','elementary','gcore','agora','acm',
 'biome','nbc','plume','tui','max','circle','discover','target','note','box','mini','metro','neon','nomad','aqua',
 'arc','composer','lightning','meteor','loops','lucia','h3','maze','bamboo','backbone','electron','flutter','kotlin',
 'markdown','crayon','geode','ghost','harbor','hermes','honey','lighthouse','literal','monica','napster','co_op','coop',
 'cora','cts','ccc','dmm','fi','fox','hevy','iconify','kimi','linphone','mta','odido','smugmug','wyze','source_engine'}

ms_dir = D + '/ms/package/rounded/'
def ms_ok(n): return os.path.exists(ms_dir + n + '-fill.svg') or os.path.exists(ms_dir + n + '.svg')

def pretty(d):
    return ' '.join(w.capitalize() for w in d.strip('_').split('_'))

glyphs = collections.OrderedDict()   # key -> {kind, ref, title}
comp_map = collections.OrderedDict()  # component -> key
src = collections.Counter()
for d, e in entries.items():
    g = None
    if d in MONO:
        g = ('mono', MONO[d][0], MONO[d][1])
    elif d in SI and SI[d] in by_slug:
        g = ('si', SI[d], by_slug[SI[d]]['title'])
    elif d in MS and ms_ok(MS[d]):
        g = ('ms', MS[d], pretty(MS[d]))
    else:
        # automatic: Arcticons title must match the Simple Icons title (or alias), and drawable must agree
        hit = None
        for t in e['titles']:
            if norm(t) in by_title: hit = by_title[norm(t)]; break
        if hit and (norm(d) in (hit['slug'], norm(hit['title'])) or len(e['titles']) == 1):
            if norm(d) in (hit['slug'], norm(hit['title'])):
                g = ('si', hit['slug'], hit['title'])
        if not g and d.startswith('google_') and norm(d) in by_slug:
            g = ('si', norm(d), by_slug[norm(d)]['title'])
    if not g: continue
    key = g[0] + ':' + g[1]
    if g[0] == 'mono': key = 'mono:' + g[2]
    if key not in glyphs:
        glyphs[key] = {'kind': g[0], 'ref': g[1], 'title': g[2], 'drawables': []}
    glyphs[key]['drawables'].append(d)
    src[g[0]] += 1
    auto = g[0] == 'si' and d not in SI
    if auto and d in AUTO_BLOCK:
        glyphs[key]['drawables'].remove(d); src[g[0]] -= 1
        if not glyphs[key]['drawables']: del glyphs[key]
        continue
    ok_titles = None
    if auto:
        ic = by_slug[g[1]]
        ok_titles = {norm(ic['title']), ic['slug']} | {norm(a) for a in (ic.get('aliases') or {}).get('aka', [])}
    for c, ct in zip(e['comps'], e['ctitles']):
        if ok_titles is not None and norm(ct) not in ok_titles: continue
        comp_map.setdefault(c, key)

# resource names: Android-safe, unique
JAVA_KW = set(keyword.kwlist) | {'abstract','assert','boolean','break','byte','case','catch','char','class','const',
 'continue','default','do','double','else','enum','extends','final','finally','float','for','goto','if','implements',
 'import','instanceof','int','interface','long','native','new','package','private','protected','public','return',
 'short','static','strictfp','super','switch','synchronized','this','throw','throws','transient','try','void',
 'volatile','while','true','false','null'}
used = set()
for key, g in glyphs.items():
    if g['kind'] == 'si': base = g['ref']
    elif g['kind'] == 'ms': base = 'sys_' + g['ref']
    else: base = 'txt_' + norm(g['title'])
    base = re.sub(r'[^a-z0-9_]', '_', base.lower())
    if not re.match(r'[a-z]', base): base = 'i_' + base
    if base in JAVA_KW: base = 'i_' + base
    n = base; k = 2
    while n in used: n = '%s_%d' % (base, k); k += 1
    used.add(n); g['res'] = n

items = [{'component': c, 'res': glyphs[k]['res']} for c, k in comp_map.items() if k in glyphs]
usedkeys = {k for k in comp_map.values()}
for k in [k for k in glyphs if k not in usedkeys]: del glyphs[k]
out = {'glyphs': list(glyphs.values()), 'items': items}
json.dump(out, open(OUT, 'w'), indent=0, ensure_ascii=False)
print('unique icons:', len(glyphs), 'by kind:', collections.Counter(g['kind'] for g in glyphs.values()))
print('arcticons drawables used:', sum(src.values()), dict(src), 'components:', len(items))
