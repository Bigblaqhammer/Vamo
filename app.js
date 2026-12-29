// Vamô screens for the website and the installed app.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const store = {get: k => { try { return localStorage.getItem(k); } catch (e) { return null; } },
               set: (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} }};
let lang = store.get('lang') || (navigator.language.startsWith('pt') ? 'pt' : 'en');
let user = null, cfg = {}, view = 'start', filter = 'active', who = 'customer', photos = [], draft = null, timer;

// English and European Portuguese, side by side.
const WORDS = `
Book|Pedir
My moves|Os meus serviços
Jobs|Pedidos
My trips|As minhas viagens
Overview|Resumo
Moves|Serviços
Drivers|Motoristas
Support|Apoio
Sign in|Entrar
Sign out|Sair
Portugal-wide van moves|Transportes em todo o Portugal
Move anything across Portugal, at a price you both agree on.|Transporte o que quiser em Portugal, ao preço que ambos combinarem.
Post your move and your budget. Van owners accept or send an offer you can counter. Your payment is held until you confirm delivery.|Publique o serviço e o seu orçamento. Os donos de carrinhas aceitam ou enviam uma proposta que pode negociar. O pagamento fica retido até confirmar a entrega.
Now or later|Agora ou mais tarde
Payment held until delivery|Pagamento retido até à entrega
PIN or photo proof|Prova por PIN ou foto
I need a van|Preciso de carrinha
I own a van|Tenho carrinha
Pickup address|Morada de recolha
Drop-off address|Morada de entrega
Street and city|Rua e cidade
Search|Procurar
No address found. You can type it in full.|Morada não encontrada. Pode escrevê-la por completo.
Move date|Data
Time|Hora
Van size|Tamanho da carrinha
Small (boxes, chair)|Pequena (caixas, cadeira)
Medium (sofa, bed)|Média (sofá, cama)
Large (full flat)|Grande (casa completa)
Helpers|Ajudantes
Driver only|Só o motorista
Driver + 1 helper|Motorista + 1 ajudante
Driver + 2 helpers|Motorista + 2 ajudantes
What are we moving?|O que vamos transportar?
Item photos (up to 3)|Fotos dos artigos (até 3)
Your price (€)|O seu preço (€)
Post request and get offers|Publicar e receber propostas
Address results by Google Maps|Moradas por Google Maps
Map and search by OpenStreetMap|Mapa e pesquisa por OpenStreetMap
Straight-line distance|Distância em linha reta
Road distance|Distância por estrada
Your name or company|O seu nome ou empresa
Base city|Cidade base
Phone / WhatsApp|Telemóvel / WhatsApp
Van model|Modelo da carrinha
Number plate|Matrícula
Email|Email
Password (10 or more characters)|Palavra-passe (10 ou mais caracteres)
Join as a van owner|Registar como motorista
Create account|Criar conta
I have an account|Já tenho conta
New account|Nova conta
Name|Nome
Phone|Telemóvel
I want to|Quero
Move my things|Transportar as minhas coisas
Earn with my van|Ganhar com a minha carrinha
Sign in to finish your request|Entre para concluir o pedido
Try the demo|Experimentar a demo
Customer|Cliente
Driver|Motorista
Admin|Admin
How it works|Como funciona
Agree on the price|Combinem o preço
Post your budget, date and photos. Negotiate until both sides agree.|Publique o orçamento, data e fotos. Negoceiem até concordarem.
Pay securely|Pagar com segurança
Your money is held, not sent to the driver yet.|O dinheiro fica retido e ainda não vai para o motorista.
Confirm with a PIN|Confirmar com PIN
Give the delivery PIN only when your items arrive.|Dê o PIN de entrega apenas quando os artigos chegarem.
Money is released|O dinheiro é libertado
Confirm delivery and the driver gets paid.|Confirme a entrega e o motorista é pago.
Move anything across Portugal.|Transporte tudo em Portugal.
Contact support|Contactar o apoio
Active|Ativos
Finished|Concluídos
Book a move|Pedir um transporte
Nothing here yet.|Ainda não há nada.
No open jobs right now. New ones appear here.|Sem pedidos abertos. Os novos aparecem aqui.
We are checking your details. Send your licence documents through Support.|Estamos a verificar os seus dados. Envie os documentos da licença pelo Apoio.
Waiting for offers|A aguardar propostas
Waiting for payment|A aguardar pagamento
Paid and held|Pago e retido
On the way|A caminho
Delivered, please confirm|Entregue, por confirmar
Completed|Concluído
Cancelled|Cancelado
Refunded|Reembolsado
Under review|Em análise
Releasing payment|A libertar o pagamento
Refunding|A reembolsar
Helper needed|Precisa de ajudante
New|Novo
your offer|a sua proposta
their offer|proposta recebida
Accept|Aceitar
Counter|Contrapropor
Decline|Recusar
Withdraw|Retirar
Your new price (€)|O seu novo preço (€)
Send|Enviar
Send offer|Enviar proposta
I will bring the helpers and my price includes them|Levo os ajudantes e o preço já os inclui
Pay|Pagar
Cancel move|Cancelar serviço
Cancel this move?|Cancelar este serviço?
Start trip|Iniciar viagem
Mark delivered|Marcar como entregue
PIN from the customer|PIN do cliente
or take a photo|ou tire uma foto
Confirm and release money|Confirmar e libertar o dinheiro
Release the money to the driver? This cannot be undone.|Libertar o dinheiro para o motorista? Não pode ser anulado.
Report a problem|Comunicar um problema
Report a problem and hold the money?|Comunicar um problema e reter o dinheiro?
Release to driver|Pagar ao motorista
Refund customer|Reembolsar cliente
Refund the customer?|Reembolsar o cliente?
Give this pickup PIN to the driver|Dê este PIN de recolha ao motorista
Give this delivery PIN only when your items arrive|Dê este PIN apenas quando os artigos chegarem
You receive|Recebe
Money is released automatically on|O dinheiro é libertado automaticamente em
Rate this move|Avalie este serviço
Stars|Estrelas
Comment (optional)|Comentário (opcional)
Send rating|Enviar avaliação
Item|Artigo
Pickup proof|Prova de recolha
Delivery proof|Prova de entrega
Close|Fechar
Payment|Pagamento
Total held until delivery|Total retido até à entrega
Demo: no money moves. Pick a method to see the flow.|Demo: não há dinheiro real. Escolha um método para ver o fluxo.
Lock payment (demo)|Reter pagamento (demo)
Continue to secure payment|Continuar para o pagamento seguro
Your payment is being confirmed.|O seu pagamento está a ser confirmado.
Payment held. Share your PIN at pickup.|Pagamento retido. Partilhe o PIN na recolha.
Need help with a booking, payment or problem? Send us a message.|Precisa de ajuda com uma reserva ou pagamento? Envie-nos uma mensagem.
Your email or phone|O seu email ou telemóvel
Move number (optional)|Número do serviço (opcional)
How can we help?|Como podemos ajudar?
Message sent. We will reply soon.|Mensagem enviada. Responderemos em breve.
Reply|Resposta
Waiting for a reply|A aguardar resposta
Visitor|Visitante
Drivers to check|Motoristas por verificar
Approve|Aprovar
Reject|Rejeitar
Reject and delete this application?|Rejeitar e apagar este pedido?
No one is waiting.|Ninguém em espera.
Customers|Clientes
Approved drivers|Motoristas aprovados
Drivers waiting|Motoristas em espera
Open requests|Pedidos abertos
Problems to solve|Problemas por resolver
Completed moves|Serviços concluídos
Money held|Dinheiro retido
Commission earned|Comissão ganha
Commission|Comissão
Turn on notifications|Ativar notificações
Payout setup|Configurar pagamentos
Request posted. Offers will appear here.|Pedido publicado. As propostas aparecem aqui.
Sent|Enviado
Allow notifications in your phone settings. On iPhone, add the app to the Home Screen first.|Permita as notificações. No iPhone, adicione primeiro a app ao ecrã principal.
Something went wrong. Try again.|Algo correu mal. Tente novamente.
Fill in all required fields|Preencha todos os campos obrigatórios
Please sign in|Inicie sessão
Not allowed|Não permitido
Wrong email or password|Email ou palavra-passe errados
That email is already used|Este email já está registado
Enter a valid email|Indique um email válido
Password needs 10 or more characters|A palavra-passe precisa de 10 ou mais caracteres
Too many tries. Wait a few minutes.|Demasiadas tentativas. Aguarde uns minutos.
Pick a date|Escolha uma data
Date is in the past|A data já passou
Pick a time|Escolha a hora
Pick a van size|Escolha o tamanho
Enter a price|Indique um preço
Price must be between 5 and 5000 euros|O preço deve estar entre 5 e 5000 euros
Choose both addresses from the list|Escolha as duas moradas na lista
Job is no longer open|O serviço já não está disponível
This job has already changed. Refresh the page.|O serviço já mudou. Atualize a página.
The price changed. Check it again.|O preço mudou. Verifique novamente.
Wait for the other side to answer|Aguarde a resposta da outra parte
Confirm that you will bring a helper|Confirme que leva ajudantes
Add the PIN or a photo|Junte o PIN ou uma foto
Wrong PIN|PIN errado
Too many wrong PINs. Use a photo.|Demasiados PIN errados. Use uma foto.
Photo could not be read|Não foi possível ler a foto
Up to 3 photos|No máximo 3 fotos
Your account is waiting for approval|A sua conta aguarda aprovação
You already rated this move|Já avaliou este serviço
The driver is still setting up payouts. Try later.|O motorista ainda está a configurar os pagamentos.
The driver has not marked it delivered|O motorista ainda não marcou como entregue
A payment or map service did not answer. Try again.|O serviço de pagamentos ou mapas não respondeu.
Photo not found|Foto não encontrada
Pick the number of helpers|Escolha o número de ajudantes
Rate after the move is completed|Avalie depois de o serviço estar concluído
Pick customer or driver|Escolha cliente ou motorista
The driver has not set up payouts yet. Contact support.|O motorista ainda não configurou os pagamentos. Contacte o apoio.
Unknown action|Ação desconhecida
Bad request|Pedido inválido
Notifications are not supported on this browser|Este navegador não suporta notificações
Job not found|Serviço não encontrado
Offer not found|Proposta não encontrada
Pick 1 to 5 stars|Escolha de 1 a 5 estrelas
Send JSON|Pedido inválido
Payout setup is off in demo mode|Os pagamentos estão desligados na demo
Nothing to pay|Não há nada a pagar
`;
const PT = Object.fromEntries(WORDS.trim().split('\n').map(l => l.split('|')));
const t = s => lang === 'pt' ? PT[s] || s : s;
const locale = () => lang === 'pt' ? 'pt-PT' : 'en-GB';
const eur = c => new Intl.NumberFormat('pt-PT', {style:'currency', currency:'EUR'}).format(c / 100);
const today = () => new Date().toLocaleDateString('sv-SE', {timeZone:'Europe/Lisbon'});
const stars = r => r && r.n ? `★ ${r.avg} (${r.n})` : t('New');

