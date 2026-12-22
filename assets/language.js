(()=>{
'use strict';
// Additive language layer. Does not modify original React structure, dates or student data.
const translations={{translations}};
const reverse={};
Object.entries(translations).forEach(([kk,arr])=>{reverse[kk]=kk;arr.forEach(v=>{if(!reverse[v])reverse[v]=kk;});});
const locales=['kk','ru','en'];
let lang=locales.includes(localStorage.getItem('smart-starosta-language-v9'))?localStorage.getItem('smart-starosta-language-v9'):'kk';
window.SS_LANG=lang;
const texts=new WeakMap(),attributes=new WeakMap();
const live=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
function baseFrom(value){const trimmed=value.trim();return reverse[trimmed]||trimmed;}
function translateValue(value){
 const trimmed=value.trim();if(!trimmed)return value;
 if(lang !== 'kk') {
   const code=locales.indexOf(lang);
   const markedText=value.match(/^(\d+)\s+келді\s*\/\s*(\d+)\s+белгіленді$/);
   if(markedText)return lang==='ru'?`${markedText[1]} пришли / ${markedText[2]} отмечено`:`${markedText[1]} present / ${markedText[2]} marked`;
   const lessons=value.match(/^(\d+)\s*сабақ$/);
   if(lessons)return `${lessons[1]} ${lang==='ru'?'занятий':'lessons'}`;
   const unknown=value.match(/^Белгіленбеген:\s*(\d+)$/);
   if(unknown)return lang==='ru'?`Не отмечено: ${unknown[1]}`:`Unmarked: ${unknown[1]}`;
   const daily=value.match(/^Белгіленген (\d+) студенттің (\d+) сабаққа келген \(([^)]+)\)\. Кешіккендер қатысқандарға қосылды\.$/);
   if(daily)return lang==='ru'?`Из ${daily[1]} отмеченных студентов ${daily[2]} пришли на занятия (${daily[3]}). Опоздавшие учтены.`:`${daily[2]} of ${daily[1]} marked students attended (${daily[3]}). Late arrivals count as present.`;
   const report=value.match(/^(.+) тобы · (\d+ \S+)\. (\d+) студенттің (\d+) белгіленгені: (\d+) қатысты, (\d+) кешікті, (\d+) себепті, (\d+) қатыспады\. (\d+) студент әлі белгіленбеген\.$/);
   if(report){const stamp=report[2].replace(/(қаңтар|ақпан|наурыз|сәуір|мамыр|маусым|шілде|тамыз|қыркүйек|қазан|қараша|желтоқсан)/g,m=>({қаңтар:['января','January'],ақпан:['февраля','February'],наурыз:['марта','March'],сәуір:['апреля','April'],мамыр:['мая','May'],маусым:['июня','June'],шілде:['июля','July'],тамыз:['августа','August'],қыркүйек:['сентября','September'],қазан:['октября','October'],қараша:['ноября','November'],желтоқсан:['декабря','December']})[m][lang==='ru'?0:1]);return lang==='ru'?`Группа ${report[1]} · ${stamp}. Студентов: ${report[3]}; отмечено: ${report[4]}. Присутствовали: ${report[5]}, опоздали: ${report[6]}, уважительная причина: ${report[7]}, отсутствовали: ${report[8]}. Без отметки: ${report[9]}.`:`Group ${report[1]} · ${stamp}. Students: ${report[3]}; marked: ${report[4]}. Present: ${report[5]}, late: ${report[6]}, excused: ${report[7]}, absent: ${report[8]}. Unmarked: ${report[9]}.`;}
 }
 const orig=baseFrom(trimmed);
 const translated=translations[orig]?.[locales.indexOf(lang)-1]||orig;
 if(orig!==trimmed||translated!==orig)return value.replace(trimmed,translated);
 // Long text: translate stable fragments, without affecting names or dates.
 let out=value;
 const phrases=[
   ['Староста күнделігі','Дневник старосты','Class leader diary'],
   ['қатысу тарихы','история посещаемости','attendance history'],
   ['барлық студенттің белгісі','отметки всех студентов','all student marks'],
   ['топтың есебі жүктелді','отчёт группы загружен','group report loaded'],
   ['КЕЛДІ (кешікті','ПРИШЁЛ (опоздал','PRESENT (late'],
   ['КЕЛМЕДІ (себепті)','НЕ ПРИШЁЛ (уважительная причина)','ABSENT (excused)'],
   ['топтың есебі','отчёт группы','group report'],
   ['есеп жүктелді','отчёт загружен','report downloaded'],
   ['студент белгіленді','студентов отмечено','students marked'],
   ['Жұмыс кеңістігі','Рабочая область','Workspace'],
   ['қараша','ноября','November'],['қаңтар','января','January'],['ақпан','февраля','February'],['наурыз','марта','March'],['сәуір','апреля','April'],['мамыр','мая','May'],['маусым','июня','June'],['шілде','июля','July'],['тамыз','августа','August'],['қыркүйек','сентября','September'],['қазан','октября','October'],['желтоқсан','декабря','December']
 ];
 for(const row of phrases){for(const variant of row){if(out.includes(variant)){out=out.replace(variant,lang==='kk'?row[0]:row[locales.indexOf(lang)]);break;}}}
 return out;
}
function shouldSkip(n){const p=n.parentElement;return !p||['SCRIPT','STYLE','NOSCRIPT','TEXTAREA'].includes(p.tagName)||!!p.closest('[contenteditable="true"]');}
function translateNode(node){if(shouldSkip(node))return;
 const current=node.nodeValue||'';
 let info=texts.get(node);
 if(!info||current!==info.last){info={orig:baseFrom(current.trim())===current.trim()?current:current.replace(current.trim(),baseFrom(current)),last:current};texts.set(node,info);}
 const target=translateValue(info.orig);
 if(current!==target){info.last=target;node.nodeValue=target;}
}
function translateElement(el){if(!(el instanceof Element))return;
 const names=['placeholder','title','aria-label'];
 let state=attributes.get(el);if(!state){state={};attributes.set(el,state);}
 for(const name of names){if(!el.hasAttribute(name))continue;const current=el.getAttribute(name);
   if(!state[name]||state[name].last!==current)state[name]={orig:current,last:current};
   const target=translateValue(state[name].orig);
   if(target!==current){state[name].last=target;el.setAttribute(name,target);}
 }
}
function scan(node){if(node.nodeType===3){translateNode(node);return;}
 if(node.nodeType!==1)return;
 translateElement(node);
 const walker=document.createTreeWalker(node,NodeFilter.SHOW_ELEMENT|NodeFilter.SHOW_TEXT);
 while(walker.nextNode()){const child=walker.currentNode;if(child.nodeType===3)translateNode(child);else translateElement(child);}
}
function updateSelectors(){
 for(const el of document.querySelectorAll('#ss-head-language,#ss-login-language,.ss-lang-inline'))if(el.value!==lang)el.value=lang;
 const floating=document.querySelector('#ss-login-language');
 if(floating) {const hide=!!document.getElementById('cloud-gate')?.hidden && !!document.getElementById('cloud-setup')?.hidden;if(floating.hidden!==hide)floating.hidden=hide;}
}
let running=false;
function rerenderTranslation(){if(running)return;running=true;
 try{scan(document.body);updateSelectors();}finally{running=false;}
}
window.SS_setLanguage=next=>{
 if(!locales.includes(next))return;
 lang=next;window.SS_LANG=next;localStorage.setItem('smart-starosta-language-v9',next);
 document.documentElement.lang=next;rerenderTranslation();
};
const controls=['ss-head-language','ss-login-language'];
for(const id of controls)document.getElementById(id)?.addEventListener('change',event=>window.SS_setLanguage(event.target.value));
const observer=new MutationObserver(muts=>{
 if(running)return;
 let shouldUpdate=false;
 for(const m of muts){if(m.type==='childList'||m.type==='characterData'||m.attributeName==='hidden'){
   shouldUpdate=true;break;
 }}
 if(shouldUpdate)rerenderTranslation();
});
observer.observe(document.body,{childList:true,subtree:true,characterData:true,attributes:true,attributeFilter:['hidden']});
rerenderTranslation();
})();
