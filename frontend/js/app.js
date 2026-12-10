/* ===== Dados (protótipo: localStorage; depois será o PostgreSQL) ===== */
const $=id=>document.getElementById(id), v=id=>($(id)||{}).value||'';
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let mem={};
const st={get(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return mem[k]??null}},set(k,x){try{localStorage.setItem(k,JSON.stringify(x))}catch(e){mem[k]=x}}};
const db=()=>st.get('ib_db')||{users:[],bookings:[]}, save=d=>st.set('ib_db',d);

/* ===== Regras do negócio ===== */
const SV=[['Corte simples',50],['Corte com penteado',60],['Corte completo (barba e penteado)',70],['Somente barba',20],['Plano mensal',200]];
// Feriados nacionais (fixos + móveis de 2026). Depois: BrasilAPI no back-end.
const HOL=['01-01','04-21','05-01','09-07','10-12','11-02','11-15','11-20','12-25','2026-04-03','2026-06-04'];
const ymd=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
const fd=i=>i.split('-').reverse().join('/');
const isHol=i=>HOL.includes(i.slice(5))||HOL.includes(i);
function hours(i){const w=new Date(i+'T12:00:00').getDay();
  if(w==0||w==1||isHol(i))return null;               // fechado: seg, dom e feriados
  return w==6?[10,11,12,13,14]:[10,11,13,14,15,16,17,18]}  // sáb 10-15; ter-sex 10-19 (almoço 12-13)
function slots(i,ppl){const hs=hours(i);if(!hs)return null;
  const busy=new Set();db().bookings.filter(b=>b.date==i).forEach(b=>{for(let k=0;k<b.people;k++)busy.add(b.hour+k)});
  const now=new Date(),today=i==ymd(now),w=new Date(i+'T12:00:00').getDay();
  const all=w==6?hs:[...hs,12].sort((a,b)=>a-b);
  return all.map(h=>{if(h==12&&w!=6)return{h,ok:false,lunch:true};
    let ok=true;for(let k=0;k<ppl;k++)if(!hs.includes(h+k)||busy.has(h+k))ok=false;  // 2 pessoas = 2h seguidas; última hora só 1 pessoa
    if(today&&h<=now.getHours())ok=false;return{h,ok}})}
function cpfOk(c){c=c.replace(/\D/g,'');if(c.length!=11||/^(\d)\1+$/.test(c))return false;
  for(let t=9;t<11;t++){let s=0;for(let i=0;i<t;i++)s+=c[i]*(t+1-i);if((s*10%11)%10!=c[t])return false}return true}
const PW=/^(?=.*[A-Z])(?=.*\d)(?=.*[^A-Za-z0-9]).{8,}$/;
async function hash(s){try{const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s));return[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join('')}catch(e){return s}}

/* ===== Estado e sessão (login a cada 15 dias) ===== */
const fresh=scr=>({scr,svc:null,ppl:1,date:'',hour:null,cur:null,confirm:false,toast:'',msg:''});
let S=fresh('login'),last='';
function sess(){const s=st.get('ib_s');if(!s)return null;
  if(Date.now()-s.at>15*864e5){st.set('ib_s',null);S.msg='Sua sessão expirou. Faça login novamente.';return null}
  return db().users.find(u=>u.email==s.email)||null}
const err=m=>{const e=$('err');if(e)e.textContent=m};
const start=u=>{st.set('ib_s',{email:u.email,at:Date.now()});S=fresh('agenda');render()};