async function api(path, data) {
  const res = await fetch('/api/' + path, data === undefined ? {} :
    {method:'POST', headers:{'Content-Type':'application/json','X-App':'vamo'}, body:JSON.stringify(data)});
  const out = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(out.error || 'Something went wrong. Try again.');
  return out;
}

let toastTimer;
function say(message, bad = true) {
  if (message.startsWith('Fill in:')) message = 'Fill in all required fields';
  const inModal = $('#modal').open && $('#modal .err');
  if (inModal) { inModal.textContent = t(message); return; }
  const box = $('#toast'); box.textContent = t(message); box.className = bad ? 'bad' : ''; box.hidden = false;
  clearTimeout(toastTimer); toastTimer = setTimeout(() => box.hidden = true, 5000);
}

// ---------- small building blocks ----------
const input = (label, name, type = 'text', extra = 'required') => `<label>${t(label)}<input name="${name}" type="${type}" ${extra}></label>`;
const options = list => list.map(([v, n]) => `<option value="${v}">${t(n)}</option>`).join('');
const select = (label, name, list) => `<label>${t(label)}<select name="${name}">${options(list)}</select></label>`;
const button = (label, act, data = '', kind = '') => `<button type="button" class="btn sm ${kind}" data-act="${act}" ${data}>${t(label)}</button>`;

