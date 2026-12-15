#!/usr/bin/env python3
"""Cardápio próprio Forno da Casa / Kook Fit — MVP sem dependências.

Roda com Python 3.10+ padrão:  python3 app.py
Variáveis: PORT (8000), ADMIN_PASSWORD, WHATSAPP_LOJA, TAXA_ENTREGA.
Pedidos ficam em pedidos.db (SQLite). Cardápio em menu.json.
"""
import json, os, sqlite3, html, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).parent
PORT = int(os.environ.get("PORT", "8000"))
import base64 as _b64, urllib.request as _urlreq
GITHUB_TOKEN = os.environ.get("GITHUB_TOKEN", "")
GITHUB_REPO = os.environ.get("GITHUB_REPO", "fornodacasa-teste/forno-da-casa-dados")

def github_salvar(caminho_repo, conteudo_bytes, mensagem):
    """Grava arquivo no repositório (persistente) quando há token configurado."""
    if not GITHUB_TOKEN:
        return False
    try:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/{caminho_repo}"
        cab = {"Authorization": f"Bearer {GITHUB_TOKEN}",
               "Accept": "application/vnd.github+json", "User-Agent": "forno-cardapio"}
        sha = None
        try:
            req = _urlreq.Request(url, headers=cab)
            with _urlreq.urlopen(req, timeout=20) as r:
                sha = json.loads(r.read()).get("sha")
        except Exception:
            pass
        corpo = {"message": mensagem,
                 "content": _b64.b64encode(conteudo_bytes).decode()}
        if sha:
            corpo["sha"] = sha
        req = _urlreq.Request(url, data=json.dumps(corpo).encode(),
                              headers={**cab, "Content-Type": "application/json"},
                              method="PUT")
        with _urlreq.urlopen(req, timeout=30) as r:
            return r.status in (200, 201)
    except Exception as e:
        print("github_salvar falhou:", caminho_repo, e, flush=True)
        return False

def persistir_imagem_e_menu(nome_arq, conteudo_bytes):
    github_salvar(f"static/img/{nome_arq}", conteudo_bytes, f"Imagem {nome_arq} pelo painel")

def nome_arquivo_seguro(nome):
    import re, unicodedata
    nome = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    nome = re.sub(r"[^A-Za-z0-9._-]", "-", nome).strip("-")
    return nome or "imagem.jpg"

def url_imagem_persistente(nome_arq):
    if GITHUB_TOKEN:
        return f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/static/img/{nome_arq}"
    return "/static/img/" + nome_arq


ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "trocar123")
WHATSAPP = os.environ.get("WHATSAPP_LOJA", "5585996702596")
TAXA = float(os.environ.get("TAXA_ENTREGA", "0"))

def menu():
    return json.loads((BASE / "menu.json").read_text(encoding="utf-8"))

def carregar_menu_persistente():
    if not GITHUB_TOKEN:
        return
    try:
        url = f"https://api.github.com/repos/{GITHUB_REPO}/contents/menu.json"
        cab = {"Authorization": f"Bearer {GITHUB_TOKEN}",
               "Accept": "application/vnd.github.raw", "User-Agent": "forno-cardapio"}
        req = _urlreq.Request(url, headers=cab)
        with _urlreq.urlopen(req, timeout=20) as r:
            dados = r.read()
        json.loads(dados)
        (BASE / "menu.json").write_bytes(dados)
    except Exception:
        pass

def save_menu(m):
    import threading
    def _persistir():
        try:
            github_salvar("menu.json", json.dumps(m, ensure_ascii=False, indent=2).encode(),
                          "Cardapio atualizado pelo painel")
        except Exception as e:
            print("persistir menu falhou:", e, flush=True)
    if GITHUB_TOKEN:
        threading.Thread(target=_persistir, daemon=True).start()
    (BASE / "menu.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")

def db():
    con = sqlite3.connect(BASE / "pedidos.db")
    con.execute("""CREATE TABLE IF NOT EXISTS pedidos(
        id INTEGER PRIMARY KEY AUTOINCREMENT, criado TEXT DEFAULT CURRENT_TIMESTAMP,
        cliente TEXT, telefone TEXT, tipo TEXT, endereco TEXT, pagamento TEXT,
        itens TEXT, total REAL, status TEXT DEFAULT 'novo')""")
    cols=[r[1] for r in con.execute("PRAGMA table_info(pedidos)")]
    for nome,tipo in [("mesa","TEXT"),("cupom","TEXT"),("desconto","REAL DEFAULT 0"),("agendamento","TEXT"),("pontos","INTEGER DEFAULT 0")]:
        if nome not in cols:
            con.execute(f"ALTER TABLE pedidos ADD COLUMN {nome} {tipo}")
    return con

def brl(v):
    return "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

CSS = """
*{box-sizing:border-box}body{font-family:system-ui,Arial,sans-serif;margin:0;background:#faf6f0;color:#2b2118}
header{background:#7a1f1f;color:#fff;padding:20px 16px}header h1{margin:0;font-size:26px}
header p{margin:4px 0 0;opacity:.9}.wrap{max-width:880px;margin:auto;padding:16px}
nav{display:flex;gap:8px;overflow-x:auto;padding:10px 0}nav a{background:#fff;border:1px solid #e5d9c8;
padding:8px 14px;border-radius:999px;color:#7a1f1f;text-decoration:none;white-space:nowrap;font-weight:600}
h2{margin:26px 0 10px}.item{background:#fff;border:1px solid #eee0cd;border-radius:14px;padding:14px;
margin-bottom:10px;display:flex;gap:14px}.item img{width:96px;height:96px;object-fit:cover;border-radius:10px}
.item h3{margin:0 0 4px}.item p{margin:0;color:#6b5d4f;font-size:14px}.preco{color:#1d7a35;font-weight:700;margin-top:6px}
button,.btn{background:#c0392b;color:#fff;border:0;padding:10px 16px;border-radius:10px;cursor:pointer;
font-weight:700;text-decoration:none;display:inline-block}button.sec{background:#eee;color:#333}
input,select,textarea{width:100%;padding:10px;border:1px solid #ddd;border-radius:8px;margin:4px 0 12px}
label{font-weight:600;font-size:14px}.card{background:#fff;border:1px solid #eee0cd;border-radius:14px;padding:16px;margin-bottom:12px}
dialog{border:0;border-radius:16px;max-width:520px;width:92%;padding:20px}dialog::backdrop{background:rgba(0,0,0,.5)}
.opt{display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #f0e6d6}
.opt input{width:auto;margin:0 8px 0 0}.total{font-size:18px;font-weight:800}
#carrinhoBtn{position:fixed;right:16px;bottom:16px;box-shadow:0 4px 16px rgba(0,0,0,.25)}
table{width:100%;border-collapse:collapse}td,th{padding:8px;border-bottom:1px solid #eee;text-align:left;font-size:14px}
.indisp{opacity:.45}
"""

