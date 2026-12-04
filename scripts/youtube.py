"""Instagram'a giden videoyu YouTube'a (Shorts) da yükler.
Kullanım: python3 scripts/youtube.py queue/<klasör>
Gerekli ortam değişkenleri (GitHub Secrets): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
Anahtarlar yoksa sessizce atlar; hata Instagram akışını durdurmaz."""
import json, os, pathlib, re, sys, urllib.parse, urllib.request

def main(folder):
    cid, sec, rt = (os.environ.get(k, '').strip().strip('"').strip() for k in ('YT_CLIENT_ID', 'YT_CLIENT_SECRET', 'YT_REFRESH_TOKEN'))
    print(f'Anahtarlar: client_id={"tamam" if cid.endswith(".apps.googleusercontent.com") else "HATALI"}, '
          f'secret={"tamam" if sec.startswith("GOCSPX") else "HATALI"}, refresh={"tamam" if rt.startswith("1//") else "HATALI"}')
    if not (cid and sec and rt):
        print('YouTube anahtarları tanımlı değil, atlanıyor.'); return
    d = pathlib.Path(folder); post = json.loads((d / 'post.json').read_text())
    if (d / 'YT_ID').exists():
        print('Zaten YouTube\'a yüklenmiş:', (d / 'YT_ID').read_text().strip()); return
    if post.get('source'):
        sys.path.insert(0, str(pathlib.Path(__file__).parent)); import yatay
        video = pathlib.Path('/tmp/yatay.mp4')
        yatay.build(post['source'], str(d / 'side.png'), 'assets/yt-outro.png', float(post['cut']), str(video))
    else:
        video = d / post.get('files', ['1.mp4'])[0]
    if (d / 'YT_ID').exists():
        print('Zaten YouTube\'a yüklenmiş:', (d / 'YT_ID').read_text().strip()); return
    tok = json.load(urllib.request.urlopen(urllib.request.Request(
        'https://oauth2.googleapis.com/token',
        data=urllib.parse.urlencode(dict(client_id=cid, client_secret=sec, refresh_token=rt, grant_type='refresh_token')).encode())))['access_token']
    cap = post.get('caption', '')
    first = cap.split('\n')[0].strip()
    long = post.get('long', False)
    title = post.get('title') or re.sub(r'\s+', ' ', first)
    if len(title) > 95: title = title[:94].rstrip() + '…'
    if not long and len(title) <= 90: title += ' #shorts'
    tags = [t.lstrip('#') for t in re.findall(r'#\w+', cap)]
    desc = re.sub(r'\n?Yarın [^\n]*|\n?Sıradaki:[^\n]*', '', cap).strip()
    desc += '\n\nInstagram: @kalanbirsayfa'
    kurgu = '(kurgu)' in first or 'kurgu' in tags
    meta = dict(snippet=dict(title=title, description=desc[:4900], tags=tags[:15], categoryId='27', defaultLanguage='tr', defaultAudioLanguage='tr'),
                status=dict(privacyStatus=os.environ.get('YT_PRIVACY', 'public'), selfDeclaredMadeForKids=False, containsSyntheticMedia=kurgu))
    if post.get('publishAt'):
        meta['status'].update(privacyStatus='private', publishAt=post['publishAt'])
    size = video.stat().st_size
    init = urllib.request.Request(
        'https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=true',
        data=json.dumps(meta).encode(), method='POST',
        headers={'Authorization': f'Bearer {tok}', 'Content-Type': 'application/json; charset=UTF-8',
                 'X-Upload-Content-Type': 'video/mp4', 'X-Upload-Content-Length': str(size)})
    loc = urllib.request.urlopen(init).headers['Location']
    up = urllib.request.Request(loc, data=video.read_bytes(), method='PUT',
                                headers={'Authorization': f'Bearer {tok}', 'Content-Type': 'video/mp4'})
    res = json.load(urllib.request.urlopen(up, timeout=900))
    vid = res['id']; st = res.get('status', {})
    (d / 'YT_ID').write_text(vid)
    print(f'YouTube yüklendi: https://youtube.com/watch?v={vid}  durum={st.get("privacyStatus")} upload={st.get("uploadStatus")}')
    cover = d / post.get('cover', 'kapak.jpg')
    if cover.exists():
        try:
            urllib.request.urlopen(urllib.request.Request(
                f'https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}', data=cover.read_bytes(), method='POST',
                headers={'Authorization': f'Bearer {tok}', 'Content-Type': 'image/jpeg'}))
        except Exception as e:
            print('Kapak ayarlanamadı (kanal doğrulaması gerekebilir):', e)

if __name__ == '__main__':
    try:
        main(sys.argv[1])
    except urllib.error.HTTPError as e:
        print('YouTube hatası', e.code, e.read().decode('utf-8', 'replace')); sys.exit(0)
    except Exception as e:
        print('YouTube hatası:', e); sys.exit(0)
