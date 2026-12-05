(()=> {
 const cfg=window.QUIOSCO_SUPABASE||{};
 if(!cfg.url||!cfg.anonKey||!window.supabase?.createClient)return;
 // Persistencia explícita para conservar la sesión tras recargar.
 const client=window.supabase.createClient(cfg.url,cfg.anonKey,{
   auth:{
     persistSession:true,
     autoRefreshToken:true,
     detectSessionInUrl:true,
     storage:window.localStorage,
     storageKey:'sb-ppkmwbldzyxnqgqrevqt-auth-token'
   }
 });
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
 backdrop.innerHTML='<section class="q-auth-card" role="dialog" aria-modal="true" aria-labelledby="q-auth-title"><h2 id="q-auth-title">Tu cuenta en El Quiosco</h2><p>Accede con tu correo y contraseña. La sesión se mantiene iniciada en este dispositivo.</p><form id="q-auth-form"><label for="q-auth-email">Correo electrónico</label><input id="q-auth-email" type="email" required autocomplete="email" placeholder="tu correo"><label for="q-auth-password">Contraseña</label><input id="q-auth-password" type="password" required minlength="8" autocomplete="current-password" placeholder="Al menos 8 caracteres"><div class="q-auth-actions"><button type="submit" id="q-auth-submit">Iniciar sesión</button><button type="button" class="secondary" id="q-auth-register">Crear cuenta</button><button type="button" class="secondary" id="q-auth-close">Cerrar</button></div></form><p><button type="button" class="secondary" id="q-auth-reset" style="border:0;background:transparent;text-decoration:underline;cursor:pointer">He olvidado mi contraseña</button></p><p class="q-auth-status" id="q-auth-status" aria-live="polite"></p></section>';
 document.body.append(backdrop);
 const form=backdrop.querySelector('#q-auth-form'),status=backdrop.querySelector('#q-auth-status');
 const emailField=backdrop.querySelector('#q-auth-email'),passwordField=backdrop.querySelector('#q-auth-password'),submit=backdrop.querySelector('#q-auth-submit'),register=backdrop.querySelector('#q-auth-register');
 let mode='login';
 const showAuth=()=>{menu.classList.remove('open');backdrop.classList.add('open');emailField.focus()};
 const setMode=next=>{mode=next;submit.textContent=mode==='login'?'Iniciar sesión':'Crear cuenta';register.hidden=mode==='register';passwordField.autocomplete=mode==='login'?'current-password':'new-password';status.textContent=mode==='register'?'Crea una cuenta con tu correo y una contraseña de al menos 8 caracteres.':'';};
 trigger.addEventListener('click',()=>menu.classList.toggle('open'));
 document.addEventListener('click',e=>{if(!host.contains(e.target))menu.classList.remove('open')});
 backdrop.querySelector('#q-auth-close').addEventListener('click',()=>backdrop.classList.remove('open'));
 backdrop.addEventListener('click',e=>{if(e.target===backdrop)backdrop.classList.remove('open')});
 register.addEventListener('click',()=>setMode('register'));
 form.addEventListener('submit',async e=>{
   e.preventDefault();const email=emailField.value.trim(),password=passwordField.value;
   if(password.length<8){status.textContent='La contraseña debe tener al menos 8 caracteres.';return;}
   submit.disabled=true;status.textContent=mode==='login'?'Iniciando sesión…':'Creando tu cuenta…';
   const result=mode==='login'
     ?await client.auth.signInWithPassword({email,password})
     :await client.auth.signUp({email,password,options:{emailRedirectTo:location.origin+base+'/perfil/'}});
   submit.disabled=false;
   if(result.error){status.textContent='No se ha podido '+(mode==='login'?'iniciar sesión: ':'crear la cuenta: ')+result.error.message;return;}
   if(mode==='register'&&!result.data.session){status.textContent='Cuenta creada. Revisa tu correo para confirmar el registro y después podrás entrar con tu contraseña.';return;}
   status.textContent='Sesión iniciada. Ya puedes entrar en tu espacio personal.';
   setTimeout(()=>{backdrop.classList.remove('open');if(location.pathname.includes('/perfil'))location.reload();},700);
 });
 backdrop.querySelector('#q-auth-reset').addEventListener('click',async()=>{
   const email=emailField.value.trim();if(!email){status.textContent='Escribe primero tu correo electrónico.';emailField.focus();return;}
   status.textContent='Enviando instrucciones…';
   const {error}=await client.auth.resetPasswordForEmail(email,{redirectTo:location.origin+base+'/perfil/'});
   status.textContent=error?'No se ha podido enviar: '+error.message:'Te hemos enviado un correo para restablecer la contraseña.';
 });
 auth.addEventListener('click',async()=>{
   if(auth.dataset.signed==='1'){await client.auth.signOut();menu.classList.remove('open');}
   else {setMode('login');showAuth();}
 });
 client.auth.onAuthStateChange((_event,session)=>render(session));
 client.auth.getSession().then(({data})=>render(data.session));
 function render(session){
   const signed=!!session?.user;
   trigger.textContent=signed?'Mi perfil · '+(session.user.email||'cuenta').split('@')[0]:'Mi perfil';
   auth.textContent=signed?'Cerrar sesión':'Iniciar sesión';
   auth.dataset.signed=signed?'1':'0';
   window.dispatchEvent(new CustomEvent('quiosco-auth-state',{detail:{session}}));
 }
 window.QuioscoAccount={client,base};
})();