/* ===== Telas ===== */
const brand='<div class="top"><b>Isaac Barber</b></div>';
const hdr=u=>`<div class="top"><span>Olá, <b>${esc(u.nome.split(' ')[0])}</b>.<br>Bem-vindo ao Isaac Barber</span><button class="out" data-a="logout">Fazer logout</button></div>`;
const ic=p=>`<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="2" aria-hidden="true">${p}</svg>`;
const bot=a=>`<nav class="bot"><button class="${a=='agenda'?'on':''}" data-a="go:agenda">${ic('<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>')}Agendar</button><button class="${a!='agenda'?'on':''}" data-a="go:meus">${ic('<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/>')}Meu agendamento</button></nav>`;
const inp=(id,l,t='text',ph='')=>`<label>${l}<input class="in" id="${id}" type="${t}" placeholder="${ph}"></label>`;
const ban=()=>{const t=S.toast;S.toast='';return t?`<div class="ban" role="status">${esc(t)}</div>`:''};
const G='<button class="gbtn" data-a="google"><svg width="18" height="18" viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg><span>Entrar com Google</span></button>';
const book=()=>db().bookings.find(b=>b.id==S.cur);
const hr=b=>b.people>1?`${b.hour}:00 às ${b.hour+b.people}:00`:`${b.hour}:00`;

const R={
login:()=>`${brand}<div class="bd"><h1 class="ent">Entrar</h1>${inp('l-email','E-mail','email','seu@email.com')}${inp('l-pass','Senha','password','Senha')}
<div style="text-align:right"><button class="lnk" data-a="go:esq">Esqueci a senha</button></div><p class="err" id="err" role="alert">${esc(S.msg)}</p>
<button class="btn" data-a="login">Entrar</button><div class="hint" style="text-align:center">ou</div>${G}
<div style="margin-top:auto;text-align:center;font-size:14px">Não tem conta? <button class="lnk" data-a="go:cad">Criar cadastro</button></div></div>`,
esq:()=>`${brand}<div class="bd"><h1 style="margin-top:24px">Esqueci a senha</h1><span class="hint">Informe seu e-mail para receber o link de redefinição.</span>${inp('e-email','E-mail','email','seu@email.com')}<p class="err" id="err" role="alert"></p>
<button class="btn" data-a="esq">Enviar link</button><button class="lnk" data-a="go:login">Voltar ao login</button></div>`,
cad:()=>`${brand}<div class="bd"><h1>Criar cadastro</h1>${G.replace('Entrar','Cadastrar')}<div class="hint" style="text-align:center">ou preencha os dados</div>
${inp('c-nome','Nome completo','text','Nome completo')}${inp('c-email','E-mail','email','seu@email.com')}${inp('c-cpf','CPF','text','000.000.000-00')}${inp('c-cep','CEP','text','00000-000')}
<span class="hint" id="cephint" style="margin-top:-8px">Ao preencher o CEP, rua, bairro e cidade são completados automaticamente.</span>
${inp('c-rua','Rua')}${inp('c-bairro','Bairro')}${inp('c-cidade','Cidade / UF')}${inp('c-num','Número')}${inp('c-p1','Senha','password')}${inp('c-p2','Confirmar senha','password')}
<span class="hint" style="margin-top:-8px">Mínimo 8 caracteres, 1 letra maiúscula, 1 número e 1 caractere especial.</span><p class="err" id="err" role="alert"></p>
<button class="btn" data-a="cad">Criar conta</button><button class="lnk" data-a="go:login">Já tenho conta</button></div>`,
agenda:u=>{const sl=S.date?slots(S.date,S.ppl):[],dup=S.date&&db().bookings.some(b=>b.email==u.email&&b.date==S.date);
  const now=new Date(),mx=new Date(now.getTime()+60*864e5);
  const grid=!S.date?'<span class="hint">Escolha uma data para ver os horários.</span>':!sl?'<div class="err" style="display:block">Fechado neste dia (segunda, domingo ou feriado).</div>'
   :`<div class="g">${sl.map(s=>`<button class="sl ${s.lunch||!s.ok?'x':''} ${S.hour==s.h?'on':''}" data-a="slot:${s.h}" ${s.ok?'':'disabled'}>${s.lunch?'12h almoço':s.h+'h'}</button>`).join('')}</div>`;
  return `${hdr(u)}${ban()}<div class="bd"><h1>Agendar horário</h1><span class="hint">Todas as opções são obrigatórias</span>
<h2>1. Serviço</h2>${SV.map((s,i)=>`<label class="rd"><input type="radio" name="svc" data-f="svc" value="${i}" ${S.svc===i?'checked':''}>${s[0]}<span>R$ ${s[1]}</span></label>`).join('')}
<h2>2. Quantas pessoas?</h2><div class="g g2"><button class="sl ${S.ppl==1?'on':''}" data-a="ppl:1">1 pessoa</button><button class="sl ${S.ppl==2?'on':''}" data-a="ppl:2">2 pessoas</button></div>
<span class="hint">Máximo de 2 pessoas (soma 2h na agenda). Faltando 1h para fechar, só é possível 1 pessoa.</span>
<h2>3. Data</h2><label>Terça a sábado<input class="in" type="date" data-f="date" value="${S.date}" min="${ymd(now)}" max="${ymd(mx)}"></label>
<h2>4. Horário</h2>${grid}<span class="hint">Cinza riscado = ocupado ou indisponível.</span>
<p class="err" id="err" role="alert">${dup?'Você já tem um agendamento neste dia. Escolha outra data.':''}</p><button class="btn" data-a="book" ${dup?'disabled':''}>Confirmar agendamento</button></div>${bot('agenda')}`},
ok:u=>{const b=book();if(!b){S.scr='agenda';return R.agenda(u)}const p=SV[b.svc][1]*b.people;
  return `${hdr(u)}${ban()}<div class="bd"><div style="display:flex;justify-content:flex-end"><button class="out w" data-a="home">Voltar à tela inicial</button></div>
<h1>Agendamento concluído</h1><div class="card"><div class="row"><span>Data</span><b>${fd(b.date)}</b></div><div class="row"><span>Horário</span><b>${hr(b)}</b></div>
<div class="row"><span>Serviço</span><b style="text-align:right">${SV[b.svc][0]}</b></div><div class="row"><span>Pessoas</span><b>${b.people}</b></div><div class="row"><span>Valor</span><b>R$ ${p}</b></div>
<button class="red" style="margin-top:10px" data-a="cancel">Cancelar agendamento</button></div></div>${bot('ok')}
${S.confirm?`<div class="mod" role="dialog" aria-modal="true"><div class="card"><h2 style="font-size:18px">Deseja realmente cancelar o agendamento?</h2><span class="hint">O horário voltará a ficar disponível e você receberá uma notificação.</span>
<button class="btn2" data-a="keep">Não, manter</button><button class="red" data-a="yes">Sim, cancelar</button></div></div>`:''}`},
meus:u=>{const t=ymd(new Date()),l=db().bookings.filter(b=>b.email==u.email&&b.date>=t).sort((a,b)=>a.date.localeCompare(b.date)||a.hour-b.hour);
  return `${hdr(u)}<div class="bd"><h1>Meu agendamento</h1>${l.length?l.map(b=>`<div class="card"><div class="row"><b>${fd(b.date)}</b><b>${hr(b)}</b></div><span>${SV[b.svc][0]} · ${b.people} pessoa(s)</span><button class="btn" data-a="open:${b.id}">Ver detalhes</button></div>`).join(''):'<div class="card"><span>Você não tem agendamentos futuros.</span><button class="btn" data-a="go:agenda">Agendar horário</button></div>'}</div>${bot('meus')}`}
};

