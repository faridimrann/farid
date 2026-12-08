import asyncio, json, os
from playwright.async_api import async_playwright
OUT=os.environ.get('OUT','out'); os.makedirs(OUT,exist_ok=True)
U='http://localhost:8766/index.html'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); res={}
        for w,h,th in [(390,844,'light'),(390,844,'dark'),(1280,860,'light')]:
            pg=await b.new_page(viewport={'width':w,'height':h},color_scheme=th)
            await pg.goto(U); await pg.wait_for_timeout(300); await pg.evaluate('StokGA.demo()'); await pg.wait_for_timeout(200)
            for v in ['beranda','catat','riwayat','laporan','data']:
                await pg.evaluate(f"location.hash='{v}'"); await pg.wait_for_timeout(300)
                await pg.add_script_tag(path='node_modules/axe-core/axe.min.js')
                r=await pg.evaluate("axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})")
                for x in r['violations']:
                    k=f"{x['id']} [{x['impact']}] {x['help']}"
                    res.setdefault(k,{'where':[],'nodes':[]})
                    res[k]['where'].append(f'{v}@{w}/{th}')
                    for n in x['nodes'][:3]: res[k]['nodes'].append((n['target'],n.get('failureSummary','')[:200]))
            await pg.close()
        json.dump(res,open(f'{OUT}/axe.json','w'),indent=1)
        print('AXE violations:',len(res))
        for k,v in res.items(): print(k,'::',v['where'][:4])
        await b.close()
asyncio.run(main())