function bookingForm() {
  const address = (name, label) => `<label>${t(label)}<span class="find"><input name="${name}" data-place autocomplete="off" placeholder="${t('Street and city')}" required>
    ${cfg.search === 'osm' ? `<button type="button" class="btn ghost sm" data-act="find" data-for="${name}">${t('Search')}</button>` : ''}</span></label><div class="list" data-list="${name}"></div>`;
  return `<form data-form="job">${address('pickup', 'Pickup address')}${address('dropoff', 'Drop-off address')}
    <div id="preview-map" hidden><div class="map"></div><p class="small muted"></p></div>
    <div class="two">${input('Move date', 'date', 'date', `required min="${today()}"`)}${input('Time', 'time', 'time', 'required value="10:00"')}</div>
    <div class="two">${select('Van size', 'van_size', [['small','Small (boxes, chair)'], ['medium','Medium (sofa, bed)'], ['large','Large (full flat)']])}
      ${select('Helpers', 'helpers', [['0','Driver only'], ['1','Driver + 1 helper'], ['2','Driver + 2 helpers']])}</div>
    <label>${t('What are we moving?')}<textarea name="details" rows="2" maxlength="500" required></textarea></label>
    <label>${t('Item photos (up to 3)')}<input id="items" type="file" accept="image/*" multiple></label>
    <div class="photos" id="thumbs">${photos.map(src => `<img src="${src}" alt="">`).join('')}</div>
    ${input('Your price (€)', 'price', 'number', 'required min="5" max="5000" step="1" inputmode="numeric"')}
    <button class="btn wide act">${t('Post request and get offers')}</button>
    <p class="small muted" style="margin-top:8px">${t(cfg.search === 'google' ? 'Address results by Google Maps' : 'Map and search by OpenStreetMap')}</p></form>`;
}

const driverForm = () => `<form data-form="register"><input type="hidden" name="role" value="driver">
  <div class="two">${input('Your name or company', 'name')}${input('Base city', 'city')}</div>
  <div class="two">${input('Van model', 'vehicle')}${input('Number plate', 'plate')}</div>
  <div class="two">${input('Phone / WhatsApp', 'phone', 'tel')}${input('Email', 'email', 'email')}</div>
  ${input('Password (10 or more characters)', 'password', 'password', 'required minlength="10" autocomplete="new-password"')}
  <button class="btn wide act">${t('Join as a van owner')}</button></form>`;

const demoButtons = () => cfg.demoAccounts ? `<p class="small muted act">${t('Try the demo')}</p><div class="row">
  ${button('Customer', 'demo', 'data-role="customer"', 'ghost')}${button('Driver', 'demo', 'data-role="driver"', 'ghost')}${button('Admin', 'demo', 'data-role="admin"', 'ghost')}</div>` : '';

function home() {
  const steps = [['Agree on the price','Post your budget, date and photos. Negotiate until both sides agree.'],
    ['Pay securely','Your money is held, not sent to the driver yet.'], ['Confirm with a PIN','Give the delivery PIN only when your items arrive.'],
    ['Money is released','Confirm delivery and the driver gets paid.']];
  return `<div class="wrap"><section class="hero"><div>
    <span class="pill">${t('Portugal-wide van moves')}${cfg.commission ? '' : ` · ${t('Commission')} 0%`}</span>
    <h1>${t('Move anything across Portugal, at a price you both agree on.')}</h1>
    <p class="lead">${t('Post your move and your budget. Van owners accept or send an offer you can counter. Your payment is held until you confirm delivery.')}</p>
    <div class="row">${['Now or later','Payment held until delivery','PIN or photo proof'].map(x => `<span class="chip">${t(x)}</span>`).join('')}</div>
    ${demoButtons()}</div>
    <div class="card"><div class="seg">${[['customer','I need a van'], ['driver','I own a van']].map(([k, n]) => `<button type="button" data-act="who" data-who="${k}" class="${who === k ? 'on' : ''}">${t(n)}</button>`).join('')}</div>
    <div data-pane="customer" ${who === 'customer' ? '' : 'hidden'}>${bookingForm()}</div>
    <div data-pane="driver" ${who === 'driver' ? '' : 'hidden'}>${driverForm()}</div></div></section>
    <h2>${t('How it works')}</h2><div class="steps">${steps.map((s, i) => `<div class="card"><b>${i + 1}</b><h3>${t(s[0])}</h3><p class="small muted">${t(s[1])}</p></div>`).join('')}</div></div>`;
}

