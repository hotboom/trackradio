# SPDX-License-Identifier: GPL-2.0-or-later
import re, os, sys, threading, queue, ctypes as c, random
from pathlib import Path
from difflib import SequenceMatcher
from functools import partial

import i18n
from i18n import tr

class Problem(Exception): pass

RUSSIAN_PHRASES = (
    'Лезем на чердак…', 'Перебираем пластинки…', 'Мотаем кассеты…',
    'Крутим бобины…', 'Протираем диски…', 'Будим диджея…',
    'Отряхиваем нафталин…', 'Реанимируем басиста…',
    'Собираем золотой состав…', 'Чиним синтезатор…',
    'Проветриваем гараж…', 'Разгоняем моль…', 'Вскрываем музыкальные архивы…',
    'Распечатываем саркофаг…', 'Дозваниваемся до продюсера…',
    'Разыскиваем барабанщика…', 'Откапываем вокалиста…',
    'Размораживаем клавишника…', 'Воскрешаем хит-парады…',
    'Снимаем паутину с колонок…', 'Спускаемся в подвал…',
    'Начёсываем ирокез…', 'Натягиваем кожаные штаны…', 'Раскручиваем диско-шар…',
    'Продуваем саксофон…', 'Смазываем тромбон…', 'Расчехляем балалайку…',
    'Наматываем бобины…', 'Ворошим прошлое…', 'Прогреваем лампы...',
)


# Translated phrases are selected randomly from the English pool.
ENGLISH_PHRASES = (
    'Climbing into the attic…', 'Flipping through records…', 'Rewinding tapes…',
    'Spinning the reels…', 'Polishing the discs…', 'Waking up the DJ…',
    'Shaking off the mothballs…', 'Reviving the bassist…',
    'Reuniting the classic lineup…', 'Fixing the synthesizer…',
    'Airing out the garage…', 'Chasing away the moths…', 'Cracking open the music archives…',
    'Unsealing the sarcophagus…', 'Trying to reach the producer…',
    'Tracking down the drummer…', 'Unearthing the vocalist…',
    'Defrosting the keyboard player…', 'Bringing the charts back to life…',
    'Clearing cobwebs off the speakers…', 'Heading down to the basement…',
    'Teasing up the mohawk…', 'Squeezing into leather pants…', 'Spinning up the disco ball…',
    'Warming up the saxophone…', 'Oiling the trombone…', 'Unpacking the balalaika…',
    'Winding the reels…', 'Digging through the past…', 'Warming up the tubes...',
)
RADIO_PHRASES = {'ru': RUSSIAN_PHRASES, 'en': ENGLISH_PHRASES}


def radio_phrase(previous=None):
    phrases = RADIO_PHRASES[i18n.LANGUAGE]
    return random.choice([phrase for phrase in phrases if phrase != previous])


def is_radio_phrase(status):
    return status in RADIO_PHRASES[i18n.LANGUAGE]


def progress_count(status):
    match = re.search(r'·\s*(\d+) (?:из|of) 50$', status)
    return min(50, int(match[1])) if match else None


def artwork(path):
    """Read only embedded artwork; never download covers or audio."""
    try:
        import mutagen
        track = mutagen.File(path)
        pictures = getattr(track, 'pictures', None)
        if pictures:
            return pictures[0].data
        tags = getattr(track, 'tags', None)
        if tags:
            for value in tags.values():
                if getattr(value, 'FrameID', '') == 'APIC':
                    return value.data
            covers = tags.get('covr')
            if covers:
                return bytes(covers[0])
    except Exception:
        pass
    try:
        from mutagen.id3 import ID3
        covers = ID3(path).getall('APIC')
        if covers:
            return covers[0].data
    except Exception:
        pass
    return None

def metadata(path):
    import mutagen
    from mutagen.id3 import ID3
    artist = title = ''
    length = 0
    try:
        f = mutagen.File(path, easy=True)
        length = getattr(getattr(f,'info',None),'length',0) or 0
        if f:
            artist = str((f.get('artist') or f.get('albumartist') or [''])[0]).strip()
            title = str((f.get('title') or [''])[0]).strip()
    except Exception:
        pass
    if not title:
        try:
            tags=ID3(path)
            artist=str(tags.get('TPE1',artist)).strip()
            title=str(tags.get('TIT2','')).strip()
        except Exception:
            pass
    name = re.sub(r'^\s*\d{1,3}(?:[.)_-]\s*|\s+-?\s*)','',path.stem.replace('_',' ')).strip()
    parts = re.split(r'\s+[-–—]\s+',name,maxsplit=1)
    if len(parts)==2 and not artist:
        artist=parts[0] if title.casefold()!=parts[0].casefold() else parts[1]
    if not title:
        title=parts[0] if artist and artist.casefold()==parts[-1].casefold() else parts[-1]
    if not title: raise Problem(tr('Не удалось прочитать название трека. Проверьте теги или имя файла.'))
    return artist,title,length

