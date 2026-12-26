from pathlib import Path
import sys, json, subprocess, uuid
from cors_boundary_fixture import origins
import argparse
parser = argparse.ArgumentParser()
parser.add_argument('--playwright-cli', required=True)
args = parser.parse_args()
cli = args.playwright_cli
session = 'net-cors-' + uuid.uuid4().hex[:8]

def pw(*args):
    p = subprocess.run([cli, '-s=' + session, *args], capture_output=True, text=True, timeout=40)
    if p.returncode:
        raise AssertionError((args, p.stdout, p.stderr))
    return p.stdout
with origins() as x:
    try:
        pw('open', x['page_origin'])
        script = "async page => {\n    return await page.evaluate(async () => {\n      const results={};\n      try { await fetch(apiOrigin+'/simple',{method:'POST',headers:{'Content-Type':'text/plain'},body:'fake'});results.simple='readable'; } catch(e) { results.simple=e.name; }\n      try { await fetch(apiOrigin+'/json',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});results.json='readable'; } catch(e) { results.json=e.name; }\n      const allowed=await fetch(apiOrigin+'/allowed');results.allowed=await allowed.json();\n      return results;\n    });\n  }"
        out = pw('run-code', script)
        assert '"simple": "TypeError"' in out or '"simple":"TypeError"' in out
        assert '"json": "TypeError"' in out or '"json":"TypeError"' in out
        assert '"allowed": true' in out or '"allowed":true' in out
        with x['lock']:
            state = dict(x['state'])
        assert state['simple_effects'] == 1 and state['json_effects'] == 0 and (state['preflights'] == 1), state
        version = pw('run-code', 'async page => ({browser: page.context().browser().version()})')
        record = {'checks': 3, 'passed': ['Simple cross-origin POST applies fake effect while browser refuses response access', 'JSON POST preflight is refused before actual mutation', 'Exact allowed Origin makes response readable'], 'state': state, 'browser_version_output': version, 'scope': 'Actual browser Fetch CORS on two owned IPv4 loopback origins,no credentials/cookies. Not CSRF defense,authentication,production origin policy,private-network exposure or internet connectivity certification.', 'cleanup': 'Unique named browser closed;both owned servers/connections/threads stopped by context manager.'}
        print(json.dumps(record, indent=2))
    finally:
        pw('close')