const STATUS = {open:'Waiting for offers', agreed:'Waiting for payment', paid:'Paid and held', started:'On the way', delivered:'Delivered, please confirm',
  completed:'Completed', cancelled:'Cancelled', refunded:'Refunded', disputed:'Under review', releasing:'Releasing payment', refunding:'Refunding'};
const SIZE = {small:'Small (boxes, chair)', medium:'Medium (sofa, bed)', large:'Large (full flat)'};
const HELP = ['Driver only', 'Driver + 1 helper', 'Driver + 2 helpers'];
const KIND = {item:'Item', pickup:'Pickup proof', delivery:'Delivery proof'};
let loaded = [];

function card(j) {
  const role = user.role, id = `data-id="${j.id}"`;
  const offers = (j.offers || []).map(o => {
    const mine = o.last_by === role, oid = `data-offer="${o.id}" data-amount="${o.amount_cents}"`;
    return `<div class="offer">${role === 'customer' ? `<b>${esc(o.name)}</b> <span class="small">${stars(o.rating)}</span><br><span class="small muted">${esc(o.vehicle)}</span><br>` : ''}
      <span class="price">${eur(o.amount_cents)}</span> <span class="small muted">${t(mine ? 'your offer' : 'their offer')}</span>
      <div class="row">${mine ? '' : button('Accept', 'accept', oid)}${!mine && role === 'customer' ? button('Counter', 'counter', oid, 'ghost') : ''}
      ${button(role === 'driver' ? 'Withdraw' : 'Decline', 'remove', oid, 'ghost')}</div>
      <form data-form="post" data-path="offers/${o.id}/counter" hidden>${input('Your new price (€)', 'price', 'number', 'required min="5" step="1"')}<button class="btn sm act">${t('Send')}</button></form></div>`;
  }).join('');
  let actions = '';
  if (role === 'driver' && j.status === 'open') actions += `<form data-form="post" data-path="jobs/${j.id}/offer">
    ${input('Your price (€)', 'price', 'number', `required min="5" step="1" value="${j.price_cents / 100}"`)}
    ${j.helpers ? `<label class="check"><input type="checkbox" name="with_helper" required>${t('I will bring the helpers and my price includes them')}</label>` : ''}
    <button class="btn wide act">${t('Send offer')}</button></form>`;
  if (role === 'driver' && ['paid','started'].includes(j.status)) actions += `<form data-form="proof" data-path="jobs/${j.id}/${j.status === 'paid' ? 'start' : 'delivered'}">
    ${input('PIN from the customer', 'pin', 'text', 'inputmode="numeric" maxlength="4" autocomplete="off"')}
    <label>${t('or take a photo')}<input name="proof" type="file" accept="image/*" capture="environment"></label>
    <button class="btn wide act">${t(j.status === 'paid' ? 'Start trip' : 'Mark delivered')}</button></form>`;
  let row = '';
  if (role === 'customer') {
    if (j.status === 'agreed') row += button('Pay', 'pay', id);
    if (j.status === 'delivered') row += button('Confirm and release money', 'confirm', id);
    if (['open','agreed','paid'].includes(j.status)) row += button('Cancel move', 'cancel', id, 'ghost');
  }
  if (role !== 'admin' && ['paid','started','delivered'].includes(j.status)) row += button('Report a problem', 'dispute', id, 'ghost');
  if (role === 'admin') {
    if (['disputed','delivered'].includes(j.status)) row += button('Release to driver', 'release', id);
    if (['disputed','paid','started'].includes(j.status)) row += button('Refund customer', 'refund', id, 'ghost');
  }
  const rate = j.can_rate ? `<form data-form="post" data-path="jobs/${j.id}/rate" class="offer"><b>${t('Rate this move')}</b>
    <div class="two">${select('Stars', 'stars', [['5','★★★★★'], ['4','★★★★'], ['3','★★★'], ['2','★★'], ['1','★']])}${input('Comment (optional)', 'comment', 'text', 'maxlength="300"')}</div>
    <button class="btn sm act">${t('Send rating')}</button></form>` : '';
  const distance = j.distance_m ? `${(j.distance_m / 1000).toFixed(1)} km${j.duration_s ? `, ${Math.round(j.duration_s / 60)} min` : ` (${t('Straight-line distance').toLowerCase()})`}` : '';
  const when = j.release_at ? new Date(j.release_at * 1000).toLocaleString(locale(), {dateStyle:'medium', timeStyle:'short', timeZone:'Europe/Lisbon'}) : '';
  return `<article class="card"><div class="row between"><span class="badge ${['open','agreed','delivered','disputed'].includes(j.status) ? 'warn' : ''}">${t(STATUS[j.status])}</span>
      <span class="price">${eur(j.agreed_cents || j.price_cents)}</span></div>
    <div class="route"><div>${esc(j.pickup)}</div><div>${esc(j.dropoff)}</div></div>
    <p class="small muted">#${j.id} · ${new Date(j.move_date + 'T12:00').toLocaleDateString(locale(), {day:'numeric', month:'short', year:'numeric'})}, ${esc(j.move_time)}<br>
      ${t(SIZE[j.van_size])} · ${t(HELP[j.helpers])}${distance ? '<br>' + distance : ''}</p>
    <p class="act">${esc(j.details)}</p>
    <div class="photos">${j.photos.map(f => `<img src="/api/photos/${f.id}" alt="${t(KIND[f.kind])}" title="${t(KIND[f.kind])}" data-act="zoom">`).join('')}</div>
    ${j.customer_rating ? `<p class="small muted">${t('Customer')}: ${stars(j.customer_rating)}</p>` : ''}
    ${j.you_get_cents != null ? `<p><b>${t('You receive')} ${eur(j.you_get_cents)}</b></p>` : ''}
    ${j.contact ? `<p class="small">${esc(j.contact.name)} · ${esc(j.contact.phone)} ${esc(j.contact.plate)}</p>` : ''}
    ${j.pin ? `<div class="pin"><span>${t(j.status === 'paid' ? 'Give this pickup PIN to the driver' : 'Give this delivery PIN only when your items arrive')}</span><b>${esc(j.pin)}</b></div>` : ''}
    ${when ? `<p class="small muted">${t('Money is released automatically on')} <b>${when}</b></p>` : ''}
    ${(j.polyline && cfg.mapsKey) || j.points ? `<div class="map" data-map="${j.id}"></div>` : ''}
    ${offers}<div class="act">${actions}<div class="row">${row}</div>${rate}</div></article>`;
}

