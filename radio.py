# SPDX-License-Identifier: GPL-2.0-or-later
import re, os, sys, threading, queue, ctypes as c
from pathlib import Path
from difflib import SequenceMatcher
from functools import partial

class Problem(Exception): pass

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
    if not title: raise Problem('Не удалось прочитать название трека. Проверьте теги или имя файла.')
    return artist,title,length

def valid(v):
    return isinstance(v,str) and re.fullmatch('[A-Za-z0-9_-]{11}',v)

def sim(a,b):
    def norm(s): return re.sub(r'[\W_]+',' ',(s or '').casefold()).strip()
    return SequenceMatcher(None,norm(a),norm(b)).ratio()

def build(path,status):
    import requests
    from ytmusicapi import YTMusic
    if not path.is_file(): raise Problem('Файл недоступен. Проверьте путь и подключение к диску.')
    artist,title,length=metadata(path)
    query=' '.join((artist,title)).strip()[:200]
    status('Ищу в YouTube Music…',query)
    with requests.Session() as s:
        s.request=partial(s.request,timeout=(6,15))
        yt=YTMusic(requests_session=s)
        hits=[]
        for kind in ['songs','videos']:
            hits=[t for t in yt.search(query,filter=kind,limit=8) if valid(t.get('videoId'))]
            if hits: break
        if not hits: raise Problem('В YouTube Music ничего не найдено. Проверьте теги.\n\n'+query)
        def score(t):
            a=max((sim(artist,x.get('name')) for x in t.get('artists') or []),default=0)
            d=t.get('duration_seconds')
            return sim(title,t.get('title'))+(.75*a if artist else 0)+(.15 if length and d and abs(d-length)<5 else 0)
        song=max(hits,key=score)
        seed=song['videoId']
        label=' — '.join(filter(None,[', '.join(a.get('name','') for a in song.get('artists') or []),song.get('title')]))
        ids=[seed]
        error=None
        for i in range(4):
            status('Собираю радио  ·  %d из 50'%len(ids),label)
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
            if len(ids)==50: break
        if len(ids)<2: raise Problem('YouTube Music не вернул радио. Попробуйте другой трек или повторите позже.'+(' ('+type(error).__name__+')' if error else ''))
        return 'https://www.youtube.com/watch_videos?video_ids='+','.join(ids),len(ids)

def main():
    from ctypes import wintypes as w
    u=c.windll.user32
    u.SetProcessDPIAware()
    def box(msg,flags=16):
        return u.MessageBoxW(None,msg,'Track Radio',flags|0x10000)
    if len(sys.argv)!=2:
        box('Выберите трек правой кнопкой мыши в Проводнике.',64)
        return
    q=queue.Queue()
    def worker():
        try:
            result=build(Path(sys.argv[1]),lambda a,b:q.put(('status',a,b)))
            q.put(('done',*result))
        except Problem as e: q.put(('error',str(e)))
        except Exception as e:
            q.put(('error','Не удалось получить подборку. Проверьте доступ к music.youtube.com и повторите попытку.\n\n'+type(e).__name__))
    create=u.CreateWindowExW
    create.restype=w.HWND
    create.argtypes=[w.DWORD,w.LPCWSTR,w.LPCWSTR,w.DWORD,c.c_int,c.c_int,c.c_int,c.c_int,w.HWND,w.HMENU,w.HINSTANCE,c.c_void_p]
    dpi=getattr(u,'GetDpiForSystem',lambda:96)()
    px=lambda n:round(n*dpi/96)
    W,H=px(460),px(146)
    wnd=create(0x40000,'STATIC','Track Radio',0x10C80000|0x5,(u.GetSystemMetrics(0)-W)//2,(u.GetSystemMetrics(1)-H)//2,W,H,None,None,None,None)
    u.SendMessageW.argtypes=[w.HWND,w.UINT,w.WPARAM,w.LPARAM]
    g=c.windll.gdi32
    g.CreateFontW.restype=w.HANDLE
    labels=[]
    for y,size,bold in [(18,19,600),(53,15,400)]:
        h=create(0,'STATIC','',0x50004081,px(10),px(y),px(424),px(30),wnd,None,None,None)
        font=g.CreateFontW(-px(size),0,0,0,bold,0,0,0,1,0,0,5,0,'Segoe UI')
        u.SendMessageW(h,0x30,font,1)
        labels.append(w.HWND(h))
    u.SetWindowTextW(labels[0],'Читаю теги трека…')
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
            for h,t in zip(labels,event[1:]):u.SetWindowTextW(h,t)
            continue
        u.DestroyWindow(w.HWND(wnd))
        if event[0]=='error':box(event[1]);return
        _,url,count=event
        if count<50 and box(f'Получено {count} из 50 треков. Открыть эту подборку?',36)!=6:return
        try: os.startfile(url)
        except OSError:box('Не удалось открыть ссылку. Проверьте браузер по умолчанию в параметрах Windows.')
        return

if __name__=='__main__':
    try: main()
    except Exception as e: c.windll.user32.MessageBoxW(None,str(e),'Track Radio',16)
