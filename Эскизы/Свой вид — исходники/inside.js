// управление эскизом: тема и экран снаружи, кружки в ⚙ внутри
window.SK={
 th:"light",look:"__LOOK__",
 dress(t){this.th=t;const h=document.documentElement,own=!Themes.THEMES[t],old=t==="old";
  h.dataset.look=old?"now":this.look;Themes.apply(own?"own":t);h.dataset.palette=t;
  h.dataset.theme=t==="dark"?"dark":"light";
  h.style.colorScheme=t==="dark"||t==="night"?"dark":"light";this.marks()},
 marks(){document.querySelectorAll(".thm button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.th===this.th));const n=document.querySelector(".thm-name");if(n)n.textContent=SK_TH.find(x=>x[0]===this.th)[1]},
 async go(s){const nap=ms=>new Promise(r=>setTimeout(r,ms)),K=window.__sk;
  for(let i=0;i<80&&!document.querySelector("#main .hero,#main .list,#main .topbar");i++)await nap(50);
  document.querySelector("#modalRoot .back")&&K.closeModal();K.quit();
  const tab=t=>K.tab(t);
  if(s==="card"||s==="card0"){tab("today");K.startReview();if(s==="card")K.show()}
  else if(s==="lesson"){tab("lessons");K.startLesson("03")}
  else if(s==="practice"||s==="story"){tab("lessons");K.startLesson("03");K.toStep(1);
   if(s==="story"){K.toStep(2)}}
  else if(s==="book"){tab("books");await K.openBook("b1",0,0);const w=t=>[...document.querySelectorAll(".reader .w")].find(x=>x.dataset.w===t);
   K.unf();w("lantern").click();document.querySelector("#unk").click();await nap(150);K.unf();w("hearth").click();scrollTo(0,0)}
  else if(s==="shelf")tab("books");
  else if(s==="gear"){tab("today");document.querySelector("#gear").click()}
  else tab(s);
  K.unf()}
};
const SK_OWN={thorn:["#14362b","#96204c"],deck:["#5c1328","#e8b98a"],glass:["#23263a","#ffb648"]}["__LOOK__"];
const SK_TH=[["light","Светлая",`linear-gradient(135deg,${SK_OWN[0]} 50%,#fff 50%)`],["dark","Тёмная",`linear-gradient(135deg,${SK_OWN[0]} 50%,#0c0f12 50%)`],["old","Прежний вид","linear-gradient(135deg,#9a4b26 50%,#f3ece0 50%)"],...Object.entries(Themes.THEMES).map(([k,t])=>[k,t[0],t[1]])];
window.skPicker=()=>`<div class="fld"><label>Тема</label><div class="thmrow"><div class="thm">${SK_TH.map(([k,n,c])=>`<button type="button" data-th="${k}" title="${n}" aria-label="${n}" aria-pressed="${k===SK.th}" style="background:${c}"></button>`).join("")}</div><span class="thm-name">${SK_TH.find(x=>x[0]===SK.th)[1]}</span></div></div>`;
document.addEventListener("click",e=>{const b=e.target.closest(".thm button");if(b){SK.dress(b.dataset.th);parent.themeFrom?.(b.dataset.th)}},true);