async function list(kind) {
  loaded = await api('jobs');
  const done = j => ['completed','cancelled','refunded'].includes(j.status);
  let show = loaded, top = '';
  if (kind === 'jobs') show = loaded.filter(j => j.status === 'open');
  if (kind === 'mine' || kind === 'trips') {
    const own = kind === 'trips' ? loaded.filter(j => j.mine) : loaded;
    show = own.filter(j => done(j) === (filter === 'done'));
    top = `<div class="seg" style="max-width:340px">${[['active','Active'], ['done','Finished']].map(([k, n]) => `<button type="button" data-act="filter" data-filter="${k}" class="${filter === k ? 'on' : ''}">${t(n)}</button>`).join('')}</div>`;
  }
  if (user.role === 'driver') {
    if (!user.approved) top += `<p class="card">${t('We are checking your details. Send your licence documents through Support.')}</p>`;
    else if (!cfg.demo) top += `<p>${button('Payout setup', 'payouts', '', 'ghost')}</p>`;
  }
  const empty = kind === 'jobs' ? 'No open jobs right now. New ones appear here.' : 'Nothing here yet.';
  const book = user.role === 'customer' && filter === 'active' ? button('Book a move', 'go', 'data-view="book"') : '';
  return `${top}<div class="grid">${show.map(card).join('')}</div>${show.length ? '' : `<p class="muted act">${t(empty)}</p><p class="act">${book}</p>`}`;
}

async function support() {
  const items = user.role === 'admin' || view === 'support' ? await api('tickets') : [];
  return `${user.role === 'admin' ? '' : `<p>${button('Contact support', 'support')}</p>`}<div class="grid act">${items.map(x => `<article class="card">
    <p class="small muted">${esc(x.name)}${user.role === 'admin' ? ' · ' + esc(x.email) : ''}${x.job_id ? ' · #' + esc(x.job_id) : ''}</p><p>${esc(x.message)}</p>
    ${x.reply ? `<p class="act"><b>${t('Reply')}:</b> ${esc(x.reply)}</p>` : user.role === 'admin' ?
      `<form data-form="post" data-path="tickets/${x.id}/reply">${input('Reply', 'reply')}<button class="btn sm act">${t('Send')}</button></form>` : `<p class="small muted act">${t('Waiting for a reply')}</p>`}</article>`).join('')}</div>
    ${items.length ? '' : `<p class="muted">${t('Nothing here yet.')}</p>`}`;
}

async function overview() {
  const s = await api('stats');
  const rows = [['Problems to solve', s.disputed, 'moves'], ['Drivers waiting', s.waiting, 'drivers'], ['Money held', eur(s.held_cents), 'moves'], ['Open requests', s.open],
    ['Completed moves', s.completed], ['Customers', s.customers], ['Approved drivers', s.drivers], ['Commission earned', eur(s.fees_cents)]];
  return `<div class="stats">${rows.map(([n, v, go]) => `<div class="card" ${go ? `data-act="go" data-view="${go}" role="button" tabindex="0" style="cursor:pointer"` : ''}><b>${v}</b><span class="small muted">${t(n)}</span></div>`).join('')}</div>`;
}

async function drivers() {
  const found = await api('drivers');
  return `<div class="grid">${found.map(d => `<article class="card"><h3>${esc(d.name)}</h3><p class="small">${esc(d.email)} · ${esc(d.phone)}<br>${esc(d.city)} · ${esc(d.vehicle)} · ${esc(d.plate)}</p>
    <div class="row act">${button('Approve', 'approve', `data-id="${d.id}"`)}${button('Reject', 'reject', `data-id="${d.id}"`, 'ghost')}</div></article>`).join('')}</div>
    ${found.length ? '' : `<p class="muted">${t('No one is waiting.')}</p>`}`;
}

const TABS = {customer: [['book','Book'], ['mine','My moves'], ['support','Support']], driver: [['jobs','Jobs'], ['trips','My trips'], ['support','Support']],
  admin: [['overview','Overview'], ['moves','Moves'], ['drivers','Drivers'], ['support','Support']]};

// Keep typed text when the screen is drawn again.
function keep() {
  return $$('#view form').flatMap(f => [...f.elements].filter(e => e.name && e.type !== 'file' && e.type !== 'hidden').map(e =>
    [f.dataset.form + (f.dataset.path || ''), e.name, e.type === 'checkbox' ? e.checked : e.value, e.dataset.id]));
}
function restore(saved) {
  for (const [form, name, value, place] of saved) {
    const f = $$('#view form').find(x => x.dataset.form + (x.dataset.path || '') === form), e = f && f.elements[name];
    if (!e) continue;
    if (e.type === 'checkbox') e.checked = value; else e.value = value;
    if (place) e.dataset.id = place;
  }
}

