"""Export an exact declared-cache trace as a standalone vector/raster teaching figure."""
from pathlib import Path
import json
import subprocess
from cpu_models import ReadCache,matrix_addresses

HERE=Path(__file__).resolve().parent

def main():
    out=HERE.parent/'figures';out.mkdir(exist_ok=True)
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="600" viewBox="0 0 1100 600">',
           '<rect width="1100" height="600" fill="white"/>',
           '<text x="30" y="40" font-family="Arial" font-size="25" font-weight="bold">Traversal order changes a declared cache trace</text>',
           '<text x="30" y="72" font-family="Arial" font-size="17">Model: initially empty, 2 sets, 1 way, 16-byte lines; packed 4 x 4 array, 4-byte elements.</text>']
    data={}
    for mode,xorigin in [('row',55),('column',610)]:
        cache=ReadCache(2,1,16);visits={}
        for ordinal,address in enumerate(matrix_addresses(4,4,mode),1):
            hit=cache.access(address);index=address//4;visits[divmod(index,4)]=(ordinal,hit)
        data[mode]={'hits':cache.hits,'misses':cache.misses,'visits':[{'row':r,'column':c,'visit':o,'hit':h}for (r,c),(o,h)in sorted(visits.items())]}
        parts.append(f'<text x="{xorigin}" y="125" font-family="Arial" font-size="22" font-weight="bold">{mode.title()}-first: {cache.misses} misses, {cache.hits} hits</text>')
        for r in range(4):
            for c in range(4):
                ordinal,hit=visits[(r,c)];x=xorigin+82*c;y=150+82*r
                parts.append(f'<rect x="{x}" y="{y}" width="76" height="76" rx="5" fill="'+('#ccf0da'if hit else '#ffd5cc')+'" stroke="#34465a"/>')
                parts.append(f'<text x="{x+38}" y="{y+35}" text-anchor="middle" font-family="Arial" font-size="23">{ordinal}</text>')
                parts.append(f'<text x="{x+38}" y="{y+60}" text-anchor="middle" font-family="Arial" font-size="15">'+('hit'if hit else 'miss')+'</text>')
        parts.append(f'<text x="{xorigin}" y="510" font-family="Arial" font-size="16">Each cell shows its visit number, not elapsed time.</text>')
    parts.extend(['<text x="30" y="555" font-family="Arial" font-size="18">Green = hit; red = miss. With enough capacity for all four lines, both orders have four cold misses.</text>',
                  '<text x="30" y="582" font-family="Arial" font-size="16">Read-only address model: no prefetching, virtual translation, coherence or hardware timing.</text>','</svg>'])
    assert (data['row']['misses'],data['column']['misses'])==(4,16)
    svg=out/'cache-traversal-model.svg';png=out/'cache-traversal-model.png';svg.write_text('\n'.join(parts)+'\n')
    p=subprocess.run(['rsvg-convert',str(svg),'-o',str(png)],capture_output=True,text=True,timeout=30);p.check_returncode()
    print(json.dumps(data,indent=2))

if __name__=='__main__':main()