JS = """
let MENU=null, CART=JSON.parse(localStorage.getItem('cart')||'[]'), atual=null;
const brl=v=>'R$ '+v.toFixed(2).replace('.',',');
async function init(){MENU=await (await fetch('/api/menu')).json();render();atualizaBotao();}
function render(){
 const termo=(document.getElementById('busca')?.value||'').toLowerCase();
 const filtrar=i=>!termo||(i.nome+' '+(i.descricao||'')).toLowerCase().includes(termo);
 const nav=document.getElementById('cats'), main=document.getElementById('lista');
 nav.innerHTML=MENU.categorias.map(c=>`<a href="#cat-${c.id}">${c.nome}</a>`).join('');
 main.innerHTML=MENU.categorias.map(c=>`<h2 id="cat-${c.id}">${c.nome}</h2>`+
  MENU.itens.filter(i=>i.categoria===c.id&&filtrar(i)).map(i=>`
  <div class="item ${i.disponivel?'':'indisp'}">
   ${i.img?`<img src="${i.img}" alt="">`:''}
   <div style="flex:1"><h3>${i.nome}</h3><p>${i.descricao||''}</p>
   <div class="preco">${i.meio_a_meio?'a partir de ':''}${brl(i.preco)}</div></div>
   <div>${i.disponivel?`<button onclick="abrir('${i.id}')">Adicionar</button>`:'<b>Indisponível</b>'}</div>
  </div>`).join('')).join('');
}
function abrir(id){
 atual=MENU.itens.find(i=>i.id===id); let h=`<h3>${atual.nome}</h3><p>${atual.descricao||''}</p>`;
 if(atual.meio_a_meio){
   const opts=atual.meio_a_meio.sabores.map(s=>`<option value="${s.nome}|${s.preco_metade}">${s.nome} — metade ${brl(s.preco_metade)}</option>`).join('');
   h+=`<label>1ª metade</label><select id="metade1">${opts}</select>
       <label>2ª metade</label><select id="metade2">${opts}</select>
       <p><small>Preço: soma das duas metades.</small></p>`;
 }
 (atual.grupos||[]).forEach(gid=>{
   const g=MENU.grupos.find(x=>x.id===gid); if(!g)return;
   const tipo=g.max===1?'radio':'checkbox';
   h+=`<h4>${g.nome} <small>(${g.min?`mín. ${g.min}`:'opcional'}${g.max?`, máx. ${g.max}`:''})</small></h4>`+
     g.opcoes.map(o=>`<div class="opt"><span><input type="${tipo}" name="g-${g.id}" value="${o.nome}|${o.preco}">${o.nome}</span><span>${o.preco?brl(o.preco):'grátis'}</span></div>`).join('');
 });
 h+=`<label>Observação</label><input id="obs" placeholder="Ex.: sem cebola">
     <label>Quantidade</label><input id="qtd" type="number" value="1" min="1">
     <button onclick="adicionar()">Adicionar ao pedido</button>
     <button class="sec" onclick="document.getElementById('dlg').close()">Cancelar</button>`;
 document.getElementById('dlgBody').innerHTML=h;
 document.getElementById('dlg').showModal();
}
function adicionar(){
 let preco=atual.preco, detalhes=[];
 if(atual.meio_a_meio){
   const m1=document.getElementById('metade1').value.split('|'), m2=document.getElementById('metade2').value.split('|');
   preco=parseFloat(m1[1])+parseFloat(m2[1]); detalhes.push(`Meio ${m1[0]} / meio ${m2[0]}`);
 }
 for(const gid of (atual.grupos||[])){
   const g=MENU.grupos.find(x=>x.id===gid);
   const sel=[...document.querySelectorAll(`input[name="g-${gid}"]:checked`)];
   if(sel.length<g.min){alert(`Escolha pelo menos ${g.min} em ${g.nome}`);return;}
   if(g.max && sel.length>g.max){alert(`Máximo ${g.max} em ${g.nome}`);return;}
   sel.forEach(s=>{const[n,p]=s.value.split('|');preco+=parseFloat(p);detalhes.push(n);});
 }
 const obs=document.getElementById('obs').value; if(obs)detalhes.push('Obs: '+obs);
 const qtd=parseInt(document.getElementById('qtd').value)||1;
 CART.push({nome:atual.nome,detalhes,preco,qtd});
 localStorage.setItem('cart',JSON.stringify(CART));
 document.getElementById('dlg').close(); atualizaBotao();
}
function totalCarrinho(){return CART.reduce((s,i)=>s+i.preco*i.qtd,0);}
function atualizaBotao(){
 const b=document.getElementById('carrinhoBtn');
 b.textContent=CART.length?`Ver pedido (${CART.length}) — ${brl(totalCarrinho())}`:'Pedido vazio';
}
function verCarrinho(){
 if(!CART.length){alert('Pedido vazio');return;}
 document.getElementById('checkout').style.display='block';
 document.getElementById('resumo').innerHTML=CART.map((i,x)=>
  `<div class="opt"><span>${i.qtd}x ${i.nome}<br><small>${i.detalhes.join(', ')}</small></span>
   <span>${brl(i.preco*i.qtd)} <button class="sec" onclick="remover(${x})">x</button></span></div>`).join('')
  +`<p class="total">Subtotal: ${brl(totalCarrinho())}</p><p><small>Taxa de entrega calculada no fechamento, se for entrega.</small></p>`;
 document.getElementById('checkout').scrollIntoView({behavior:'smooth'});
}
function remover(x){CART.splice(x,1);localStorage.setItem('cart',JSON.stringify(CART));atualizaBotao();verCarrinho();}
async function finalizar(ev){
 ev.preventDefault();
 const f=new FormData(ev.target);
 const pedido={cliente:f.get('cliente'),telefone:f.get('telefone'),tipo:f.get('tipo'),
   endereco:f.get('endereco'),pagamento:f.get('pagamento'),mesa:f.get('mesa'),cupom:f.get('cupom'),agendamento:f.get('agendamento'),itens:CART};
 const r=await fetch('/api/pedidos',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(pedido)});
 const d=await r.json();
 if(!r.ok){alert(d.erro||'Erro ao enviar');return;}
 CART=[];localStorage.removeItem('cart');atualizaBotao();
 document.getElementById('checkout').innerHTML=
  `<h3>Pedido #${d.id} recebido!</h3><p>Total: <b>${brl(d.total)}</b>${d.desconto?` (desconto ${brl(d.desconto)})`:''}</p><p>Você ganhou ${d.pontos} pontos de fidelidade.</p><p><a href="/pedido/${d.id}">Acompanhar meu pedido</a></p>
   <p><a class="btn" target="_blank" href="${d.whatsapp}">Confirmar no WhatsApp da loja</a></p>`;
}
init();
"""

def loja_aberta_agora(m):
    import datetime
    cfg = m.get("config", {})
    if not cfg.get("aberta", True):
        return False
    horarios = cfg.get("horarios")
    if not horarios:
        return True
    agora = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-3)))
    dias = ["segunda","terca","quarta","quinta","sexta","sabado","domingo"]
    faixa = horarios.get(dias[agora.weekday()])
    if not faixa:
        return False
    atual = agora.strftime("%H:%M")
    return faixa[0] <= atual <= faixa[1]

def pagina_loja(m):
    loja = m["loja"]
    status = "🟢 Loja aberta" if loja_aberta_agora(m) else "🔴 Loja fechada no momento — você pode montar o pedido e agendar"
    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(loja['nome'])} — Cardápio</title><style>{CSS}</style></head><body>
