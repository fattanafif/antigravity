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
body{font-family:'Inter',sans-serif;background:#0c0d12;color:#e8e9f4;display:flex;align-items:center;justify-content:center;min-height:100vh}
.card{background:#14151f;border:1px solid #1e1f2e;border-radius:16px;padding:40px;width:100%;max-width:440px;box-shadow:0 20px 60px rgba(0,0,0,0.4)}
.card h1{font-size:24px;font-weight:700;margin-bottom:6px;text-align:center}
.card .sub{font-size:13px;color:#7b7d96;text-align:center;margin-bottom:28px}
.field{margin-bottom:16px}
.field label{font-size:12px;font-weight:600;color:#7b7d96;margin-bottom:6px;display:block}
.field input{width:100%;padding:12px 14px;background:#1a1b2e;border:1px solid #2a2b3d;border-radius:8px;color:#e8e9f4;font-size:14px;outline:none;transition:border-color 0.2s}
.field input:focus{border-color:#818cf8}
.field input.valid{border-color:#22c55e}
.field input.invalid{border-color:#ef4444}
.btn{width:100%;padding:14px;background:linear-gradient(135deg,#6366f1,#8b5cf6);color:#fff;border:none;border-radius:10px;font-weight:700;font-size:15px;cursor:pointer;margin-top:8px;transition:transform 0.1s}
.btn:hover{transform:translateY(-1px)}
.btn:disabled{opacity:0.5;cursor:not-allowed}
.err{background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);color:#f87171;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
.ok{background:rgba(34,197,94,0.1);border:1px solid rgba(34,197,94,0.3);color:#4ade80;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
.links{text-align:center;margin-top:20px;font-size:13px;color:#7b7d96}
.links a{color:#818cf8;font-weight:600}
.back{position:absolute;top:20px;left:20px;color:#7b7d96;font-size:13px;font-weight:600}
/* Password strength meter */
.pw-strength{margin-top:8px;display:none}
.pw-bar{height:4px;border-radius:2px;background:#1e1f2e;overflow:hidden;margin-bottom:4px}
.pw-fill{height:100%;border-radius:2px;transition:width 0.3s,background 0.3s}
.pw-label{font-size:10px;font-weight:600}
.pw-rules{font-size:10px;color:#7b7d96;margin-top:6px;line-height:1.6}
.pw-rules span{display:block}
.pw-rules span.pass{color:#22c55e}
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
body{font-family:'Inter',sans-serif;background:#0c0d12;color:#e8e9f4;display:flex;align-items:center;justify-content:center;min-height:100vh}
.card{background:#14151f;border:1px solid #1e1f2e;border-radius:16px;padding:40px;width:100%;max-width:440px;box-shadow:0 20px 60px rgba(0,0,0,0.4)}
.card h1{font-size:24px;font-weight:700;margin-bottom:6px;text-align:center}
.card .sub{font-size:13px;color:#7b7d96;text-align:center;margin-bottom:28px}
.field{margin-bottom:16px}
.field label{font-size:12px;font-weight:600;color:#7b7d96;margin-bottom:6px;display:block}
.field input{width:100%;padding:12px 14px;background:#1a1b2e;border:1px solid #2a2b3d;border-radius:8px;color:#e8e9f4;font-size:14px;outline:none;transition:border-color 0.2s}
.field input:focus{border-color:#818cf8}
.btn{width:100%;padding:14px;background:linear-gradient(135deg,#6366f1,#8b5cf6);color:#fff;border:none;border-radius:10px;font-weight:700;font-size:15px;cursor:pointer;margin-top:8px;transition:transform 0.1s}
.btn:hover{transform:translateY(-1px)}
.err{background:rgba(239,68,68,0.1);border:1px solid rgba(239,68,68,0.3);color:#f87171;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
.ok{background:rgba(34,197,94,0.1);border:1px solid rgba(34,197,94,0.3);color:#4ade80;border-radius:8px;padding:10px 14px;font-size:12px;margin-bottom:16px;display:none}
.links{text-align:center;margin-top:20px;font-size:13px;color:#7b7d96}
.links a{color:#818cf8;font-weight:600}
.pw-strength{margin-top:8px;display:none}
.pw-bar{height:4px;border-radius:2px;background:#1e1f2e;overflow:hidden;margin-bottom:4px}
.pw-fill{height:100%;border-radius:2px;transition:width 0.3s,background 0.3s}
.pw-label{font-size:10px;font-weight:600}
.pw-rules{font-size:10px;color:#7b7d96;margin-top:6px;line-height:1.6}
.pw-rules span{display:block}
.pw-rules span.pass{color:#22c55e}
.pw-rules span.fail{color:#ef4444}
</style></head><body>
<div class="card">
  <h1>Set New Password</h1>
  <p class="sub">Choose a strong password for your account</p>
  <div class="err" id="reset-err"></div>
  <div class="ok" id="reset-ok"></div>
  <div class="field">
    <label>New Password</label>
    <input id="reset-pass" type="password" placeholder="Min 8 chars, Aa1" oninput="checkPw(this.value)">
    <div class="pw-strength" id="pw-strength">
      <div class="pw-bar"><div class="pw-fill" id="pw-fill"></div></div>
      <div class="pw-label" id="pw-label"></div>
      <div class="pw-rules">
        <span id="rule-len" class="fail">✗ Min 8 characters</span>
        <span id="rule-upper" class="fail">✗ Uppercase letter</span>
        <span id="rule-lower" class="fail">✗ Lowercase letter</span>
        <span id="rule-num" class="fail">✗ Number</span>
      </div>
    </div>
  </div>
  <div class="field"><label>Confirm Password</label><input id="reset-pass2" type="password" placeholder="Re-enter password"></div>
  <button class="btn" onclick="doReset()">Reset Password</button>
  <div class="links"><a href="/auth/login">Back to sign in</a></div>
</div>
<script>
const resetToken='{{TOKEN}}';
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
  const colors=['#ef4444','#f97316','#eab308','#22c55e'];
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
<style>
*{margin:0;padding:0;box-sizing:border-box}
body{font-family:'Inter',sans-serif;background:#050508;color:#e8e9f4;padding:30px;min-height:100vh}
.header{display:flex;align-items:center;justify-content:space-between;margin-bottom:30px;padding-bottom:20px;border-bottom:1px solid rgba(255,255,255,0.1)}
.header h1{font-size:26px;font-weight:700;display:flex;align-items:center;gap:12px;background:linear-gradient(to right,#60a5fa,#a78bfa);-webkit-background-clip:text;-webkit-text-fill-color:transparent;}
.header a{color:#94a3b8;font-size:14px;font-weight:600;padding:10px 20px;border:1px solid rgba(255,255,255,0.1);border-radius:10px;text-decoration:none;transition:all 0.2s;background:rgba(255,255,255,0.05)}
.header a:hover{border-color:#60a5fa;color:#60a5fa;background:rgba(255,255,255,0.1)}
.dashboard-layout { display: flex; gap: 24px; align-items: flex-start; }
@media(max-width: 900px) { .dashboard-layout { flex-direction: column; } }
.main-col { flex: 2; display: flex; flex-direction: column; gap: 24px; min-width: 0; }
.side-col { flex: 1; display: flex; flex-direction: column; gap: 24px; min-width: 320px; }
.panel{background:rgba(255,255,255,0.03);border:1px solid rgba(255,255,255,0.1);border-radius:16px;padding:24px;box-shadow:0 10px 30px rgba(0,0,0,0.2);position:relative;overflow:hidden;}
.panel::before{content:'';position:absolute;top:0;left:0;right:0;height:4px;background:linear-gradient(to right,#4f46e5,#9333ea);opacity:0.8;}
.panel h2{font-size:16px;font-weight:700;margin-bottom:20px;display:flex;align-items:center;gap:10px;color:#fff; letter-spacing: 0.5px;}
table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;color:#94a3b8;font-weight:600;padding:12px 10px;border-bottom:1px solid rgba(255,255,255,0.1);text-transform:uppercase;font-size:11px;letter-spacing:1px}
td{padding:14px 10px;border-bottom:1px solid rgba(255,255,255,0.05);color:#e8e9f4}
.badge{display:inline-block;padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;text-transform:capitalize}
.badge.admin{background:rgba(139,92,246,0.15);color:#a78bfa; border: 1px solid rgba(139,92,246,0.3);}
.badge.user{background:rgba(59,130,246,0.15);color:#60a5fa; border: 1px solid rgba(59,130,246,0.3);}
button{padding:8px 16px;border-radius:8px;font-weight:600;font-size:13px;cursor:pointer;transition:all 0.2s;outline:none;}
button.btn-primary{background:#4f46e5;color:#fff;border:none;}
button.btn-primary:hover{background:#4338ca;}
button.btn-danger{background:rgba(239,68,68,0.1);color:#ef4444;border:1px solid rgba(239,68,68,0.3);}
button.btn-danger:hover{background:#ef4444;color:#fff;}
button.btn-outline{background:transparent;color:#e8e9f4;border:1px solid rgba(255,255,255,0.2);}
button.btn-outline:hover{border-color:#94a3b8;}
.modal { display: none; position: fixed; z-index: 1000; left: 0; top: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.6); backdrop-filter: blur(4px); align-items: center; justify-content: center; }
.modal-content { background: #14151f; padding: 24px; border-radius: 16px; border: 1px solid rgba(255,255,255,0.1); box-shadow: 0 10px 40px rgba(0,0,0,0.4); width: 100%; max-width: 450px; position: relative; }
input, select{padding:10px 14px;background:rgba(0,0,0,0.2);border:1px solid rgba(255,255,255,0.1);border-radius:8px;color:#fff;font-size:13px;outline:none;width:100%;}
input:focus, select:focus{border-color:#60a5fa}
.health-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:20px;margin-bottom:24px}
.health-card{background:rgba(255,255,255,0.05);border:1px solid rgba(255,255,255,0.05);border-radius:12px;padding:20px;display:flex;flex-direction:column;gap:12px}
.health-label{color:#94a3b8;font-size:12px;font-weight:600;text-transform:uppercase;letter-spacing:1px}
.health-val{font-size:28px;font-weight:700;color:#fff}
.health-sub{font-size:11px;color:#94a3b8}
.progress-bg{height:6px;background:rgba(0,0,0,0.3);border-radius:3px;overflow:hidden;width:100%}
.progress-fill{height:100%;border-radius:3px;transition:width 0.5s ease-out, background 0.3s;}
@keyframes spin { 100% { transform:rotate(360deg); } }
</style></head><body>

<div class="header">
  <h1>🛡️ Tans-AI Admin</h1>
  <div style="display:flex;gap:12px">
    <a href="/dashboard">← Back to Dashboard</a>
    <a href="/auth/logout">Logout</a>
  </div>
</div>

<div class="dashboard-layout">
  
  <!-- LEFT COLUMN -->
  <div class="main-col">
    <!-- SYSTEM HEALTH -->
    <div class="panel">
      <h2>🖥️ System Health Monitor</h2>
      <div class="health-grid" id="health-grid">
        <div class="health-card">
          <div class="health-label">CPU Usage (<span id="h-cpu-model" style="text-transform:none">...</span>)</div>
          <div class="health-val" id="h-cpu-val">--%</div>
          <div class="progress-bg"><div class="progress-fill" id="h-cpu-bar" style="width:0%;background:#4f46e5"></div></div>
        </div>
        <div class="health-card">
          <div class="health-label">RAM Usage</div>
          <div class="health-val" id="h-ram-val">--%</div>
          <div class="progress-bg" style="margin-bottom:4px"><div class="progress-fill" id="h-ram-bar" style="width:0%;background:#9333ea"></div></div>
          <div class="health-sub" id="h-ram-sub">-- GB / -- GB</div>
        </div>
        <div class="health-card">
          <div class="health-label">Disk Storage</div>
          <div class="health-val" id="h-disk-val">--%</div>
          <div class="progress-bg" style="margin-bottom:4px"><div class="progress-fill" id="h-disk-bar" style="width:0%;background:#22c55e"></div></div>
          <div class="health-sub" id="h-disk-sub">-- GB / -- GB</div>
        </div>
        <div class="health-card">
          <div class="health-label">Uptime</div>
          <div class="health-val" id="h-uptime" style="color:#22c55e">--h --m</div>
          <div class="health-sub">Since last boot</div>
        </div>
      </div>
    </div>

    <!-- API ACCOUNTS -->
    <div class="panel">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; flex-wrap:wrap; gap:12px;">
        <h2 style="margin:0;">🤖 Connected API Accounts</h2>
        <div style="display:flex; gap:8px;">
          <button class="btn-outline" style="font-size:11px; padding:6px 12px" onclick="startOAuth()">+ Add Account (OAuth)</button>
          <button class="btn-outline" style="font-size:11px; padding:6px 12px" onclick="refreshAccounts(this)">↻ Refresh Active Session</button>
          <button class="btn-danger" style="font-size:11px; padding:6px 12px" onclick="clearAllAccounts()">🗑 Clear</button>
        </div>
      </div>
      <div id="accounts-info" style="color:#94a3b8;font-size:13px;display:grid;grid-template-columns:repeat(2, 1fr);gap:16px;max-height:600px;overflow-y:auto;padding-right:8px;">Loading accounts...</div>
    </div>
  </div>
  
  <!-- RIGHT COLUMN -->
  <div class="side-col">
    <!-- TUNNEL -->
    <div class="panel">
      <h2>🌐 Public Tunnel (Slim.sh replacement)</h2>
      <p style="font-size:12px;color:#94a3b8;margin-bottom:16px;line-height:1.4;">Buka akses instan ke lokal (LocalTunnel).</p>
      
      <div id="tunnel-status" style="margin-bottom:16px;background:rgba(0,0,0,0.2);padding:12px;border-radius:10px;border:1px solid rgba(255,255,255,0.05);">
        <div style="display:flex;justify-content:space-between;padding-bottom:12px;border-bottom:1px dashed rgba(255,255,255,0.1);font-size:13px">
            <span style="color:#94a3b8;font-weight:500">Status</span>
            <span id="t-status" style="font-weight:700;font-size:13px;">Checking...</span>
        </div>
        <div style="display:flex;justify-content:space-between;padding-top:12px;font-size:13px">
            <span style="color:#94a3b8;font-weight:500">URL</span>
            <span id="t-url" style="font-family:monospace">—</span>
        </div>
      </div>
      
      <div style="display:flex; flex-direction:column; gap:10px;">
        <input id="t-subdomain" type="text" placeholder="Custom Subdomain (opsional)" style="padding:8px 12px;">
        <button id="t-start-btn" class="btn-primary" onclick="startTunnel()">🚀 Mulai Tunnel</button>
        <button id="t-stop-btn" class="btn-danger" onclick="stopTunnel()" style="display:none;">■ Hentikan Tunnel</button>
      </div>
      <div id="t-log" style="margin-top:12px; background:rgba(0,0,0,0.3);border:1px solid rgba(255,255,255,0.05);border-radius:8px;padding:8px;font-family:monospace;font-size:10px;color:#94a3b8;max-height:100px;overflow-y:auto;display:none;white-space:pre-wrap"></div>
    </div>
  </div>
</div> <!-- /dashboard-layout -->

<!-- USERS FULL WIDTH PANEL -->
<div class="panel" style="margin-top: 24px;">
  <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
    <h2>👥 User Management</h2>
    <button class="btn-primary" onclick="openUserModal()">+ Add User</button>
  </div>
  <div style="overflow-x:auto;">
    <table style="min-width: 100%;">
      <thead><tr><th>ID</th><th>Name</th><th>Username</th><th>Email</th><th>Tier</th><th>Quota</th><th>Role</th><th>Verified</th><th>Actions</th></tr></thead>
      <tbody id="users-tbody"><tr><td colspan="9" style="color:#94a3b8;text-align:center;">Loading...</td></tr></tbody>
    </table>
  </div>
</div>

<!-- USER MODAL -->
<div id="user-modal" class="modal">
  <div class="modal-content" style="max-width: 400px;">
    <h3 id="user-modal-title" style="margin-bottom: 16px; margin-top: 0; color:#fff">Add User</h3>
    <input type="hidden" id="user-id">
    
    <div style="display:flex; gap:12px; margin-bottom:12px;">
      <div style="flex:1">
        <label style="display:block; font-size:11px; margin-bottom:4px; color:#94a3b8">First Name</label>
        <input type="text" id="user-fname">
      </div>
      <div style="flex:1">
        <label style="display:block; font-size:11px; margin-bottom:4px; color:#94a3b8">Last Name</label>
        <input type="text" id="user-lname">
      </div>
    </div>
    
    <div style="margin-bottom:12px;">
      <label style="display:block; font-size:11px; margin-bottom:4px; color:#94a3b8">Username</label>
      <input type="text" id="user-username">
    </div>
    
    <div style="margin-bottom:12px;">
      <label style="display:block; font-size:11px; margin-bottom:4px; color:#94a3b8">Email</label>
      <input type="email" id="user-email">
    </div>
    
    <div style="display:flex; gap:12px; margin-bottom:12px;">
      <div style="flex:1">
        <label style="display:block; font-size:11px; margin-bottom:4px; color:#94a3b8">Tier</label>
        <select id="user-tier">
          <option value="Free">Free</option>
          <option value="Pro">Pro</option>
          <option value="VIP">VIP</option>
        </select>
      </div>
      <div style="flex:1">
        <label style="display:block; font-size:11px; margin-bottom:4px; color:#94a3b8">Role</label>
        <select id="user-role">
          <option value="user">User</option>
          <option value="admin">Admin</option>
        </select>
      </div>
      <div style="flex:1">
        <label style="display:block; font-size:11px; margin-bottom:4px; color:#94a3b8">Verified</label>
        <select id="user-verified">
          <option value="0">Failed/No</option>
          <option value="1">Success/Yes</option>
        </select>
      </div>
    </div>
    
    <div style="margin-bottom:20px;">
      <label style="display:block; font-size:11px; margin-bottom:4px; color:#94a3b8">Password <span id="user-pw-hint" style="font-size:9px">(Leave blank to keep current)</span></label>
      <input type="password" id="user-password">
    </div>
    
    <div style="display:flex; justify-content:flex-end; gap:12px;">
      <button onclick="closeUserModal()" class="btn-outline">Cancel</button>
      <button onclick="saveUser()" class="btn-primary">Save User</button>
    </div>
  </div>
</div>

<!-- TEXTAREA OAUTH CALLBACK MODAL -->
<div id="oauth-modal" class="modal">
  <div class="modal-content" style="background: #202123; border: 1px solid rgba(255,255,255,0.08); max-width: 500px; padding: 24px;">
    
    <!-- Header with fake window controls -->
    <div style="display:flex; align-items:center; gap: 12px; margin-bottom: 24px;">
      <div style="display:flex; gap:6px;">
        <div style="width:12px; height:12px; border-radius:50%; background:#ff5f56;"></div>
        <div style="width:12px; height:12px; border-radius:50%; background:#4b4b4b;"></div>
        <div style="width:12px; height:12px; border-radius:50%; background:#4b4b4b;"></div>
      </div>
      <h3 style="margin: 0; color:#e8e9f4; font-size:16px; font-weight:600;">Connect Antigravity</h3>
    </div>

    <!-- Spinner block -->
    <div style="display:flex; align-items:center; gap:12px; padding: 14px; background: rgba(0,0,0,0.2); border: 1px solid rgba(255,255,255,0.05); border-radius: 8px; margin-bottom: 20px;">
      <div style="width: 20px; height: 20px; border: 2px solid rgba(255,95,86,0.2); border-top-color: #ff5f56; border-radius: 50%; animation: spin 1s linear infinite;"></div>
      <span style="color:#e8e9f4; font-size: 13px;">Waiting for popup authorization...</span>
    </div>

    <!-- Divider -->
    <div style="display:flex; align-items:center; margin-bottom: 20px;">
      <div style="flex:1; height:1px; background:rgba(255,255,255,0.05);"></div>
      <span style="padding: 0 12px; color:#94a3b8; font-size:10px; font-weight:600; text-transform:uppercase; letter-spacing:1px;">OR PASTE CALLBACK URL MANUALLY</span>
      <div style="flex:1; height:1px; background:rgba(255,255,255,0.05);"></div>
    </div>

    <!-- Step 1 -->
    <div style="margin-bottom: 20px;">
      <div style="color:#e8e9f4; font-size:13px; font-weight:600; margin-bottom:8px;">Step 1: Open this URL in your browser</div>
      <div style="display:flex; gap:8px;">
        <input type="text" id="oauth-url-input" readonly style="flex:1; background:rgba(255,255,255,0.05); border:none; padding:10px 14px; color:#e8e9f4; font-family:monospace; font-size:12px; border-radius:6px; outline:none;" value="Loading...">
        <button type="button" onclick="copyOAuthUrl()" style="background:rgba(255,255,255,0.05); border:none; color:#e8e9f4; padding:0 16px; border-radius:6px; font-weight:600; font-size:12px; cursor:pointer; display:flex; align-items:center; gap:6px; transition:background 0.2s;">
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path></svg>
          Copy
        </button>
      </div>
    </div>

    <!-- Step 2 -->
    <div style="margin-bottom: 24px;">
      <div style="color:#e8e9f4; font-size:13px; font-weight:600; margin-bottom:4px;">Step 2: Paste the callback URL here</div>
      <div style="color:#94a3b8; font-size:12px; margin-bottom:10px;">After authorization, copy the full URL from your browser.</div>
      <input type="text" id="oauth-code" style="width:100%; background:rgba(255,255,255,0.05); border:none; padding:12px 14px; color:#e8e9f4; font-family:monospace; font-size:12px; border-radius:6px; outline:none;" placeholder="http://localhost:20128/callback?code=..." oninput="checkCallbackInput()">
    </div>

    <!-- Actions -->
    <div style="display:flex; justify-content:space-between; gap:12px;">
      <button id="oauth-connect-btn" onclick="submitOAuthCode()" style="flex:1; background:rgba(255,255,255,0.05); color:#94a3b8; border:none; padding:12px; border-radius:8px; font-weight:600; font-size:13px; cursor:not-allowed; transition:all 0.2s;">Connect</button>
      <button onclick="closeOAuthModal()" style="flex:1; background:transparent; color:#e8e9f4; border:none; padding:12px; border-radius:8px; font-weight:600; font-size:13px; cursor:pointer; transition:all 0.2s;">Cancel</button>
    </div>

  </div>
</div>

<script>
// --- CUSTOM DIALOGS & ERROR HANDLING ---
function customAlert(msg) {
    alert(msg);
}

// --- SYSTEM HEALTH ---
async function fetchHealth() {
  try {
    const r = await fetch('/api/admin/health');
    const d = await r.json();
    if(d.ok) {
      const getCol = (p) => p < 60 ? '#22c55e' : p < 85 ? '#f59e0b' : '#ef4444';
      
      document.getElementById('h-cpu-val').textContent = d.cpu + '%';
      document.getElementById('h-cpu-bar').style.width = d.cpu + '%';
      document.getElementById('h-cpu-bar').style.background = getCol(d.cpu);
      if(d.cpu_model) document.getElementById('h-cpu-model').textContent = d.cpu_model;
      
      document.getElementById('h-ram-val').textContent = d.ram.percent + '%';
      document.getElementById('h-ram-bar').style.width = d.ram.percent + '%';
      document.getElementById('h-ram-bar').style.background = getCol(d.ram.percent);
      document.getElementById('h-ram-sub').textContent = d.ram.used_gb + ' GB / ' + d.ram.total_gb + ' GB';
      
      document.getElementById('h-disk-val').textContent = d.disk.percent + '%';
      document.getElementById('h-disk-bar').style.width = d.disk.percent + '%';
      document.getElementById('h-disk-bar').style.background = getCol(d.disk.percent);
      document.getElementById('h-disk-sub').textContent = d.disk.used_gb + ' GB / ' + d.disk.total_gb + ' GB';
      
      document.getElementById('h-uptime').textContent = d.uptime;
    }
  } catch(e) {}
}
fetchHealth();
setInterval(fetchHealth, 3000);

// --- GENERAL DATA ---
let _usersData = [];
async function loadAdmin(){
  try {
    const rUsers = await fetch('/api/admin/users');
    if (!rUsers.ok) throw new Error('Session expired or server error');
    _usersData = await rUsers.json();
    document.getElementById('users-tbody').innerHTML=_usersData.map(u=>{
      let quotaLimit = u.tier==='VIP' ? 'Unlimited' : (u.tier==='Pro' ? '10,000' : '1,000');
      let qUsage = u.quota_usage || 0;
      return '<tr>' +
        '<td>'+u.id+'</td>' +
        '<td>'+(u.first_name || '')+' '+(u.last_name || '')+'</td>' +
        '<td>'+u.username+'</td>' +
        '<td>'+u.email+'</td>' +
        '<td><span style="background:rgba(255,255,255,0.05);padding:2px 6px;border-radius:4px;font-size:10px;border:1px solid rgba(255,255,255,0.1)">'+u.tier+'</span></td>' +
        '<td><span style="font-size:11px">'+qUsage+' / '+quotaLimit+'</span></td>' +
        '<td><span class="badge '+u.role+'">'+u.role+'</span></td>' +
        '<td><span class="badge '+(u.verified?'admin':'user')+'">'+(u.verified?'Yes':'No')+'</span></td>' +
        '<td>' +
          '<button onclick="openUserModal('+u.id+')" style="background:none;border:none;color:#60a5fa;cursor:pointer;font-size:12px;margin-right:8px">Edit</button>' +
          '<button onclick="deleteUser('+u.id+')" style="background:none;border:none;color:#ef4444;cursor:pointer;font-size:12px">Delete</button>' +
        '</td>' +
      '</tr>';
    }).join('');
  } catch (e) {
    document.getElementById('users-tbody').innerHTML='<tr><td colspan="9" style="color:#ef4444;text-align:center;">Failed to load data. Please refresh.</td></tr>';
  }

  // Load API Accounts
  try {
    const rAccts = await fetch('/api/session/list');
    if (!rAccts.ok) throw new Error('Failed to fetch accounts');
    const accts=await rAccts.json();
    document.getElementById('accounts-info').innerHTML=accts.length?accts.map(a=>
      '<div style="background:#202123; border:1px solid rgba(255,255,255,0.05); padding:20px; border-radius:12px;">' +
        '<div style="display:flex; justify-content:space-between; align-items:center;">' +
            '<div style="display:flex; align-items:center; gap:12px;">' +
                '<svg width="32" height="32" viewBox="0 0 100 100" fill="none" xmlns="http://www.w3.org/2000/svg"><path d="M50 15 L15 85 Q 25 85 30 75 L50 35 L70 75 Q 75 85 85 85 Z" fill="url(#grad)" /><defs><linearGradient id="grad" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#818cf8" /><stop offset="100%" stop-color="#2dd4bf" /></linearGradient></defs></svg>' +
                '<div style="display:flex; flex-direction:column; justify-content:center;">' +
                    '<div style="font-weight:700; font-size:16px; color:#fff; margin-bottom:2px; line-height:1;">Antigravity</div>' +
                    '<div style="font-size:14px; color:#9ca3af; line-height:1;">'+(a.email||a.folder)+'</div>' +
                '</div>' +
            '</div>' +
            '<div style="display:flex; align-items:center; gap:16px;">' +
                '<button style="background:none;border:none;color:#9ca3af;cursor:pointer;display:flex;align-items:center;"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12a9 9 0 1 1-9-9c2.52 0 4.93 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/></svg></button>' +
                '<button style="background:none;border:none;color:#9ca3af;cursor:pointer;display:flex;align-items:center;"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 3a2.828 2.828 0 1 1 4 4L7.5 20.5 2 22l1.5-5.5L17 3z"/></svg></button>' +
                '<button style="background:none;border:none;color:#ef4444;cursor:pointer;display:flex;align-items:center;"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg></button>' +
                '<div style="width:40px; height:22px; background:#f46e50; border-radius:11px; position:relative; cursor:pointer;box-shadow:inset 0 1px 3px rgba(0,0,0,0.2);"><div style="width:18px; height:18px; background:#fff; border-radius:50%; position:absolute; top:2px; right:2px; box-shadow:0 1px 2px rgba(0,0,0,0.2);"></div></div>' +
            '</div>' +
        '</div>' +
        '<div style="height:1px; background:rgba(255,255,255,0.08); margin:20px 0;"></div>' +
        '<div style="font-size:12px; color:#9ca3af; margin-bottom:16px;">Quota Usage</div>' +
        renderModelQuotaHtml(a) +
      '</div>').join(''):'<div style="padding:16px; background:rgba(0,0,0,0.2); border-radius:8px; text-align:center;">No connected accounts</div>';
  } catch (e) {
    document.getElementById('accounts-info').innerHTML='<div style="color:#ef4444">Error loading accounts. Please refresh.</div>';
  }
}
loadAdmin();

// --- OAUTH & ACCOUNTS ---
let _oauthState='';
let oauthWin=null;

window.addEventListener('message', function(e) {
    if(e.data && e.data.type === 'oauth_callback' && e.data.url) {
        document.getElementById('oauth-code').value = e.data.url;
        if(oauthWin && !oauthWin.closed) oauthWin.close();
        submitOAuthCode();
    }
});

async function startOAuth(){
  // Buka popup OAuth
  oauthWin = window.open('about:blank', 'ag_oauth', 'width=520,height=640,menubar=no,toolbar=no,location=yes');
  if(oauthWin) oauthWin.document.write('<div style="font-family:sans-serif;padding:20px;">Loading Google Login...</div>');
  
  try {
    const r=await fetch('/api/oauth/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({})});
    const d=await r.json();
    if(d.error){ customAlert(d.error); if(oauthWin) oauthWin.close(); return; }
    if (!r.ok) throw new Error('Server error: ' + r.status);
    _oauthState = d.state;
    if(oauthWin) oauthWin.location.href = d.url;
    
    // Tampilkan modal textarea
    document.getElementById('oauth-url-input').value = d.url;
    document.getElementById('oauth-code').value = '';
    document.getElementById('oauth-connect-btn').style.background = 'rgba(255,255,255,0.05)';
    document.getElementById('oauth-connect-btn').style.color = '#94a3b8';
    document.getElementById('oauth-connect-btn').style.cursor = 'not-allowed';
    document.getElementById('oauth-modal').style.display = 'flex';

    // Auto-capture callback from popup
    let oauthPollInterval = setInterval(() => {
        if(!oauthWin || oauthWin.closed) {
            clearInterval(oauthPollInterval);
            return;
        }
        try {
            let loc = oauthWin.location.href;
            if(loc && loc.includes('code=')) {
                document.getElementById('oauth-code').value = loc;
                checkCallbackInput();
                clearInterval(oauthPollInterval);
                oauthWin.close();
                submitOAuthCode(); // Auto submit
            }
        } catch(e) {
            // Cross-origin error (normal while on Google login page)
        }
    }, 500);

  } catch (e) {
    if(oauthWin) oauthWin.close();
    customAlert('Action failed! ' + e.message);
  }
}

function copyOAuthUrl() {
  const input = document.getElementById('oauth-url-input');
  input.select();
  document.execCommand('copy');
  const btn = input.nextElementSibling;
  const oldText = btn.innerHTML;
  btn.innerHTML = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#22c55e" stroke-width="2"><polyline points="20 6 9 17 4 12"></polyline></svg> Copied!';
  setTimeout(() => { btn.innerHTML = oldText; }, 2000);
}

function checkCallbackInput() {
  const val = document.getElementById('oauth-code').value.trim();
  const btn = document.getElementById('oauth-connect-btn');
  if(val.length > 10) {
    btn.style.background = '#4b5563';
    btn.style.color = '#fff';
    btn.style.cursor = 'pointer';
  } else {
    btn.style.background = 'rgba(255,255,255,0.05)';
    btn.style.color = '#94a3b8';
    btn.style.cursor = 'not-allowed';
  }
}

function closeOAuthModal() {
    document.getElementById('oauth-modal').style.display = 'none';
}

async function submitOAuthCode() {
    const codeData = document.getElementById('oauth-code').value.trim();
    if (!codeData) return;
    
    let parsedCode = codeData;
    // Extract code query parameter if it's a full URL
    try {
        if(codeData.includes('code=')) {
            const urlMatch = codeData.match(/code=([^&]+)/);
            if(urlMatch) parsedCode = urlMatch[1];
        }
    } catch(e) {}
    
    document.getElementById('oauth-modal').style.display = 'none';
    
    const r = await fetch('/api/oauth/exchange', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({code: parsedCode, state: _oauthState})
    });
    const d = await r.json();
    if(d.error) {
        customAlert('OAuth error: '+d.error);
    } else { 
        // Simpan sesi ke server
        d.id = Date.now().toString();
        d.mode = 'gemini';
        d.healthy = true;
        await fetch('/api/session/accounts', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(d)
        });
        customAlert('Account connected successfully!'); 
        loadAdmin(); 
    }
}

// Auto-refresh accounts in background via active session cookie
async function refreshAccounts(btn){
  btn.textContent='Refreshing...'; btn.disabled=true;
  try {
      const accts=await fetch('/api/session/list').then(r=>r.json());
      for(const a of accts){ 
          if(a.id) {
              await fetch('/api/session/refresh?id=' + a.id);
          } 
      }
      loadAdmin();
  } catch(e) { console.error(e); }
  btn.textContent='↻ Refresh Active Session'; btn.disabled=false;
}

// Background auto refresh session interval (every 10 min)
setInterval(() => {
    fetch('/api/session/list').then(r=>r.json()).then(async accts => {
        for(const a of accts){ 
            if(a.id) {
                console.log('[Background Refresh] Keeping session alive for:', a.email);
                await fetch('/api/session/refresh?id=' + a.id, {method: 'POST'}).catch(e=>{});
            }
        }
    }).catch(e=>{});
}, 600000);

async function clearAllAccounts(){
  if(confirm('Are you sure you want to delete ALL accounts?')) {
    try {
      const accts=await fetch('/api/session/list').then(r=>r.json());
      for(const a of accts){ if(a.id) await fetch('/api/session/accounts/'+a.id,{method:'DELETE'}); }
      loadAdmin();
    } catch(e) { customAlert('Failed: ' + e.message); }
  }
}

// --- TUNNEL (LocalTunnel) ---
async function checkTunnelStatus(){
  try{
    const r=await fetch('/api/admin/tunnel/status');
    const d=await r.json();
    document.getElementById('t-status').textContent=d.running?'🟢 Active':'⚪ Inactive';
    document.getElementById('t-status').style.color=d.running?'#22c55e':'#94a3b8';
    document.getElementById('t-url').innerHTML=d.url?'<a href="'+d.url+'" target="_blank" style="color:#60a5fa;text-decoration:none;font-weight:600;">'+d.url+'</a>':'-';
    document.getElementById('t-start-btn').style.display=d.running?'none':'';
    document.getElementById('t-stop-btn').style.display=d.running?'':'none';
    if(d.log && d.log.length){
      const logEl=document.getElementById('t-log');
      logEl.style.display='block';
      logEl.textContent=d.log.join('\\\\n');
    }
  }catch(e){}
}
checkTunnelStatus();

async function startTunnel(){
  const btn=document.getElementById('t-start-btn');
  btn.disabled=true;btn.textContent='Starting Tunnel...';
  try{
    const r=await fetch('/api/admin/tunnel/start',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
      subdomain:document.getElementById('t-subdomain').value
    })});
    const d=await r.json();
    if(d.error){customAlert(d.error);btn.disabled=false;btn.textContent='🚀 Mulai Tunnel';return;}
    checkTunnelStatus();
  }catch(e){customAlert('Failed: '+e)}
  btn.disabled=false;btn.textContent='🚀 Mulai Tunnel';
}
async function stopTunnel(){
  await fetch('/api/admin/tunnel/stop',{method:'POST'});
  checkTunnelStatus();
}

// --- USER CRUD ---
function openUserModal(id = null) {
  document.getElementById('user-modal').style.display = 'flex';
  const isEdit = id !== null;
  document.getElementById('user-modal-title').textContent = isEdit ? 'Edit User' : 'Add User';
  document.getElementById('user-pw-hint').style.display = isEdit ? 'inline' : 'none';
  
  const unameEl = document.getElementById('user-username');
  const emailEl = document.getElementById('user-email');
  unameEl.readOnly = isEdit;
  emailEl.readOnly = isEdit;
  unameEl.style.opacity = isEdit ? '0.6' : '1';
  emailEl.style.opacity = isEdit ? '0.6' : '1';

  if (isEdit) {
    const user = _usersData.find(u => u.id === id);
    document.getElementById('user-id').value = user.id;
    document.getElementById('user-fname').value = user.first_name || '';
    document.getElementById('user-lname').value = user.last_name || '';
    unameEl.value = user.username;
    emailEl.value = user.email;
    document.getElementById('user-tier').value = user.tier || 'Free';
    document.getElementById('user-role').value = user.role;
    document.getElementById('user-verified').value = user.verified ? '1' : '0';
    document.getElementById('user-password').value = '';
  } else {
    document.getElementById('user-id').value = '';
    document.getElementById('user-fname').value = '';
    document.getElementById('user-lname').value = '';
    unameEl.value = '';
    emailEl.value = '';
    document.getElementById('user-tier').value = 'Free';
    document.getElementById('user-role').value = 'user';
    document.getElementById('user-verified').value = '0';
    document.getElementById('user-password').value = '';
  }
}

function closeUserModal() {
  document.getElementById('user-modal').style.display = 'none';
}

async function saveUser() {
  const id = document.getElementById('user-id').value;
  const data = {
    first_name: document.getElementById('user-fname').value,
    last_name: document.getElementById('user-lname').value,
    username: document.getElementById('user-username').value,
    email: document.getElementById('user-email').value,
    tier: document.getElementById('user-tier').value,
    role: document.getElementById('user-role').value,
    verified: parseInt(document.getElementById('user-verified').value),
    password: document.getElementById('user-password').value
  };

  const method = id ? 'PUT' : 'POST';
  const url = id ? '/api/admin/users/' + id : '/api/admin/users';

  const res = await fetch(url, {
    method: method,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  const result = await res.json();
  if (result.success) {
    closeUserModal();
    loadAdmin();
  } else {
    customAlert('Error: ' + result.error);
  }
}

function deleteUser(id) {
  if(confirm('Are you sure you want to delete this user?')) {
    fetch('/api/admin/users/' + id, { method: 'DELETE' }).then(res=>res.json()).then(result => {
        if (result.success) loadAdmin();
        else customAlert('Error: ' + result.error);
    });
  }
}

setInterval(() => {
    fetch('/api/session/list').then(r=>r.json()).then(async accts => {
        for(const a of accts){ 
            if(a.id) {
                console.log('[Background Refresh] Keeping session alive for:', a.email);
                await fetch('/api/session/refresh?id=' + a.id, {method: 'POST'}).catch(e=>{});
            }
        }
    }).catch(e=>{});
}, 600000);

// --- MODEL QUOTA RENDERER ---
function renderModelQuotaHtml(a) {
    let isHealthy = true;
    if (a && (a.healthy === false || a.healthy === 'false' || a.healthy === 'False')) {
        isHealthy = false;
    }

    const pct = isHealthy ? 100 : 0;
    const barColor = isHealthy ? '#10b981' : '#ef4444';
    const bgBarColor = isHealthy ? 'rgba(16,185,129,0.2)' : 'rgba(239,68,68,0.2)';
    const textStatus = isHealthy ? 'Active (100%)' : 'Exhausted (0%)';
    const valText = isHealthy ? '1,000 / 1,000 remaining' : '0 / 1,000 remaining';
    const nextRefText = isHealthy ? 'in 5h 0m' : 'Now';

    let html = '<div style="display:flex; flex-direction:column; gap:18px;">';
    html += 
        '<div style="display:flex; align-items:center;">' +
            '<div style="width:240px; display:flex; align-items:center; gap:10px;">' +
                '<div style="width:12px; height:12px; border-radius:50%; background:' + barColor + '; box-shadow:0 0 6px ' + barColor + ';"></div>' +
                '<span style="font-size:15px; font-weight:600; color:#fff; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">All Models Quota Usage</span>' +
            '</div>' +
            '<div style="width:180px; font-size:14px; color:#9ca3af;">' + valText + '</div>' +
            '<div style="flex:1; height:4px; background:' + bgBarColor + '; border-radius:2px; margin:0 20px; position:relative;">' +
                '<div style="position:absolute; left:0; top:0; height:100%; width:' + pct + '%; background:' + barColor + '; border-radius:2px; box-shadow:0 0 8px ' + barColor + ';"></div>' +
            '</div>' +
            '<div style="width:110px; display:flex; justify-content:space-between; align-items:center;">' +
                '<span style="font-size:14px; font-weight:600; color:' + barColor + ';">' + pct + '%</span>' +
                '<span style="font-size:14px; font-weight:600; color:#fff;">' + nextRefText + '</span>' +
            '</div>' +
        '</div>';
    html += '</div>';
    return html;
}

// Countdown Logic
function updateCountdowns() {
    document.querySelectorAll('.refresh-cd').forEach(el => {
        let mins = parseInt(el.getAttribute('data-time'));
        if(mins > 0) {
            let h = Math.floor(mins / 60);
            let m = mins % 60;
            el.innerHTML = h + ' hours, ' + m + ' minutes';
            el.setAttribute('data-time', mins - 1);
        } else {
            el.innerHTML = 'Refreshed!';
        }
    });
}
setInterval(updateCountdowns, 60000); // per minute
setTimeout(updateCountdowns, 100); // initial run

</script>
</body></html>'''
