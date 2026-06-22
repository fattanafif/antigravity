"""
HTML templates for Antigravity Quota Dashboard v5
Landing Page, Auth Pages, Admin Panel
"""

LANDING_HTML = """<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Antigravity AI · Smart Quota Dashboard</title>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;600;700&family=Inter:wght@400;500;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Inter',sans-serif;background:#050508;color:#e8e9f4;overflow-x:hidden}
a{color:#818cf8;text-decoration:none}
/* Star particles background */
.space-bg { position:fixed; top:0; left:0; width:100vw; height:100vh; z-index:-1; overflow:hidden; background: radial-gradient(circle at center, #0a0b16 0%, #050508 100%); }
.star { position:absolute; background:#fff; border-radius:50%; opacity:0; animation: twinkle linear infinite; }
@keyframes twinkle { 0% {opacity:0; transform:scale(0.5)} 50% {opacity:0.8; transform:scale(1)} 100% {opacity:0; transform:scale(0.5)} }
/* Orbs */
.orb { position:absolute; border-radius:50%; filter:blur(100px); opacity:0.4; z-index:-1; animation:float 20s ease-in-out infinite alternate; }
.orb-1 { width:500px; height:500px; background:#4f46e5; top:-200px; left:-100px; animation-delay:0s; }
.orb-2 { width:400px; height:400px; background:#a855f7; bottom:-100px; right:-50px; animation-delay:-5s; }
.orb-3 { width:300px; height:300px; background:#2dd4bf; top:50%; left:50%; transform:translate(-50%,-50%); animation-delay:-10s; opacity:0.1; }
@keyframes float { 0% {transform:translate(0,0)} 100% {transform:translate(50px,50px)} }

.hero{min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:40px 20px;position:relative}
.logo{font-family:'Space Grotesk',sans-serif;font-size:56px;font-weight:700;background:linear-gradient(to right,#818cf8,#c084fc,#2dd4bf);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:16px;text-shadow:0 0 40px rgba(168,85,247,0.4)}
.hero h1{font-family:'Space Grotesk',sans-serif;font-size:32px;font-weight:700;margin-bottom:16px;letter-spacing:-0.5px}
.subtitle{font-size:18px;color:#94a3b8;max-width:650px;line-height:1.7;margin-bottom:48px}
.cta{display:flex;gap:16px;flex-wrap:wrap;justify-content:center}
.btn-primary{padding:16px 36px;border-radius:12px;font-weight:600;font-size:16px;background:linear-gradient(135deg,#4f46e5,#9333ea);color:#fff;box-shadow:0 0 30px rgba(79,70,229,0.5);transition:all 0.3s;border:1px solid rgba(255,255,255,0.1)}
.btn-primary:hover{transform:translateY(-2px);box-shadow:0 0 40px rgba(147,51,234,0.7);background:linear-gradient(135deg,#4338ca,#7e22ce)}
.btn-secondary{padding:16px 36px;border-radius:12px;font-weight:600;font-size:16px;border:1px solid rgba(148,163,184,0.2);color:#f8fafc;background:rgba(15,23,42,0.6);backdrop-filter:blur(10px);transition:all 0.3s}
.btn-secondary:hover{border-color:#818cf8;background:rgba(30,41,59,0.8)}

.features{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:24px;max-width:1100px;margin:80px auto;padding:0 20px;position:relative;z-index:1}
.feat{background:rgba(15,23,42,0.4);backdrop-filter:blur(12px);border:1px solid rgba(148,163,184,0.1);border-radius:16px;padding:32px;transition:all 0.3s;box-shadow:0 4px 20px rgba(0,0,0,0.2)}
.feat:hover{border-color:rgba(129,140,248,0.5);transform:translateY(-4px);box-shadow:0 10px 30px rgba(0,0,0,0.4), inset 0 0 20px rgba(129,140,248,0.05)}
.feat h3{font-family:'Space Grotesk',sans-serif;font-size:18px;margin-bottom:12px;display:flex;align-items:center;gap:10px;color:#f8fafc}
.feat h3 svg{width:20px;height:20px;color:#818cf8}
.feat p{font-size:14px;color:#94a3b8;line-height:1.6}
.footer{text-align:center;padding:40px 20px;color:#475569;font-size:13px;border-top:1px solid rgba(148,163,184,0.1);margin-top:40px;position:relative;z-index:1}
</style></head><body>
<div class="space-bg" id="space">
  <div class="orb orb-1"></div><div class="orb orb-2"></div><div class="orb orb-3"></div>
</div>
<script>
  const space = document.getElementById('space');
  for(let i=0; i<50; i++){
    let star = document.createElement('div');
    star.className = 'star';
    star.style.width = Math.random()*3+'px';
    star.style.height = star.style.width;
    star.style.left = Math.random()*100+'vw';
    star.style.top = Math.random()*100+'vh';
    star.style.animationDuration = (Math.random()*3+2)+'s';
    star.style.animationDelay = Math.random()*5+'s';
    space.appendChild(star);
  }
</script>

<div class="hero">
  <div class="logo">⚡ ANTIGRAVITY</div>
  <h1>Beyond Smart. Infinite AI Agent Platform.</h1>
  <p class="subtitle">Experience zero limits with auto-rotating Google accounts, intelligent model fallback chains, and real-time streaming wrapped in a stunning cosmic interface.</p>
  <div class="cta">
    <a href="/auth/register" class="btn-primary">Launch Dashboard</a>
    <a href="/auth/login" class="btn-secondary">Authenticate</a>
  </div>
</div>
<div class="features">
  <div class="feat"><h3><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/></svg> Infinite Accounts</h3><p>Seamlessly multiplex dozens of Google accounts. Automatically shifts traffic to fresh accounts before hitting quota limits.</p></div>
  <div class="feat"><h3><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/></svg> Global Neural Net</h3><p>Auto-detect prompt complexity and route to optimal nodes. Switches gracefully between Flash for speed and Claude/Pro for deep reasoning.</p></div>
  <div class="feat"><h3><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg> Real-Time Telemetry</h3><p>Live progress bars, countdown timers, and per-model granular usage statistics synchronized via background workers.</p></div>
</div>
<div class="footer">Antigravity AI Agent Platform v5 · Neural network powered by Gemini & Cloudcode API</div>
</body></html>"""