async function render(preserve = false) {
  user = await api('me');
  let saved = [];
  document.documentElement.lang = lang === 'pt' ? 'pt-PT' : 'en';
  history.replaceState(null, '', location.pathname + location.search + (user ? '#' + view : ''));   // refresh keeps the screen
  if (user && !TABS[user.role].some(([k]) => k === view)) view = TABS[user.role][0][0];
  $('#demo').hidden = !cfg.demo; $('#demo').textContent = lang === 'pt' ? 'MODO DEMO: não há pagamentos reais' : 'DEMO MODE: no real payments';
  $('#top').innerHTML = `${button(lang === 'pt' ? 'EN' : 'PT', 'lang', '', 'ghost')}${button('Support', 'support', '', 'ghost')}${user ? button('Sign out', 'logout', '', 'ghost') : button('Sign in', 'signin')}`;
  $('#tag').textContent = t('Move anything across Portugal.'); $('#footSupport').textContent = t('Contact support');
  $('#tabs').hidden = !user;
  $('#tabs').innerHTML = user ? TABS[user.role].map(([k, n]) => `<button type="button" data-act="go" data-view="${k}" class="${k === view ? 'on' : ''}">${t(n)}</button>`).join('') : '';
  if (!user) { if (preserve) saved = keep(); $('#view').innerHTML = home(); }
  else {
    const title = TABS[user.role].find(([k]) => k === view)[1];
    let content;
    if (view === 'book') content = `<div class="card" style="max-width:560px">${bookingForm()}</div>`;
    else if (view === 'support') content = await support();
    else if (view === 'overview') content = await overview();
    else if (view === 'drivers') content = await drivers();
    else content = await list(view);
    const notify = cfg.pushKey && 'PushManager' in window && Notification.permission !== 'granted' ? button('Turn on notifications', 'notify', '', 'ghost') : '';
    if (preserve) saved = keep();                  // read typed text at the last moment
    $('#view').innerHTML = `<div class="wrap"><div class="row between"><h2>${t(title)}</h2>${notify}</div>${content}</div>`;
  }
  restore(saved);
  drawMaps();
  clearTimeout(timer); timer = setTimeout(tick, 20000);
}

// Look for new offers, but never wipe something a person is filling in.
function tick() {
  const busy = $('#modal').open || photos.length || !user || view === 'book' || document.activeElement.matches('input,select,textarea') ||
    $$('#view form').some(f => !f.hidden && [...f.elements].some(e => e.type === 'file' ? e.files.length : e.type === 'checkbox' ? e.checked : e.tagName !== 'SELECT' && e.type !== 'hidden' && e.value !== e.defaultValue));
  if (busy) timer = setTimeout(tick, 20000); else render(true).catch(() => {});
}

// ---------- maps: Google when a key is set, OpenStreetMap (Leaflet) otherwise ----------
function loadMaps() {
  const add = (tag, props) => document.head.append(Object.assign(document.createElement(tag), props));
  if (cfg.mapsKey) add('script', {src: 'https://maps.googleapis.com/maps/api/js?libraries=geometry&loading=async&callback=drawMaps&key=' + encodeURIComponent(cfg.mapsKey)});
  else {
    const base = 'https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/';
    add('link', {rel: 'stylesheet', href: base + 'leaflet.css', integrity: 'sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=', crossOrigin: ''});
    add('script', {src: base + 'leaflet.js', integrity: 'sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=', crossOrigin: '', onload: () => drawMaps()});
  }
}
function showMap(el, data) {
  if (cfg.mapsKey) {
    if (!window.google?.maps?.geometry || !data.polyline) return;
    const path = google.maps.geometry.encoding.decodePath(data.polyline), box = new google.maps.LatLngBounds();
    const map = new google.maps.Map(el, {disableDefaultUI: true, zoomControl: true});
    path.forEach(p => box.extend(p)); new google.maps.Polyline({path, map, strokeColor: '#0f766e', strokeWeight: 5}); map.fitBounds(box);
  } else {
    if (!window.L || !data.points) return;
    const map = L.map(el, {scrollWheelZoom: false});
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {maxZoom: 18, attribution: '&copy; OpenStreetMap'}).addTo(map);
    data.points.forEach(p => L.circleMarker(p, {radius: 7, color: '#0f766e', fillOpacity: .9}).addTo(map));
    L.polyline(data.points, {color: '#0d9488', weight: 4, dashArray: '6,6'}).addTo(map);
    map.fitBounds(data.points, {padding: [24, 24]});
  }
  el.dataset.done = '1';
}
window.drawMaps = () => $$('.map[data-map]:not([data-done])').forEach(el => showMap(el, loaded.find(j => j.id == el.dataset.map) || {}));

async function previewRoute(form) {
  const [a, b] = ['pickup', 'dropoff'].map(n => form.elements[n].dataset.id);
  const box = $('#preview-map', form);
  if (!a || !b) { box.hidden = true; return; }
  const r = await api(`preview?a=${encodeURIComponent(a)}&b=${encodeURIComponent(b)}`);
  if (!r.distance_m) return;
  box.hidden = false;
  box.innerHTML = '<div class="map"></div><p class="small muted"></p>';
  $('p', box).textContent = `${t(r.duration_s ? 'Road distance' : 'Straight-line distance')}: ${(r.distance_m / 1000).toFixed(1)} km${r.duration_s ? `, ${Math.round(r.duration_s / 60)} min` : ''}`;
  showMap($('.map', box), r);
}