function render(){const y=scrollY,u=sess(),auth=['login','cad','esq'];
  if(!u&&!auth.includes(S.scr))S.scr='login';
  if(u&&auth.includes(S.scr))S.scr='agenda';
  $('app').innerHTML=R[S.scr](u);S.msg='';
  scrollTo(0,S.scr==last?y:0);last=S.scr}
function fix(){if(S.hour==null)return;const s=S.date&&slots(S.date,S.ppl),c=s&&s.find(z=>z.h==S.hour);if(!c||!c.ok)S.hour=null}

/* ===== Ações ===== */
async function doLogin(){const e=v('l-email').trim().toLowerCase(),p=await hash(v('l-pass'));
  const u=db().users.find(x=>x.email==e&&x.pass==p);u?start(u):err('E-mail ou senha incorretos.')}
function google(){const d=db();let u=d.users.find(x=>x.email=='cliente.google@gmail.com');   // simulado; depois: Google OAuth
  if(!u){u={nome:'Cliente Google',email:'cliente.google@gmail.com',pass:null};d.users.push(u);save(d)}start(u)}
async function doCad(){const f={nome:v('c-nome').trim(),email:v('c-email').trim().toLowerCase(),cpf:v('c-cpf').replace(/\D/g,''),cep:v('c-cep').replace(/\D/g,''),rua:v('c-rua').trim(),bairro:v('c-bairro').trim(),cidade:v('c-cidade').trim(),num:v('c-num').trim()},p1=v('c-p1'),d=db();
  if(f.nome.split(/\s+/).length<2)return err('Informe o nome completo.');
  if(!/^\S+@\S+\.\S+$/.test(f.email))return err('E-mail inválido.');
  if(!cpfOk(f.cpf))return err('CPF inválido.');
  if(f.cep.length!=8||!f.rua||!f.bairro||!f.cidade||!f.num)return err('Preencha o endereço completo (CEP, rua, bairro, cidade e número).');
  if(!PW.test(p1))return err('A senha precisa ter no mínimo 8 caracteres, 1 maiúscula, 1 número e 1 caractere especial.');
  if(p1!=v('c-p2'))return err('As senhas não conferem.');
  if(d.users.some(u=>u.email==f.email||u.cpf==f.cpf))return err('Já existe uma conta com este e-mail ou CPF.');
  const u={...f,pass:await hash(p1)};d.users.push(u);save(d);start(u)}