AUTH_HTML = """<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{MODE}} — Antigravity AI</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<script>
  let tk = "{{TURNSTILE_KEY}}";
  const h = window.location.hostname;
  if (h === 'localhost' || h === '127.0.0.1' || h.startsWith('192.168.') || h.startsWith('10.') || h.includes('ngrok') || h.includes('trycloudflare')) {
    tk = "1x00000000000000000000AA"; // Force dummy key on local network
  }
  
  if (tk) {
    window.addEventListener('DOMContentLoaded', () => {
      const wrap = document.querySelector('.turnstile-wrap');
      if (wrap) {
        wrap.innerHTML = `<div class="cf-turnstile" data-sitekey="${tk}" data-theme="dark" data-callback="${window.location.pathname.includes('login') ? 'onTurnstileLogin' : 'onTurnstileReg'}" data-error-callback="onTurnstileError"></div>`;
        const s = document.createElement('script');
        s.src = "https://challenges.cloudflare.com/turnstile/v0/api.js";
        s.async = true; s.defer = true;
        document.head.appendChild(s);
      }
    });
  } else {
    document.write('<style>.turnstile-wrap { display: none !important; }</style>');
  }
</script>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Inter',sans-serif;background:radial-gradient(circle at 50% 50%, #0d0e1b 0%, #040508 100%);color:#e8e9f4;display:flex;align-items:center;justify-content:center;min-height:100vh;position:relative}
.card{background:rgba(255,255,255,0.015);border:1px solid rgba(255,255,255,0.06);border-radius:20px;padding:40px;width:100%;max-width:440px;box-shadow:0 20px 65px rgba(0,0,0,0.5);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);position:relative;overflow:hidden;}
.card::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(to right,#4f46e5,#9333ea,#60a5fa,#4f46e5);background-size:300% 100%;animation:gradient-pulse 8s linear infinite;opacity:0.8;}
@keyframes gradient-pulse {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
.card h1{font-size:24px;font-weight:700;margin-bottom:6px;text-align:center;text-shadow:0 0 15px rgba(255,255,255,0.1);}
.card .sub{font-size:13px;color:#7b7d96;text-align:center;margin-bottom:28px}
.field{margin-bottom:16px}
.field label{font-size:12px;font-weight:600;color:#7b7d96;margin-bottom:6px;display:block}
.field input{width:100%;padding:12px 14px;background:rgba(0,0,0,0.3);border:1px solid rgba(255,255,255,0.08);border-radius:8px;color:#e8e9f4;font-size:14px;outline:none;transition:all 0.3s cubic-bezier(0.4, 0, 0.2, 1)}
.field input:focus{border-color:#60a5fa;box-shadow:0 0 10px rgba(96,165,250,0.25);}
.field input.valid{border-color:#10b981}
.field input.invalid{border-color:#ef4444}
.btn{width:100%;padding:14px;background:linear-gradient(135deg,#4f46e5 0%,#7c3aed 100%);color:#fff;border:none;border-radius:10px;font-weight:700;font-size:15px;cursor:pointer;margin-top:8px;transition:all 0.3s cubic-bezier(0.4, 0, 0.2, 1);box-shadow:0 4px 15px rgba(79,70,229,0.3);}
.btn:hover{transform:translateY(-2px);box-shadow:0 6px 20px rgba(79,70,229,0.45);}
.btn:disabled{opacity:0.5;cursor:not-allowed;transform:none;box-shadow:none;}
.err{background:rgba(239,68,68,0.08);border:1px solid rgba(239,68,68,0.25);color:#f87171;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
.ok{background:rgba(16,185,129,0.08);border:1px solid rgba(16,185,129,0.25);color:#34d399;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
.links{text-align:center;margin-top:20px;font-size:13px;color:#7b7d96}
.links a{color:#60a5fa;font-weight:600;text-decoration:none;transition:color 0.2s;}
.links a:hover{color:#a78bfa;}
.back{position:absolute;top:20px;left:20px;color:#7b7d96;font-size:13px;font-weight:600;text-decoration:none;transition:color 0.2s;}
.back:hover{color:#fff;}
/* Password strength meter */
.pw-strength{margin-top:8px;display:none}
.pw-bar{height:4px;border-radius:2px;background:#1e1f2e;overflow:hidden;margin-bottom:4px}
.pw-fill{height:100%;border-radius:2px;transition:width 0.3s,background 0.3s}
.pw-label{font-size:10px;font-weight:600}
.pw-rules{font-size:10px;color:#7b7d96;margin-top:6px;line-height:1.6}
.pw-rules span{display:block}
.pw-rules span.pass{color:#10b981}
.pw-rules span.fail{color:#ef4444}
/* Turnstile */
.turnstile-wrap{display:flex;justify-content:center;margin:16px 0 8px}
.grid-2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.pw-input-wrap{position:relative}
.pw-toggle{position:absolute;right:14px;top:10px;cursor:pointer;color:#7b7d96;font-size:16px;user-select:none;line-height:1}
.pw-toggle:hover{color:#c5c6d8}
</style></head><body>
<a href="/" class="back">← Back</a>
<div class="card">

<!-- LOGIN FORM -->
<div id="form-login" style="display:none">
  <h1>Welcome Back</h1>
  <p class="sub">Sign in to your dashboard</p>
  <div class="err" id="login-err"></div>
  <div class="field"><label>Email or Username</label><input id="login-user" placeholder="you@example.com"></div>
  <div class="field"><label>Password</label><div class="pw-input-wrap"><input id="login-pass" type="password" placeholder="••••••••"><span class="pw-toggle" onclick="togglePw(this, 'login-pass')">👁️</span></div></div>
  <button class="btn" id="login-btn" onclick="doLogin()">Sign In</button>
  <div class="links"><a href="/auth/forgot">Forgot password?</a> · <a href="/auth/register">Create account</a></div>
</div>

<!-- REGISTER FORM -->
<div id="form-register" style="display:none">
  <h1>Create Account</h1>
  <p class="sub">Get started with Antigravity AI</p>
  <div class="err" id="reg-err"></div>
  <div class="grid-2">
    <div class="field"><label>First Name</label><input id="reg-fname" placeholder="John"></div>
    <div class="field"><label>Last Name</label><input id="reg-lname" placeholder="Doe"></div>
  </div>
  <div class="field"><label>Username</label><input id="reg-user" placeholder="johndoe" oninput="validateRegUser(this)"><div class="pw-rules" id="user-rules"><span id="user-rule" class="fail">5-15 characters, letters/numbers/underscore</span></div></div>
  <div class="field"><label>Email</label><input id="reg-email" type="email" placeholder="you@example.com" oninput="validateRegEmail(this)"></div>
  <div class="field">
    <label>Password</label>
    <div class="pw-input-wrap">
      <input id="reg-pass" type="password" placeholder="Min 8 chars, Aa1!" oninput="checkPwStrength(this.value); validateConfirm()">
      <span class="pw-toggle" onclick="togglePw(this, 'reg-pass')">👁️</span>
    </div>
    <div class="pw-strength" id="pw-strength">
      <div class="pw-bar"><div class="pw-fill" id="pw-fill"></div></div>
      <div class="pw-label" id="pw-label"></div>
      <div class="pw-rules" id="pw-rules" style="display:grid;grid-template-columns:1fr 1fr;gap:4px">
        <span id="rule-len" class="fail">✗ Min 8 chars</span>
        <span id="rule-upper" class="fail">✗ Uppercase</span>
        <span id="rule-lower" class="fail">✗ Lowercase</span>
        <span id="rule-num" class="fail">✗ Number</span>
        <span id="rule-sym" class="fail">✗ Symbol (!@#...)</span>
      </div>
    </div>
  </div>
  <div class="field">
    <label>Confirm Password</label>
    <div class="pw-input-wrap">
      <input id="reg-pass2" type="password" placeholder="Re-enter password" oninput="validateConfirm()">
      <span class="pw-toggle" onclick="togglePw(this, 'reg-pass2')">👁️</span>
    </div>
  </div>
  <div class="turnstile-wrap"></div>
  <button class="btn" id="reg-btn" onclick="doRegister()" disabled>Sign Up</button>
  <div class="links">Already have an account? <a href="/auth/login">Sign in</a></div>
</div>

<!-- FORGOT FORM -->
<div id="form-forgot" style="display:none">
  <h1>Forgot Password</h1>
  <p class="sub">Enter your email to receive a reset link</p>
  <div class="err" id="forgot-err"></div>
  <div class="ok" id="forgot-ok"></div>
  <div class="field"><label>Email</label><input id="forgot-email" placeholder="you@example.com"></div>
  <button class="btn" onclick="doForgot()">Send Reset Link</button>
  <div class="links"><a href="/auth/login">Back to sign in</a></div>
</div>

</div>
<script>
const mode = '{{MODE}}';
document.getElementById('form-'+mode).style.display='block';
document.querySelectorAll('input').forEach(el=>{el.addEventListener('keydown',e=>{if(e.key==='Enter'){const btn=el.closest('[id^=form]').querySelector('.btn');if(btn)btn.click();}})});

let turnstileLoginToken = '';
let turnstileRegToken = '';
function onTurnstileLogin(t){ turnstileLoginToken=t; }
function onTurnstileReg(t){ turnstileRegToken=t; }
function onTurnstileError(){
  console.warn("Turnstile error caught. Bypassing...");
  turnstileLoginToken="bypass";
  turnstileRegToken="bypass";
  document.querySelectorAll('.turnstile-wrap').forEach(el => {
    el.innerHTML = '<div style="color:#22c55e;text-align:center;font-size:13px;padding:10px;border:1px solid #22c55e;border-radius:8px;">✅ Turnstile bypassed for development</div>';
    el.style.display = 'block';
  });
}

function showErr(id,msg){const el=document.getElementById(id);el.textContent=msg;el.style.display='block';}

function togglePw(btn, id){
  const el = document.getElementById(id);
  if(el.type === 'password'){ el.type = 'text'; btn.style.color='#818cf8'; }
  else { el.type = 'password'; btn.style.color='#7b7d96'; }
}

let isPwGood = false;
let isPwMatch = false;

function evaluateRegForm(){
  const btn = document.getElementById('reg-btn');
  if(isPwGood && isPwMatch) btn.disabled = false;
  else btn.disabled = true;
}

// Password strength meter
function checkPwStrength(v){
  document.getElementById('pw-strength').style.display='block';
  const len=v.length>=8, upper=/[A-Z]/.test(v), lower=/[a-z]/.test(v), num=/[0-9]/.test(v), sym=/[^A-Za-z0-9]/.test(v);
  const el=id=>document.getElementById(id);
  el('rule-len').className=len?'pass':'fail'; el('rule-len').textContent=(len?'✓':'✗')+' Min 8 chars';
  el('rule-upper').className=upper?'pass':'fail'; el('rule-upper').textContent=(upper?'✓':'✗')+' Uppercase';
  el('rule-lower').className=lower?'pass':'fail'; el('rule-lower').textContent=(lower?'✓':'✗')+' Lowercase';
  el('rule-num').className=num?'pass':'fail'; el('rule-num').textContent=(num?'✓':'✗')+' Number';
  el('rule-sym').className=sym?'pass':'fail'; el('rule-sym').textContent=(sym?'✓':'✗')+' Symbol (!@#)';
  const score=[len,upper,lower,num,sym].filter(Boolean).length;
  const fill=el('pw-fill'), label=el('pw-label');
  const colors=['#ef4444','#ef4444','#eab308','#22c55e','#10b981'];
  const labels=['Weak','Weak','Medium','Good','Very Good'];
  fill.style.width=(score*20)+'%'; fill.style.background=colors[score-1]||'#ef4444';
  label.textContent=labels[score-1]||'Weak'; label.style.color=colors[score-1]||'#ef4444';
  isPwGood = (score >= 4);
  evaluateRegForm();
}
function validateRegUser(el){
  const v=el.value; const ok=/^[a-zA-Z0-9_]{5,15}$/.test(v);
  el.className=v?ok?'valid':'invalid':'';
  document.getElementById('user-rule').className=ok?'pass':'fail';
}
function validateRegEmail(el){
  const v=el.value; const ok=/^[^@]+@[^@]+\\.[^@]+$/.test(v);
  el.className=v?ok?'valid':'invalid':'';
}
function validateConfirm(){
  const p1=document.getElementById('reg-pass').value;
  const p2=document.getElementById('reg-pass2');
  p2.className=p2.value?(p1===p2.value?'valid':'invalid'):'';
  isPwMatch = (p2.value && p1===p2.value);
  evaluateRegForm();
}

async function doLogin(){
  const el=document.getElementById('login-err');el.style.display='none';
  const r=await fetch('/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
    login:document.getElementById('login-user').value,
    password:document.getElementById('login-pass').value
  })});
  const d=await r.json();
  if(d.ok){location.href=d.redirect}else{showErr('login-err',d.error);}
}
async function doRegister(){
  const el=document.getElementById('reg-err');el.style.display='none';
  const r=await fetch('/auth/register',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
    first_name:document.getElementById('reg-fname').value,
    last_name:document.getElementById('reg-lname').value,
    username:document.getElementById('reg-user').value,
    email:document.getElementById('reg-email').value,
    password:document.getElementById('reg-pass').value,
    confirm_password:document.getElementById('reg-pass2').value,
    turnstile:turnstileRegToken
  })});
  const d=await r.json();
  if(d.ok){location.href=d.redirect}else{showErr('reg-err',d.error); if(typeof turnstile!=='undefined') turnstile.reset();}
}
async function doForgot(){
  const el=document.getElementById('forgot-err');el.style.display='none';
  const ok=document.getElementById('forgot-ok');ok.style.display='none';
  const r=await fetch('/auth/forgot',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
    email:document.getElementById('forgot-email').value
  })});
  const d=await r.json();
  if(d.ok){ok.innerHTML=d.message+(d.dev_url?'<br><a href="'+d.dev_url+'" style="color:#818cf8;word-break:break-all">'+d.dev_url+'</a>':'');ok.style.display='block'}
  else{showErr('forgot-err',d.error)}
}
</script>
</body></html>"""