let session = Math.random().toString(36).slice(2), typing;
async function search(field) {
  const box = $(`[data-list="${field.name}"]`, field.form);
  const found = await api(`places?q=${encodeURIComponent(field.value)}&s=${session}`);
  box.innerHTML = found.map(p => `<button type="button" data-act="place" data-for="${field.name}" data-place="${esc(p.id)}">${esc(p.text)}</button>`).join('')
    || (field.value.trim().length > 2 ? `<p class="small muted">${t('No address found. You can type it in full.')}</p>` : '');
}

// ---------- pop-ups ----------
function open(html) {
  const m = $('#modal');
  m.innerHTML = `<div class="row between"><span></span><button type="button" class="btn ghost sm" data-act="close">${t('Close')}</button></div>${html}<p class="err" role="alert"></p>`;
  if (!m.open) m.showModal();
}
function authForm(mode = 'login') {
  const reg = mode === 'register';
  open(`<h2>${t(draft ? 'Sign in to finish your request' : reg ? 'Create account' : 'Sign in')}</h2><form data-form="${mode}">
    ${reg ? `${select('I want to', 'role', [['customer','Move my things'], ['driver','Earn with my van']])}${input('Name', 'name')}${input('Phone', 'phone', 'tel')}
      <div id="van" hidden>${input('Base city', 'city', 'text', '')}${input('Van model', 'vehicle', 'text', '')}${input('Number plate', 'plate', 'text', '')}</div>` : ''}
    ${input('Email', 'email', 'email', 'required autocomplete="email"')}${input('Password (10 or more characters)', 'password', 'password', `required minlength="10" autocomplete="${reg ? 'new' : 'current'}-password"`)}
    <button class="btn wide act">${t(reg ? 'Create account' : 'Sign in')}</button></form>
    <button type="button" class="link" data-act="${reg ? 'signin' : 'register'}">${t(reg ? 'I have an account' : 'New account')}</button>${demoButtons()}`);
}
function supportForm(job = '') {
  open(`<h2>${t('Contact support')}</h2><p class="small muted">${t('Need help with a booking, payment or problem? Send us a message.')}</p><form data-form="ticket">
    ${user ? '' : input('Your email or phone', 'contact')}${input('Move number (optional)', 'job_id', 'text', `inputmode="numeric" value="${job}"`)}
    <label>${t('How can we help?')}<textarea name="message" rows="3" maxlength="1000" required></textarea></label><button class="btn wide act">${t('Send')}</button></form>`);
}
function payment(j) {
  const demo = cfg.demo ? `<p class="small muted">${t('Demo: no money moves. Pick a method to see the flow.')}</p><div class="paygrid">
    ${['MB WAY','Multibanco','Visa / Mastercard','Apple Pay','Google Pay','SEPA'].map((m, i) => `<button type="button" data-act="method" class="${i ? '' : 'on'}">${m}</button>`).join('')}</div>` : '';
  open(`<h2>${t('Payment')}</h2><div class="route"><div>${esc(j.pickup)}</div><div>${esc(j.dropoff)}</div></div>
    <p>${t('Total held until delivery')}: <span class="price">${eur(j.agreed_cents)}</span></p>${demo}
    <button type="button" class="btn wide act" data-act="confirm-pay" data-id="${j.id}">${t(cfg.demo ? 'Lock payment (demo)' : 'Continue to secure payment')}</button>`);
}

// Shrink a phone photo before sending. Redrawing it also removes the location data inside.
async function small(file) {
  const img = await createImageBitmap(file).catch(() => { throw new Error('Photo could not be read'); });
  const scale = Math.min(1, 1200 / Math.max(img.width, img.height));
  const canvas = Object.assign(document.createElement('canvas'), {width: img.width * scale, height: img.height * scale});
  canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL('image/jpeg', 0.75);
}

async function sendJob(data) {
  await api('jobs', data);
  draft = null; photos = []; view = 'mine'; filter = 'active';
  await render(); scrollTo(0, 0); say('Request posted. Offers will appear here.', false);
}
async function signedIn() {
  $('#modal').close();
  user = await api('me');
  view = TABS[user.role][0][0];
  if (draft && user.role === 'customer') {
    try { await sendJob(draft); return; }
    catch (err) { view = 'book'; const d = draft; draft = null; await render(); restore(Object.entries(d).map(([k, v]) => ['job', k, v, d[k + '_place']])); say(err.message); return; }
  }
  draft = null; photos = []; await render(); scrollTo(0, 0);
}

document.addEventListener('submit', async e => {
  e.preventDefault();
  const form = e.target, kind = form.dataset.form, send = form.querySelector('button:not([type=button])');
  const data = Object.fromEntries([...new FormData(form)].filter(([, v]) => !(v instanceof File)));
  send.disabled = true;
  try {
    $('#toast').hidden = true;
    if (kind === 'job') {
      $$('[data-place]', form).filter(i => i.tagName === 'INPUT').forEach(i => data[i.name + '_place'] = i.dataset.id || '');
      data.photos = photos;
      if (!user) { draft = data; authForm('register'); } else await sendJob(data);
    } else if (kind === 'register' || kind === 'login') { await api(kind, data); await signedIn(); }
    else if (kind === 'ticket') { await api('tickets', data); $('#modal').close(); await render(true); say('Message sent. We will reply soon.', false); }
    else {
      if (kind === 'proof' && form.proof.files[0]) data.photo = await small(form.proof.files[0]);
      await api(form.dataset.path, data);
      document.activeElement.blur(); await render(); say('Sent', false);
    }
  } catch (err) { say(err.message); }
  send.disabled = false;
});

const CONFIRM = {cancel:'Cancel this move?', confirm:'Release the money to the driver? This cannot be undone.', release:'Release the money to the driver? This cannot be undone.',
  refund:'Refund the customer?', dispute:'Report a problem and hold the money?', reject:'Reject and delete this application?'};