function cep(x){x=x.replace(/\D/g,'');if(x.length!=8)return;const h=$('cephint');
  fetch(`https://viacep.com.br/ws/${x}/json/`).then(r=>r.json()).then(j=>{if(j.erro)throw 0;$('c-rua').value=j.logradouro;$('c-bairro').value=j.bairro;$('c-cidade').value=j.localidade+'/'+j.uf;h.textContent='Endereço preenchido pelo CEP.'})
  .catch(()=>{h.textContent='Não foi possível buscar o CEP. Preencha o endereço manualmente.'})}
function reserve(){const u=sess();
  if(S.svc==null||!S.date||S.hour==null)return err('Selecione serviço, data e horário.');
  const s=slots(S.date,S.ppl),c=s&&s.find(z=>z.h==S.hour);if(!c||!c.ok)return err('Esse horário não está mais disponível.');
  const d=db();if(d.bookings.some(b=>b.email==u.email&&b.date==S.date))return err('Você já tem um agendamento neste dia.');
  const b={id:Date.now(),email:u.email,date:S.date,hour:S.hour,people:S.ppl,svc:S.svc};d.bookings.push(b);save(d);
  S.cur=b.id;S.scr='ok';S.toast='Agendamento confirmado! Você receberá uma notificação.';render()}
function act(a){const[x,y]=a.split(':');
  if(x=='go'){S.scr=y;render()}
  else if(x=='login')doLogin();else if(x=='google')google();else if(x=='cad')doCad();
  else if(x=='esq'){err('Se o e-mail estiver cadastrado, você receberá o link de redefinição. (simulado)')}
  else if(x=='logout'){st.set('ib_s',null);S=fresh('login');render()}
  else if(x=='ppl'){S.ppl=+y;fix();render()}
  else if(x=='slot'){S.hour=+y;render()}
  else if(x=='book')reserve();
  else if(x=='open'){S.cur=+y;S.scr='ok';render()}
  else if(x=='home'){S=fresh('agenda');render()}
  else if(x=='cancel'){S.confirm=true;render()}
  else if(x=='keep'){S.confirm=false;render()}
  else if(x=='yes'){const d=db();d.bookings=d.bookings.filter(b=>b.id!=S.cur);save(d);S=fresh('agenda');S.toast='Agendamento cancelado com sucesso';render()}}
document.addEventListener('click',e=>{const b=e.target.closest('[data-a]');if(b&&!b.disabled)act(b.dataset.a)});
document.addEventListener('change',e=>{const f=e.target.dataset.f;if(!f)return;if(f=='svc')S.svc=+e.target.value;if(f=='date'){S.date=e.target.value;S.hour=null}fix();render()});
document.addEventListener('input',e=>{if(e.target.id=='c-cep')cep(e.target.value)});
render();
