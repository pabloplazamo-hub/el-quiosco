(()=> {
 const root=document.getElementById('home-podcast-list');
 if(!root)return;
 const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const dateLabel=value=>{
   const d=new Date(value);
   if(!value||Number.isNaN(d.getTime()))return '';
   const p=new Intl.DateTimeFormat('es-ES',{weekday:'short',day:'2-digit',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(d);
   const get=t=>p.find(x=>x.type===t)?.value||'';
   return get('weekday').replace(/[.,]$/,'')+'. '+get('day')+' · '+get('hour')+':'+get('minute');
 };
 let podcasts=[],episodes=[],request=0;
 const show=(html)=>{root.innerHTML=html;};
 async function loadData(){
   try{
     const [p,e]=await Promise.all([
       fetch('/el-quiosco/data/podcasts.json',{cache:'no-store'}),
       fetch('/el-quiosco/data/podcast-episodes.json',{cache:'no-store'})
     ]);
     if(!p.ok||!e.ok)throw new Error('No se han podido cargar los episodios');
     const [pd,ed]=await Promise.all([p.json(),e.json()]);
     podcasts=pd.podcasts||[];episodes=ed.episodes||[];
   }catch(error){show('<p class="home-podcast-empty">No se han podido cargar los episodios ahora mismo.</p>');}
 }
 async function render(session){
   const current=++request;
   if(!session?.user){
     show('<p class="home-podcast-empty">Inicia sesión y sigue tus podcasts para ver aquí sus últimos episodios.</p><a class="home-podcast-link" href="/el-quiosco/perfil/">Acceder a mi cuenta ↗</a>');
     return;
   }
   const client=window.QuioscoAccount?.client;
   if(!client){show('<p class="home-podcast-empty">No se ha podido conectar con tu cuenta.</p>');return;}
   show('<p class="home-podcast-empty">Cargando tus episodios…</p>');
   const {data,error}=await client.from('podcast_follows').select('podcast_id');
   if(current!==request)return;
   if(error){show('<p class="home-podcast-empty">No se han podido consultar tus podcasts seguidos.</p><a class="home-podcast-link" href="/el-quiosco/podcasts/">Ir a podcasts ↗</a>');return;}
   const ids=new Set((data||[]).map(x=>x.podcast_id));
   if(!ids.size){show('<p class="home-podcast-empty">Todavía no sigues ningún podcast.</p><a class="home-podcast-link" href="/el-quiosco/podcasts/">Descubrir podcasts ↗</a>');return;}
   const latest=episodes.filter(e=>ids.has(e.podcast_id)).sort((a,b)=>new Date(b.published_at||0)-new Date(a.published_at||0)).slice(0,4);
   if(!latest.length){show('<p class="home-podcast-empty">Aún no hay episodios recientes de los podcasts que sigues.</p><a class="home-podcast-link" href="/el-quiosco/podcasts/">Ver tus podcasts ↗</a>');return;}
   show(latest.map(e=>{
     const podcast=podcasts.find(p=>p.id===e.podcast_id);
     const href=e.episode_url||e.spotify_url||podcast?.spotify_url||'/el-quiosco/podcasts/';
     return '<article class="home-podcast-episode"><div class="home-podcast-meta">'+esc(dateLabel(e.published_at))+'</div><a class="home-podcast-title" href="'+esc(href)+'" target="_blank" rel="noopener">'+esc(e.title)+'</a><div class="home-podcast-name">'+esc(podcast?.title||'Podcast')+'</div></article>';
   }).join('')+'<a class="home-podcast-link" href="/el-quiosco/podcasts/">Ver todos mis podcasts ↗</a>');
 }
 loadData().then(()=>{
   const existing=window.QuioscoAccount;
   if(existing?.client)existing.client.auth.getSession().then(({data})=>render(data.session));
   else show('<p class="home-podcast-empty">Inicia sesión para consultar tus podcasts.</p><a class="home-podcast-link" href="/el-quiosco/perfil/">Acceder a mi cuenta ↗</a>');
 });
 window.addEventListener('quiosco-auth-state',e=>render(e.detail?.session));
})();