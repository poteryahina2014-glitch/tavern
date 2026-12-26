# проверка эскиза: контраст, вылезание, ошибки, снимки. python check.py <папка снимков> [виды]
import sys,pathlib,re,io
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
O=pathlib.Path(sys.argv[1]);U=pathlib.Path("D:/Юля/Projects/Таверна/Архив/Эскизы/Свой вид.html").as_uri()
LIB=r"""()=>{const c=document.createElement('canvas').getContext('2d',{willReadFrequently:true});
const px=(s,b)=>{c.clearRect(0,0,1,1);if(b){c.fillStyle=`rgb(${b})`;c.fillRect(0,0,1,1)}c.fillStyle=s;c.fillRect(0,0,1,1);const d=c.getImageData(0,0,1,1).data;return [d[0],d[1],d[2]]};
const lum=a=>{const f=a.map(v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4);return .2126*f[0]+.7152*f[1]+.0722*f[2]};
window.CR=e=>{const st=[];for(let x=e;x;x=x.parentElement)st.push(getComputedStyle(x).backgroundColor);let b=[255,255,255];st.reverse().forEach(z=>b=px(z,b));const t=px(getComputedStyle(e).color,b),L=[lum(t),lum(b)].sort((a,b)=>b-a);return (L[0]+.05)/(L[1]+.05)};
window.ALL=()=>{const bad={};document.querySelectorAll('body *').forEach(e=>{if(![...e.childNodes].some(n=>n.nodeType==3&&/[\p{L}\d]/u.test(n.data)))return;const r=e.getBoundingClientRect(),s=getComputedStyle(e);if(!r.width||s.visibility=='hidden'||s.fontSize=='0px'||e.closest('script,style,:disabled'))return;const k=CR(e),z=parseFloat(s.fontSize);if(k<(z>=24||(z>=18.6&&+s.fontWeight>=700)?3:4.5)){const q=(e.className||e.tagName)+'|'+e.parentElement.className;if(!bad[q]||bad[q]>k)bad[q]=+k.toFixed(2)}});return {bad,over:document.documentElement.scrollWidth-innerWidth}};
window.READ=()=>{const w=document.querySelectorAll('.reader .w')[8],o={};w.style.transition='none';const c0=w.className;for(const c of ['w','w lw','w unk','w sel','w unk sel']){w.className=c;o[c.slice(2)||'текст']=CR(w)}w.className='w';w.style.background='var(--surface-2)';o['под мышкой']=CR(w);w.style.background='';w.className=c0;return o}}"""
def one(a):
    look,w,ss=a;out=[]
    with sync_playwright() as p:
        b=p.chromium.launch(channel="msedge");pg=b.new_page(viewport=dict(width=w,height=844));errs=[]
        pg.on("pageerror",lambda e:errs.append(str(e)[:200]));pg.on("console",lambda m:m.type=="error" and errs.append(m.text[:200]))
        pg.goto(U+f"#m=pc&l={look}&t=light&s=today");pg.wait_for_timeout(2500)
        fr=pg.query_selector(f'.f[data-l={look}] iframe').content_frame();fr.evaluate(LIB);fr.add_style_tag(content='*,*::before,*::after{transition:none!important}')
        for s in ss:
            fr.evaluate("s=>SK.go(s)",s);pg.wait_for_timeout(650)
            for t in "light dark old sage blue night".split():
                fr.evaluate("t=>SK.dress(t)",t);pg.wait_for_timeout(40)
                r=fr.evaluate("ALL()")
                if r["bad"] or r["over"]>0: out.append(f"{look} {w} {t} {s} {r}")
                if s=="book":
                    q=fr.evaluate("READ()");k=min(q,key=q.get);out.append(f"  ЧТЕНИЕ {look} {w} {t}: текст {q['текст']:.1f}, хуже всего {k} {q[k]:.2f}")
                if t=="light" or w<500 and (t=="dark" or s in("card","book","today")): pg.screenshot(path=O/f"{look}-{w}-{t}-{s}.png")
        b.close();return out+[f"{look} {w} ошибки {errs}"]
SS="today card0 card lesson|practice story book|shelf words songs gear".split("|")
if __name__=="__main__":
    J=[(l,w,s.split()) for l in (sys.argv[2:] or ["thorn","deck","glass"]) for w in (390,1280) for s in SS]
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(one,J): print("\n".join(r))
