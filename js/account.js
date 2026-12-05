(()=> {
 const cfg=window.QUIOSCO_SUPABASE||{};
 if(!cfg.url||!cfg.anonKey||!window.supabase?.createClient)return;
 const client=window.supabase.createClient(cfg.url,cfg.anonKey);
 const base='/el-quiosco';
 const style=document.createElement('style');
 style.textContent=`
 .q-account{margin-left:auto;position:relative;font:10px 'DM Mono',monospace;text-transform:uppercase;letter-spacing:.04em}
 .q-account button{border:1px solid currentColor;background:transparent;color:inherit;padding:8px 11px;cursor:pointer;font:inherit}
 .q-account button:hover{background:#17201d;color:#f4f1e9}
 .q-account-menu{display:none;position:absolute;z-index:200;right:0;top:calc(100% + 8px);min-width:190px;padding:8px;background:#f4f1e9;color:#17201d;border:1px solid #17201d;box-shadow:0 8px 20px #17201d22}
 .q-account-menu.open{display:grid;gap:5px}
 .q-account-menu a,.q-account-menu button{display:block;text-align:left;text-decoration:none;color:inherit;padding:9px;border:0;background:transparent;font:10px 'DM Mono',monospace}
 .q-account-menu a:hover,.q-account-menu button:hover{background:#17201d;color:#f4f1e9}
 .q-auth-backdrop{display:none;position:fixed;inset:0;background:#17201d88;z-index:9999;align-items:center;justify-content:center;padding:20px}
 .q-auth-backdrop.open{display:flex}
 .q-auth-card{width:min(420px,100%);background:#f4f1e9;color:#17201d;padding:25px;border:1px solid #17201d;box-shadow:0 18px 50px #0003}
 .q-auth-card h2{font:700 27px Georgia,serif;margin:0 0 8px}
 .q-auth-card p{font:14px/1.5 system-ui;color:#59635c}
 .q-auth-card input{width:100%;padding:12px;border:1px solid #c9c8bd;background:transparent;font:15px system-ui;margin:8px 0 12px}
 .q-auth-actions{display:flex;gap:8px;flex-wrap:wrap}
 .q-auth-actions button{padding:10px 13px;border:1px solid #17201d;background:#17201d;color:#f4f1e9;cursor:pointer;font:11px 'DM Mono',monospace;text-transform:uppercase}
 .q-auth-actions button.secondary{background:transparent;color:#17201d}
 .q-auth-status{min-height:22px;font-size:12px!important}
 @media(max-width:600px){.q-account{margin-left:0}.q-account-menu{right:0}}
 `;
 document.head.append(style);
 const nav=document.querySelector('nav');
 const host=document.createElement('div');host.className='q-account';
 const trigger=document.createElement('button');trigger.type='button';trigger.textContent='Mi perfil';
 const menu=document.createElement('div');menu.className='q-account-menu';
 const profile=document.createElement('a');profile.href=base+'/perfil/';profile.textContent='Mi espacio personal';
 const auth=document.createElement('button');auth.type='button';
 menu.append(profile,auth);host.append(trigger,menu);
 if(nav)nav.append(host);else document.body.append(host);
 const backdrop=document.createElement('div');backdrop.className='q-auth-backdrop';
 backdrop.innerHTML='<section class="q-auth-card" role="dialog" aria-modal="true" aria-labelledby="q-auth-title"><h2 id="q-auth-title">Tu cuenta en El Quiosco</h2><p>Un único perfil privado para guardar y organizar tus contenidos en todas las secciones.</p><form id="q-auth-form"><label for="q-auth-email">Correo electrónico</label><input id="q-auth-email" type="email" required autocomplete="email" placeholder="tu correo"><div class="q-auth-actions"><button type="submit">Enviar enlace de acceso</button><button type="button" class="secondary" id="q-auth-close">Cerrar</button></div></form><p class="q-auth-status" id="q-auth-status" aria-live="polite"></p></section>';
 document.body.append(backdrop);
 const form=backdrop.querySelector('#q-auth-form'),status=backdrop.querySelector('#q-auth-status');
 const showAuth=()=>{menu.classList.remove('open');backdrop.classList.add('open');backdrop.querySelector('input').focus()};
 trigger.addEventListener('click',()=>menu.classList.toggle('open'));
 document.addEventListener('click',e=>{if(!host.contains(e.target))menu.classList.remove('open')});
 backdrop.querySelector('#q-auth-close').addEventListener('click',()=>backdrop.classList.remove('open'));
 backdrop.addEventListener('click',e=>{if(e.target===backdrop)backdrop.classList.remove('open')});
 form.addEventListener('submit',async e=>{
   e.preventDefault();const email=backdrop.querySelector('input').value.trim();status.textContent='Enviando enlace…';
   const {error}=await client.auth.signInWithOtp({email,options:{emailRedirectTo:location.origin+base+'/perfil/'}});
   status.textContent=error?'No se ha podido enviar: '+error.message:'Te hemos enviado un enlace. Ábrelo para acceder a tu espacio personal.';
 });
 auth.addEventListener('click',async()=>{
   if(auth.dataset.signed==='1'){await client.auth.signOut();menu.classList.remove('open');}
   else showAuth();
 });
 client.auth.onAuthStateChange((_event,session)=>render(session));
 client.auth.getSession().then(({data})=>render(data.session));
 function render(session){
   const signed=!!session?.user;
   trigger.textContent=signed?'Mi perfil · '+(session.user.email||'cuenta').split('@')[0]:'Mi perfil';
   auth.textContent=signed?'Cerrar sesión':'Iniciar sesión';
   auth.dataset.signed=signed?'1':'0';
 }
 window.QuioscoAccount={client,base};
})();