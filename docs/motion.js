// Плавность «Таверны» (образец — motion.js «Питомцев»): выделение вкладки и шага урока переезжает, экран въезжает,
// строки переезжают на новые места, слово открывается из своей картинки, окошко перевода и сообщения появляются мягко.
// app.js каждый раз рисует экран заново: before() запоминает, где что стояло, after() двигает новое со старого места.
// Нажатий движение не держит; ошибка здесь не мешает записи данных (safe внизу); анимация в системе выключена — движения нет.
window.MO=(()=>{
  const EASE="cubic-bezier(.22,.8,.3,1)";
  const calm=matchMedia("(prefers-reduced-motion: reduce)");
  const moves=()=>!calm.matches&&!document.hidden;
  const inView=(top,bottom)=>bottom>-100&&top<innerHeight+100;
  const near=r=>r.width>0&&inView(r.top,r.bottom);
  const TABS=["today","lessons","words","books","songs"];
  const go=(el,k,duration,o)=>el.animate(k,{duration,easing:EASE,...o});

  /* ---------- выделение: плашка едет, пока едет — своего фона у кнопки нет ---------- */
  const BARS=[["#tabs",'[aria-pressed="true"]'],["#main .steps",".cur"]];
  const live=[]; // едущая плашка каждого ряда
  const boxOf=b=>({x:b.offsetLeft,y:b.offsetTop,w:b.offsetWidth,h:b.offsetHeight});
  const pressed=([bar,b])=>{const e=document.querySelector(`${bar} ${b}`);return e&&e.offsetWidth?e:null};
  function barsNow(){
    return BARS.map((b,n)=>{
      const s=live[n]&&live[n].s,q=s&&s.parentElement;
      if(q&&q.offsetWidth){const a=s.getBoundingClientRect(),p=q.getBoundingClientRect();return {x:a.left-p.left-q.clientLeft,y:a.top-p.top-q.clientTop,w:a.width,h:a.height}} // посреди движения — откуда она сейчас
      const e=pressed(b);return e&&boxOf(e);
    });
  }
  function slide(n,b,o){
    if(live[n])live[n].end();
    const t=boxOf(b);if(!o||Math.abs(o.x-t.x)+Math.abs(o.y-t.y)<2)return;
    const s=document.createElement("i"),css=getComputedStyle(b);s.className="slider";s.setAttribute("aria-hidden","true");
    Object.assign(s.style,{width:t.w+"px",height:t.h+"px",transform:`translate(${t.x}px,${t.y}px)`,borderRadius:css.borderRadius,background:css.backgroundColor});
    b.style.background="none";b.parentElement.prepend(s);
    const me=live[n]={s,end(){s.remove();b.style.background="";if(live[n]===me)live[n]=null}};
    setTimeout(me.end,200);
    go(s,[{transform:`translate(${o.x}px,${o.y}px)`,width:o.w+"px",height:o.h+"px"},{}],200);
  }

  /* ---------- кто есть кто на экране ---------- */
  const PARTS=".sec,.row,.hero,.stats";
  const IDS=["lesson","text","card","book","song"];
  const isSec=el=>el.matches(".sec");
  function keyed(main){
    const m=new Map();
    main.querySelectorAll(PARTS).forEach(el=>{
      const h=isSec(el)&&el.querySelector("h2"),id=IDS.find(k=>el.dataset[k]);
      const k=h?"s:"+h.textContent.trim().split(" ")[0]:id?id+":"+el.dataset[id]:el.className; // у раздела — значок: число рядом меняется
      if(!m.has(k))m.set(k,el);
    });
    return m;
  }

  /* ---------- до и после рисования ---------- */
  let last=null,from=null,movingT=0;
  // картинка строки, на которую нажали, — оттуда откроется окно
  document.addEventListener("click",e=>{
    const t=e.target.closest&&e.target.closest(".row,#rnote,#addW,.icon"),p=t&&(t.querySelector(".ic")||t);
    from=p?{r:p.getBoundingClientRect(),t:Date.now()}:null;
  },true);
  const fresh=()=>from&&Date.now()-from.t<600?from:null;
  const width=main=>{const b=main.querySelector(".bar i");return b?b.style.width:null};

  function before(main){
    if(!moves())return null;
    const w={bars:barsNow(),at:new Map(),cnt:document.querySelector("#cntDue").textContent,bar:width(main)};
    keyed(main).forEach((el,k)=>{const r=el.getBoundingClientRect();if(near(r))w.at.set(k,{r,el,cls:el.parentElement.className})});
    return w;
  }
  // ctx: tab — вкладка, key — что открыто (урок, книга, повторение), step — место внутри, shown — ответ виден, wait — ещё грузится
  function after(main,w,ctx){
    if(ctx.wait)return; // «Загружаю…» не въезжает: въедет сама глава
    const was=last;last=ctx;
    if(!w||!was||!moves())return;
    BARS.forEach((b,n)=>{const e=pressed(b);if(e)slide(n,e,w.bars[n]);else if(live[n])live[n].end()});
    const c=document.querySelector("#cntDue");if(c.textContent!==w.cnt)go(c,[{transform:"scale(1.35)"},{}],200);
    const kids=[...main.children];
    if(was.key!==ctx.key)return enter(kids,ctx.key?1:-1);
    if(!ctx.key&&was.tab!==ctx.tab)return enter(kids,TABS.indexOf(ctx.tab)-TABS.indexOf(was.tab));
    if(ctx.key){
      const bar=main.querySelector(".bar i"),b=width(main);
      if(bar&&w.bar&&w.bar!==b)go(bar,[{width:w.bar},{width:b}],240);
      if(was.step!==ctx.step)return enter(kids.filter(x=>!x.matches(".topbar,.steps")),ctx.step-was.step);
      // кнопки ответов стоят на месте: по ним жмут подряд
      if(was.i!==ctx.i){
        const q=main.querySelector(".rcard,.xbox");if(q)enter([q],1);
        main.querySelectorAll(".opts .opt").forEach(x=>go(x,[{opacity:.3},{}],160));
      }else if(ctx.shown&&!was.shown)main.querySelectorAll(".rback,.xe,.gap").forEach(x=>go(x,[{opacity:0,transform:x.matches(".rback")?"translateY(10px)":"none"},{opacity:1,transform:"none"}],200));
      return;
    }
    const now=keyed(main),rects=new Map(),shift=new Map(),fades=new Set();let moved=false;
    now.forEach((el,k)=>rects.set(k,el.getBoundingClientRect()));
    const over=el=>el.parentElement&&el.parentElement.closest(PARTS);
    now.forEach((el,k)=>{ // сверху вниз: раздел едет целиком, строка — относительно него
      const r=rects.get(k),up=over(el),[px,py]=shift.get(up)||[0,0],o=near(r)&&w.at.get(k);
      shift.set(el,[px,py]);
      if(!near(r))return;
      const d=o&&[o.r.left-r.left,o.r.top-r.top];
      if(!d||Math.hypot(...d)>900){if(!fades.has(up))go(el,[{opacity:0},{}],180);fades.add(el);return}
      const x=d[0]-px,y=d[1]-py;
      if(Math.hypot(x,y)>3){moved=true;go(el,[{transform:`translate(${x}px,${y}px)`},{transform:"none"}],240);shift.set(el,d)}
    });
    if(moved){main.classList.add("moving");clearTimeout(movingT);movingT=setTimeout(()=>main.classList.remove("moving"),250)}
    const gone=new Set(),melt=[];
    w.at.forEach((o,k)=>{if(now.has(k))return;const up=over(o.el);gone.add(o.el);if(!gone.has(up)&&melt.length<14)melt.push(o)}); // строка ушедшего раздела тает вместе с ним
    melt.forEach(ghost);
  }
  // экран после смены прокручен вверх — считаем от верха страницы
  function enter(els,d){
    from=null;
    els.forEach(el=>{
      const r=el.getBoundingClientRect();
      if(near(r)||inView(r.top+scrollY,r.bottom+scrollY))go(el,[{transform:`translateX(${d<0?-32:32}px)`,opacity:0},{transform:"none",opacity:1}],200);
    });
  }

  // ушедшая строка тает на своём месте, остальные съезжаются
  const plain=root=>{[root,...root.querySelectorAll("*")].forEach(x=>[...x.attributes].forEach(a=>{if(/^(id|name|for|data-|autofocus)/.test(a.name))x.removeAttribute(a.name)}));root.inert=true;root.setAttribute("aria-hidden","true");return root};
  function ghost(o){
    const g=document.createElement("div");g.className=o.cls+" melt";g.append(o.el);plain(g);
    Object.assign(g.style,{left:o.r.left+"px",top:o.r.top+"px",width:o.r.width+"px",height:o.r.height+"px"});
    document.body.append(g);bye(g,[{},{opacity:0,transform:"scale(.96)"}],160);
  }
  function bye(el,k,duration){
    setTimeout(()=>el.remove(),duration); // не по концу анимации: в свёрнутом окне она стоит
    el.animate(k,{duration,easing:"ease-out",fill:"forwards"});
  }

  /* ---------- окна и окошко слова ---------- */
  const hurry=()=>document.querySelectorAll(".leaving").forEach(x=>x.remove()); // открывают новое — прежнее уже не тает
  function opened(ov){
    const f=fresh(),m=ov.firstElementChild;from=null;hurry();
    if(!moves())return;
    go(ov,[{backgroundColor:"rgba(0,0,0,0)"},{}],200);
    if(f){
      const r=m.getBoundingClientRect();m.style.transformOrigin=`${f.r.left+f.r.width/2-r.left}px ${f.r.top+f.r.height/2-r.top}px`;
      go(m,[{opacity:0,transform:"scale(.8)"},{opacity:1,transform:"none"}],260);
    }else go(m,[{opacity:0,transform:"translateY(48px)"},{opacity:1,transform:"none"}],260);
  }
  // уходит копия окна, само окно убрано сразу: под копией всё нажимается
  function copy(el){
    hurry();
    const F="input,textarea",c=el.cloneNode(true),a=el.querySelectorAll(F);
    c.querySelectorAll(F).forEach((x,n)=>{x.value=a[n].value});
    plain(c).classList.add("leaving");document.body.append(c);return c;
  }
  function closed(ov){
    if(!ov||!moves())return;
    const y=ov.firstElementChild.scrollTop,c=copy(ov);c.firstElementChild.scrollTop=y;
    bye(c,[{},{backgroundColor:"rgba(0,0,0,0)"}],190);
    go(c.firstElementChild,[{},{opacity:0,transform:"translateY(48px)"}],190,{easing:"ease-in",fill:"forwards"});
  }
  const sheetIn=el=>{hurry();if(moves())go(el,[{transform:"translateY(100%)"},{transform:"none"}],260)};
  const sheetOut=el=>{if(moves())bye(copy(el),[{},{transform:"translateY(100%)"}],190)};

  /* ---------- сообщение ---------- */
  const low="translate(-50%,10px)",up="translate(-50%,0)";
  function toastIn(el,isNew){
    if(el._bye){el._bye.cancel();el._bye=null;isNew=true}
    if(isNew&&moves())go(el,[{opacity:0,transform:low},{opacity:1,transform:up}],180);
  }
  function toastOut(el){
    if(!moves())return el.remove();
    const a=el._bye=el.animate([{},{opacity:0,transform:low}],{duration:160,easing:"ease-out",fill:"forwards"});
    setTimeout(()=>{if(el._bye===a)el.remove()},160);
  }

  const safe=f=>(...a)=>{try{return f(...a)}catch(e){console.error(e);return null}};
  return Object.fromEntries(Object.entries({before,after,opened,closed,sheetIn,sheetOut,toastIn,toastOut}).map(([k,f])=>[k,safe(f)]));
})();