RESET_HTML = """<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Reset Password — Antigravity AI</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Inter',sans-serif;background:radial-gradient(circle at 50% 50%, #0d0e1b 0%, #040508 100%);color:#e8e9f4;display:flex;align-items:center;justify-content:center;min-height:100vh;position:relative}
.card{background:rgba(255,255,255,0.015);border:1px solid rgba(255,255,255,0.06);border-radius:20px;padding:40px;width:100%;max-width:440px;box-shadow:0 20px 65px rgba(0,0,0,0.5);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);position:relative;overflow:hidden;}
.card::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(to right,#4f46e5,#9333ea,#60a5fa,#4f46e5);background-size:300% 100%;animation:gradient-pulse 8s linear infinite;opacity:0.8;}
@keyframes gradient-pulse {
    0% { background-position: 0% 50%; }
    50% { background-position: 100% 50%; }
    100% { background-position: 0% 50%; }
}
.card h1{font-size:24px;font-weight:700;margin-bottom:6px;text-align:center;text-shadow:0 0 15px rgba(255,255,255,0.1);}
.card .sub{font-size:13px;color:#7b7d96;text-align:center;margin-bottom:28px}
.field{margin-bottom:16px}
.field label{font-size:12px;font-weight:600;color:#7b7d96;margin-bottom:6px;display:block}
.field input{width:100%;padding:12px 14px;background:rgba(0,0,0,0.3);border:1px solid rgba(255,255,255,0.08);border-radius:8px;color:#e8e9f4;font-size:14px;outline:none;transition:all 0.3s cubic-bezier(0.4, 0, 0.2, 1)}
.field input:focus{border-color:#60a5fa;box-shadow:0 0 10px rgba(96,165,250,0.25);}
.btn{width:100%;padding:14px;background:linear-gradient(135deg,#4f46e5 0%,#7c3aed 100%);color:#fff;border:none;border-radius:10px;font-weight:700;font-size:15px;cursor:pointer;margin-top:8px;transition:all 0.3s cubic-bezier(0.4, 0, 0.2, 1);box-shadow:0 4px 15px rgba(79,70,229,0.3);}
.btn:hover{transform:translateY(-2px);box-shadow:0 6px 20px rgba(79,70,229,0.45);}
.err{background:rgba(239,68,68,0.08);border:1px solid rgba(239,68,68,0.25);color:#f87171;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
.ok{background:rgba(16,185,129,0.08);border:1px solid rgba(16,185,129,0.25);color:#34d399;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
.links{text-align:center;margin-top:20px;font-size:13px;color:#7b7d96}
.links a{color:#60a5fa;font-weight:600;text-decoration:none;transition:color 0.2s;}
.links a:hover{color:#a78bfa;}
.pw-strength{margin-top:8px;display:none}
.pw-bar{height:4px;border-radius:2px;background:#1e1f2e;overflow:hidden;margin-bottom:4px}
.pw-fill{height:100%;border-radius:2px;transition:width 0.3s,background 0.3s}
.pw-label{font-size:10px;font-weight:600}
.pw-rules{font-size:10px;color:#7b7d96;margin-top:6px;line-height:1.6}
.pw-rules span{display:block}
.pw-rules span.pass{color:#10b981}
.pw-rules span.fail{color:#ef4444}
.pw-input-wrap{position:relative}
.pw-toggle{position:absolute;right:14px;top:10px;cursor:pointer;color:#7b7d96;font-size:16px;user-select:none;line-height:1}
.pw-toggle:hover{color:#c5c6d8}
</style></head><body>
<div class="card">
  <h1>Set New Password</h1>
  <p class="sub">Choose a strong password for your account</p>
  <div class="err" id="reset-err"></div>
  <div class="ok" id="reset-ok"></div>
  <div class="field">
    <label>New Password</label>
    <div class="pw-input-wrap">
      <input id="reset-pass" type="password" placeholder="Min 8 chars, Aa1" oninput="checkPw(this.value)">
      <span class="pw-toggle" onclick="togglePw(this, 'reset-pass')">👁️</span>
    </div>
    <div class="pw-strength" id="pw-strength">
      <div class="pw-bar"><div class="pw-fill" id="pw-fill"></div></div>
      <div class="pw-label" id="pw-label"></div>
      <div class="pw-rules" style="display:grid;grid-template-columns:1fr 1fr;gap:4px">
        <span id="rule-len" class="fail">✗ Min 8 characters</span>
        <span id="rule-upper" class="fail">✗ Uppercase letter</span>
        <span id="rule-lower" class="fail">✗ Lowercase letter</span>
        <span id="rule-num" class="fail">✗ Number</span>
      </div>
    </div>
  </div>
  <div class="field">
    <label>Confirm Password</label>
    <div class="pw-input-wrap">
      <input id="reset-pass2" type="password" placeholder="Re-enter password">
      <span class="pw-toggle" onclick="togglePw(this, 'reset-pass2')">👁️</span>
    </div>
  </div>
  <button class="btn" onclick="doReset()">Reset Password</button>
  <div class="links"><a href="/auth/login">Back to sign in</a></div>
</div>
<script>
const resetToken='{{TOKEN}}';
function togglePw(btn, id){
  const el = document.getElementById(id);
  if(el.type === 'password'){ el.type = 'text'; btn.style.color='#60a5fa'; }
  else { el.type = 'password'; btn.style.color='#7b7d96'; }
}
function checkPw(v){
  document.getElementById('pw-strength').style.display='block';
  const len=v.length>=8,up=/[A-Z]/.test(v),lo=/[a-z]/.test(v),nm=/[0-9]/.test(v);
  const el=id=>document.getElementById(id);
  el('rule-len').className=len?'pass':'fail'; el('rule-len').textContent=(len?'✓':'✗')+' Min 8 characters';
  el('rule-upper').className=up?'pass':'fail'; el('rule-upper').textContent=(up?'✓':'✗')+' Uppercase letter';
  el('rule-lower').className=lo?'pass':'fail'; el('rule-lower').textContent=(lo?'✓':'✗')+' Lowercase letter';
  el('rule-num').className=nm?'pass':'fail'; el('rule-num').textContent=(nm?'✓':'✗')+' Number';
  const score=[len,up,lo,nm].filter(Boolean).length;
  const fill=el('pw-fill'),label=el('pw-label');
  const colors=['#ef4444','#f97316','#eab308','#10b981'];
  const labels=['Weak','Fair','Good','Strong'];
  fill.style.width=(score*25)+'%'; fill.style.background=colors[score-1]||'#ef4444';
  label.textContent=labels[score-1]||''; label.style.color=colors[score-1]||'#ef4444';
}
async function doReset(){
  document.getElementById('reset-err').style.display='none';
  document.getElementById('reset-ok').style.display='none';
  const r=await fetch('/auth/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
    token:resetToken,
    password:document.getElementById('reset-pass').value,
    confirm_password:document.getElementById('reset-pass2').value
  })});
  const d=await r.json();
  if(d.ok){
    document.getElementById('reset-ok').textContent=d.message;
    document.getElementById('reset-ok').style.display='block';
    if(d.redirect) setTimeout(()=>location.href=d.redirect, 2000);
  } else {
    document.getElementById('reset-err').textContent=d.error;
    document.getElementById('reset-err').style.display='block';
  }
}
</script>
</body></html>"""

VERIFY_HTML = """<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Verify Email — Antigravity AI</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Inter',sans-serif;background:#0c0d12;color:#e8e9f4;display:flex;align-items:center;justify-content:center;min-height:100vh}
.card{background:#14151f;border:1px solid #1e1f2e;border-radius:16px;padding:40px;width:100%;max-width:440px;box-shadow:0 20px 60px rgba(0,0,0,0.4)}
.card h1{font-size:24px;font-weight:700;margin-bottom:6px;text-align:center}
.card .sub{font-size:13px;color:#7b7d96;text-align:center;margin-bottom:28px}
.field{margin-bottom:16px}
.field input{width:100%;padding:12px 14px;background:#1a1b2e;border:1px solid #2a2b3d;border-radius:8px;color:#e8e9f4;font-size:24px;letter-spacing:8px;text-align:center;outline:none;transition:border-color 0.2s;font-family:monospace}
.field input:focus{border-color:#818cf8}
.btn{width:100%;padding:14px;background:linear-gradient(135deg,#6366f1,#8b5cf6);color:#fff;border:none;border-radius:10px;font-weight:700;font-size:15px;cursor:pointer;margin-top:8px;transition:transform 0.1s}
.btn:hover{transform:translateY(-1px)}
.btn-resend{background:transparent;border:1px solid #2a2b3d;color:#c5c6d8;margin-top:12px}
.err{background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);color:#f87171;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
.ok{background:rgba(34,197,94,0.1);border:1px solid rgba(34,197,94,0.3);color:#4ade80;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
</style></head><body>
<div class="card">
  <h1>Check Your Email</h1>
  <p class="sub">We sent a 6-digit code to <strong>{{EMAIL}}</strong></p>
  <div class="err" id="verify-err"></div>
  <div class="ok" id="verify-ok"></div>
  <div class="field">
    <input id="verify-otp" type="text" maxlength="6" placeholder="------" autocomplete="off" autofocus>
  </div>
  <button class="btn" onclick="doVerify()">Verify Code</button>
  <button class="btn btn-resend" onclick="doResend()">Resend Code</button>
</div>
<script>
const email='{{EMAIL}}';
document.getElementById('verify-otp').addEventListener('keydown', e => {
  if (e.key === 'Enter') doVerify();
});
async function doVerify(){
  const err=document.getElementById('verify-err'), ok=document.getElementById('verify-ok');
  err.style.display='none'; ok.style.display='none';
  const r=await fetch('/auth/verify',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
    email: email,
    otp: document.getElementById('verify-otp').value
  })});
  const d=await r.json();
  if(d.ok){
    ok.textContent=d.message; ok.style.display='block';
    setTimeout(()=>location.href=d.redirect, 1500);
  } else {
    err.textContent=d.error; err.style.display='block';
  }
}
async function doResend(){
  const err=document.getElementById('verify-err'), ok=document.getElementById('verify-ok');
  err.style.display='none'; ok.style.display='none';
  const r=await fetch('/auth/resend_otp',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({email: email})});
  const d=await r.json();
  if(d.ok){
    ok.textContent=d.message; ok.style.display='block';
  } else {
    err.textContent=d.error; err.style.display='block';
  }
}
</script>
</body></html>"""


