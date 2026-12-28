"""Public contribution calendar. Standard library only, no token required."""
from datetime import date, timedelta
from urllib.request import Request,urlopen
from pathlib import Path
import re,json,sys,os
def fetch():
    user=os.environ['GITHUB_REPOSITORY_OWNER']
    if not re.fullmatch('[A-Za-z0-9-]{1,39}',user):raise ValueError('Invalid user')
    req=Request(f'https://github.com/users/{user}/contributions',headers={'Accept-Language':'en-US','User-Agent':'Fuyao-Profile'})
    with urlopen(req,timeout=25) as resp:body=resp.read().decode()
    pairs=re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]+data-level="(\d+)"[\s\S]{1,550}?>(No|[\d,]+) contributions? on [^<]+<',body)
    return [dict(date=d,count=int(n.replace('No','0').replace(',','')),level=int(k)) for d,k,n in pairs]
def draw(rows,m):
    data={date.fromisoformat(row['date']):row for row in rows}
    if not 365<=len(data)<=371 or (max(data)-min(data)).days+1!=len(data):raise ValueError('Incomplete calendar')
    end=max(data)
    year=[data[end-timedelta(days=i)] for i in range(365)]
    total=sum(d['count'] for d in year)
    active=sum(bool(d['count']) for d in year)
    streak=run=0
    for row in year:
        run=run+1 if row['count'] else 0
        streak=max(run,streak)
    w,h,n,step,oy=(600,302,26,21,128) if m else (1080,268,53,18.9,105)
    ox=(w-(n-1)*step)/2
    start=end-timedelta(days=(end.weekday()+1)%7+7*(n-1))
    palette=['#1c2b40','#234f6a','#197d9b','#32c5ce','#8af9de']
    desc=f'截至 {end} 近一年 {total} 次贡献，{active} 个活跃日，最长连续 {streak} 天'
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{desc}"><title>{desc}</title><rect width="{w}" height="{h}" rx="14" fill="#0e192a"/>']
    def text(x,y,v,z=16,c='#a4b7ce',weight=400):
        s.append(f'<text x="{x}" y="{y}" font-size="{z}" fill="{c}" font-weight="{weight}" font-family="Segoe UI,Arial,Microsoft YaHei,PingFang SC,sans-serif">{v}</text>')
    for x,v,label in zip([28,185] if m else [34,233],[total,active],['次贡献','个活跃日']):
        text(x,49,v,31,'#f1f9ff',700)
        text(x+len(str(v))*18+10,47,label,18 if m else 17)
    offset=360 if m else 438
    text(offset,47,'最长连续',18 if m else 17)
    text(offset+84,49,streak,31,'#f1f9ff',700)
    text(offset+94+len(str(streak))*18,47,'天',18 if m else 17)
    if m:
        text(30,79,'近一年统计  /  下图为近 26 周')
        text(437,79,f'截至 {end:%Y.%m.%d}')
    else:text(833,45,f'{end-timedelta(days=364):%Y.%m.%d} – {end:%Y.%m.%d}')
    last=-9
    cells={}
    for i in range(n):
        first=start+timedelta(weeks=i)
        x=ox+i*step
        month=(first+timedelta(days=6)).month
        if (month!=(first-timedelta(days=1)).month or (i==0 and first.day<13)) and i-last>2 and i<n-1:
            text(round(x-step/2,2),oy-23,f'{month} 月',16 if m else 15)
            last=i
        for j in range(7):
            d=first+timedelta(days=j)
            if d not in data: continue
            k=data[d]['level']
            if k:cells.setdefault(i,[]).append(j)
            y=oy+j*step
            size=step-3.6
            s.append(f'<rect x="{x-size/2:.1f}" y="{y-size/2:.1f}" width="{size:.1f}" height="{size:.1f}" rx="3" fill="{palette[k]}"><title>{d} · {data[d]["count"]}</title></rect>')
    # Cross active cells week by week; a short trail keeps the underlying values visible.
    route=[(-2,3)]
    def go(x,y):
        a,b=route[-1]
        while a!=x:
            a+=1
            route.append((a,b))
        while b!=y:
            b+=1 if y>b else -1
            route.append((a,b))
    for col in range(n):
        y=route[-1][1]
        targets=cells.get(col,[])
        if targets:
            if abs(y-targets[-1])<abs(y-targets[0]):targets=targets[::-1]
            for row in targets:go(col,row)
        elif col%5==1:go(col,[1,4,2,5,3,0,4,2,5,1,3][col//5])
    go(n+11,route[-1][1])
    pts=[(round(ox+x*step,2),round(oy+y*step,2)) for x,y in route]
    idx=round(len(pts)*.35)
    frames=''.join(f'{i*100/(len(pts)-1):.4f}%{{transform:translate({x}px,{y}px)}}' for i,(x,y) in enumerate(pts))
    s.append(f'<style>@keyframes slither{n}{{{frames}}}.worm{n}{{animation:slither{n} 16.5s linear infinite}}@media(prefers-reduced-motion:reduce){{.worm{n}{{animation:none}}}}</style>')
    for i in reversed(range(10)):
        x,y=pts[idx-i]
        if i==0:
            body='<rect x="-9" y="-9" width="18" height="18" rx="5" fill="#d6fffa"/><rect x="-5" y="-5" rx="3" width="13" height="10" fill="#13253f"/><path d="M0 -2v4m5-4v4" stroke="#38e8ec" stroke-width="2.2"/>'
        else:
            size=round(step-3.6-i*.66,1)
            color=['','#65f6df','#50d7ef','#41baff','#53a0ff','#658eff','#8883ff','#a07afe','#a078ec','#7d63c9'][i]
            body=f'<rect x="{-size/2}" y="{-size/2}" width="{size}" height="{size}" rx="3.2" fill="{color}" opacity="{1-i*.042:.2f}"/>'
        delay=16.5*(idx-i)/(len(pts)-1)
        s.append(f'<g class="worm{n}" transform="translate({x} {y})" style="animation-delay:-{delay:.4f}s">{body}</g>')
    for i,c in enumerate(palette):
        s.append(f'<rect x="{w-139+17*i}" y="{h-27}" width="13" height="13" rx="3" fill="{c}"/>')
    text(w-162,h-15,'少',14);text(w-46,h-15,'多',14)
    text(31 if m else 36,h-16,'GitHub 公开贡献日历',15)
    return ''.join(s)+'</svg>'

DAY_COLORS = {
    '#0e192a': '#ffffff', '#1c2b40': '#edf0f6', '#f1f9ff': '#25294f',
    '#a4b7ce': '#535f72', '#234f6a': '#d4dcff', '#197d9b': '#b4b6ff',
    '#32c5ce': '#9585ea', '#8af9de': '#5640bf', '#65f6df': '#13acac',
    '#50d7ef': '#19aac5', '#41baff': '#3491dc',
}


def themed(chart, dark):
    """Apply the profile palette without drawing a second section heading."""
    if not dark:
        chart = re.sub(r'#[0-9a-f]{6}\b', lambda match: DAY_COLORS.get(match[0], match[0]), chart)
    return chart


def panel(chart, mobile, dark):
    """Fit the live chart into the C profile layout, keeping its animated trail."""
    w, h, pad, height, font = (600, 359, 28, 274, 27) if mobile else (1080, 330, 46, 245, 25)
    bg, ink, rule = ('#0b142d', '#f1f6ff', '#34476e') if dark else ('#ffffff', '#1c2845', '#d6deef')
    chart = themed(chart, dark)
    chart = re.sub(r'<svg [^>]*?viewBox=', f'<svg x="{pad}" y="55" width="{w-2*pad}" height="{height}" viewBox=', chart, count=1)
    desc = re.search(r'<title>([^<]+)</title>', chart)[1]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{desc}">'
        f'<title>{desc}</title><rect width="{w}" height="{h}" fill="{bg}"/>'
        f'<text x="{pad}" y="28" fill="{ink}" font-family="Segoe UI Emoji,Apple Color Emoji,sans-serif" font-size="{font-1}">📊</text>'
        f'<text x="{pad+40}" y="28" fill="{ink}" font-family="Segoe UI,Arial,Microsoft YaHei,PingFang SC,sans-serif" font-size="{font}" font-weight="650">贡献记录</text>'
        f'<path d="M{pad+58+font*4} 19H{w-pad}" stroke="{rule}" stroke-width="1.3"/>{chart}</svg>'
    )


def render(days, folder):
    for mobile in (False, True):
        chart = draw(days, mobile)
        for theme in ('day', 'night'):
            name = 'calendar-' + theme + ('-sm' if mobile else '') + '.svg'
            (folder / name).write_text(panel(chart, mobile, theme == 'night'), encoding='utf-8')


if __name__ == '__main__':
    days = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')) if len(sys.argv) > 1 else fetch()
    render(days, Path(__file__).resolve().parents[1] / 'art')