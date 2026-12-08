import os
ENGINE=os.environ.get('ENGINE','chromium');OUT=os.environ.get('OUT','/tmp/qa');os.makedirs(OUT,exist_ok=True)
import asyncio, json
from playwright.async_api import async_playwright
URL='http://localhost:8766/index.html'
res=[]
def ok(n,c,i=''):res.append(c);print(('PASS ' if c else 'FAIL ')+n+('' if c else ' | '+str(i)))
async def main():
    async with async_playwright() as p:
        b=await getattr(p,ENGINE).launch(); ctx=await b.new_context(viewport={'width':390,'height':844},accept_downloads=True)
        pg=await ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        await pg.goto(URL); await pg.wait_for_timeout(1500)
        ok('service worker active', await pg.evaluate("navigator.serviceWorker.controller!==null || !!navigator.serviceWorker.getRegistration"))
        await pg.reload(); await pg.wait_for_timeout(1200)
        ctl=await pg.evaluate("!!navigator.serviceWorker.controller"); ok('SW controls page', ctl)
        await pg.evaluate('StokGA.demo()'); await pg.wait_for_timeout(400)
        # multi-tab
        pg2=await ctx.new_page(); await pg2.goto(URL+'#riwayat'); await pg2.wait_for_timeout(600)
        n0=await pg2.locator('.lrow').count()
        await pg.evaluate("location.hash='riwayat'"); await pg.wait_for_timeout(300)
        await pg.locator('.lrow').first.click(); await pg.wait_for_timeout(450); await pg.click('#tDel'); await pg.wait_for_timeout(450); await pg.click('#askOk'); await pg.wait_for_timeout(600)
        n1=await pg2.locator('.lrow').count(); ok('second tab syncs', n1==n0-1,(n0,n1))
        await pg2.close()
        # backup reminder on beranda
        await pg.evaluate("location.hash='beranda'"); await pg.wait_for_timeout(300)
        ok('backup reminder shown', await pg.locator('#bakB').count()==1)
        async with pg.expect_download() as dl: await pg.click('#bakB')
        await pg.wait_for_timeout(300); ok('reminder hides after backup', await pg.locator('#bakB').count()==0)
        # offline
        await ctx.set_offline(True); await pg.reload(); await pg.wait_for_timeout(1000)
        ok('loads offline', await pg.locator('.qa').count()==1)
        await pg.evaluate("location.hash='laporan'"); await pg.wait_for_timeout(400)
        try:
            async with pg.expect_download(timeout=10000) as dl: await pg.click('#xPdf')
            ok('PDF offline', True)
        except Exception as e: ok('PDF offline',False,e)
        try:
            async with pg.expect_download(timeout=10000) as dl: await pg.click('#xXls')
            ok('Excel offline', True)
        except Exception as e: ok('Excel offline',False,e)
        await ctx.set_offline(False)
        # months back
        for i in range(14): await pg.click('#mP'); await pg.wait_for_timeout(60)
        ok('14 months back renders', await pg.locator('#hK').count()==1)
        # v1 migration
        v1={"items":[{"id":"a","name":"kertas","total":20,"unit":"pak","min":2,"created":1}],"logs":[{"id":"l","date":"2026-12-01","name":"andi","div":"sales","itemId":"a","qty":3,"note":"","created":2}],"v":1}
        await pg.evaluate("d=>{localStorage.setItem('stokga.v1',JSON.stringify(d))}",v1); await pg.goto(URL+'#data'); await pg.reload(); await pg.wait_for_timeout(600)
        t=await pg.inner_text('#dl'); ok('v1 migrated', 'Kertas' in t and 'Bungkus' in t and '17' in t, t[:120])
        # huge data perf
        big={"v":2,"items":[{"id":f"i{k}","name":f"Barang {k}","unit":"Pcs","initial":100000,"min":5,"created":k} for k in range(60)],"ins":[],"logs":[{"id":f"l{k}","date":f"2026-{(k%12)+1:02d}-{(k%28)+1:02d}","name":f"Karyawan {k%40}","div":f"Divisi {k%8}","itemId":f"i{k%60}","qty":(k%5)+1,"note":"","created":k} for k in range(3000)],"people":[],"divs":[f"Divisi {k}" for k in range(8)],"notes":{},"set":{"company":"MC Group","dept":"General Affair","logo":"","sign":True,"signMade":"Rina","signMadeRole":"Staf","signOk":"Budi","signOkRole":"Manajer","theme":"auto","lastBackup":"2026-12-01"}}
        await pg.evaluate("d=>{localStorage.setItem('stokga.v1',JSON.stringify(d))}",big)
        import time
        for v in ['beranda','riwayat','laporan']:
            t0=time.time(); await pg.goto(URL+'#'+v); await pg.reload(); await pg.wait_for_selector('.pg'); dt=time.time()-t0
            ok(f'{v} with 3000 logs < 2.5s', dt<2.5, round(dt,2))
        await pg.evaluate("location.hash='laporan'"); await pg.wait_for_timeout(300)
        async with pg.expect_download(timeout=30000) as dl: await pg.click('#xPdf')
        f=await dl.value; await f.save_as(OUT+'/big.pdf')
        async with pg.expect_download(timeout=30000) as dl: await pg.click('#xXls')
        f=await dl.value; await f.save_as(OUT+'/big.xlsx')
        ok('no errors', not errs, errs)
        await b.close()
    print('TOTAL',sum(res),'/',len(res))
asyncio.run(main())