document.addEventListener('click', async e => {
  if (e.target === $('#modal')) return $('#modal').close();
  const go = e.target.closest('[data-go]');
  if (go) { view = user ? TABS[user.role][0][0] : 'start'; await render(true); return scrollTo(0, 0); }
  const b = e.target.closest('[data-act]');
  if (!b) return;
  const act = b.dataset.act, id = b.dataset.id;
  if (CONFIRM[act] && !confirm(t(CONFIRM[act]))) return;
  try {
    b.disabled = true;
    if (act === 'lang') { lang = lang === 'pt' ? 'en' : 'pt'; store.set('lang', lang); await render(true); }
    else if (act === 'who') { who = b.dataset.who; $$('[data-pane]').forEach(p => p.hidden = p.dataset.pane !== who); $$('[data-act=who]').forEach(x => x.classList.toggle('on', x === b)); }
    else if (act === 'go') { view = b.dataset.view; filter = 'active'; photos = []; await render(); scrollTo(0, 0); }
    else if (act === 'filter') { filter = b.dataset.filter; await render(); }
    else if (act === 'signin') authForm('login');
    else if (act === 'register') authForm('register');
    else if (act === 'close') $('#modal').close();
    else if (act === 'support') supportForm();
    else if (act === 'demo') { await api('login', {email: `${b.dataset.role}@demo.pt`, password: 'demo-password-1'}); await signedIn(); }
    else if (act === 'logout') {
      const sub = 'serviceWorker' in navigator && await (await navigator.serviceWorker.ready).pushManager?.getSubscription();
      if (sub) await api('push', {endpoint: sub.endpoint, off: true});
      await api('logout', {}); view = 'start'; draft = null; photos = []; await render(); scrollTo(0, 0);
    }
    else if (act === 'find') await search(b.closest('.find').querySelector('input'));
    else if (act === 'place') {
      const form = b.closest('form'), field = form.elements[b.dataset.for];
      field.value = b.textContent; field.dataset.id = b.dataset.place; b.parentElement.innerHTML = ''; await previewRoute(form);
    }
    else if (act === 'zoom') open(`<img src="${b.src}" alt="${esc(b.alt)}">`);
    else if (act === 'counter') { const f = b.closest('.offer').querySelector('form'); f.hidden = !f.hidden; if (!f.hidden) f.elements.price.focus(); }
    else if (act === 'accept') { await api(`offers/${b.dataset.offer}/accept`, {amount_cents: Number(b.dataset.amount)}); await render(); }
    else if (act === 'remove') { await api(`offers/${b.dataset.offer}/remove`, {}); await render(); }
    else if (act === 'pay') payment(loaded.find(j => j.id == id));
    else if (act === 'method') $$('[data-act=method]').forEach(x => x.classList.toggle('on', x === b));
    else if (act === 'confirm-pay') {
      const out = await api(`jobs/${id}/pay`, {});
      if (out.url) location.href = out.url; else { $('#modal').close(); await render(); say('Payment held. Share your PIN at pickup.', false); }
    }
    else if (['cancel','confirm','release','refund','dispute'].includes(act)) { await api(`jobs/${id}/${act}`, {}); await render(); if (act === 'dispute') supportForm(id); }
    else if (act === 'approve' || act === 'reject') { await api(`drivers/${id}/${act}`, {}); await render(); }
    else if (act === 'payouts') location.href = (await api('payouts', {})).url;
    else if (act === 'notify') {
      if (await Notification.requestPermission() !== 'granted') throw new Error('Allow notifications in your phone settings. On iPhone, add the app to the Home Screen first.');
      const key = Uint8Array.from(atob(cfg.pushKey.replace(/-/g, '+').replace(/_/g, '/')), c => c.charCodeAt(0));
      const sub = await (await navigator.serviceWorker.ready).pushManager.subscribe({userVisibleOnly: true, applicationServerKey: key});
      await api('push', {endpoint: sub.endpoint}); await render();
    }
  } catch (err) { say(err.message); }
  b.disabled = false;
});

document.addEventListener('keydown', e => { if (e.key === 'Enter' && e.target.matches('[role=button]')) e.target.click();
  // In free map mode, Enter in an address box searches instead of posting the form.
  if (e.key === 'Enter' && cfg.search === 'osm' && e.target.matches('input[data-place]')) { e.preventDefault(); search(e.target).catch(err => say(err.message)); } });

document.addEventListener('change', async e => {
  const el = e.target;
  if (el.name === 'role' && el.tagName === 'SELECT') { const d = el.value === 'driver'; $('#van').hidden = !d; $$('#van input').forEach(x => x.required = d); }
  if (el.id !== 'items') return;
  try {
    if (el.files.length > 3) { el.value = ''; photos = []; $('#thumbs').innerHTML = ''; throw new Error('Up to 3 photos'); }
    photos = await Promise.all([...el.files].map(small));
    $('#thumbs').innerHTML = photos.map(src => `<img src="${src}" alt="">`).join('');
  } catch (err) { say(err.message); }
});

document.addEventListener('input', e => {
  const field = e.target;
  if (!field.matches('input[data-place]')) return;
  delete field.dataset.id; $('#preview-map', field.form).hidden = true;
  if (cfg.search !== 'google') return;
  clearTimeout(typing); typing = setTimeout(() => search(field).catch(err => say(err.message)), 350);
});

(async function start() {
  try {
    cfg = await api('config');
    view = location.hash.slice(1) || 'start';
    loadMaps();
    if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js');
    await render();
    if (new URLSearchParams(location.search).has('paid')) { history.replaceState(null, '', '/' + location.hash); say('Your payment is being confirmed.', false); }
  } catch (err) { say(err.message); }
})();
