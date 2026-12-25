import asyncio, sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(); c=await b.new_context(viewport={'width':360,'height':740},is_mobile=True,has_touch=True)
        m=await c.new_page(); E=[]; m.on('pageerror',lambda e:E.append(str(e)))
        await m.goto('http://localhost:3311/app/'); await m.wait_for_timeout(800)
        await m.fill('#s_shop','G'); await m.fill('#s_owner','K'); await m.evaluate("document.getElementById('s_pin').value='246810';doSetup()"); await m.wait_for_timeout(1200)
        await m.evaluate("""closeModal&&closeModal();me={id:'owner',role:'owner'};
          for(let i=0;i<2000;i++){ const p=newProduct({name:'Produit '+i,price:100+(i%50)*100,cost:80+(i%50)*80,min:3,cat:'C'+(i%5)}); p.stock=50; db.products.push(p); }
          const P=db.products, t0=Date.now();
          for(let k=0;k<20000;k++){ const a=P[(k*7)%P.length], b2=P[(k*13)%P.length]; const d=new Date(t0-(k%60)*864e5-(k%600)*6e4).toISOString();
            db.sales.push({id:uid(),no:20000-k,date:d,user:'owner',pay:k%3?'cash':'momo',items:[{pid:a.id,name:a.name,qty:1,price:a.price,cost:a.cost,mult:1},{pid:b2.id,name:b2.name,qty:2,price:b2.price,cost:b2.cost,mult:1}],sub:a.price+2*b2.price,total:a.price+2*b2.price,discount:0}); }
          db.sales.sort((x,y)=>x.date<y.date?1:-1); saveLocalNow(); 1""")
        mode=sys.argv[1] if len(sys.argv)>1 else 'all'
        cdp=await c.new_cdp_session(m); await cdp.send('Emulation.setCPUThrottlingRate',{'rate':6})
        for ess in ['true','false']:
            await m.evaluate(f"db.settings.essentiel={ess};go('stock')")
            r=[]
            for i in range(3): r.append(await m.evaluate("(async()=>{const t=performance.now();go('home');await new Promise(r=>requestAnimationFrame(()=>setTimeout(r,0)));return performance.now()-t})()"))
            r.sort(); print('accueil essentiel='+ess, round(r[1]),'ms', flush=True)
        await cdp.send('Profiler.enable'); await cdp.send('Profiler.setSamplingInterval',{'interval':200})
        for ess in ['true','false']:
            await m.evaluate(f"db.settings.essentiel={ess};go('stock')")
            await cdp.send('Profiler.start'); await m.evaluate("go('home')"); prof=(await cdp.send('Profiler.stop'))['profile']
            nodes={n['id']:n for n in prof['nodes']}; self={}
            dt=prof['timeDeltas']; 
            for sid,d in zip(prof['samples'],dt):
                n=nodes[sid]; cf=n['callFrame']; k=(cf['functionName'] or '(anon)')+':'+str(cf['lineNumber']+1); self[k]=self.get(k,0)+d
            tot=sum(self.values()); print('--- essentiel',ess,'total',round(tot/1000),'ms')
            # inclusive: build parent map
            par={}
            for n in prof['nodes']:
                for ch in n.get('children',[]): par[ch]=n['id']
            inc={}
            for sid,d in zip(prof['samples'],dt):
                seen=set(); x=sid
                while x in nodes:
                    cf=nodes[x]['callFrame']; k=(cf['functionName'] or '(anon)')+':'+str(cf['lineNumber']+1)
                    if k not in seen: inc[k]=inc.get(k,0)+d; seen.add(k)
                    x=par.get(x)
            for k,v in sorted(inc.items(),key=lambda x:-x[1])[:22]: print('  incl',round(v/1000),k)
            for k,v in sorted(self.items(),key=lambda x:-x[1])[:10]: print('  self',round(v/1000),k)
        if mode=='all':
            fns=['todayNums()','computeAlerts()','alertCount()','todoList&&todoList()','dayReport()']
            for f in fns:
                t=await m.evaluate(f"(()=>{{const t=performance.now();try{{ {f} }}catch(e){{return 'ERR '+e.message}};return Math.round(performance.now()-t)}})()"); print(f, t, flush=True)
        print('ERR',E[:2]); await b.close()
asyncio.run(main())
