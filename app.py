import os, sqlite3, secrets, json
from flask import Flask, request, jsonify, render_template_string, abort
import qrcode, io, base64
app=Flask(__name__)
KEY=os.environ.get('ADMIN_KEY','')
if not KEY: raise RuntimeError('Set ADMIN_KEY before starting')
DB=os.environ.get('DB_PATH','poll.db')
Q=[['How comfortable are you using AI as an athletic administrator?',['Just getting started','Use it occasionally','Use it regularly','Use it almost every day']],['Which area would you most like AI to help you with?',['Content creation and communications','Presentations and professional development','Coach evaluations and feedback','Planning and organization','Developing better AI prompts']],['What is your biggest obstacle when using AI?',['Knowing what to ask','Getting quality responses','Finding the right tools','Trusting the information','Finding time to learn']],['What is one task you wish AI could take off your plate tomorrow?',[]],['What is one thing you will put into practice after today?',[]]]
def db():
 c=sqlite3.connect(DB,timeout=10); c.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY, q INTEGER, opened INTEGER, revealed INTEGER)'); c.execute('INSERT OR IGNORE INTO state VALUES(1,-1,0,0)'); c.execute('CREATE TABLE IF NOT EXISTS votes(q INTEGER, voter TEXT, answer TEXT, approved INTEGER, PRIMARY KEY(q,voter))'); c.commit(); return c
@app.get('/state')
def state():
 with db() as c:
  q,o,r=c.execute('SELECT q,opened,revealed FROM state').fetchone(); rows=c.execute('SELECT answer,count(*) FROM votes WHERE q=? AND approved=1 GROUP BY answer ORDER BY count(*) DESC',(q,)).fetchall(); total=c.execute('SELECT count(*) FROM votes WHERE q=?',(q,)).fetchone()[0]
 return jsonify(q=q,opened=o,revealed=r,results=rows if r else [],total=total,questions=Q)
@app.post('/vote')
def vote():
 d=request.get_json(); voter=str(d.get('voter',''))[:80]; a=str(d.get('answer','')).strip()[:120]
 with db() as c:
  q,o,r=c.execute('SELECT q,opened,revealed FROM state').fetchone()
  if not o or q<0 or d.get('q')!=q or not voter or not a or (Q[q][1] and a not in Q[q][1]): return jsonify(error='Poll closed or invalid response'),400
  c.execute('INSERT OR IGNORE INTO votes VALUES(?,?,?,?)',(q,voter,a,int(bool(Q[q][1]))))
 return jsonify(ok=True)
def auth():
 if not secrets.compare_digest(request.headers.get('X-Admin',''),KEY): abort(403)
@app.route('/admin',methods=['GET','POST'])
def admin():
 auth()
 with db() as c:
  if request.method=='POST':
   d=request.get_json(); action=d['action']
   if action=='launch':
    q=int(d['q']); assert -1<=q<len(Q); c.execute('UPDATE state SET q=?,opened=?,revealed=1 WHERE id=1',(q,int(q>=0)))
   elif action=='close': c.execute('UPDATE state SET opened=0 WHERE id=1')
   elif action=='reveal': c.execute('UPDATE state SET revealed=1-revealed WHERE id=1')
   elif action=='approve': c.execute('UPDATE votes SET approved=1 WHERE q=? AND voter=?',(d['q'],d['voter']))
   elif action=='reset': c.execute('DELETE FROM votes'); c.execute('UPDATE state SET q=-1,opened=0,revealed=0')
  q=c.execute('SELECT q FROM state').fetchone()[0]; pending=c.execute('SELECT voter,answer FROM votes WHERE q=? AND approved=0',(q,)).fetchall()
 return jsonify(pending=pending)
@app.get('/qr')
def qr():
 url=os.environ.get('PUBLIC_URL',request.url_root).rstrip('/')+'/join'; b=io.BytesIO(); qrcode.make(url).save(b,format='PNG'); return app.response_class(b.getvalue(),mimetype='image/png')
