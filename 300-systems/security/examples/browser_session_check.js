async (page, config) => {
  const browser=page.context().browser();
  // This exception is scoped to the owned self-signed fixture; not a TLS validation test.
  const context=await browser.newContext({ignoreHTTPSErrors:true});
  const copy=await browser.newContext({ignoreHTTPSErrors:true});
  const passed=[];
  function check(name,condition){if(!condition)throw new Error(name);passed.push(name);}
  try {
    const p=await context.newPage();await p.goto(config.origin+'/ui');
    const login=await p.evaluate(()=>fetch('/fixture/login',{method:'POST'}).then(r=>r.json()));
    const cookies=await context.cookies(config.origin);
    const cookie=cookies.find(c=>c.name==='__Host-session');
    check('browser stores Secure HttpOnly host cookie',cookie?.secure&&cookie.httpOnly&&cookie.sameSite==='Lax'&&cookie.path==='/');
    check('HttpOnly value is absent from document.cookie',(await p.evaluate(()=>document.cookie))==='');
    check('authenticated fetch automatically uses the cookie',(await p.evaluate(()=>fetch('/whoami').then(r=>r.json()))).authenticated);
    check('missing CSRF token is rejected',(await p.evaluate(()=>fetch('/action',{method:'POST'}).then(r=>r.status)))===403);
    check('wrong CSRF token is rejected',(await p.evaluate(()=>fetch('/action',{method:'POST',headers:{'x-csrf-token':'bad'}}).then(r=>r.status)))===403);
    const acted=await p.evaluate(async()=>{const {csrf}=await fetch('/csrf').then(r=>r.json());return fetch('/action',{method:'POST',headers:{'x-csrf-token':csrf}}).then(r=>r.status);});
    check('same-origin script can act despite HttpOnly',acted===200);
    await copy.addCookies([cookie]);
    await p.goto(config.peer);
    await p.evaluate(async origin=>{await fetch(origin+'/probe?tag=same-site',{method:'POST',mode:'no-cors',credentials:'include'});},config.origin);
    await p.evaluate(async origin=>{await fetch(origin+'/action',{method:'POST',mode:'no-cors',credentials:'include'});},config.origin);
    await p.goto(config.peer.replace('localhost','127.0.0.1'));
    await p.evaluate(async origin=>{await fetch(origin+'/probe?tag=cross-site',{method:'POST',mode:'no-cors',credentials:'include'});},config.origin);
    await p.goto(config.origin+'/ui');
    const stats=await p.evaluate(()=>fetch('/fixture/stats').then(r=>r.json()));
    check('same-site cross-origin request still carries Lax cookie',stats.probes['same-site']===true);
    check('cross-site POST does not carry this Lax cookie',stats.probes['cross-site']===false);
    check('origin check rejects same-site cross-origin action',stats.originRejects===1&&stats.originRejectHadCookie===true&&stats.actions===1);
    check('logout removes server session',(await p.evaluate(csrf=>fetch('/logout',{method:'POST',headers:{'x-csrf-token':csrf}}).then(r=>r.status),login.csrf))===200);
    const q=await copy.newPage();await q.goto(config.origin+'/ui');
    check('copied old cookie cannot authenticate after logout',!(await q.evaluate(()=>fetch('/whoami').then(r=>r.json()))).authenticated);
    return {checks:passed.length,passed,scope:'Actual isolated browser and owned HTTPS fixture; generated self-signed certificate accepted only in these test contexts; no real identity proof or TLS trust validation'};
  } finally {await context.close();await copy.close();}
}