ADMIN_HTML = '''<!DOCTYPE html><html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Admin Panel - Tans AI</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<!-- Chart.js for System Health Graph -->
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Inter',sans-serif;background:#050508;color:#e8e9f4;min-height:100vh;overflow-x:hidden;display:flex}

/* Sidebar Layout */
.sidebar{width:260px;background:rgba(255,255,255,0.02);border-right:1px solid rgba(255,255,255,0.06);display:flex;flex-direction:column;padding:24px 16px;backdrop-filter:blur(10px);z-index:10;}
.sidebar h1{font-size:20px;font-weight:700;display:flex;align-items:center;gap:10px;background:linear-gradient(135deg,#60a5fa,#c084fc);-webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:32px;padding-left:8px;}
.nav-item{display:flex;align-items:center;gap:12px;padding:12px 16px;border-radius:10px;color:#94a3b8;font-size:14px;font-weight:600;cursor:pointer;transition:all 0.3s;margin-bottom:8px;}
.nav-item:hover{background:rgba(255,255,255,0.05);color:#fff;}
.nav-item.active{background:linear-gradient(135deg, rgba(99,102,241,0.15) 0%, rgba(139,92,246,0.15) 100%);color:#a78bfa;border:1px solid rgba(139,92,246,0.3);box-shadow:inset 0 0 10px rgba(139,92,246,0.1);}

.main-content{flex:1;padding:32px 40px;height:100vh;overflow-y:auto;}
.header-actions{display:flex;justify-content:flex-end;margin-bottom:24px;}
.header-actions a{color:#94a3b8;font-size:13px;font-weight:600;padding:10px 20px;border:1px solid rgba(255,255,255,0.08);border-radius:10px;text-decoration:none;transition:all 0.3s;background:rgba(255,255,255,0.03);margin-left:12px;}
.header-actions a:hover{border-color:#60a5fa;color:#60a5fa;background:rgba(96,165,250,0.08);}

/* Sections */
.view-section{display:none;animation:fadeIn 0.3s ease;}
.view-section.active{display:block;}
@keyframes fadeIn { from{opacity:0;transform:translateY(10px)} to{opacity:1;transform:translateY(0)} }

.panel{background:rgba(255,255,255,0.015);border:1px solid rgba(255,255,255,0.06);border-radius:20px;padding:24px;box-shadow:0 20px 40px rgba(0,0,0,0.4);position:relative;overflow:hidden;backdrop-filter:blur(20px);margin-bottom:24px;}
.panel::before{content:'';position:absolute;top:0;left:0;right:0;height:3px;background:linear-gradient(to right,#4f46e5,#9333ea,#60a5fa,#4f46e5);background-size:300% 100%;animation:gradient-pulse 8s linear infinite;opacity:0.8;}
@keyframes gradient-pulse { 0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%} }
.panel h2{font-size:18px;font-weight:700;margin-bottom:20px;color:#fff;}

/* Buttons */
button{padding:8px 16px;border-radius:8px;font-weight:600;font-size:13px;cursor:pointer;transition:all 0.3s;outline:none;}
button.btn-primary{background:linear-gradient(135deg,#4f46e5,#7c3aed);color:#fff;border:none;box-shadow:0 4px 15px rgba(79,70,229,0.3);}
button.btn-primary:hover{background:linear-gradient(135deg,#5a52ff,#8b5cf6);transform:translateY(-2px);box-shadow:0 6px 20px rgba(79,70,229,0.45);}
button.btn-primary:disabled{opacity:0.5;cursor:not-allowed;transform:none;}
button.btn-danger{background:rgba(239,68,68,0.08);color:#f87171;border:1px solid rgba(239,68,68,0.25);}
button.btn-danger:hover{background:#ef4444;color:#fff;transform:translateY(-2px);}
button.btn-outline{background:transparent;color:#e8e9f4;border:1px solid rgba(255,255,255,0.15);}
button.btn-outline:hover{border-color:#94a3b8;background:rgba(255,255,255,0.05);transform:translateY(-2px);}

/* Table */
table{width:100%;border-collapse:collapse;font-size:13px;text-align:left;}
th{color:#94a3b8;font-weight:600;padding:12px 10px;border-bottom:1px solid rgba(255,255,255,0.08);text-transform:uppercase;font-size:11px;}
td{padding:14px 10px;border-bottom:1px solid rgba(255,255,255,0.03);color:#e8e9f4;}
.badge{display:inline-block;padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;text-transform:capitalize;}
.badge.admin{background:rgba(167,139,250,0.1);color:#c084fc;border:1px solid rgba(167,139,250,0.25);}
.badge.user{background:rgba(59,130,246,0.1);color:#60a5fa;border:1px solid rgba(59,130,246,0.25);}

/* Inputs & Modals */
.modal{display:none;position:fixed;z-index:1000;left:0;top:0;width:100%;height:100%;background:rgba(0,0,0,0.7);backdrop-filter:blur(8px);align-items:center;justify-content:center;}
.modal-content{background:#0c0d16;padding:24px;border-radius:20px;border:1px solid rgba(255,255,255,0.08);box-shadow:0 20px 50px rgba(0,0,0,0.6);width:100%;max-width:480px;position:relative;}
input,select{padding:10px 14px;background:rgba(0,0,0,0.3);border:1px solid rgba(255,255,255,0.08);border-radius:8px;color:#fff;font-size:13px;outline:none;width:100%;transition:all 0.3s;}
input:focus,select:focus{border-color:#60a5fa;box-shadow:0 0 10px rgba(96,165,250,0.25);}
label{display:block;font-size:11px;margin-bottom:4px;color:#94a3b8;font-weight:600;}

/* Password Strength */
.pw-wrap{position:relative;}
.pw-toggle{position:absolute;right:14px;top:8px;cursor:pointer;color:#7b7d96;font-size:16px;}
.pw-toggle:hover{color:#c5c6d8;}
.pw-bar{height:4px;border-radius:2px;background:#1e1f2e;margin-top:6px;overflow:hidden;}
.pw-fill{height:100%;width:0%;transition:width 0.3s, background 0.3s;}
.pw-labels{display:flex;justify-content:space-between;margin-top:4px;font-size:10px;color:#7b7d96;}

/* Grid Layout for Accounts */
.accounts-grid{display:grid;grid-template-columns:repeat(3, 1fr);gap:16px;max-height:calc(100vh - 200px);overflow-y:auto;padding-right:8px;}
@media(max-width:1400px){ .accounts-grid{grid-template-columns:repeat(2, 1fr);} }
@media(max-width:900px){ .accounts-grid{grid-template-columns:1fr;} }

/* Health Monitor */
.health-grid{display:grid;grid-template-columns:repeat(4, 1fr);gap:20px;margin-bottom:24px;}
.health-card{background:rgba(255,255,255,0.02);border:1px solid rgba(255,255,255,0.05);border-radius:14px;padding:20px;display:flex;flex-direction:column;gap:12px;}
.health-val{font-size:28px;font-weight:700;color:#fff;}
.progress-bg{height:6px;background:rgba(0,0,0,0.4);border-radius:3px;overflow:hidden;width:100%;border:1px solid rgba(255,255,255,0.03);}
/* Toast Container */
.toast-container{position:fixed;bottom:20px;right:20px;z-index:9999;display:flex;flex-direction:column;gap:10px;}
.toast{background:rgba(12,13,22,0.95);border:1px solid rgba(239,68,68,0.3);color:#f8fafc;padding:16px 20px;border-radius:12px;box-shadow:0 10px 30px rgba(0,0,0,0.5);backdrop-filter:blur(10px);font-size:13px;display:flex;flex-direction:column;gap:2px;animation:slideIn 0.3s ease;max-width:380px;}
@keyframes slideIn{from{transform:translateX(100%);opacity:0}to{transform:translateX(0);opacity:1}}
.toast.success{border-color:rgba(16,185,129,0.3);}
.toast-title{font-weight:700;margin-bottom:2px;}
.toast-body{color:#94a3b8;font-size:12px;line-height:1.4;}
.toast-btn{background:none;border:none;color:#60a5fa;font-weight:600;font-size:11px;cursor:pointer;padding:0;margin-top:6px;text-transform:uppercase;display:block;}
</style></head><body>

<!-- SIDEBAR -->
<div class="sidebar">
  <h1>🛡️ Tans-AI Admin</h1>
  <div class="nav-item active" onclick="switchView('health', this)">🖥️ System Health Monitor</div>
  <div class="nav-item" onclick="switchView('users', this)">👥 Management User</div>
  <div class="nav-item" onclick="switchView('accounts', this)">🤖 Connected API Accounts</div>
  <div class="nav-item" onclick="switchView('tunnel', this)">🌐 CloudFlare Tunnel</div>
</div>

<!-- MAIN CONTENT -->
<div class="main-content">
  <div class="header-actions">
    <a href="/dashboard">← Back to Dashboard</a>
    <a href="/auth/logout">Logout</a>
  </div>

  <!-- VIEW 1: SYSTEM HEALTH -->
  <div id="view-health" class="view-section active">
    <div class="panel">
      <h2>🖥️ System Health Monitor</h2>
      <div class="health-grid" id="health-grid">
        <div class="health-card">
          <label class="health-label" style="color:#94a3b8;font-size:11px;font-weight:600;text-transform:uppercase;">CPU Usage (<span id="h-cpu-model" style="text-transform:none">...</span>)</label>
          <div class="health-val" id="h-cpu-val">--%</div>
          <div class="progress-bg"><div class="progress-fill" id="h-cpu-bar" style="width:0%;background:#4f46e5"></div></div>
        </div>
        <div class="health-card">
          <label class="health-label" style="color:#94a3b8;font-size:11px;font-weight:600;text-transform:uppercase;">RAM Usage</label>
          <div class="health-val" id="h-ram-val">--%</div>
          <div class="progress-bg"><div class="progress-fill" id="h-ram-bar" style="width:0%;background:#9333ea"></div></div>
          <div style="font-size:11px;color:#94a3b8;margin-top:4px;" id="h-ram-sub">-- GB / -- GB</div>
        </div>
        <div class="health-card">
          <label class="health-label" style="color:#94a3b8;font-size:11px;font-weight:600;text-transform:uppercase;">Disk Storage</label>
          <div class="health-val" id="h-disk-val">--%</div>
          <div class="progress-bg"><div class="progress-fill" id="h-disk-bar" style="width:0%;background:#22c55e"></div></div>
          <div style="font-size:11px;color:#94a3b8;margin-top:4px;" id="h-disk-sub">-- GB / -- GB</div>
        </div>
        <div class="health-card">
          <label class="health-label" style="color:#94a3b8;font-size:11px;font-weight:600;text-transform:uppercase;">Uptime</label>
          <div class="health-val" id="h-uptime" style="color:#22c55e">--h --m</div>
          <div style="font-size:11px;color:#94a3b8;margin-top:4px;">Since last boot</div>
        </div>
      </div>
      
      <!-- Graph Canvas -->
      <div style="background:rgba(0,0,0,0.2);border:1px solid rgba(255,255,255,0.05);border-radius:12px;padding:16px;margin-top:-10px;height:240px;position:relative;">
        <h3 style="font-size:14px;font-weight:600;color:#cbd5e1;margin-bottom:10px;">Real-time Resource Usage</h3>
        <div style="position:relative;height:170px;width:100%;">
          <canvas id="healthChart"></canvas>
        </div>
      </div>
    </div>
  </div>

  <!-- VIEW 2: MANAGEMENT USER -->
  <div id="view-users" class="view-section">
    <div class="panel">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;">
        <h2>👥 Management User</h2>
        <button class="btn-primary" onclick="openUserModal()">+ Add User</button>
      </div>
      <div style="overflow-x:auto;">
        <table>
          <thead><tr><th>ID</th><th>Name</th><th>Username</th><th>Email</th><th>Tier</th><th>Quota</th><th>Role</th><th>Verified</th><th>Actions</th></tr></thead>
          <tbody id="users-tbody"><tr><td colspan="9" style="text-align:center;color:#94a3b8;">Loading...</td></tr></tbody>
        </table>
      </div>
    </div>
  </div>

  <!-- VIEW 3: API ACCOUNTS -->
  <div id="view-accounts" class="view-section">
    <div class="panel">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:20px;flex-wrap:wrap;gap:12px;">
        <h2>🤖 Connected API Accounts</h2>
        <div style="display:flex;gap:8px;">
          <button class="btn-outline" onclick="startOAuth()">+ Add Account (OAuth)</button>
          <button class="btn-outline" onclick="refreshAccounts(this)">↻ Refresh Active Session</button>
          <button class="btn-danger" onclick="clearAllAccounts()">🗑 Clear</button>
        </div>
      </div>
      <!-- Accounts Grid -->
      <div id="accounts-info" class="accounts-grid">
        Loading accounts...
      </div>
    </div>
  </div>

  <!-- VIEW 4: CLOUDFLARE TUNNEL -->
  <div id="view-tunnel" class="view-section">
    <div class="panel">
      <h2>🌐 CloudFlare Tunnel Setup</h2>
      <p style="font-size:13px;color:#94a3b8;margin-bottom:20px;">Configure permanent subdomains or secure dedicated tunnels with Cloudflare Tunnel (cloudflared).</p>
      
      <div id="tunnel-status" style="background:rgba(0,0,0,0.2);padding:16px;border-radius:12px;border:1px solid rgba(255,255,255,0.05);margin-bottom:24px;">
        <div style="display:flex;justify-content:space-between;padding-bottom:12px;border-bottom:1px dashed rgba(255,255,255,0.1);font-size:13px">
            <span style="color:#94a3b8;">Status</span><span id="t-status" style="font-weight:700;">Checking...</span>
        </div>
        <div style="display:flex;justify-content:space-between;padding:12px 0;border-bottom:1px dashed rgba(255,255,255,0.1);font-size:13px">
            <span style="color:#94a3b8;">Type</span><span id="t-type" style="font-weight:600">—</span>
        </div>
        <div style="display:flex;justify-content:space-between;padding-top:12px;font-size:13px">
            <span style="color:#94a3b8;">Public URL</span><span id="t-url" style="font-family:monospace;color:#60a5fa;">—</span>
        </div>
      </div>
      
      <div style="display:flex;flex-direction:column;gap:12px;max-width:600px;">
        <div>
          <label>Cloudflare Tunnel Token (optional)</label>
          <input id="t-token" type="text" placeholder="eyJh...">
        </div>
        <div>
          <label>Custom URL</label>
          <input id="t-custom-url" type="text" placeholder="e.g. app.domain.com">
        </div>
        <div style="display:flex;gap:12px;margin-top:8px;">
          <button id="t-start-btn" class="btn-primary" onclick="startTunnel()">🚀 Start Tunnel</button>
          <button id="t-stop-btn" class="btn-danger" onclick="stopTunnel()" style="display:none;">■ Stop Tunnel</button>
        </div>
      </div>

      <div style="margin-top:24px;">
        <label>Tunnel Logs</label>
        <div id="t-log" style="background:#0a0a0f;border:1px solid rgba(255,255,255,0.05);border-radius:8px;padding:12px;font-family:monospace;font-size:11px;color:#a7f3d0;max-height:200px;overflow-y:auto;display:none;white-space:pre-wrap;box-shadow:inset 0 0 10px rgba(0,0,0,0.5);"></div>
      </div>
    </div>
  </div>
</div> <!-- /main-content -->

<!-- MODAL: ADD/EDIT USER -->
<div id="user-modal" class="modal">
  <div class="modal-content">
    <h2 id="user-modal-title" style="margin-bottom:20px;color:#fff;">Add User</h2>
    <input type="hidden" id="user-id">
    
    <div style="display:flex;gap:12px;margin-bottom:12px;">
      <div style="flex:1"><label>First Name</label><input type="text" id="user-fname"></div>
      <div style="flex:1"><label>Last Name</label><input type="text" id="user-lname"></div>
    </div>
    
    <div style="display:flex;gap:12px;margin-bottom:12px;">
      <div style="flex:1"><label>Username</label><input type="text" id="user-username"></div>
      <div style="flex:1"><label>Email</label><input type="email" id="user-email"></div>
    </div>
    
    <div style="display:flex;gap:12px;margin-bottom:12px;">
      <div style="flex:1">
        <label>Tier</label>
        <select id="user-tier">
          <option value="Free">Free</option><option value="Pro">Pro</option><option value="VIP">VIP</option>
        </select>
      </div>
      <div style="flex:1">
        <label>Role</label>
        <select id="user-role">
          <option value="user">User</option><option value="admin">Admin</option>
        </select>
      </div>
      <div style="flex:1">
        <label>Verified</label>
        <select id="user-verified">
          <option value="1">Yes</option><option value="0">No</option>
        </select>
      </div>
    </div>
    
    <div style="margin-bottom:24px;">
      <label>Password <span style="font-size:10px;color:#64748b;font-weight:400;">(Min 5, Max 12, uppercase, lowercase, numbers)</span></label>
      <div class="pw-wrap">
        <input type="password" id="user-password" maxlength="12" placeholder="Leave blank to keep current" oninput="checkAdminPwStrength(this.value)">
        <span class="pw-toggle" onclick="togglePw(this, 'user-password')">👁️</span>
      </div>
      <div class="pw-bar"><div class="pw-fill" id="admin-pw-fill"></div></div>
      <div class="pw-labels">
        <span id="admin-pw-req" style="color:#ef4444">Requirements missing</span>
        <span id="admin-pw-label" style="font-weight:600"></span>
      </div>
    </div>
    
    <div style="display:flex;justify-content:flex-end;gap:12px;">
      <button onclick="closeUserModal()" class="btn-outline">Cancel</button>
      <button id="user-save-btn" onclick="saveUser()" class="btn-primary">Save User</button>
    </div>
  </div>
</div> <!-- Close #user-modal -->
<div class="toast-container" id="admin-toast-container"></div>

<script>
// --- HTML ESCAPE HELPER ---
function escapeHtml(str) {
  if (typeof str !== 'string') return str === null || str === undefined ? '' : String(str);
  return str.replace(/[&<>"']/g, function(m) {
    switch (m) {
      case '&': return '&amp;';
      case '<': return '&lt;';
      case '>': return '&gt;';
      case '"': return '&quot;';
      case "'": return '&#039;';
      default: return m;
    }
  });
}

// --- TOAST LOGIC ---
function showAdminToast(title, body, isSuccess = false, debugInfo = null) {
  const container = document.getElementById('admin-toast-container') || (() => {
    const c = document.createElement('div');
    c.className = 'toast-container';
    c.id = 'admin-toast-container';
    document.body.appendChild(c);
    return c;
  })();
  
  const t = document.createElement('div');
  t.className = 'toast' + (isSuccess ? ' success' : '');
  
  let debugBtn = '';
  if (debugInfo) {
    const escDebug = encodeURIComponent(JSON.stringify(debugInfo, null, 2));
    debugBtn = `<button class="toast-btn" onclick="alert(decodeURIComponent('${escDebug}'))">View Debug Info</button>`;
  }
  
  t.innerHTML = `
    <div class="toast-title">${title}</div>
    <div class="toast-body">${body}</div>
    ${debugBtn}
  `;
  
  container.appendChild(t);
  setTimeout(() => {
    t.style.opacity = '0';
    t.style.transition = 'opacity 0.5s ease';
    setTimeout(() => t.remove(), 500);
  }, 8000);
}

// --- AUTO REFRESH STATE ---
let _autoRefreshStatus = {};
let _lastAutoRefresh = 0;
let _autoRefreshInFlight = false;

async function autoRefreshConnectedAccounts() {
  if (_autoRefreshInFlight) return;
  const now = Date.now();
  if (now - _lastAutoRefresh < 60000) return; // 60 seconds cooldown
  
  _autoRefreshInFlight = true;
  try {
    const rAccts = await fetch('/api/session/list');
    const accounts = await rAccts.json();
    
    const activeAccounts = accounts.filter(a => 
      a.enabled !== false && a.enabled !== 'false' && a.enabled !== 'False' &&
      a.healthy !== false && a.healthy !== 'false' && a.healthy !== 'False' &&
      a.mode === 'oauth'
    );
    
    if (activeAccounts.length === 0) {
      _autoRefreshInFlight = false;
      return;
    }
    
    _lastAutoRefresh = now;
    
    activeAccounts.forEach(a => _autoRefreshStatus[a.id] = 'refreshing');
    loadAccounts(); // re-render UI to show "Refreshing session..."
    
    await Promise.allSettled(activeAccounts.map(async (account) => {
      try {
        const r = await fetch('/api/session/refresh?id=' + account.id, {method:'POST'});
        if (r.ok) {
          const d = await r.json();
          if (!d.success && !d.ok) {
            _autoRefreshStatus[account.id] = 'error';
          } else {
            _autoRefreshStatus[account.id] = 'connected';
          }
        } else {
          _autoRefreshStatus[account.id] = 'error';
        }
      } catch(e) {
        _autoRefreshStatus[account.id] = 'error';
      }
    }));
    
    loadAccounts(); // re-render UI to show updated statuses
  } catch(e) {
    console.error('Auto refresh failed', e);
  } finally {
    _autoRefreshInFlight = false;
  }
}

// --- TUNNEL LOGIC ---
let _tunnelPollInterval = null;
let _tunnelPollIntervalDuration = 5000;

async function fetchTunnelStatusRealtime() {
  try {
    const r = await fetch('/api/cloudflare-tunnel/status');
    const d = await r.json();
    const st = document.getElementById('t-status');
    const logs = document.getElementById('t-log');
    
    if (d.tokenMasked && !document.getElementById('t-token').value) {
      document.getElementById('t-token').value = d.tokenMasked;
    }
    if (d.customUrl && !document.getElementById('t-custom-url').value) {
      document.getElementById('t-custom-url').value = d.customUrl;
    }

    if(d.connected){
      st.innerText = d.status || 'Connected & Secured';
      st.style.color = '#22c55e';
      document.getElementById('t-type').innerText = d.type || 'dedicated Token';
      document.getElementById('t-url').innerHTML = d.publicUrl ? `<a href="${d.publicUrl}" target="_blank" style="color:#60a5fa;text-decoration:underline;">${d.publicUrl}</a>` : 'Waiting for URL...';
      document.getElementById('t-start-btn').style.display='none';
      document.getElementById('t-stop-btn').style.display='inline-block';
      
      if (_tunnelPollInterval && _tunnelPollIntervalDuration !== 30000 && document.getElementById('view-tunnel').classList.contains('active')) {
         clearInterval(_tunnelPollInterval);
         _tunnelPollInterval = setInterval(fetchTunnelStatusRealtime, 30000);
         _tunnelPollIntervalDuration = 30000;
      }
    } else {
      st.innerText = d.status || 'Disconnected';
      st.style.color = d.status === 'Starting' ? '#fbbf24' : '#ef4444';
      document.getElementById('t-type').innerText = d.type || '—';
      document.getElementById('t-url').innerText = d.publicUrl || '—';
      document.getElementById('t-start-btn').style.display='inline-block';
      document.getElementById('t-start-btn').innerText = d.status === 'Starting' ? '⏳ Starting...' : '🚀 Start Tunnel';
      document.getElementById('t-stop-btn').style.display='none';
      
      if(d.error && d.status !== 'Starting'){
         document.getElementById('t-type').innerText = d.error;
         document.getElementById('t-type').style.color = '#ef4444';
      } else {
         document.getElementById('t-type').style.color = '#94a3b8';
      }
      
      if (_tunnelPollInterval && _tunnelPollIntervalDuration !== 5000 && document.getElementById('view-tunnel').classList.contains('active')) {
         clearInterval(_tunnelPollInterval);
         _tunnelPollInterval = setInterval(fetchTunnelStatusRealtime, 5000);
         _tunnelPollIntervalDuration = 5000;
      }
    }

    if(d.logs && d.logs.length > 0) {
      logs.style.display = 'block';
      logs.innerHTML = d.logs.join('<br>');
      logs.scrollTop = logs.scrollHeight;
    }
  } catch(e){
    console.error(e);
  }
}

function startTunnelPolling() {
  stopTunnelPolling();
  fetchTunnelStatusRealtime();
  _tunnelPollIntervalDuration = 5000;
  _tunnelPollInterval = setInterval(fetchTunnelStatusRealtime, 5000);
}

function stopTunnelPolling() {
  if (_tunnelPollInterval) {
    clearInterval(_tunnelPollInterval);
    _tunnelPollInterval = null;
  }
}

// --- SIDEBAR LOGIC ---
function switchView(viewId, el) {
  try {
    document.querySelectorAll('.view-section').forEach(sec => sec.classList.remove('active'));
    const target = document.getElementById('view-' + viewId);
    if(target) target.classList.add('active');
    
    document.querySelectorAll('.sidebar .nav-item').forEach(nav => nav.classList.remove('active'));
    if(el) el.classList.add('active');
    
    if (viewId === 'accounts') {
      try { autoRefreshConnectedAccounts(); } catch(e) { console.warn('autoRefresh error', e); }
    }
    
    if (viewId === 'tunnel') {
      try {
        document.getElementById('t-status').innerText = 'Checking...';
        document.getElementById('t-status').style.color = '#94a3b8';
        startTunnelPolling();
      } catch(e) { console.warn('tunnel poll error', e); }
    } else {
      try { stopTunnelPolling(); } catch(e) {}
    }
  } catch(e) {
    console.error('switchView error:', e);
  }
}

// --- PASSWORD STRENGTH LOGIC ---
function togglePw(btn, id){
  const el = document.getElementById(id);
  if(el.type === 'password'){ el.type = 'text'; btn.style.color='#60a5fa'; }
  else { el.type = 'password'; btn.style.color='#7b7d96'; }
}

let isAdminPwValid = true; // True initially so editing without changing pw works
function checkAdminPwStrength(v) {
  const saveBtn = document.getElementById('user-save-btn');
  if (!v) {
    // Empty means keeping current password
    document.getElementById('admin-pw-fill').style.width = '0%';
    document.getElementById('admin-pw-req').textContent = '';
    document.getElementById('admin-pw-label').textContent = '';
    isAdminPwValid = true;
    saveBtn.disabled = false;
    return;
  }
  
  const len = v.length >= 5 && v.length <= 12;
  const upper = /[A-Z]/.test(v);
  const lower = /[a-z]/.test(v);
  const num = /[0-9]/.test(v);
  
  const rulesMet = len && upper && lower && num;
  const score = [v.length>=8, upper, lower, num].filter(Boolean).length; // Calculate visual score
  
  const fill = document.getElementById('admin-pw-fill');
  const label = document.getElementById('admin-pw-label');
  const req = document.getElementById('admin-pw-req');
  
  if(!rulesMet) {
    req.textContent = "Needs: 5-12 chars, upper, lower, num";
    req.style.color = "#ef4444";
    fill.style.width = "33%";
    fill.style.background = "#ef4444";
    label.textContent = "Weak";
    label.style.color = "#ef4444";
    isAdminPwValid = false;
    saveBtn.disabled = true;
  } else {
    req.textContent = "Requirements met ✓";
    req.style.color = "#10b981";
    isAdminPwValid = true;
    saveBtn.disabled = false;
    
    if (score === 4 && v.length >= 8) {
      fill.style.width = "100%";
      fill.style.background = "#10b981"; // Excellent
      label.textContent = "Excellent";
      label.style.color = "#10b981";
    } else {
      fill.style.width = "66%";
      fill.style.background = "#eab308"; // Good
      label.textContent = "Good";
      label.style.color = "#eab308";
    }
  }
}

// Override openUserModal to reset validation
const _origOpenUserModal = window.openUserModal;
window.openUserModal = function(id) {
  if(_origOpenUserModal) _origOpenUserModal(id);
  checkAdminPwStrength(''); // reset visual state
};

// --- CHART.JS LOGIC ---
let healthChart = null;
const maxDataPoints = 30; // 15s interval = ~7.5 mins history
const chartData = {
  labels: Array(maxDataPoints).fill(''),
  datasets: [
    { label: 'CPU Usage %', data: Array(maxDataPoints).fill(0), borderColor: '#4f46e5', backgroundColor: 'rgba(79,70,229,0.1)', fill: true, tension: 0.4 },
    { label: 'RAM Usage %', data: Array(maxDataPoints).fill(0), borderColor: '#9333ea', backgroundColor: 'rgba(147,51,234,0.1)', fill: true, tension: 0.4 }
  ]
};

function initChart() {
  try {
    if (typeof Chart === 'undefined') { console.warn('Chart.js not loaded'); return; }
    const el = document.getElementById('healthChart');
    if (!el) return;
    const ctx = el.getContext('2d');
    healthChart = new Chart(ctx, {
      type: 'line',
      data: chartData,
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 0 },
        scales: {
          y: { min: 0, max: 100, grid: { color: 'rgba(255,255,255,0.05)' }, ticks: { color: '#94a3b8' } },
          x: { grid: { display: false }, ticks: { display: false } }
        },
        plugins: { legend: { labels: { color: '#e8e9f4' } } }
      }
    });
  } catch(e) { console.warn('Chart init failed:', e); }
}

function updateChart(cpu, ram) {
  if(!healthChart) initChart();
  chartData.datasets[0].data.shift();
  chartData.datasets[0].data.push(cpu);
  chartData.datasets[1].data.shift();
  chartData.datasets[1].data.push(ram);
  healthChart.update();
}

// --- KEEP EXISTING ADMIN LOGIC (Tunnel, API, User Fetching) ---
async function loadAdmin() {
  try {
    const r = await fetch('/api/admin/health');
    const d = await r.json();
    document.getElementById('h-cpu-val').innerText = d.cpu + '%';
    document.getElementById('h-cpu-bar').style.width = d.cpu + '%';
    document.getElementById('h-cpu-model').innerText = d.cpu_model || 'Unknown';
    document.getElementById('h-ram-val').innerText = d.ram.percent + '%';
    document.getElementById('h-ram-bar').style.width = d.ram.percent + '%';
    document.getElementById('h-ram-sub').innerText = d.ram.used_gb + ' GB / ' + d.ram.total_gb + ' GB';
    document.getElementById('h-disk-val').innerText = d.disk.percent + '%';
    document.getElementById('h-disk-bar').style.width = d.disk.percent + '%';
    document.getElementById('h-disk-sub').innerText = d.disk.used_gb + ' GB / ' + d.disk.total_gb + ' GB';
    document.getElementById('h-uptime').innerText = d.uptime;
    
    // Update chart
    try { updateChart(d.cpu, d.ram.percent); } catch(ce) { console.warn('Chart update failed:', ce); }
  } catch(e){ console.warn('Health fetch failed:', e); }

  try { fetchTunnelStatusRealtime(); } catch(e) { console.warn('Tunnel status failed:', e); }

  try { loadUsers(); } catch(e) { console.warn('loadUsers failed:', e); }
  try { loadAccounts(); } catch(e) { console.warn('loadAccounts failed:', e); }
}

async function loadUsers() {
  try {
    const r = await fetch('/api/admin/users');
    const d = await r.json();
    let h = '';
    d.forEach(u => {
      let b1 = u.role === 'admin' ? 'admin' : 'user';
      let b2 = u.verified ? '<span style="color:#10b981">Yes</span>' : '<span style="color:#ef4444">No</span>';
      
      let tier = u.tier || 'Free';
      let quotaLimit = 1000;
      if (tier === 'Pro') quotaLimit = 10000;
      if (tier === 'VIP') quotaLimit = 100000;
      
      let fullName = ((u.first_name || '') + ' ' + (u.last_name || '')).trim();
      if (!fullName) fullName = '-';

      h += `<tr>
        <td>${u.id}</td>
        <td style="font-weight:600;color:#fff;">${escapeHtml(fullName)}</td>
        <td>${escapeHtml(u.username)}</td>
        <td>${escapeHtml(u.email)}</td>
        <td><span class="badge" style="background:rgba(255,255,255,0.1);color:#fff;">${escapeHtml(tier)}</span></td>
        <td>${u.quota_usage || 0} / ${quotaLimit}</td>
        <td><span class="badge ${b1}">${escapeHtml(u.role)}</span></td>
        <td>${b2}</td>
        <td>
          <button onclick="openUserModal('${u.id}')" style="background:rgba(96,165,250,0.1);color:#60a5fa;border:1px solid rgba(96,165,250,0.2);padding:4px 8px;font-size:11px;">Edit</button>
          <button onclick="deleteUser('${u.id}')" style="background:rgba(239,68,68,0.1);color:#f87171;border:1px solid rgba(239,68,68,0.2);padding:4px 8px;font-size:11px;margin-left:4px;">Delete</button>
        </td>
      </tr>`;
    });
    document.getElementById('users-tbody').innerHTML = h;
  } catch(e) {}
}

async function deleteUser(id){ if(confirm('Delete user?')){ await fetch('/api/admin/users/' + id, {method:'DELETE'}); loadAdmin(); } }
async function startTunnel(){ 
  document.getElementById('t-start-btn').innerText = '⏳ Starting...';
  document.getElementById('t-start-btn').style.pointerEvents = 'none';
  document.getElementById('t-status').innerText = 'Starting';
  document.getElementById('t-status').style.color = '#fbbf24';
  await fetch('/api/admin/tunnel/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({token:document.getElementById('t-token').value,custom_url:document.getElementById('t-custom-url').value})}); 
  startTunnelPolling(); 
  document.getElementById('t-start-btn').style.pointerEvents = 'auto';
}
async function stopTunnel(){ await fetch('/api/admin/tunnel/stop',{method:'POST'}); startTunnelPolling(); }

let _editUid = null;
function openUserModal(id) {
  _editUid = id;
  const m = document.getElementById('user-modal');
  if(!id) {
    document.getElementById('user-modal-title').innerText = 'Add User';
    document.querySelectorAll('#user-modal input').forEach(i=>i.value='');
    document.getElementById('user-tier').value='Free';
    document.getElementById('user-role').value='user';
    document.getElementById('user-verified').value='1';
  } else {
    document.getElementById('user-modal-title').innerText = 'Edit User';
    fetch('/api/admin/users').then(r=>r.json()).then(d=>{
      const u = d.find(x=>x.id==id);
      if(u) {
        document.getElementById('user-fname').value = u.first_name||'';
        document.getElementById('user-lname').value = u.last_name||'';
        document.getElementById('user-username').value = u.username;
        document.getElementById('user-email').value = u.email;
        document.getElementById('user-tier').value = u.tier||'Free';
        document.getElementById('user-role').value = u.role||'user';
        document.getElementById('user-verified').value = u.verified ? '1' : '0';
        document.getElementById('user-password').value = '';
      }
    });
  }
  m.style.display = 'flex';
  checkAdminPwStrength(''); // reset validation state
}
function closeUserModal() { document.getElementById('user-modal').style.display = 'none'; }
async function saveUser() {
  const payload = {
    first_name: document.getElementById('user-fname').value,
    last_name: document.getElementById('user-lname').value,
    username: document.getElementById('user-username').value,
    email: document.getElementById('user-email').value,
    tier: document.getElementById('user-tier').value,
    role: document.getElementById('user-role').value,
    verified: document.getElementById('user-verified').value === '1' ? 1 : 0,
    password: document.getElementById('user-password').value
  };
  
  if (_editUid) {
    await fetch('/api/admin/users/' + _editUid, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
  } else {
    await fetch('/api/admin/users', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload)
    });
  }
  
  closeUserModal();
  loadAdmin();
}

async function loadAccounts() {
  try {
    const rAccts = await fetch('/api/session/list');
    const accts = await rAccts.json();
    const isHealthy = (a) => a.healthy !== false && a.healthy !== 'false' && a.healthy !== 'False';
    const isEnabled = (a) => a.enabled !== false && a.enabled !== 'false' && a.enabled !== 'False';
    document.getElementById('accounts-info').innerHTML = accts.length ? accts.map(a => {
      const h = isHealthy(a);
      const en = isEnabled(a);
      const toggleBg = en ? '#22c55e' : '#6b7280';
      const togglePos = en ? 'right:2px' : 'left:2px';
      let statusDot = h ? '#22c55e' : '#ef4444';
      let statusText = h ? 'Connected' : 'Disconnected';
      let statusInfoHtml = '';

      if (_autoRefreshStatus[a.id] === 'refreshing') {
          statusDot = '#eab308';
          statusText = 'Refreshing session...';
      } else if (_autoRefreshStatus[a.id] === 'connected') {
          statusDot = '#22c55e';
          statusText = 'Connected';
      } else if (_autoRefreshStatus[a.id] === 'error') {
          statusDot = '#ef4444';
          statusText = 'Refresh failed';
          statusInfoHtml = '<div style="font-size:10px; color:#f87171; margin-top:2px;" title="Session expired, please reconnect this account.">Session expired, please reconnect this account.</div>';
      } else if (_autoRefreshStatus[a.id] === 'expired') {
          statusDot = '#ef4444';
          statusText = 'Expired';
          statusInfoHtml = '<div style="font-size:10px; color:#f87171; margin-top:2px;" title="Session expired, please reconnect this account.">Session expired, please reconnect this account.</div>';
      }
      
      return `<div style="background:linear-gradient(135deg,#1a1b1e 0%,#1e2024 100%);border:1px solid rgba(255,255,255,0.07);border-radius:14px;transition:border-color .2s;${en?'':'opacity:0.5;'}" onmouseover="this.style.borderColor='rgba(99,102,241,0.3)'" onmouseout="this.style.borderColor='rgba(255,255,255,0.07)'">
        <div style="padding:16px 20px;display:flex;justify-content:space-between;align-items:center;background:rgba(255,255,255,0.02);border-bottom:1px solid rgba(255,255,255,0.05);">
          <div style="display:flex;align-items:center;gap:12px;">
            <div style="width:38px;height:38px;border-radius:10px;background:linear-gradient(135deg,#4f46e5,#06b6d4);display:flex;align-items:center;justify-content:center;flex-shrink:0;">
              <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 100 100" fill="none"><path d="M50 15 L15 85 Q 25 85 30 75 L50 35 L70 75 Q 75 85 85 85 Z" fill="#fff"/></svg>
            </div>
            <div style="overflow:hidden;">
              <div style="font-weight:600;font-size:14px;color:#f1f5f9;line-height:1.2;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:160px;" title="${escapeHtml(a.email||a.folder)}">${escapeHtml(a.email||a.folder)}</div>
              <div style="display:flex;align-items:center;gap:5px;margin-top:3px;">
                <span style="width:6px;height:6px;border-radius:50%;background:${statusDot};display:inline-block;box-shadow:0 0 4px ${statusDot};"></span>
                <span style="font-size:11px;color:${statusDot};font-weight:500;">${statusText}</span>
              </div>
              ${statusInfoHtml}
            </div>
          </div>
          <div style="display:flex;align-items:center;gap:8px;">
            <button onclick="refreshSingleAccount('${a.id}', this)" title="Refresh Token" style="padding:0;width:30px;height:30px;min-width:30px;border-radius:8px;background:rgba(99,102,241,0.1);border:1px solid rgba(99,102,241,0.2);color:#818cf8;cursor:pointer;display:flex;align-items:center;justify-content:center;transition:all .2s;"><svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/></svg></button>
            <button onclick="deleteAccount('${a.id}')" title="Delete Account" style="padding:0;width:30px;height:30px;min-width:30px;border-radius:8px;background:rgba(239,68,68,0.08);border:1px solid rgba(239,68,68,0.15);color:#f87171;cursor:pointer;display:flex;align-items:center;justify-content:center;transition:all .2s;"><svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg></button>
            <div onclick="toggleAccountEnabled('${a.id}', ${en})" title="${en?'Disable':'Enable'} Account" style="width:38px;height:21px;background:${toggleBg};border-radius:11px;position:relative;cursor:pointer;flex-shrink:0;"><div style="width:17px;height:17px;background:#fff;border-radius:50%;position:absolute;top:1px;${togglePos};transition:all .3s;"></div></div>
          </div>
        </div>
        <div style="padding:14px 20px;">
          <div style="font-size:10px;font-weight:600;color:#475569;letter-spacing:0.08em;text-transform:uppercase;margin-bottom:10px;">Quota Usage</div>
          ${renderModelQuotaHtml(a)}
        </div>
      </div>`;
    }).join('') : '<div style="grid-column:1/-1;padding:32px;background:rgba(0,0,0,0.2);border-radius:12px;text-align:center;color:#94a3b8;">No connected API accounts found.</div>';
  } catch (e) {}
}

function renderModelQuotaHtml(a) {
  const MODEL_DISPLAY_NAMES = {
      'gemini-3.5-flash-low':     'Gemini 3.5 Flash (Medium)',
      'gemini-3-flash-agent':     'Gemini 3.5 Flash (High)',
      'gemini-3.1-pro-low':       'Gemini 3.1 Pro (Low)',
      'gemini-3.1-pro-high':      'Gemini 3.1 Pro (High)',
      'claude-sonnet-4-6':        'Claude Sonnet 4.6 (Thinking)',
      'claude-opus-4-6-thinking': 'Claude Opus 4.6 (Thinking)',
      'gpt-oss-120b-medium':      'GPT-OSS 120B (Medium)'
  };
  let html = '<div style="display:flex; flex-direction:column; gap:16px;">';
  if (a.quotas && Object.keys(a.quotas).length > 0) {
      Object.entries(a.quotas).forEach(([mKey, q]) => {
          const displayName = MODEL_DISPLAY_NAMES[mKey] || mKey;
          const lim = parseInt(q.limit_requests || 1000);
          const rem = parseInt(q.remaining_requests || 0);
          const pct = Math.min(100, Math.max(0, Math.round((rem / lim) * 100)));
          const isExhausted = pct === 0;
          const color = pct >= 80 ? '#10b981' : pct >= 40 ? '#f59e0b' : pct > 0 ? '#ef4444' : '#7f1d1d';
          const textColors = pct >= 80 ? '#10b981' : pct >= 40 ? '#f59e0b' : '#ef4444';
          const initialCountdownText = q.reset_requests ? formatRefreshCountdown(q.reset_requests) : '';

          // Segmented Progress Bar (10 segments)
          let segmentedBarHtml = '';
          const numSegments = 10;
          const activeSegments = Math.round(pct / 10);
          for (let idx = 0; idx < numSegments; idx++) {
              const isActive = idx < activeSegments;
              const segBg = isExhausted ? 'rgba(239, 68, 68, 0.08)' : (isActive ? color : 'rgba(255,255,255,0.05)');
              segmentedBarHtml += `<div style="flex:1;height:100%;background:${segBg};border-radius:1px;transition:background 0.3s;"></div>`;
          }

          const pctLabel = isExhausted ? 'Exhausted' : `${pct}%`;
          const used = lim - rem;
          const usageChange = used > 0 ? `<span style="font-size:9px;color:#f87171;margin-left:3px;font-weight:600;">(-${used})</span>` : '';

          html += `<div style="display:flex;flex-direction:column;gap:5px;">
              <!-- Row 1: Model Name & Countdown -->
              <div style="display:flex;justify-content:space-between;font-size:11px;align-items:center;">
                  <span style="font-weight:600;color:#e2e8f0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:170px;" title="${displayName}">${displayName}</span>
                  <span style="color:#94a3b8;font-size:11px;" data-reset-at="${q.reset_requests || ''}">${initialCountdownText}</span>
              </div>
              <!-- Row 2: Segmented Progress Bar -->
              <div style="display:flex;gap:3px;height:6px;align-items:center;background:rgba(0,0,0,0.15);padding:1px;border-radius:3px;border:1px solid rgba(255,255,255,0.02);">
                  ${segmentedBarHtml}
              </div>
              <!-- Row 3: Usage Numbers & Percentage -->
              <div style="display:flex;justify-content:space-between;font-size:10px;font-weight:500;">
                  <span style="color:#64748b;">${isExhausted ? '<span style="color:#f87171;font-weight:600;">Quota exhausted</span>' : `Remaining: ${rem}/${lim}${usageChange}`}</span>
                  <span style="font-weight:700;color:${textColors};">${pctLabel}</span>
              </div>
          </div>`;
      });
  } else {
      html += `<div style="font-size:11px;color:#94a3b8;">No quota data available.</div>`;
  }
  html += '</div>';
  return html;
}

// OAuth and Account Actions
async function startOAuth(){
  const w = window.open('about:blank', 'ag_oauth', 'width=520,height=640,menubar=no,toolbar=no,location=yes');
  if(w) w.document.write('<div style="font-family:sans-serif;padding:20px;background:#050508;color:#fff;">Loading Google Login...</div>');
  try {
    const r=await fetch('/api/oauth/start',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
    const d=await r.json();
    if(d.error){ alert(d.error); if(w) w.close(); return; }
    if(w) w.location.href = d.url;
  } catch(e){ if(w) w.close(); }
}
async function refreshAccounts(btn){
  const origText = btn.innerText;
  btn.innerText = 'Refreshing...';
  btn.disabled = true;
  try {
    const r = await fetch('/api/session/refresh_all',{method:'POST'});
    if (!r.ok) {
      let errText = 'Unknown Error';
      let debugInfo = { endpoint: '/api/session/refresh_all', status: r.status, origin: window.location.origin, referer: window.location.href };
      try {
        const d = await r.json();
        errText = d.error || errText;
      } catch(e) {
        errText = await r.text().catch(() => 'Failed to parse response');
      }
      
      let title = 'Refresh Failed';
      let msg = errText;
      if (r.status === 403 && (errText.includes('CSRF') || errText.includes('Origin') || errText.includes('Referer'))) {
        title = 'Refresh failed: domain production belum terdaftar sebagai trusted origin.';
        msg = 'Silakan periksa konfigurasi CSRF_TRUSTED_ORIGINS atau header reverse proxy Anda.';
      }
      showAdminToast(title, msg, false, debugInfo);
    } else {
      showAdminToast('Refresh Berhasil', 'Semua sesi aktif berhasil di-refresh.', true);
      loadAdmin();
    }
  } catch(e){ 
    showAdminToast('Refresh Error', e.message || e, false, { error: e.stack || e.message }); 
  }
  btn.innerText = origText;
  btn.disabled = false;
}
async function refreshSingleAccount(id, btn){
  const origHtml = btn.innerHTML;
  btn.style.opacity = '0.5';
  btn.disabled = true;
  try {
    const r = await fetch('/api/session/refresh?id='+id, {method:'POST'});
    let debugInfo = { endpoint: '/api/session/refresh?id='+id, status: r.status, origin: window.location.origin, referer: window.location.href };
    
    if (!r.ok) {
      let errText = 'Unknown Error';
      try {
        const d = await r.json();
        errText = d.error || errText;
      } catch(e) {
        errText = await r.text().catch(() => 'Failed to parse response');
      }
      
      let title = 'Refresh Failed';
      let msg = errText;
      if (r.status === 403 && (errText.includes('CSRF') || errText.includes('Origin') || errText.includes('Referer'))) {
        title = 'Refresh failed: domain production belum terdaftar sebagai trusted origin.';
        msg = 'Silakan periksa konfigurasi CSRF_TRUSTED_ORIGINS atau header reverse proxy Anda.';
      }
      showAdminToast(title, msg, false, debugInfo);
    } else {
      const d = await r.json();
      if (!d.success && !d.ok) {
        showAdminToast('Refresh Failed', d.error || 'Failed to refresh session', false, d);
      } else {
        showAdminToast('Refresh Berhasil', 'Sesi berhasil diperbarui.', true);
      }
    }
  } catch(e){ 
    showAdminToast('Refresh Error', e.message || e, false, { error: e.stack || e.message }); 
  }
  btn.style.opacity = '1';
  btn.disabled = false;
  loadAccounts();
}
async function deleteAccount(id){
  if(!confirm('Remove this account? This cannot be undone.')) return;
  try {
    await fetch('/api/session/accounts/'+id, {method:'DELETE'});
  } catch(e){}
  loadAccounts();
}
async function toggleAccountEnabled(id, curr){
  try {
    await fetch('/api/session/toggle?id='+id, {method:'POST'});
  } catch(e){}
  loadAccounts();
}
async function clearAllAccounts(){
  if(!confirm('Clear ALL accounts? You will be logged out.')) return;
  try {
    await fetch('/api/session/clear', {method:'POST'});
  } catch(e){}
  loadAccounts();
}

window.addEventListener('message', function(e) {
    if(e.data && e.data.type === 'oauth_callback' && e.data.url) {
        fetch('/api/oauth/callback', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ url: e.data.url })
        }).then(r => r.json()).then(d => {
            if (d.ok) loadAdmin();
            else alert(d.error);
        });
    }
});

function formatRefreshCountdown(resetAt) {
  if (!resetAt) return '';
  const diffMs = new Date(resetAt).getTime() - Date.now();

  if (diffMs <= 0) {
    return "Refreshing now";
  }

  const totalMinutes = Math.floor(diffMs / 60000);
  const days = Math.floor(totalMinutes / 1440);
  const hours = Math.floor((totalMinutes % 1440) / 60);
  const minutes = totalMinutes % 60;

  if (days > 0) {
    return `Refreshes in ${days} days, ${hours} hours`;
  }

  if (hours > 0) {
    return `Refreshes in ${hours} hours, ${minutes} minutes`;
  }

  return `Refreshes in ${minutes} minutes`;
}

function startCountdownTimer() {
  setInterval(() => {
    document.querySelectorAll('[data-reset-at]').forEach(el => {
      const resetAt = el.getAttribute('data-reset-at');
      if (!resetAt) return;
      const formatted = formatRefreshCountdown(resetAt);
      if (el.textContent !== formatted) {
        el.textContent = formatted;
        if (formatted === "Refreshing now" && !el.dataset.refetched) {
          el.dataset.refetched = "true";
          setTimeout(() => {
            loadAccounts();
          }, 3000);
        }
      }
    });
  }, 1000);
}

// Init
try { loadAdmin(); } catch(e) { console.error('Init loadAdmin failed:', e); }
try { startCountdownTimer(); } catch(e) { console.error('Init countdown failed:', e); }
try { setInterval(loadAdmin, 15000); } catch(e) { console.error('Init interval failed:', e); }

</script>
</body></html>
'''
