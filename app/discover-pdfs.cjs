const {chromium}=require('playwright-core');
const fs=require('node:fs');const path=require('node:path');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 try{
  if(process.argv.includes('--meny')){
   const page=await browser.newPage({acceptDownloads:true});
   page.on('request',req=>{if(/pdf|download/i.test(req.url()))console.log('PDF request',req.url());});
   page.on('download',async download=>{console.log('Download',download.suggestedFilename());await download.saveAs(path.join(__dirname,'pdfs','meny.pdf'));});
   await page.goto('https://kundeavis.meny.no/',{waitUntil:'networkidle',timeout:40000});
   await page.locator('#modDownloadPdfBtn').click();
   console.log((await page.locator('body').innerText()).slice(-5000));
   console.log(await page.locator('a[href]').evaluateAll(a=>a.filter(e=>/pdf|download/i.test(e.href)).map(e=>({text:e.textContent,href:e.href}))));
   return;
  }
  const sources=[['rema','https://www.rema.no/kampanjer/'],['kiwi','https://kiwi.no/'],['meny','https://meny.no/kampanjer'],['spar','https://spar.no/spar-kundeavis']];
  const results=await Promise.allSettled(sources.map(async([name,url])=>{
   const page=await browser.newPage();const observed=new Set();
   page.on('request',request=>{const u=request.url();if(/\.pdf|kundeavis|leaflet|catalog|incito|tilbudsavis/i.test(u)&&!u.includes('google')&&!u.includes('facebook'))observed.add(u);});
   await page.goto(url,{waitUntil:'domcontentloaded',timeout:40000});
   await page.waitForLoadState('networkidle',{timeout:12000}).catch(()=>{});
   const input=page.locator('input[placeholder="Postnummer"]').first();
   if(await input.count()){await input.fill('0150');await input.press('Enter');await page.waitForLoadState('networkidle',{timeout:12000}).catch(()=>{});}
   const detail=await page.evaluate(()=>({frames:[...document.querySelectorAll('iframe')].map(x=>x.src),links:[...document.querySelectorAll('a[href]')].map(x=>({text:x.textContent.trim().slice(0,70),href:x.href})).filter(x=>/\.pdf|kundeavis|tilbudsavis/i.test(x.href)),buttons:[...document.querySelectorAll('button')].map(x=>x.textContent.trim()).filter(x=>/uke|avis/i.test(x)).slice(0,15)}));
   fs.writeFileSync(path.join(__dirname,'research',name+'-browser.json'),JSON.stringify({observed:[...observed],...detail},null,2));
   await page.close();return {name,observed:[...observed].slice(-25),...detail};
  }));
  for(const result of results)console.log(result.status==='fulfilled'?JSON.stringify(result.value):String(result.reason));
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exit(1);});