HTML='''<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><title>AI Give & Take — Live</title><style> *{box-sizing:border-box}body{margin:0;background:#10243c;color:white;font:18px system-ui}main{max-width:1100px;margin:auto;padding:clamp(18px,4vw,60px)}header{color:#cbb778;font-weight:700;letter-spacing:2px}h1{font-size:clamp(30px,5vw,65px);line-height:1.1}button,input,textarea{font:inherit;padding:14px;border-radius:8px;border:0;margin:6px 0}button{background:#cbb778;color:#10243c;cursor:pointer;font-weight:700}button:disabled{opacity:.5}input,textarea{width:100%}.option{display:block;width:100%;text-align:left}.bar{height:24px;background:#cbb778;border-radius:5px;transition:width .3s}.track{background:#304963;border-radius:5px;margin:8px 0 24px}.qr{width:220px;max-width:40vw;border:8px solid white}.words{display:flex;flex-wrap:wrap;gap:24px;align-items:center}.muted{color:#b9c7d8}a{color:#cbb778}.layout{display:flex;gap:35px;flex-wrap:wrap;align-items:center}.panel{background:#203953;padding:20px;border-radius:12px;margin:15px 0}</style></head><body><main><header>2026 NADC · VARSITY DIVISION</header><div id="root"></div></main><script>const mode=location.pathname.slice(1)||'board', root=document.querySelector('#root');let key='',last='',sent={},draft='';let voter=localStorage.getItem('nadcVoter');if(!voter){voter=crypto.randomUUID?crypto.randomUUID():Math.random().toString(36);localStorage.setItem('nadcVoter',voter)}const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));async function cmd(action,extra={}){let r=await fetch('/admin',{method:'POST',headers:{'Content-Type':'application/json','X-Admin':key},body:JSON.stringify({action,...extra})});if(!r.ok)alert('Admin request failed');last='';tick()}async function vote(q,answer){let r=await fetch('/vote',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q,answer,voter})});if(r.ok){sent[q]=true;draft='';last='';tick()}else alert('Unable to submit. Check whether the poll is open.')}function joinLink(){return location.origin+'/join'}async function tick(){try{let s=await (await fetch('/state',{cache:'no-store'})).json(), q=s.q, item=s.questions[q];let pending=[];if(mode==='presenter'&&key){let a=await fetch('/admin',{headers:{'X-Admin':key}});if(a.ok)pending=(await a.json()).pending;else{alert('Incorrect presenter key');key=''}}let signature=JSON.stringify(mode==='join'?[q,s.opened,sent[q]]:[s,pending,key]);if(signature===last)return;last=signature;if(mode==='presenter'){root.innerHTML='<h1>Presenter controls</h1>'+(!key?'<input id="key" type="password" placeholder="Presenter key"><button id="login">Unlock</button>':'<p><a href="/board" target="_blank">Open presentation board</a> · <a href="/join" target="_blank">Open attendee page</a></p><p>Responses: '+s.total+' · '+(s.opened?'Open':'Closed')+'</p>'+s.questions.map((x,i)=>`<button class="option" data-launch="${i}">${i+1}. ${esc(x[0])}${q===i?' (active)':''}</button>`).join('')+'<button id="close">Close voting</button> <button id="reveal">Toggle results</button> <button id="lobby">Show QR lobby</button> <button id="reset">Reset all votes</button><h2>Moderation queue</h2>'+pending.map((p,i)=>`<div class="panel">${esc(p[1])} <button data-approve="${i}">Approve</button></div>`).join(''));if(!key){document.querySelector('#login').onclick=()=>{key=document.querySelector('#key').value;last='';tick()};return}document.querySelectorAll('[data-launch]').forEach(b=>b.onclick=()=>cmd('launch',{q:+b.dataset.launch}));document.querySelector('#close').onclick=()=>cmd('close');document.querySelector('#reveal').onclick=()=>cmd('reveal');document.querySelector('#lobby').onclick=()=>cmd('launch',{q:-1});document.querySelector('#reset').onclick=()=>{if(confirm('Delete all responses?')){cmd('reset')}};document.querySelectorAll('[data-approve]').forEach(b=>b.onclick=()=>cmd('approve',{q,voter:pending[+b.dataset.approve][0]}));return}if(mode==='join'){root.innerHTML='<h1>'+esc(item?item[0]:'You drive the session.')+'</h1>'+(!item||!s.opened?'<p>Waiting for the presenter to open a question…</p>':sent[q]?'<p>Response received. Stay on this page for the next question.</p>':item[1].length?item[1].map((x,i)=>`<button class="option" data-vote="${i}">${esc(x)}</button>`).join(''):'<textarea id="answer" maxlength="120" placeholder="Enter a short response"></textarea><button id="submit">Submit</button>');document.querySelectorAll('[data-vote]').forEach(b=>b.onclick=()=>vote(q,item[1][+b.dataset.vote]));let a=document.querySelector('#answer');if(a){a.value=draft;a.oninput=()=>draft=a.value;document.querySelector('#submit').onclick=()=>{if(a.value.trim())vote(q,a.value)}}return}let qr='<div class="layout"><img class="qr" src="/qr"><div><h2>Scan to participate</h2><p>'+esc(joinLink())+'</p></div></div>';root.innerHTML=!item?'<h1>YOU DRIVE THE SESSION.</h1><p>Scan. Respond. Engage.</p>'+qr:'<h1>'+esc(item[0])+'</h1><p class="muted">'+s.total+' responses · '+(s.opened?'Voting open':'Voting closed')+'</p>'+(!s.revealed?'<p>Results hidden</p>':item[1].length?item[1].map(x=>{let n=s.results.find(r=>r[0]===x)?.[1]||0,p=s.total?Math.round(n/s.total*100):0;return `<div>${esc(x)} — ${p}% (${n})</div><div class="track"><div class="bar" style="width:${p}%"></div></div>`}).join(''):'<div class="words">'+s.results.map(r=>`<span style="font-size:${Math.min(64,24+r[1]*7)}px">${esc(r[0])}</span>`).join('')+'</div>')+'<p class="muted">Join: '+esc(joinLink())+'</p>'}catch(e){if(!root.innerHTML)root.textContent='Connecting…'}}tick();setInterval(tick,1200);</script></body></html>'''
@app.get('/')
@app.get('/board')
@app.get('/join')
@app.get('/presenter')
def page(): return render_template_string(HTML)
if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.environ.get('PORT',8000)))