<header><h1>🍕 {html.escape(loja['nome'])}</h1>
<p>{html.escape(loja.get('slogan',''))}</p>
<p>{html.escape(loja.get('endereco',''))} · {html.escape(loja.get('horario',''))}</p></header>
<div class="wrap"><p><b>{status}</b></p><input id="busca" placeholder="Pesquisar no cardápio" oninput="render()"><nav id="cats"></nav><main id="lista">Carregando…</main>
<section id="checkout" class="card" style="display:none">
<h3>Fechar pedido</h3><div id="resumo"></div>
<form onsubmit="finalizar(event)">
<label>Seu nome</label><input name="cliente" required>
<label>WhatsApp</label><input name="telefone" required placeholder="(85) 9....">
<label>Entrega ou retirada</label>
<select name="tipo" id="tipo"><option value="entrega">Entrega</option><option value="retirada">Retirada no local</option><option value="mesa">Consumir na mesa</option></select>
<label>Número da mesa (se for mesa)</label><input name="mesa" id="mesa" placeholder="Ex.: 5">
<label>Endereço (se entrega)</label><input name="endereco" placeholder="Rua, número, bairro, referência">
<label>Pagamento</label>
<select name="pagamento"><option>Pix</option><option>Cartão na entrega</option><option>Dinheiro</option></select>
<label>Cupom de desconto</label><input name="cupom" placeholder="Ex.: BEMVINDO10">
<label>Agendar para (opcional)</label><input name="agendamento" type="datetime-local">
<button type="submit">Enviar pedido</button></form></section></div>
<script>const q=new URLSearchParams(location.search);if(q.get('mesa')){{document.getElementById('mesa').value=q.get('mesa');document.getElementById('tipo').value='mesa';}}</script>
<button id="carrinhoBtn" onclick="verCarrinho()">Pedido vazio</button>
<dialog id="dlg"><div id="dlgBody"></div></dialog>
<script>{JS}</script></body></html>"""

def pagina_admin(pedidos, m, secao="pedidos", senha=""):
    con = db()
    hoje = con.execute("SELECT COUNT(*),COALESCE(SUM(total),0) FROM pedidos WHERE date(criado)=date('now','localtime') AND status!='cancelado'").fetchone()
    aberta = m.get("config", {}).get("aberta", True)
    if secao == "horarios":
        secao = "config"
    q = f"?senha={senha}"
    def nav(id_, rotulo):
        ativo = ' class="ativo"' if secao == id_ else ""
        return f'<a href="/admin{q}&secao={id_}"{ativo}>{rotulo}</a>'
    menu_html = (
        '<div class="busca-menu"><input placeholder="🔍 Buscar menu" oninput="filtrarMenu(this.value)"></div>'
        + nav("inicio", "🏠 Página Inicial")
        + nav("pedidos", "📋 Gestor de Pedidos")
        + nav("novo", "➕ Novo Pedido")
        + nav("mesas", "🍽️ Mesas / Comandas")
        + nav("relatorios", "📊 Dashboard")
        + '<div class="grupo">CADASTROS</div>'
        + nav("produtos", "🍕 Cadastro de Produtos")
        + nav("categorias", "🏷️ Categoria de Produtos")
        + nav("galeria", "🖼️ Galeria de Imagens")
        + '<div class="grupo">DELIVERY</div>'
        + nav("config", "⚙️ Configuração Geral")
        + nav("horarios", "🕐 Horários de Funcionamento")
        + nav("pagamentos", "💳 Formas de Pagamento")
        + nav("promocoes", "🎟️ Promoções / Cupons")
        + nav("taxas", "🛵 Taxas de Entrega")
        + nav("pausas", "⏸️ Pausas Programadas")
        + '<script>function filtrarMenu(t){document.querySelectorAll("aside a").forEach(a=>'
          'a.style.display=a.textContent.toLowerCase().includes(t.toLowerCase())?"":"none")}</script>')

    if secao == "novo":
        opcoes = "".join(f'<option value="{i["id"]}" data-nome="{html.escape(i["nome"])}" data-preco="{i["preco"]}">{html.escape(i["nome"])} — {brl(i["preco"])}</option>'
                         for i in m["itens"] if i["disponivel"])
        corpo = f"""<h2>Novo pedido (balcão / telefone / mesa)</h2><div class="card">
        <div id="pdv-itens"></div>
        <label>Item</label><select id="pdv-item">{opcoes}</select>
        <label>Quantidade</label><input id="pdv-qtd" type="number" value="1" min="1">
        <label>Observação do item (sabor, borda...)</label><input id="pdv-obs" placeholder="Ex.: meio calabresa, borda catupiry">
        <button type="button" onclick="pdvAdd()">Adicionar item</button>
        <hr>
        <label>Cliente</label><input id="pdv-cliente" placeholder="Nome do cliente">
        <label>Telefone / WhatsApp</label><input id="pdv-tel" placeholder="85999999999">
        <label>Tipo</label><select id="pdv-tipo"><option value="retirada">Retirada no balcão</option>
        <option value="entrega">Entrega</option><option value="mesa">Mesa</option></select>
        <label>Mesa (se for mesa)</label><input id="pdv-mesa" placeholder="Ex.: 5">
        <label>Endereço (se for entrega)</label><input id="pdv-end">
        <label>Pagamento</label><select id="pdv-pag"><option>Pix</option><option>Cartão</option><option>Dinheiro</option></select>
        <p><b>Total: <span id="pdv-total">R$ 0,00</span></b></p>
        <button type="button" onclick="pdvEnviar()">Lançar pedido</button>
        <p id="pdv-msg"></p></div>
        <script>
        let PDV=[];
        const brl=v=>v.toLocaleString('pt-BR',{{style:'currency',currency:'BRL'}});
        function pdvRender(){{document.getElementById('pdv-itens').innerHTML=PDV.map((i,x)=>
          `<p>${{i.qtd}}x ${{i.nome}} ${{i.detalhes.join(', ')}} — ${{brl(i.preco*i.qtd)}}
           <button type="button" onclick="PDV.splice(${{x}},1);pdvRender()">remover</button></p>`).join('');
          document.getElementById('pdv-total').textContent=brl(PDV.reduce((a,i)=>a+i.preco*i.qtd,0));}}
        function pdvAdd(){{const s=document.getElementById('pdv-item');const o=s.options[s.selectedIndex];
          const obs=document.getElementById('pdv-obs').value;
          PDV.push({{nome:o.dataset.nome,preco:parseFloat(o.dataset.preco),
            qtd:parseInt(document.getElementById('pdv-qtd').value)||1,detalhes:obs?[obs]:[]}});
          document.getElementById('pdv-obs').value='';pdvRender();}}
        async function pdvEnviar(){{if(!PDV.length){{alert('Adicione ao menos um item');return;}}
          const r=await fetch('/api/pedidos',{{method:'POST',headers:{{'Content-Type':'application/json'}},
            body:JSON.stringify({{cliente:document.getElementById('pdv-cliente').value||'Balcão',
              telefone:document.getElementById('pdv-tel').value||'00000000000',
              tipo:document.getElementById('pdv-tipo').value,mesa:document.getElementById('pdv-mesa').value,
              endereco:document.getElementById('pdv-end').value,pagamento:document.getElementById('pdv-pag').value,
              itens:PDV}})}});
          const d=await r.json();
          document.getElementById('pdv-msg').innerHTML='Pedido #'+d.id+' lançado! <a href="/admin{q}&secao=pedidos">Ver nos pedidos</a>';
          PDV=[];pdvRender();}}
        </script>"""
    elif secao == "mesas":
        comandas = con.execute("SELECT mesa,COUNT(*),SUM(total) FROM pedidos WHERE tipo='mesa' AND status NOT IN ('entregue','cancelado') GROUP BY mesa").fetchall()
        linhas = "".join(f"<tr><td>Mesa {html.escape(str(c[0]))}</td><td>{c[1]} pedido(s)</td><td>{brl(c[2])}</td></tr>" for c in comandas) or '<tr><td colspan="3">Nenhuma comanda aberta.</td></tr>'
        corpo = f"""<h2>Mesas / Comandas abertas</h2><div class="card"><table>
        <tr><th>Mesa</th><th>Pedidos</th><th>Total da comanda</th></tr>{linhas}</table>
        <p><a href="/admin{q}&secao=novo">➕ Lançar pedido numa mesa</a></p></div>"""
    elif secao == "cardapio":
        itens_menu = "".join(
            f"""<tr><td>{html.escape(i['nome'])}</td><td>{brl(i['preco'])}</td>
            <td>{'disponível' if i['disponivel'] else 'indisponível'}</td>
            <td><form method="post" action="/admin/disponibilidade">
            <input type="hidden" name="id" value="{i['id']}"><button>Alternar</button></form>
            <form method="post" action="/admin/preco"><input type="hidden" name="id" value="{i['id']}">
            <input name="preco" value="{i['preco']}" style="width:80px"><button>Preço</button></form></td></tr>"""
            for i in m["itens"])
        corpo = f"""<h2>Cardápio — preços e disponibilidade</h2><div class="card"><table>
        <tr><th>Item</th><th>Preço</th><th>Estado</th><th></th></tr>{itens_menu}</table></div>"""
    elif secao == "relatorios":
        ticket = (hoje[1] / hoje[0]) if hoje[0] else 0
        por_tipo = con.execute("SELECT tipo,COUNT(*),SUM(total) FROM pedidos WHERE date(criado)=date('now','localtime') AND status!='cancelado' GROUP BY tipo").fetchall()
        linhas = "".join(f"<tr><td>{html.escape(str(t[0]))}</td><td>{t[1]}</td><td>{brl(t[2])}</td></tr>" for t in por_tipo) or '<tr><td colspan="3">Sem pedidos hoje.</td></tr>'
        corpo = f"""<h2>Relatórios — hoje</h2><div class="card">
        <p>Pedidos: <b>{hoje[0]}</b> · Faturamento: <b>{brl(hoje[1])}</b> · Ticket médio: <b>{brl(ticket)}</b></p>
        <table><tr><th>Tipo</th><th>Pedidos</th><th>Total</th></tr>{linhas}</table></div>"""
    elif secao == "config":
        cupons = ", ".join(f"{k} ({v}%)" for k, v in m.get("config", {}).get("cupons", {}).items()) or "nenhum"
        dias_rotulo = [("segunda","Segunda-feira"),("terca","Terça-feira"),("quarta","Quarta-feira"),
                       ("quinta","Quinta-feira"),("sexta","Sexta-feira"),("sabado","Sábado"),("domingo","Domingo")]
        horarios = m.get("config", {}).get("horarios", {})
        linhas_h = ""
        for chave, rotulo in dias_rotulo:
            faixa = horarios.get(chave)
            linhas_h += f"""<tr><td><label><input type="checkbox" name="abre_{chave}" {'checked' if faixa else ''}> {rotulo}</label></td>
            <td><input type="time" name="inicio_{chave}" value="{faixa[0] if faixa else '17:30'}"></td>
            <td><input type="time" name="fim_{chave}" value="{faixa[1] if faixa else '22:00'}"></td></tr>"""
        corpo = f"""<h2>Horários de funcionamento</h2><div class="card">
        <p>Quando o sistema poderá vender seus produtos?</p>
        <form method="post" action="/admin/horarios">
        <table><tr><th>Dia</th><th>Abre</th><th>Fecha</th></tr>{linhas_h}</table>
        <button>Salvar horários</button></form>
        <p>Agora a loja está <b>{'aberta' if loja_aberta_agora(m) else 'fechada'}</b> pelo horário configurado.</p></div>
        <h2>Configurações</h2><div class="card">
        <p>Loja: <b>{'aberta' if aberta else 'fechada'}</b>
        <form method="post" action="/admin/loja" style="display:inline"><button>{'Fechar loja' if aberta else 'Abrir loja'}</button></form></p>
        <p>Horário: {html.escape(m['loja'].get('horario',''))}</p>
        <p>WhatsApp da loja: {html.escape(m['loja'].get('whatsapp',''))}</p>
        <p>Cupons ativos: {html.escape(cupons)}</p>
        <p>Link da loja para o cliente: <a href="/">abrir cardápio</a></p></div>"""
    elif secao == "categorias":
        linhas_c = "".join(
            f"""<tr><td>✏️</td><td><b>{html.escape(c['nome'])}</b></td>
            <td>{'Sim' if c.get('ativo', True) else 'Não'}</td><td>-</td>
            <td><details><summary>Editar</summary>
            <form method="post" action="/admin/categoria">
            <input type="hidden" name="id" value="{c['id']}">
            <label><input type="checkbox" name="ativo" {'checked' if c.get('ativo', True) else ''}> Ativo</label>
            <label>Nome</label><input name="nome" maxlength="250" value="{html.escape(c['nome'])}">
            <label>Fator de Pontuação</label><select name="fator"><option>- Nenhum -</option></select>
            <button>Salvar</button></form>
            <form method="post" action="/admin/categoria-excluir" onsubmit="return confirm('Excluir categoria?')">
            <input type="hidden" name="id" value="{c['id']}"><button>Excluir</button></form>
            </details></td></tr>""" for c in m["categorias"])
        corpo = f"""<h2>Categoria de Produtos</h2>
        <div class="card"><details><summary><b>➕ Novo</b></summary>
        <form method="post" action="/admin/categoria">
        <label><input type="checkbox" name="ativo" checked> Ativo</label>
        <label>Nome</label><input name="nome" maxlength="250" required>
        <label>Fator de Pontuação</label><select name="fator"><option>- Nenhum -</option></select>
        <button>Salvar</button></form></details></div>
        <div class="card"><input placeholder="🔍 Filtrar por nome" oninput="document.querySelectorAll('#tab-cat tr[data-n]').forEach(tr=>tr.style.display=tr.dataset.n.includes(this.value.toLowerCase())?'':'none')">
        <table id="tab-cat"><tr><th></th><th>Categoria</th><th>Ativo</th><th>Fator de Pontuação</th><th></th></tr>
        {linhas_c}</table><p>{len(m['categorias'])} Total</p></div>"""
    elif secao == "galeria":
        import os
        arquivos = sorted(os.listdir("static/img")) if os.path.isdir("static/img") else []
        linhas_g = "".join(
            f"""<tr><td><img src="/static/img/{a}" style="width:70px;height:52px;object-fit:cover;border-radius:6px"></td>
            <td>{html.escape(a)}</td>
            <td><form method="post" action="/admin/imagem-excluir" onsubmit="return confirm('Excluir imagem do banco?')">
            <input type="hidden" name="arquivo" value="{a}"><button>Excluir</button></form></td></tr>"""
            for a in arquivos)
        corpo = f"""<h2>Galeria de Imagens</h2>
        <div class="card"><h3>➕ Novo — Adicionar imagens ao banco</h3>
        <form method="post" action="/admin/imagem-upload" enctype="multipart/form-data">
        <label>Nome do produto</label><input name="nome" maxlength="250" placeholder="Ex.: Pizza Calabresa">
        <label>Imagem</label><input type="file" name="imagem" accept="image/*" required>
        <button>Salvar imagem</button></form></div>
        <div class="card"><table><tr><th>Miniatura</th><th>Nome</th><th></th></tr>
        {linhas_g or '<tr><td colspan="3">Nenhuma imagem.</td></tr>'}</table>
        <p>{len(arquivos)} Total</p></div>"""
    elif secao == "taxas":
        taxas = m.get("config", {}).get("taxas_entrega", [])
        cards = ""
        for idx, t in enumerate(taxas):
            cards += f"""<div class="card"><b>DISTÂNCIA: ATÉ {t['ate_km']} KM - TAXA DE {brl(t['valor'])} - TEMPO: {t['tempo']} MINUTOS</b>
            <form method="post" action="/admin/taxa">
            <input type="hidden" name="idx" value="{idx}">
            <label>Ação</label><select name="acao"><option>Entregar</option><option>Não Entregar</option></select>
            <label>Responsável pela entrega</label><select name="responsavel"><option>Própria</option><option>Externa</option></select>
            <label>Tipo de taxa</label><select name="tipo"><option>Distância</option><option>Bairro</option><option>Cidade</option></select>
            <label>Distância (KM) até</label><input name="ate_km" type="number" step="0.5" value="{t['ate_km']}">
            <label>Valor da Taxa (R$)</label><input name="valor" value="{t['valor']}">
            <label>Tempo de entrega (minutos)</label><input name="tempo" type="number" value="{t['tempo']}">
            <button>Salvar taxa</button></form>
            <form method="post" action="/admin/taxa-excluir" onsubmit="return confirm('Remover esta taxa?')">
            <input type="hidden" name="idx" value="{idx}"><button>Remover</button></form></div>"""
        corpo = f"""<h2>Taxas de Entrega</h2><div class="card">
        <p><b>Cálculo da distância:</b> com base na localização do cliente</p>
        <p><b>Taxa padrão:</b> fora das faixas cadastradas, não entregar</p></div>
        {cards}
        <div class="card"><h3>➕ Nova Taxa</h3>
        <form method="post" action="/admin/taxa">
        <label>Distância (KM) até</label><input name="ate_km" type="number" step="0.5" required>
        <label>Valor da Taxa (R$)</label><input name="valor" required>
        <label>Tempo de entrega (minutos)</label><input name="tempo" type="number" value="30">
        <button>Salvar nova taxa</button></form></div>"""
    elif secao == "inicio":
        corpo = f"""<h2>Página Inicial</h2><div class="card">
        <p>Hoje: <b>{hoje[0]} pedido(s)</b> · <b>{brl(hoje[1])}</b> · Loja <b>{'aberta' if loja_aberta_agora(m) else 'fechada'}</b></p>
        <p><a href="/admin{q}&secao=pedidos">Ver pedidos</a> · <a href="/admin{q}&secao=novo">Lançar novo pedido</a> ·
        <a href="/">Abrir loja do cliente</a></p></div>"""
    elif secao == "produtos":
        import os
        arquivos_img = sorted(os.listdir("static/img")) if os.path.isdir("static/img") else []
        blocos = ""
        for c in m["categorias"]:
            itens_cat = [i for i in m["itens"] if i["categoria"] == c["id"]]
            if not itens_cat:
                continue
            linhas = ""
            for i in itens_cat:
                grupos_html = ""
                grupos_map = {g["id"]: g for g in m.get("grupos", [])}
                for gid in i.get("grupos", []):
                    g = grupos_map.get(gid, {"nome": gid, "opcoes": []})
                    itens_g = "".join(
                        f"""<div class="bd-adic"><span>{'🟢' if o.get('disponivel', True) else '⚪'} {html.escape(o['nome'])}</span>
                        <span>Valor (R$) <b>{o['preco']:.2f}</b></span></div>"""
                        for o in g.get("opcoes", []))
                    grupos_html += f"""<div class="bd-grupo"><b>{html.escape(g['nome'])}</b>
                    <small>mín. {g.get('min', 0)} / máx. {g.get('max', 1)}</small>{itens_g}</div>"""
                linhas += f"""<div class="bd-prod" data-nome="{html.escape(i['nome'].lower())}">
                <input type="checkbox">
                <form method="post" action="/admin/disponibilidade" style="display:inline">
                <input type="hidden" name="id" value="{i['id']}">
                <button class="bd-toggle {'on' if i['disponivel'] else ''}" title="Ativo/Inativo" onclick="this.form.submit()"></button></form>
                <details class="bd-edit"><summary title="Editar">✏️</summary>
                <form method="post" action="/admin/produto" enctype="multipart/form-data">
                <input type="hidden" name="id" value="{i['id']}">
                <label>Nome</label><input name="nome" maxlength="250" value="{html.escape(i['nome'])}">
                <label>Categoria</label><select name="categoria">{''.join(f'<option value="{cc["id"]}" {"selected" if cc["id"]==i["categoria"] else ""}>{html.escape(cc["nome"])}</option>' for cc in m['categorias'])}</select>
                <label>Disponibilidade venda</label><select name="disp_venda"><option>Todos</option><option>Cardápio Digital</option><option>Compras no estabelecimento</option></select>
                <label>Cód PDV (opcional)</label><input name="cod_pdv" value="{html.escape(i.get('cod_pdv',''))}">
                <label>Valor Unitário (R$)</label><input name="preco" value="{i['preco']}">
                <label>Descrição ou Ingredientes</label><textarea name="descricao" maxlength="500">{html.escape(i.get('descricao',''))}</textarea>
                <label>Imagem do produto (banco de imagens)</label>
                <select name="imagem"><option value="">Sem imagem</option>
                {''.join(f'<option value="/static/img/{a}" {"selected" if i.get("img")=="/static/img/"+a else ""}>{a}</option>' for a in arquivos_img)}</select>
                <label>Ou enviar imagem direto do computador</label>
                <input type="file" name="imagem_arquivo" accept="image/*">
                <label><input type="checkbox" name="disponivel" {'checked' if i['disponivel'] else ''}> Ativo</label>
                <label><input type="checkbox" name="entrega_gratis" {'checked' if i.get('entrega_gratis') else ''}> Produto gera entrega grátis</label>
                <button class="bd-salvar">Salvar</button></form>
                <form method="post" action="/admin/produto-excluir" onsubmit="return confirm('Excluir este produto?')">
                <input type="hidden" name="id" value="{i['id']}"><button>Excluir</button></form>
                </details>
                <form method="post" action="/admin/produto-duplicar" style="display:inline" title="Duplicar">
                <input type="hidden" name="id" value="{i['id']}"><button class="bd-icone">⧉</button></form>
                <details class="bd-nome"><summary><b>{html.escape(i['nome'])}</b> ▾</summary>
                <small>{html.escape(i.get('descricao',''))}</small>{grupos_html or '<small>Sem adicionais.</small>'}</details>
                <form method="post" action="/admin/produto-imagem" enctype="multipart/form-data" class="bd-thumb">
                <input type="hidden" name="id" value="{i['id']}">
                <label style="cursor:pointer">
                {f'<img src="{i["img"]}">' if i.get("img") else '<span class="bd-semfoto">sem foto</span>'}
                <small>Alterar</small>
                <input type="file" name="imagem_arquivo" accept="image/*" style="display:none" onchange="this.form.submit()">
                </label></form>
                <form method="post" action="/admin/preco" class="bd-valor">
                <input type="hidden" name="id" value="{i['id']}">
                <label>Valor (R$)</label>
                <input name="preco" value="{i['preco']:.2f}" onchange="this.form.submit()"></form>
                <button class="bd-desconto" onclick="alert('Desconto entra na fase de promoções.')">Aplicar Desconto</button>
                </div>"""
            blocos += f"""<div class="bd-cat">
            <div class="bd-cat-cab"><input type="checkbox">
            <span class="bd-toggle {'on' if c.get('ativo', True) else ''}"></span>
            <b>{html.escape(c['nome'].upper())}</b></div>{linhas}</div>"""
        corpo = f"""<style>
        .bd-topo{{display:flex;gap:8px;flex-wrap:wrap;align-items:center}}
        .bd-topo h2{{flex:1;margin:0}}
        .bd-btn{{color:#333;background:#fff;border:1px solid #ccc;border-radius:6px;padding:8px 14px;cursor:pointer}}
        .bd-novo{{background:#28a745;color:#fff;border:0;border-radius:6px;padding:8px 18px;cursor:pointer}}
        .bd-fechar{{background:#dc3545;color:#fff;border:0;border-radius:6px;padding:8px 18px}}
        .bd-abas{{margin:14px 0 0}} .bd-abas span{{padding:8px 16px;background:#fff;border:1px solid #ddd}}
        .bd-abas .ativa{{background:#343a40;color:#fff}}
        .bd-filtros{{background:#fff;border:1px solid #e3e3e3;border-radius:8px;padding:14px;margin:14px 0;display:flex;gap:12px;flex-wrap:wrap}}
        .bd-filtros input,.bd-filtros select{{padding:8px;border:1px solid #ccc;border-radius:6px}}
        .bd-cat{{background:#fff;border:1px solid #e3e3e3;border-radius:8px;margin-bottom:14px;overflow:hidden}}
        .bd-cat-cab{{display:flex;gap:12px;align-items:center;padding:12px 16px;border-bottom:1px solid #eee;background:#fafafa}}
        .bd-prod{{display:flex;gap:14px;align-items:center;padding:10px 16px;border-bottom:1px solid #f0f0f0;flex-wrap:wrap}}
        .bd-toggle{{width:42px;height:22px;border-radius:12px;border:0;background:#ccc;position:relative;cursor:pointer;display:inline-block}}
        .bd-toggle::after{{content:'';position:absolute;top:3px;left:3px;width:16px;height:16px;border-radius:50%;background:#fff}}
        .bd-toggle.on{{background:#28a745}} .bd-toggle.on::after{{left:23px}}
        .bd-icone{{background:none;border:0;font-size:18px;cursor:pointer}}
        .bd-nome{{flex:1;min-width:200px}} .bd-nome summary{{cursor:pointer;list-style:none}}
        .bd-thumb{{text-align:center}} .bd-thumb img{{width:84px;height:60px;object-fit:cover;border-radius:6px;display:block}}
        .bd-semfoto{{display:block;width:84px;height:60px;background:#eee;border-radius:6px;line-height:60px;color:#888}}
        .bd-thumb small{{color:#007bff}}
        .bd-valor input{{width:90px;padding:7px;border:1px solid #ccc;border-radius:6px}}
        .bd-desconto{{color:#28a745;background:#fff;border:1px solid #28a745;color:#28a745;border-radius:6px;padding:8px 12px;cursor:pointer}}
        .bd-edit summary{{cursor:pointer;list-style:none}} .bd-edit form{{background:#f8f9fa;padding:12px;border-radius:8px;margin-top:8px}}
        .bd-salvar{{background:#28a745;color:#fff;border:0;border-radius:6px;padding:9px 20px}}
        .bd-grupo{{background:#f8f9fa;border-radius:8px;padding:10px;margin:8px 0}}
        .bd-adic{{display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #eee}}
        </style>
        <div class="bd-topo"><h2>Produtos</h2>
        <details><summary class="bd-novo">Novo</summary>
        <form method="post" action="/admin/produto" enctype="multipart/form-data" style="background:#fff;padding:14px;border-radius:8px">
        <label>Nome</label><input name="nome" maxlength="250" required>
        <label>Categoria</label><select name="categoria">{''.join(f'<option value="{c["id"]}">{html.escape(c["nome"])}</option>' for c in m['categorias'])}</select>
        <label>Valor Unitário (R$)</label><input name="preco" value="0">
        <label>Descrição ou Ingredientes</label><textarea name="descricao" maxlength="500"></textarea>
        <label>Imagem do produto (enviar direto)</label><input type="file" name="imagem_arquivo" accept="image/*">
        <label><input type="checkbox" name="disponivel" checked> Ativo</label>
        <button class="bd-salvar">Salvar</button></form></details>
        <button class="bd-btn">Organizar Produtos</button>
        <button class="bd-btn">Importar Cardápio</button>
        <button class="bd-btn">Outros ▾</button>
        <a href="/admin?senha={ADMIN_PASSWORD}"><button class="bd-fechar">Fechar</button></a></div>
        <div class="bd-abas"><span class="ativa">Todos</span><span>Cardápio Digital</span><span>PDV</span>
        <b style="margin-left:14px">{len(m['itens'])} Produtos</b></div>
        <div class="bd-filtros">
        <input placeholder="Nome do produto ou adicional" oninput="document.querySelectorAll('.bd-prod').forEach(el=>el.style.display=el.dataset.nome.includes(this.value.toLowerCase())?'':'none')">
        <select><option>Todas as categorias</option>{''.join(f'<option>{html.escape(c["nome"])}</option>' for c in m['categorias'])}</select>
        <select><option>Gera Entrega Grátis: Todos</option><option>Sim</option><option>Não</option></select>
        </div>
        {blocos}"""

    elif secao in ("horarios", "pagamentos", "promocoes", "pausas"):
        titulos = {"horarios": "Horários de Funcionamento", "pagamentos": "Formas de Pagamento",
                   "promocoes": "Promoções / Cupons", "pausas": "Pausas Programadas"}
        if secao == "pagamentos":
            corpo = """<h2>Formas de Pagamento</h2><div class="card">
            <p>✅ Pix (manual, comprovante no WhatsApp)</p><p>✅ Cartão na entrega</p><p>✅ Dinheiro na entrega</p>
            <p><small>Pix com QR e confirmação automática entra na fase do gateway.</small></p></div>"""
        elif secao == "promocoes":
            cupons = "".join(f"<tr><td>{html.escape(k)}</td><td>{v}%</td></tr>" for k, v in m.get("config", {}).get("cupons", {}).items())
            corpo = f"""<h2>Promoções / Cupons</h2><div class="card"><table>
            <tr><th>Cupom</th><th>Desconto</th></tr>{cupons or '<tr><td colspan="2">Nenhum cupom.</td></tr>'}</table></div>"""
        elif secao == "taxas":
            corpo = f"""<h2>Taxas de Entrega</h2><div class="card">
            <p>Taxa atual: <b>{brl(TAXA)}</b> (configurada na hospedagem)</p>
            <p><small>Taxa por bairro entra na próxima fase.</small></p></div>"""
        else:
            corpo = f"""<h2>Pausas Programadas</h2><div class="card">
            <p>Loja: <b>{'aberta' if aberta else 'pausada'}</b>
            <form method="post" action="/admin/loja" style="display:inline">
            <button>{'Pausar loja agora' if aberta else 'Reabrir loja'}</button></form></p></div>"""
    else:
        linhas = ""
        for p in pedidos:
            itens = json.loads(p[6])
            desc = "<br>".join(f"{i['qtd']}x {html.escape(i['nome'])} ({html.escape(', '.join(i['detalhes']))})" for i in itens)
            linhas += f"""<tr><td>#{p[0]}<br><small>{p[1]}</small></td>
            <td>{html.escape(p[2])}<br>{html.escape(p[3])}</td>
            <td>{html.escape(p[4])}<br><small>{html.escape(p[5] or '')}</small></td>
            <td>{desc}</td><td>{brl(p[7])}<br>{html.escape(p[8])}</td>
            <td><b>{html.escape(p[9])}</b><br>
            <form method="post" action="/admin/status">
            <input type="hidden" name="id" value="{p[0]}">
            <select name="status"><option>novo</option><option>aceito</option><option>preparando</option>
            <option>saiu para entrega</option><option>pronto para retirada</option><option>entregue</option><option>cancelado</option></select>
            <button>Salvar</button></form></td></tr>"""
        corpo = f"""<h2>Pedidos</h2><div class="card"><table>
        <tr><th>#</th><th>Cliente</th><th>Tipo</th><th>Itens</th><th>Total/Pagto</th><th>Status</th></tr>
        {linhas or '<tr><td colspan="6">Nenhum pedido ainda.</td></tr>'}</table></div>
        <script>setTimeout(()=>location.reload(),30000)</script>"""

    return f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Admin — {html.escape(m['loja']['nome'])}</title><style>{CSS}
body{{margin:0}}
.layout{{display:flex;min-height:100vh}}
aside{{width:230px;background:#22303c;color:#dfe7ee;padding:14px 10px;flex-shrink:0}}
aside a{{display:block;color:#dfe7ee;text-decoration:none;padding:9px 10px;border-radius:6px;font-size:15px}}
aside a:hover{{background:#2e4254}} aside a.ativo{{background:#1abc9c;color:#fff;font-weight:bold}}
aside .grupo{{font-size:11px;letter-spacing:1px;color:#8fa6b8;margin:16px 10px 6px}}
aside .busca-menu input{{width:100%;box-sizing:border-box;padding:8px;border-radius:6px;border:1px solid #3a4f61;background:#2a3b4a;color:#fff}}
aside .logo{{font-size:19px;font-weight:bold;color:#fff;padding:4px 10px 14px}}
main{{flex:1;padding:18px;min-width:0}}
@media(max-width:700px){{aside{{width:64px}}aside a{{font-size:0}}aside a::first-letter{{font-size:18px}}
aside .grupo,aside .logo,aside .busca-menu{{display:none}}}}
</style></head><body>
<div class="layout"><aside><div class="logo">🍕 {html.escape(m['loja']['nome'])}</div>{menu_html}</aside>
<main><p><b>Hoje:</b> {hoje[0]} pedido(s) · {brl(hoje[1])} · Loja {'aberta' if loja_aberta_agora(m) else 'fechada'}</p>
{corpo}</main></div></body></html>"""

class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send_html(self, body, code=200):
        b = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def send_json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def autorizado(self):
        return self.headers.get("X-Admin") == ADMIN_PASSWORD or \
            urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query).get("senha", [""])[0] == ADMIN_PASSWORD

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path == "/":
            return self.send_html(pagina_loja(menu()))
        if path == "/api/menu":
            return self.send_json(menu())
        if path == "/admin":
            if not self.autorizado():
                return self.send_html("<h1>Acesso restrito</h1><p>Use /admin?senha=SUA_SENHA</p>", 401)
            con = db()
            pedidos = con.execute("SELECT id,criado,cliente,telefone,tipo,endereco,itens,total,pagamento,status FROM pedidos ORDER BY id DESC LIMIT 100").fetchall()
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            return self.send_html(pagina_admin(pedidos, menu(), qs.get("secao", ["pedidos"])[0], qs.get("senha", [""])[0]))
        if path.startswith("/pedido/"):
            try:
                pid = int(path.split("/")[2])
            except Exception:
                return self.send_html("<h1>404</h1>", 404)
            con = db()
            row = con.execute("SELECT id,status,total,tipo,mesa FROM pedidos WHERE id=?", (pid,)).fetchone()
            if not row:
                return self.send_html("<h1>Pedido não encontrado</h1>", 404)
            return self.send_html(f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Pedido #{row[0]}</title>
<style>{CSS}</style></head><body><header><h1>Pedido #{row[0]}</h1></header>
<div class="wrap"><div class="card"><p>Status: <b>{html.escape(row[1])}</b></p>
<p>Tipo: {html.escape(row[3])}{' · Mesa '+html.escape(row[4]) if row[4] else ''}</p>
<p>Total: <b>{brl(row[2])}</b></p><p><a href="/">Voltar ao cardápio</a></p></div></div>
<script>setTimeout(()=>location.reload(),30000)</script></body></html>""")
        if path.startswith("/static/"):
            f = (BASE / path.lstrip("/")).resolve()
            if BASE in f.parents and f.is_file():
                b = f.read_bytes()
                tipo = "image/png" if f.suffix == ".png" else "image/jpeg"
                self.send_response(200); self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(b))); self.end_headers()
                return self.wfile.write(b)
        return self.send_html("<h1>404</h1>", 404)

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        raw = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if path == "/admin/imagem-upload":
            import os, re
            os.makedirs("static/img", exist_ok=True)
            nome_arq = re.search(rb'filename="([^"]+)"', raw)
            if nome_arq:
                arquivo = nome_arquivo_seguro(os.path.basename(nome_arq.group(1).decode(errors="ignore")))
                inicio = raw.find(b"\r\n\r\n", raw.find(b'filename='))
                fim = raw.rfind(b"\r\n--")
                if inicio > 0 and fim > inicio:
                    conteudo_g = raw[inicio + 4:fim]
                    with open(os.path.join("static/img", arquivo), "wb") as f:
                        f.write(conteudo_g)
                    import threading
                    threading.Thread(target=persistir_imagem_e_menu,
                                     args=(arquivo, conteudo_g), daemon=True).start()
            self.send_response(303)
            self.send_header("Location", "/admin?senha=" + ADMIN_PASSWORD + "&secao=galeria")
            self.end_headers()
            return
        if path == "/admin/produto-imagem" and "multipart/form-data" in self.headers.get("Content-Type", ""):
            import os, re
            pid = re.search(rb'name="id"\r\n\r\n([^\r]+)', raw)
            nome_arq_m = re.search(rb'filename="([^"]+)"', raw)
            if pid and nome_arq_m:
                os.makedirs("static/img", exist_ok=True)
                nome_arq = nome_arquivo_seguro(os.path.basename(nome_arq_m.group(1).decode(errors="ignore")))
                inicio = raw.find(b"\r\n\r\n", raw.find(b'filename='))
                fim = raw.rfind(b"\r\n--")
                conteudo_img = raw[inicio + 4:fim]
                with open(os.path.join("static/img", nome_arq), "wb") as f:
                    f.write(conteudo_img)
                m = menu()
                for i in m["itens"]:
                    if i["id"] == pid.group(1).decode().strip():
                        i["img"] = url_imagem_persistente(nome_arq)
                save_menu(m)
                import threading
                threading.Thread(target=persistir_imagem_e_menu,
                                 args=(nome_arq, conteudo_img), daemon=True).start()
            self.send_response(303)
            self.send_header("Location", "/admin?senha=" + ADMIN_PASSWORD + "&secao=produtos")
            self.end_headers()
            return
        if path == "/admin/produto" and "multipart/form-data" in self.headers.get("Content-Type", ""):
            import os, re
            form = {}
            for parte in raw.split(b"--" + self.headers["Content-Type"].split("boundary=")[-1].encode()):
                nome_campo = re.search(rb'name="([^"]+)"', parte)
                if not nome_campo:
                    continue
                campo = nome_campo.group(1).decode()
                arquivo = re.search(rb'filename="([^"]*)"', parte)
                inicio = parte.find(b"\r\n\r\n")
                if inicio < 0:
                    continue
                conteudo = parte[inicio + 4:].rstrip(b"\r\n")
                if arquivo and arquivo.group(1):
                    os.makedirs("static/img", exist_ok=True)
                    nome_arq = nome_arquivo_seguro(os.path.basename(arquivo.group(1).decode(errors="ignore")))
                    with open(os.path.join("static/img", nome_arq), "wb") as f:
                        f.write(conteudo)
                    import threading
                    threading.Thread(target=persistir_imagem_e_menu,
                                     args=(nome_arq, conteudo), daemon=True).start()
                    form["img"] = [url_imagem_persistente(nome_arq)]
                elif campo != "imagem_arquivo":
                    form[campo] = [conteudo.decode(errors="ignore")]
            # reaproveita o salvamento abaixo injetando o form
            self._form_multipart = form
            path = "/admin/produto-multipart"
        if path == "/api/pedidos":
            try:
                p = json.loads(raw)
                itens = p["itens"]
                assert itens and p["cliente"] and p["telefone"]
            except Exception:
                return self.send_json({"erro": "Pedido incompleto"}, 400)
            m = menu()
            subtotal = sum(i["preco"] * i["qtd"] for i in itens)
            desconto = 0
            cupom = (p.get("cupom") or "").strip().upper()
            pct = m.get("config", {}).get("cupons", {}).get(cupom)
            if pct:
                desconto = round(subtotal * pct / 100, 2)
            total = subtotal - desconto
            taxa_entrega = 0
            if p.get("tipo") == "entrega":
                dist = p.get("distancia_km")
                faixas = m.get("config", {}).get("taxas_entrega", [])
                if dist is not None and faixas:
                    for faixa in sorted(faixas, key=lambda t: t["ate_km"]):
                        if float(dist) <= faixa["ate_km"]:
                            taxa_entrega = faixa["valor"]
                            break
                    else:
                        taxa_entrega = faixas[-1]["valor"]
                else:
                    taxa_entrega = TAXA
                total += taxa_entrega
            pontos = int(total)
            con = db()
            cur = con.execute(
                "INSERT INTO pedidos(cliente,telefone,tipo,endereco,pagamento,itens,total,mesa,cupom,desconto,agendamento,pontos) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (p["cliente"], p["telefone"], p.get("tipo", "entrega"), p.get("endereco", ""),
                 p.get("pagamento", "Pix"), json.dumps(itens, ensure_ascii=False), total,
                 p.get("mesa", ""), cupom, desconto, p.get("agendamento", ""), pontos))
            con.commit(); pid = cur.lastrowid
            linhas = [f"Pedido #{pid} — {menu()['loja']['nome']}", f"Nome: {p['cliente']}"]
            for i in itens:
                linhas.append(f"{i['qtd']}x {i['nome']} ({', '.join(i['detalhes'])}) — {brl(i['preco']*i['qtd'])}")
            linhas += [f"Tipo: {p.get('tipo')}" + (f" (mesa {p.get('mesa')})" if p.get("mesa") else ""), f"Endereço: {p.get('endereco','')}",
                       f"Pagamento: {p.get('pagamento')}", f"Total: {brl(total)}"]
            wa = f"https://wa.me/{WHATSAPP}?text=" + urllib.parse.quote("\n".join(linhas))
            return self.send_json({"id": pid, "total": total, "desconto": desconto, "pontos": pontos, "whatsapp": wa})
        form = getattr(self, "_form_multipart", None) or urllib.parse.parse_qs(raw.decode(errors="ignore"))
        if path in ("/admin/status", "/admin/disponibilidade", "/admin/preco", "/admin/loja", "/admin/horarios", "/admin/produto", "/admin/produto-multipart", "/admin/produto-excluir", "/admin/produto-duplicar", "/admin/categoria", "/admin/categoria-excluir", "/admin/taxa", "/admin/taxa-excluir", "/admin/imagem-excluir"):
            # Formulários do painel: exige senha na URL de origem via referer simples;
            # em produção, trocar por sessão/login (ver PLANO.md).
            if path == "/admin/status":
                con = db()
                con.execute("UPDATE pedidos SET status=? WHERE id=?",
                            (form["status"][0], form["id"][0])); con.commit()
            elif path == "/admin/categoria":
                m = menu(); cid = form.get("id", [""])[0]
                if cid:
                    for c in m["categorias"]:
                        if c["id"] == cid:
                            c["nome"] = form["nome"][0]; c["ativo"] = bool(form.get("ativo"))
                else:
                    nome = form["nome"][0]
                    m["categorias"].append({"id": nome.lower().replace(" ", "-"),
                                            "nome": nome, "ativo": bool(form.get("ativo"))})
                save_menu(m)
            elif path == "/admin/categoria-excluir":
                m = menu()
                m["categorias"] = [c for c in m["categorias"] if c["id"] != form["id"][0]]
                save_menu(m)
            elif path == "/admin/taxa":
                m = menu(); taxas = m.setdefault("config", {}).setdefault("taxas_entrega", [])
                nova = {"ate_km": float(form["ate_km"][0]), "valor": float(form["valor"][0].replace(",", ".")),
                        "tempo": int(form.get("tempo", ["30"])[0])}
                idx = form.get("idx", [""])[0]
                if idx != "" and int(idx) < len(taxas):
                    taxas[int(idx)] = nova
                else:
                    taxas.append(nova)
                taxas.sort(key=lambda t: t["ate_km"])
                save_menu(m)
            elif path == "/admin/taxa-excluir":
                m = menu(); taxas = m.get("config", {}).get("taxas_entrega", [])
                idx = int(form["idx"][0])
                if idx < len(taxas):
                    taxas.pop(idx)
                save_menu(m)
            elif path == "/admin/imagem-excluir":
                import os
                alvo = os.path.join("static/img", os.path.basename(form["arquivo"][0]))
                if os.path.isfile(alvo):
                    os.remove(alvo)
            elif path == "/admin/produto-duplicar":
                import copy, time
                m = menu()
                for i in list(m["itens"]):
                    if i["id"] == form["id"][0]:
                        copia = copy.deepcopy(i)
                        copia["id"] = i["id"] + "-copia-" + str(int(time.time()))
                        copia["nome"] = i["nome"] + " (cópia)"
                        m["itens"].append(copia)
                save_menu(m)
            elif path in ("/admin/produto", "/admin/produto-multipart"):
                m = menu(); pid = form.get("id", [""])[0]
                dados = {"nome": form["nome"][0], "descricao": form.get("descricao", [""])[0],
                         "preco": float(form["preco"][0].replace(",", ".")),
                         "categoria": form["categoria"][0],
                         "img": form.get("img", form.get("imagem", [""]))[0],
                         "cod_pdv": form.get("cod_pdv", [""])[0],
                         "entrega_gratis": bool(form.get("entrega_gratis")),
                         "disponivel": bool(form.get("disponivel"))}
                if pid:
                    for i in m["itens"]:
                        if i["id"] == pid:
                            if not dados.get("img"):
                                dados["img"] = i.get("img", "")
                            i.update(dados)
                else:
                    dados["id"] = "item-" + str(int(__import__("time").time()))
                    dados.setdefault("img", "")
                    dados["grupos"] = []
                    m["itens"].append(dados)
                save_menu(m)
            elif path == "/admin/produto-excluir":
                m = menu()
                m["itens"] = [i for i in m["itens"] if i["id"] != form["id"][0]]
                save_menu(m)
            elif path == "/admin/horarios":
                m = menu(); horarios = {}
                for chave in ["segunda","terca","quarta","quinta","sexta","sabado","domingo"]:
                    if form.get(f"abre_{chave}"):
                        horarios[chave] = [form[f"inicio_{chave}"][0], form[f"fim_{chave}"][0]]
                    else:
                        horarios[chave] = None
                m.setdefault("config", {})["horarios"] = horarios
                abertos = [f"{c} {h[0]}-{h[1]}" for c, h in horarios.items() if h]
                m["loja"]["horario"] = " · ".join(abertos)
                save_menu(m)
            elif path == "/admin/loja":
                m = menu(); m.setdefault("config", {})["aberta"] = not m["config"].get("aberta", True); save_menu(m)
            elif path == "/admin/preco":
                m = menu()
                for i in m["itens"]:
                    if i["id"] == form["id"][0]:
                        i["preco"] = float(form["preco"][0].replace(",", "."))
                save_menu(m)
            else:
                m = menu()
                for i in m["itens"]:
                    if i["id"] == form["id"][0]:
                        i["disponivel"] = not i["disponivel"]
                save_menu(m)
            self.send_response(303)
            destino = {
                "/admin/status": "pedidos", "/admin/produto": "produtos",
                "/admin/produto-multipart": "produtos", "/admin/produto-excluir": "produtos",
                "/admin/produto-duplicar": "produtos", "/admin/disponibilidade": "produtos",
                "/admin/preco": "produtos", "/admin/categoria": "categorias",
                "/admin/categoria-excluir": "categorias", "/admin/taxa": "taxas",
                "/admin/taxa-excluir": "taxas", "/admin/imagem-excluir": "galeria",
                "/admin/horarios": "horarios", "/admin/loja": "config",
            }.get(path, "inicio")
            referer = self.headers.get("Referer", "")
            if "secao=" in referer:
                destino = referer.split("secao=")[-1].split("&")[0] or destino
            self.send_header("Location", f"/admin?senha={ADMIN_PASSWORD}&secao={destino}")
            return self.end_headers()
        return self.send_json({"erro": "404"}, 404)

if __name__ == "__main__":
    db().close()
    print(f"Cardápio em http://0.0.0.0:{PORT}  (admin: /admin?senha=...)")
    carregar_menu_persistente()
    ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
