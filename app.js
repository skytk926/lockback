const OWNER="skytk926",REPO="lockback",BRANCH="main",$=id=>document.getElementById(id);
const $status=$("save-status"),$button=$("save-button");
const localToday=new Date();$("study-date").value=new Date(localToday-localToday.getTimezoneOffset()*60000).toISOString().slice(0,10);
$("github-token").value=sessionStorage.getItem("lockback_token")||"";
const headers=token=>({Accept:"application/vnd.github+json",Authorization:"Bearer "+token,"X-GitHub-Api-Version":"2022-11-28","Content-Type":"application/json"});
$("save-button").addEventListener("click",async()=>{
 const token=$("github-token").value.trim(),content=$("study-content").value.trim(),date=$("study-date").value;
 if(!token||!content||!date){$status.textContent="请填写日期、内容和 Token。";return}
 $button.disabled=true;$status.textContent="正在保存……";sessionStorage.setItem("lockback_token",token);
 const url="https://api.github.com/repos/"+OWNER+"/"+REPO+"/contents/inbox/"+date+".json";
 try{
  const h=headers(token),get=await fetch(url,{headers:h});let entries=[],sha;
  if(get.status===200){const old=await get.json();sha=old.sha;const raw=atob(old.content.replace(/\n/g,""));entries=JSON.parse(decodeURIComponent(escape(raw)))}
  else if(get.status!==404)throw Error("读取失败："+get.status+"，请检查 Token 权限");
  entries.push({created_at:new Date().toISOString(),content});
  const encoded=btoa(unescape(encodeURIComponent(JSON.stringify(entries,null,2)+"\n")));
  const put=await fetch(url,{method:"PUT",headers:h,body:JSON.stringify({message:"Add Japanese study notes for "+date,content:encoded,branch:BRANCH,...(sha?{sha}:{})})});
  if(!put.ok){const e=await put.json();throw Error(e.message||"GitHub 保存失败："+put.status)}
  $("study-content").value="";$status.textContent="保存成功，已写入 GitHub。";
 }catch(e){$status.textContent=e.message}finally{$button.disabled=false}
});
function esc(s){return s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]))}
function md(s){
 s=esc(s).replace(/^### (.+)$/gm,"<h3>$1</h3>").replace(/^## (.+)$/gm,"<h2>$1</h2>").replace(/^# (.+)$/gm,"<h1>$1</h1>");
 s=s.replace(/^&gt; (.+)$/gm,"<blockquote>$1</blockquote>").replace(/^[-*] (.+)$/gm,"<li>$1</li>").replace(/\*\*(.+?)\*\*/g,"<strong>$1</strong>").replace(/\*(.+?)\*/g,"<em>$1</em>");
 s=s.replace(/^(?!<h[1-3]>|<blockquote>|<li>)(.+)$/gm,"<p>$1</p>");
 s=s.replace(/(?:<li>.*?<\/li>\n?)+/gs,x=>"<ul>"+x+"</ul>");
 return s.replace(/\n{2,}/g,"");
}
async function openArticle(path){
 const view=$("article-view");view.hidden=false;view.innerHTML="<p>正在打开……</p>";view.scrollIntoView({behavior:"smooth"});
 try{const r=await fetch(path);if(!r.ok)throw Error("文章读取失败");view.innerHTML=md(await r.text())}catch(e){view.textContent=e.message}
}
async function loadArticles(){
 const list=$("article-list");
 try{
  const r=await fetch("articles/index.json",{cache:"no-store"});if(!r.ok)throw Error("文章列表暂时无法读取");
  const data=await r.json();if(!data.length){list.innerHTML='<p class="hint">还没有文章。先收集学习内容，自动整理后文章会出现在这里。</p>';return}
  list.innerHTML=data.map(a=>'<a class="article-link" href="#article-view" data-path="'+encodeURIComponent(a.path)+'"><strong>'+esc(a.title)+'</strong><span>'+esc(a.date)+'　阅读 →</span></a>').join("");
  list.querySelectorAll("[data-path]").forEach(a=>a.addEventListener("click",()=>openArticle(decodeURIComponent(a.dataset.path))));
 }catch(e){list.textContent=e.message}
}
loadArticles();