def valid(v):
    return isinstance(v,str) and re.fullmatch('[A-Za-z0-9_-]{11}',v)

def sim(a,b):
    def norm(s): return re.sub(r'[\W_]+',' ',(s or '').casefold()).strip()
    return SequenceMatcher(None,norm(a),norm(b)).ratio()

def build(path,status):
    import requests
    from ytmusicapi import YTMusic
    if not path.is_file(): raise Problem(tr('Файл недоступен. Проверьте путь и подключение к диску.'))
    artist,title,length=metadata(path)
    query=' '.join((artist,title)).strip()[:200]
    status(radio_phrase(),query)
    with requests.Session() as s:
        s.request=partial(s.request,timeout=(6,15))
        yt=YTMusic(requests_session=s)
        hits=[]
        for kind in ['songs','videos']:
            hits=[t for t in yt.search(query,filter=kind,limit=8) if valid(t.get('videoId'))]
            if hits: break
        if not hits: raise Problem(tr('В YouTube Music ничего не найдено. Проверьте теги.\n\n')+query)
        def score(t):
            a=max((sim(artist,x.get('name')) for x in t.get('artists') or []),default=0)
            d=t.get('duration_seconds')
            return sim(title,t.get('title'))+(.75*a if artist else 0)+(.15 if length and d and abs(d-length)<5 else 0)
        song=max(hits,key=score)
        seed=song['videoId']
        label=' — '.join(filter(None,[', '.join(a.get('name','') for a in song.get('artists') or []),song.get('title')]))
        ids=[seed]
        error=None
        phrase=radio_phrase()
        for i in range(4):
            status(phrase + '  ·  ' + tr('{count} из 50', count=len(ids)),label)
            try:
                tracks=yt.get_watch_playlist(videoId=seed if i<2 else ids[-1],radio=i%2==0,limit=50)['tracks']
            except requests.RequestException:
                if len(ids)==1: raise
                break
            except Exception as e:
                error=e
                continue
            for t in tracks:
                v=t.get('videoId')
                if valid(v) and v not in ids and t.get('isAvailable') is not False:
                    ids.append(v)
                    if len(ids)==50: break
            status(phrase + '  ·  ' + tr('{count} из 50', count=len(ids)),label)
            if len(ids)==50: break
        if len(ids)<2: raise Problem(tr('YouTube Music не вернул радио. Попробуйте другой трек или повторите позже.')+(' ('+type(error).__name__+')' if error else ''))
        return 'https://www.youtube.com/watch_videos?video_ids='+','.join(ids),len(ids)

def main():
    from ctypes import wintypes as w
    u=c.windll.user32
    u.SetProcessDPIAware()
    def box(msg,flags=16):
        return u.MessageBoxW(None,msg,'Track Radio',flags|0x10000)
    if len(sys.argv)!=2:
        box(tr('Выберите трек правой кнопкой мыши в Проводнике.'),64)
        return
    q=queue.Queue()
    def worker():
        try:
            result=build(Path(sys.argv[1]),lambda a,b:q.put(('status',a,b)))
            q.put(('done',*result))
        except Problem as e: q.put(('error',str(e)))
        except Exception as e:
            q.put(('error',tr('Не удалось получить подборку. Проверьте доступ к music.youtube.com и повторите попытку.\n\n')+type(e).__name__))
    from windows_ui import RadioWindow
    window=RadioWindow(Path(sys.argv[1]))
    wnd=window.hwnd
    threading.Thread(target=worker,daemon=True).start()
    msg=w.MSG()
    while True:
        while u.PeekMessageW(c.byref(msg),None,0,0,1):
            if msg.message==0x10 or (msg.message==0x100 and msg.wParam==27): return
            u.TranslateMessage(c.byref(msg))
            u.DispatchMessageW(c.byref(msg))
        if wnd and not u.IsWindow(w.HWND(wnd)):return
        try: event=q.get(timeout=.04)
        except queue.Empty:continue
        if event[0]=='status':
            window.set_status(*event[1:])
            continue
        u.DestroyWindow(w.HWND(wnd))
        if event[0]=='error':box(event[1]);return
        _,url,count=event
        if count<50 and box(tr('Получено {count} из 50 треков. Открыть эту подборку?', count=count),36)!=6:return
        try: os.startfile(url)
        except OSError:box(tr('Не удалось открыть ссылку. Проверьте браузер по умолчанию в параметрах Windows.'))
        return

if __name__=='__main__':
    try: main()
    except Exception as e: c.windll.user32.MessageBoxW(None,str(e),'Track Radio',16)
