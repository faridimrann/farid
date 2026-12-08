import os
ENGINE=os.environ.get('ENGINE','chromium');OUT=os.environ.get('OUT','/tmp/qa');os.makedirs(OUT,exist_ok=True)
import asyncio, json, datetime
from playwright.async_api import async_playwright
URL='http://localhost:8766/index.html'
res=[]
def ok(name,cond,info=''):
    res.append((name,bool(cond),info)); print(('PASS ' if cond else 'FAIL ')+name+(' | '+str(info) if info and not cond else ''))
async def LS(pg): return json.loads(await pg.evaluate("localStorage.getItem('stokga.v1')") or 'null')
async def main():
    async with async_playwright() as p:
        b=await getattr(p,ENGINE).launch()
        ctx=await b.new_context(viewport={'width':390,'height':844},accept_downloads=True)
        pg=await ctx.new_page(); errs=[]; dialogs=[]
        pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('dialog',lambda d:(dialogs.append(d.message),asyncio.ensure_future(d.dismiss())))
        await pg.goto(URL); await pg.wait_for_timeout(400)
        ok('empty state shown', await pg.locator('#eAdd').count()==1)
        # 1 add item
        await pg.click('#eAdd'); await pg.wait_for_timeout(450)
        await pg.fill('#fN','kertas a4 80 gr'); await pg.fill('#fI','10'); await pg.fill('#fU','rim'); await pg.fill('#fM','2')
        await pg.click('.sw form button.pri'); await pg.wait_for_timeout(450)
        d=await LS(pg); it=d['items'][0]
        ok('item title-case + unit', it['name']=='Kertas A4 80 gr' and it['unit']=='Rim', it)
        # duplicate item
        await pg.evaluate("location.hash='data'"); await pg.wait_for_timeout(300)
        await pg.click('#dAdd'); await pg.wait_for_timeout(450); await pg.fill('#fN','KERTAS A4 80 GR'); await pg.click('.sw form button.pri'); await pg.wait_for_timeout(200)
        ok('duplicate item blocked', 'sudah terdaftar' in (await pg.inner_text('#eN')))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
        # 2 catat out with new person via picker
        await pg.evaluate("location.hash='catat'"); await pg.wait_for_timeout(300)
        await pg.click('[data-pick=person]'); await pg.wait_for_timeout(450)
        await pg.click('.sw .opt.add'); await pg.wait_for_timeout(450)
        await pg.fill('#pN','budi  santoso'); await pg.click('#pD'); await pg.wait_for_timeout(450)
        await pg.locator('.sw .opt[data-v="HRD"]').click(); await pg.wait_for_timeout(400)
        await pg.click('.sw form button.pri'); await pg.wait_for_timeout(500)
        ok('person auto-filled', 'Budi Santoso' in await pg.inner_text('[data-pick=person]') and 'HRD' in await pg.inner_text('[data-pick=div]'))
        await pg.click('[data-pick=item]'); await pg.wait_for_timeout(450); await pg.locator('.sw .opt[data-v]').first.click(); await pg.wait_for_timeout(400)
        await pg.fill('#cQ','3'); await pg.wait_for_timeout(100)
        ok('preview after = 7', '7 Rim' in await pg.inner_text('.sumr'), await pg.inner_text('.sumr'))
        await pg.click('#txc button.pri'); await pg.wait_for_timeout(500)
        d=await LS(pg); ok('log saved', len(d['logs'])==1 and d['logs'][0]['qty']==3 and d['logs'][0]['name']=='Budi Santoso', d['logs'])
        ok('form keeps person after save', 'Budi Santoso' in await pg.inner_text('[data-pick=person]'))
        # 3 over take
        await pg.click('[data-pick=item]'); await pg.wait_for_timeout(450); await pg.locator('.sw .opt[data-v]').first.click(); await pg.wait_for_timeout(400)
        await pg.fill('#cQ','8'); await pg.click('#txc button.pri'); await pg.wait_for_timeout(300)
        ok('over-take blocked', 'Sisa stok hanya 7' in await pg.inner_text('[data-e=qty]'), await pg.inner_text('[data-e=qty]'))
        d=await LS(pg); ok('no extra log', len(d['logs'])==1)
        # 4 barang masuk yesterday
        yd=(datetime.date.today()-datetime.timedelta(days=1)).isoformat()
        await pg.locator('.seg button[data-k=in]').click(); await pg.wait_for_timeout(300)
        await pg.click('[data-pick=item]'); await pg.wait_for_timeout(450); await pg.locator('.sw .opt[data-v]').first.click(); await pg.wait_for_timeout(400)
        await pg.fill('#cQ','5'); await pg.fill('#cD',yd); await pg.click('#txc button.pri'); await pg.wait_for_timeout(500)
        d=await LS(pg); ok('masuk saved', len(d['ins'])==1)
        # take 10 today -> sisa 2
        await pg.locator('.seg button[data-k=out]').click(); await pg.wait_for_timeout(300)
        await pg.click('[data-pick=item]'); await pg.wait_for_timeout(450); await pg.locator('.sw .opt[data-v]').first.click(); await pg.wait_for_timeout(400)
        await pg.fill('#cQ','10'); await pg.wait_for_timeout(100)
        ok('low-stock warning shown', await pg.locator('.sw3').count()==1)
        await pg.click('#txc button.pri'); await pg.wait_for_timeout(500)
        # 6 delete masuk -> should be blocked (stock negative)
        await pg.evaluate("location.hash='riwayat'"); await pg.wait_for_timeout(300)
        await pg.locator('.seg button[data-k=in]').click(); await pg.wait_for_timeout(300)
        await pg.locator('.lrow').first.click(); await pg.wait_for_timeout(450); await pg.click('#tDel'); await pg.wait_for_timeout(450); await pg.click('#askOk'); await pg.wait_for_timeout(400)
        d=await LS(pg); ok('delete masuk blocked (negative)', len(d['ins'])==1 and 'minus' in await pg.inner_text('#toast'), await pg.inner_text('#toast'))
        # 7 delete out + undo
        await pg.locator('.seg button[data-k=out]').click(); await pg.wait_for_timeout(300)
        await pg.locator('.lrow').first.click(); await pg.wait_for_timeout(450); await pg.click('#tDel'); await pg.wait_for_timeout(450); await pg.click('#askOk'); await pg.wait_for_timeout(400)
        d=await LS(pg); n1=len(d['logs'])
        await pg.click('#toast .tu'); await pg.wait_for_timeout(300)
        d=await LS(pg); ok('delete + undo', n1==1 and len(d['logs'])==2, (n1,len(d['logs'])))
        # 5 edit to exceed
        await pg.locator('.lrow').first.click(); await pg.wait_for_timeout(450); await pg.click('#tEd'); await pg.wait_for_timeout(500)
        await pg.fill('#eQ','50'); await pg.locator('.sw form button.pri').click(); await pg.wait_for_timeout(300)
        ok('edit exceeding blocked', 'Sisa stok hanya' in await pg.inner_text('.sw [data-e=qty]'))
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
        # edit date earlier than masuk causing negative
        await pg.locator('.lrow').first.click(); await pg.wait_for_timeout(450); await pg.click('#tEd'); await pg.wait_for_timeout(500)
        fut=(datetime.date.today()+datetime.timedelta(days=3)).isoformat()
        await pg.fill('#eQ','1'); await pg.fill('#eD',fut); await pg.locator('.sw form button.pri').click(); await pg.wait_for_timeout(400)
        d=await LS(pg); ok('future date blocked', all(l['date']!=fut for l in d['logs']) and 'melebihi' in await pg.inner_text('.sw [data-e=date]'), [l['date'] for l in d['logs']])
        await pg.keyboard.press('Escape'); await pg.wait_for_timeout(300)
        # 8 rename person
        await pg.evaluate("location.hash='data'"); await pg.wait_for_timeout(300)
        await pg.locator('.segd button[data-k=karyawan]').click(); await pg.wait_for_timeout(300)
        await pg.locator('[data-ep]').first.click(); await pg.wait_for_timeout(450); await pg.fill('#pN','budi santosa'); await pg.click('.sw form button.pri'); await pg.wait_for_timeout(400)
        d=await LS(pg); ok('rename person updates logs', all(l['name']=='Budi Santosa' for l in d['logs']))
        # 9 delete division with people
        await pg.locator('.segd button[data-k=divisi]').click(); await pg.wait_for_timeout(300)
        await pg.locator('[data-dd="HRD"]').click(); await pg.wait_for_timeout(300)
        ok('delete div with people blocked', 'masih memiliki' in await pg.inner_text('#toast'))
        # rename division
        await pg.locator('[data-ed="HRD"]').click(); await pg.wait_for_timeout(450); await pg.fill('#dN','human resources'); await pg.click('.sw form button.pri'); await pg.wait_for_timeout(400)
        d=await LS(pg); ok('rename div cascades', d['people'][0]['div']=='Human Resources' and all(l['div']=='Human Resources' for l in d['logs']))
        # 12 XSS
        await pg.locator('.segd button[data-k=barang]').click(); await pg.wait_for_timeout(300)
        await pg.click('#dAdd'); await pg.wait_for_timeout(450); await pg.fill('#fN','<img src=x onerror=alert(1)>'); await pg.fill('#fI','5'); await pg.click('.sw form button.pri'); await pg.wait_for_timeout(500)
        for v in ['beranda','riwayat','laporan','data']:
            await pg.evaluate(f"location.hash='{v}'"); await pg.wait_for_timeout(300)
        ok('no script injection', not dialogs, dialogs)
        # 10 laporan nav
        await pg.evaluate("location.hash='laporan'"); await pg.wait_for_timeout(300)
        ok('next month disabled', await pg.locator('#mN').is_disabled())
        await pg.click('#mP'); await pg.wait_for_timeout(300)
        ok('prev month renders', await pg.locator('#hK').count()==1)
        await pg.click('#mN'); await pg.wait_for_timeout(300)
        # 11 backup / wipe / restore
        await pg.evaluate("location.hash='data'"); await pg.wait_for_timeout(300)
        await pg.locator('.segd button[data-k=atur]').click(); await pg.wait_for_timeout(300)
        async with pg.expect_download() as dl: await pg.click('#bBak')
        f=await dl.value; path=OUT+'/backup.json'; await f.save_as(path)
        bk=json.load(open(path)); ok('backup has data', len(bk['items'])==2 and len(bk['logs'])==2)
        await pg.click('#bWipe'); await pg.wait_for_timeout(450); await pg.click('#askOk'); await pg.wait_for_timeout(400)
        d=await LS(pg); ok('wipe', len(d['items'])==0)
        await pg.evaluate("location.hash='data'"); await pg.wait_for_timeout(200)
        await pg.locator('.segd button[data-k=atur]').click(); await pg.wait_for_timeout(300)
        async with pg.expect_file_chooser() as fc: await pg.click('#bRes')
        await (await fc.value).set_files(path); await pg.wait_for_timeout(500); await pg.click('#askOk'); await pg.wait_for_timeout(400)
        d=await LS(pg); ok('restore', len(d['items'])==2 and len(d['logs'])==2)
        # reload persistence
        await pg.reload(); await pg.wait_for_timeout(500); d=await LS(pg); ok('persist after reload', len(d['logs'])==2)
        ok('no page errors', not errs, errs)
        await b.close()
    print('TOTAL', sum(1 for r in res if r[1]), '/', len(res))
asyncio.run(main())
