import re,json,io,urllib.parse
P="D:/Юля/Projects/Таверна/";D=P+"docs/";S=P+"Архив/Эскизы/Свой вид — исходники/"
r=lambda f:io.open(f,encoding="utf-8").read()
def sub(s,a,b):
    assert s.count(a)==1,(a[:60],s.count(a));return s.replace(a,b)
# --- рисунки (маски: цвет даёт тема)
def uri(vb,body): return "url(\"data:image/svg+xml,"+urllib.parse.quote(f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 {vb}'>{body}</svg>",safe="=:/ '(),")+"\")"
ln=lambda d,w=1.8:f"<path d='{d}' fill='none' stroke='#000' stroke-width='{w}' stroke-linecap='round' stroke-linejoin='round'/>"
fl=lambda d:f"<path d='{d}'/>"
SPR=ln("M6 90C5 44 14 14 90 6",2.2)+ln("M7 62L1 55M11 42L3 37M20 28L13 19M34 18L29 8M54 11L52 2M9 74L16 68M15 36L24 36M28 23L35 28M44 14L50 21",2)+fl("M22 40C34 36 40 42 42 52C30 54 23 50 22 40zM46 20C52 30 60 32 70 28C66 18 56 14 46 20z")+"<circle cx='17' cy='54' r='4.2'/><circle cx='68' cy='15' r='4.2'/><circle cx='25' cy='58' r='3.2'/>"
fp=lambda t:f"<g transform='{t}'>{SPR}</g>"
I={
"candle":uri("24 24",ln("M12 2.5c2.4 2.6 2.6 4.6 0 6.2c-2.6-1.6-2.4-3.6 0-6.2zM12 8.700v2.500M8.500 11.200h7V19h-7zM5 21.500h14M5 21.500c0-1.600.8-2.500 2.500-2.500h9c1.700 0 2.500.9 2.500 2.500")),
"scroll":uri("24 24",ln("M7 4h11.500a2 2 0 0 1 2 2v1.500h-4M16.500 7.500V18a2.500 2.500 0 0 1-2.500 2.500H5.500A2.500 2.500 0 0 1 3 18v-1h9v1a2.200 2.200 0 0 0 2 2.500M5 17V6a2 2 0 0 1 2-2M8.500 8.500h5M8.500 12h5")),
"key":uri("24 24",ln("M7.500 3.200a4.300 4.300 0 1 0 .01 0zM10.600 10.600L20.500 20.500M17 17l2.600-2.600M13.800 13.800l2.200-2.200")),
"books":uri("24 24",ln("M4 4h4.500v16H4zM8.500 6.500H13V20H8.500zM14.200 5.600l4.200-1.200 3.400 14.400-4.200 1.200zM4 8h4.500M8.500 16.500H13")),
"note":uri("24 24",ln("M9 18V5.500l10.500-2V16M9 9l10.500-2")+"<ellipse cx='6.500' cy='18' rx='3' ry='2.500'/><ellipse cx='17' cy='16' rx='3' ry='2.500'/>"),
"moon":uri("32 32",fl("M20.500 3A13 13 0 1 0 29 21.500A11 11 0 0 1 20.500 3z")+ln("M17 27C18 20 22 15 30 12M20.500 20l-1.500-5M25 15l0-5M22 18l5 1.500",1.800)),
"card":uri("32 32",ln("M7 3h18a2 2 0 0 1 2 2v22a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z",2)+fl("M16 8l1.800 6.200L24 16l-6.200 1.800L16 24l-1.800-6.200L8 16l6.200-1.800z")),
"window":uri("32 32",ln("M5 29V14a11 11 0 0 1 22 0v15zM16 3v26M5 15h22M5 22h22M16 15L8.500 6.500M16 15l7.500-8.500",2)),
"vine":uri("150 14",ln("M4 7C30 1 50 13 75 7S120 1 146 7",1.600)+ln("M24 5l-3-4M42 7.500l3 5M98 5l-3-4M118 4l3 5",1.500)+"<circle cx='75' cy='7' r='3.500'/>"),
"rhomb":uri("150 14",ln("M6 7h52M92 7h52",1.200)+fl("M75 0l7 7-7 7-7-7zM63 4l3 3-3 3-3-3zM87 4l3 3-3 3-3-3z")),
"panes":uri("150 14",ln("M8 7h46M96 7h46M75 1a6 6 0 1 0 .01 0zM75 1v12M69 7h12",1.500)+fl("M60 3l4 4-4 4-4-4zM90 3l4 4-4 4-4-4z")),
"thorns":uri("84 14",fl("M0 0H84V2.500C78 4 74 3 70 3.500L67 8.500 65 3.500C58 2 52 3 47 3.500L42 11 40 3.500C34 3 30 2.500 26 3L24 7 21 3C14 2.500 10 4 7 3.500L4 9 2 3 0 2.500z")),
"sprig1":uri("92 92",SPR),"sprig2":uri("92 92",fp("translate(92 0) scale(-1 1)")),"sprig3":uri("92 92",fp("translate(0 92) scale(1 -1)")),"sprig4":uri("92 92",fp("translate(92 92) scale(-1 -1)")),
}
looks=re.sub(r"@@(\w+)@@",lambda m:I[m.group(1)],r(S+"looks.css"))
# --- приложение
app=r(D+"app.js")
app=app.replace('"tav:"+k','"sk-__LOOK__:"+k').replace('removeItem("tav:fs")','removeItem("sk-__LOOK__:fs")')
app=sub(app,"openModal(`<h2>⚙ Настройки</h2>\n","openModal(`<h2>⚙ Настройки</h2>\n    ${skPicker()}\n")
app=sub(app,"window.__tav={","window.__sk={quit,startReview,startLesson,toStep,openBook,closeModal,show(){mode.shown=true;paint(vReview)},tab(t){tab=t;render();scrollTo(0,0)},unf(){freezeTill=0}};\nwindow.__tav={")
mock=re.search(r"<script>(\s*// Заглушка Supabase.*?)</script>",r(D+"test-mock.html"),re.S).group(1)
def js(s): return "<script>"+s.replace("</script","<\\/script")+"</script>"
html=r(D+"index.html")
html=re.sub(r'<link rel="(manifest|icon|apple-touch-icon)"[^>]*>\n','',html)
html=sub(html,'<html lang="ru">','<html lang="ru" data-look="__LOOK__" data-theme="light" data-palette="light">')
html=sub(html,"&display=swap","&family=Philosopher:wght@400;700&family=Alegreya+Sans:wght@400;500;700&family=Yeseva+One&family=Jost:wght@400;500;600;700&family=El+Messiri:wght@500;600;700&family=Fira+Sans:wght@400;500;600;700&display=swap")
html=sub(html,'<link rel="stylesheet" href="style.css">',"<style>"+r(D+"style.css")+"</style>")
html=sub(html,'<link rel="stylesheet" href="motion.css">',"<style>"+r(D+"motion.css")+"</style><style>"+looks+"</style>")
html=re.sub(r'<script src="(https:[^"]*|errlog\.js|version\.js)"[^>]*></script>\n',"",html)
html=sub(html,'<script src="config.js"></script>',js('if(!crypto.randomUUID)crypto.randomUUID=()=>"id"+Math.random().toString(36).slice(2)+Date.now();')+js(mock)+js(r(S+"data.js"))+js('const CONFIG={url:"",key:""};')+js(r(P+"../Где что лежит/docs/themes.js"))+js(r(S+"inside.js")))
html=sub(html,'<script src="motion.js"></script>',js(r(D+"motion.js")))
html=sub(html,'<script src="app.js"></script>',js(app))
# --- данные: из большого словаря — только слова, которые есть в текстах эскиза
J=lambda f:json.loads(r(D+f))
data={f:J(f) for f in["data/core.json","data/pics.json","data/irr.json","lessons/index.json"]+[f"lessons/0{i}.json" for i in range(1,9)]}
big=J("data/dict.json");txt=(r(S+"data.js")+mock+json.dumps([data[k] for k in data if k.startswith("lessons")])).lower()
W=set(re.findall(r"[a-z]+",txt));B=set(W)
for w in W:
    if w in big["f"]:B.add(big["f"][w])
    for e in("s","es","ed","ing","ly","er","est","d","r"):
        if w.endswith(e):
            b=w[:-len(e)];B|={b,b+"e",b[:-1],b+"y",b[:-1]+"y"}
data["data/dict.json"]={"w":{k:v for k,v in big["w"].items() if k in B},"f":{k:v for k,v in big["f"].items() if k in B}}
esc=lambda o:json.dumps(o,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
out=r(S+"оболочка.html").replace("__DATA__",esc(data)).replace("__TPL__",esc(html))
io.open(P+"Архив/Эскизы/Свой вид.html","w",encoding="utf-8",newline="\n").write(out)
print(len(out.encode())//1024,"KB, слов словаря",len(data["data/dict.json"]["w"]))
