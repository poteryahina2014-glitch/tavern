// пробные данные: слова — из уроков 1 и 2; книги и страница — примеры, написаны для эскиза
(()=>{const DB=window.__DB,D=n=>{const d=new Date();d.setDate(d.getDate()+n);return `${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,"0")}-${String(d.getDate()).padStart(2,"0")}`},U="u1",R=parent.DATA;
const note={hearth:"Skyrim — камин в «Гарцующей кобыле»",cloak:"Эш у двери, с плаща течёт вода"};
const due=[1,-3,4,0,-1,9,0,2,0,16];
DB.t_cards=["01","02"].flatMap((l,k)=>R[`lessons/${l}.json`].words.map((w,i)=>({id:l+i,user_id:U,word:w.w,tr:w.tr,emoji:w.e,ex:w.ex,ex_ru:w.ex_ru,note:note[w.w]||null,src:"lesson:"+l,due:D(due[i]+k),ivl:[3,7,24][(i+k)%3],ease:2.5,reps:2+i%3,lapses:i%2,last_seen:D(-3),created_at:"2026-12-0"+(k+1)})));
DB.t_lessons=[{user_id:U,lesson:"01",done_on:D(-9)},{user_id:U,lesson:"02",done_on:D(-3)}];
DB.t_texts=[{id:"t1",user_id:U,ref:"lesson:01",title:"1. Таверна у леса",rating:"yes",due:D(4),ivl:7,reads:2,last_read:D(-3)},{id:"t2",user_id:U,ref:"lesson:02",title:"2. Сделка с фейри",rating:"part",due:D(0),ivl:3,reads:1,last_read:D(-3)}];
const bk=(id,title,ch,pos,c)=>({id,user_id:U,title,author:"пример",chapters:ch,pos:1e6+pos*1000,created_at:c});
DB.t_books=[bk("b1","The Lantern Road",24,0,"2026-12-20"),bk("b2","The Moth Queen’s Oath",31,11,"2026-12-10"),bk("b3","Frost on the Ivy Crown",40,2,"2026-12-01")];
const body=["(Example page, written for this sketch.)",
"The old lantern burned at the bend of the road like a small hearth, and nobody in the village would say who lit it. Every evening it was dark. Every night, when the first star came out, it was golden and alive.",
"Wren stopped under it and shook the snow from her cloak. Her hands were cold, and the letter in her pocket felt heavier than a stone.",
"“You are late,” said a voice from the trees.",
"She did not scream. She had promised herself that. “I was afraid,” she answered. “That is not the same thing as late.”",
"The stranger laughed softly. He stepped into the light, and the snow did not mark his boots. There was a crown of black thorns in his hair, and frost on his sleeves.",
"“Honest,” he said. “My court has forgotten how that sounds.”",
"“I did not come for your court. I came for my sister.”",
"The wind went quiet. Far away, behind the dark trees, Wren could see one small window and the red glow of a fire. Somebody was singing there. She knew the song. She knew the voice.",
"“One night,” said the stranger, and he held out his hand. “Sit at my table, drink nothing, and tell no lies. If you can do that, she walks home with you before the sun is up.”",
"Wren looked at the lantern, then at his open hand. Every story she had ever heard told her to run.",
"She took it."].join("\n");
for(const b of DB.t_books)DB.t_chapters.push(...Array.from({length:b.chapters},(_,n)=>({user_id:U,book_id:b.id,n,title:n?"Chapter "+(n+1):"The Lantern at the Bend",body})));
DB.t_songs=DB.t_songs.slice(0,1);DB.t_songs[0].artist="пример";DB.t_songs[0].lines=DB.t_songs[0].lines.filter(x=>!/long line/.test(x.e||""));
try{Object.keys(localStorage).filter(k=>k.startsWith("sk-__LOOK__:")).forEach(k=>localStorage.removeItem(k));}catch(e){}
window.fetch=async u=>{if(!(u in R))throw new Error("нет "+u);return {json:async()=>structuredClone(R[u]),text:async()=>""}};
window.APP_VERSION="";
})();
