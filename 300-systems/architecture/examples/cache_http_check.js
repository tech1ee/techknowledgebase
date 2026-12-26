async page => {
  const result=await page.evaluate(async()=>{
    const passed=[];
    const check=(name,condition)=>{if(!condition)throw new Error(name);passed.push(name);};
    const read=async(path,options)=>{const r=await fetch(path,options);return {status:r.status,body:await r.text()};};
    const stats=async()=>{const r=await fetch('/inspect',{cache:'no-store'});return r.json();};
    const first=await read('/asset');const second=await read('/asset');
    let s=await stats();check('fresh max-age response avoids another origin request',first.body===second.body&&s.counts['/asset']===1);
    const validate1=await read('/validate');const validate2=await read('/validate');s=await stats();
    check('no-cache performs origin revalidation',s.counts['/validate']===2&&s.requests.filter(r=>r.path==='/validate')[1].conditional==='"v1"');
    check('browser combines 304 with retained representation',validate1.body===validate2.body&&validate2.status===200);
    const n1=await read('/no-store');const n2=await read('/no-store');s=await stats();
    check('no-store responses are fetched again',n1.body!==n2.body&&s.counts['/no-store']===2);
    const vanilla=await read('/vary',{headers:{'X-Flavor':'vanilla'}});const chocolate=await read('/vary',{headers:{'X-Flavor':'chocolate'}});const vanilla2=await read('/vary',{headers:{'X-Flavor':'vanilla'}});s=await stats();
    check('Vary separates request-header variants',vanilla.body==='vanilla'&&chocolate.body==='chocolate'&&vanilla2.body==='vanilla');
    // Implementations may retain one or both variants; correctness does not require both stay stored.
    check('Vary origin saw both requested variants',s.counts['/vary']>=2&&s.counts['/vary']<=3);
    document.cookie='identity=alice; Path=/';const alice=await read('/profile-unsafe');
    document.cookie='identity=bob; Path=/';const staleAccount=await read('/profile-unsafe');s=await stats();
    check('private alone is not an account namespace',alice.body==='profile:alice'&&staleAccount.body==='profile:alice'&&s.counts['/profile-unsafe']===1);
    const bypassed=await read('/profile-unsafe',{cache:'no-store'});
    check('explicit no-store request fetches current fixture identity',bypassed.body==='profile:bob');
    document.cookie='identity=alice; Path=/';const safeAlice=await read('/profile-safe');
    document.cookie='identity=bob; Path=/';const safeBob=await read('/profile-safe');
    check('revalidated cookie-varying profile returns current identity',safeAlice.body==='profile:alice'&&safeBob.body==='profile:bob');
    document.cookie='identity=; Path=/; Max-Age=0';
    return {checks:passed.length,passed,scope:'Real isolated Chromium HTTP cache on owned loopback fixture. Unsigned cookie identities are test labels,not authentication. No shared CDN,service worker,logout clearing,HTTPs,provider or production privacy certification.'};
  });
  return result;
}
