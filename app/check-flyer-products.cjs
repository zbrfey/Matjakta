const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {findChrome}=require('./test-chrome.cjs');
(async()=>{
 const executablePath=findChrome();
 const browser=await chromium.launch({headless:true,...(executablePath?{executablePath}:{})});
 try{
  const p=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});p.setDefaultTimeout(6000);
  const errors=[];p.on('pageerror',e=>errors.push(e.message));const data=JSON.parse(fs.readFileSync(path.join(__dirname,'sources.json'),'utf8'));
  await p.goto(process.argv[2]||pathToFileURL(path.join(__dirname,'index.html')).href);await p.locator('[data-view="flyers"]').click();
  let checked=0;const hits=[];
  for(const chain of data.sources){
   await p.locator(`.publication[data-open="${chain.id}"]`).click();
   const expected=data.offers.filter(o=>o.chain===chain.id);assert.equal(await p.locator('#reader .flyer-product').count(),expected.length);
   assert.equal(await p.locator('#reader .flyer-info,#reader .flyer-add').count(),0,'No persistent flyer action buttons');
   for(const width of [320,390,780]){
    await p.setViewportSize({width,height:844});
    const geometry=await p.locator('.flyer-product').evaluateAll(products=>products.map(el=>{
     el.scrollIntoView({block:'center',inline:'center',behavior:'instant'});const r=el.getBoundingClientRect(),s=el.closest('.reader-sheet').getBoundingClientRect();const hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);
     return {id:el.dataset.product,bounds:[(r.left-s.left)/s.width,(r.top-s.top)/s.height,(r.right-s.left)/s.width,(r.bottom-s.top)/s.height],background:getComputedStyle(el).backgroundColor,text:el.textContent,hit:hit?.dataset.product||hit?.id||hit?.tagName};
    }));
    for(const item of geometry){const o=expected.find(o=>o.id===item.id);for(let n=0;n<4;n++)assert.ok(Math.abs(item.bounds[n]-o.bounds[n])<.001);assert.equal(item.text,'');assert.equal(item.background,'rgba(0, 0, 0, 0)');if(item.hit!==item.id)hits.push(item.id+' center hits '+item.hit+' at '+width);}
   }
   checked+=expected.length;await p.keyboard.press('Escape');
  }
  assert.equal(checked,data.offers.length);assert.ok(checked>=100,'Must have substantial clickable offers');assert.deepEqual(hits,[],'Each product photo center opens its own action panel');
  // Pick a real priced offer on page 1 (or earliest page) of REMA 1000
  const remaOffer=data.offers.filter(o=>o.chain==='rema'&&o.price!==null).sort((a,b)=>a.page-b.page)[0]||data.offers.find(o=>o.chain==='rema');
  assert.ok(remaOffer,'REMA 1000 must have at least one offer');
  await p.setViewportSize({width:390,height:844});await p.locator('.publication[data-open="rema"]').click();
  const product=p.locator(`[data-product="${remaOffer.id}"]`),dialog=p.locator('#product-actions');
  await product.scrollIntoViewIfNeeded();
  const reader=p.locator('#reader-viewport');const top=await reader.evaluate(el=>el.scrollTop);
  await product.tap();assert.equal(await dialog.evaluate(el=>el.open),true);assert.equal(await p.locator('#quick-title').textContent(),remaOffer.name);
  assert.equal(await p.locator('#quick-add').getAttribute('aria-pressed'),'false');
  await dialog.evaluate(el=>el.getAnimations().forEach(a=>a.finish()));await p.screenshot({path:path.join(__dirname,'app-product-actions.png')});
  await p.touchscreen.tap(8,170);assert.equal(await dialog.evaluate(el=>el.open),false,'Tap outside dismisses');await p.waitForFunction(t=>Math.abs(document.getElementById('reader-viewport').scrollTop-t)<2,top);
  assert.equal(await p.locator('#nav-count').textContent(),'0','Outside tap does not add anything');
  await product.tap();await p.locator('#quick-add').tap();assert.equal(await dialog.evaluate(el=>el.open),false);assert.equal(await p.locator('#nav-count').textContent(),'1');
  await product.tap();assert.equal(await p.locator('#quick-add').getAttribute('aria-pressed'),'true');assert.match(await p.locator('#quick-add').innerText(),/Lagt til/);
  await p.locator('#quick-info').tap();assert.equal(await dialog.evaluate(el=>el.open),false);assert.equal(await p.locator('#product-sheet').evaluate(el=>el.open),true);
  assert.equal(await p.locator('#product-title').textContent(),remaOffer.name);assert.equal(await p.locator('#product-save').getAttribute('aria-pressed'),'true');assert.ok(await p.locator('.related-product').count()>=1);
  await p.locator('[data-close="product-sheet"]').click();await p.waitForFunction(t=>Math.abs(document.getElementById('reader-viewport').scrollTop-t)<2,top);
  await product.focus();await p.keyboard.press('Enter');assert.equal(await dialog.evaluate(el=>el.open),true);await p.keyboard.press('Escape');assert.equal(await dialog.evaluate(el=>el.open),false);assert.equal(await p.locator('#reader').evaluate(el=>el.open),true);
  assert.equal(await product.evaluate(el=>el===document.activeElement),true,'Escape restores focus');
  for(let n=0;n<4;n++)await p.locator('#reader-viewport').press('+');await product.click();assert.equal(await dialog.evaluate(el=>el.open),true,'Product taps remain aligned after zoom');await p.keyboard.press('Escape');await p.locator('#reader-viewport').press('0');
  await p.keyboard.press('Escape');
  const sparOffer=data.offers.find(o=>o.chain==='spar');
  assert.ok(sparOffer,'SPAR must have at least one offer');
  for(const width of [320,390,1280]){
   await p.setViewportSize({width,height:844});await p.locator('.publication[data-open="spar"]').click();await p.locator(`[data-product="${sparOffer.id}"]`).click();
   const info=await p.locator('#quick-info').boundingBox(),add=await p.locator('#quick-add').boundingBox(),popup=await dialog.boundingBox();
   assert.ok(info.width>=130&&add.width>=130&&info.height>=100&&add.height>=100,'Two generous mobile touch areas');assert.ok(Math.abs(info.width-add.width)<1);assert.ok(info.x+info.width<=add.x+1);
   assert.ok(popup.x>=0&&popup.x+popup.width<=width&&popup.y>=0&&popup.y+popup.height<=844,'Popup stays on-screen');
   if(width===390){await dialog.evaluate(el=>el.getAnimations().forEach(a=>a.finish()));await p.screenshot({path:path.join(__dirname,'app-product-actions-spar.png')});}
   await p.locator('[data-close="product-actions"]').click();await p.keyboard.press('Escape');
  }
  // The reader shows the app's own tab menu: a tab closes the paper and switches view.
  await p.locator('.publication[data-open="spar"]').click();assert.equal(await p.locator('.reader-nav [data-reader-view="flyers"]').getAttribute('aria-current'),'page');
  assert.equal(await p.locator('#reader-nav-count').textContent(),'1','Reader tab menu shows the list badge');
  await p.locator('.reader-nav [data-reader-view="list"]').click();assert.equal(await p.locator('#reader').evaluate(el=>el.open),false,'Reader tab closes the paper');
  assert.equal(await p.locator('#list-panel').isVisible(),true,'Reader tab opens Handleliste');assert.equal(await p.locator('.list-row').count(),1);
  await p.locator('[data-view="flyers"]').click();
  await p.locator('[data-view="list"]').click();assert.equal(await p.locator('.list-row').count(),1);await p.reload();assert.equal(await p.locator('.list-row').count(),1);
  // Sharing: formatted text, and a shared-list link opening a save dialog for the recipient.
  const text=await p.evaluate(()=>{let t='';window.MatjaktaAndroid={share:(_,x)=>t=x};document.querySelector('[data-action="share"]').click();delete window.MatjaktaAndroid;return t;});
  assert.match(text,/^🛒 Handleliste fra Matjakta/);assert.match(text,/\n☐ /);
  const secondOffer=data.offers.find(o=>o.id!==remaOffer.id&&o.price!==null);
  const enc=t=>Buffer.from(t,'utf8').toString('base64url');
  await p.goto(p.url().split('#')[0]+'#liste=v1.'+enc(JSON.stringify({v:1,i:[secondOffer.id,'gone-item'],n:'Husk handlenett'})));
  const sharedDialog=p.locator('#shared-list');await sharedDialog.waitFor({state:'visible'});
  assert.equal(await p.locator('.shared-row').count(),1);assert.match(await p.locator('.shared-missing').innerText(),/1 vare er ikke lenger/);assert.match(await p.locator('.shared-note').innerText(),/Husk handlenett/);
  assert.equal(p.url().includes('#liste'),false,'Shared payload is cleared from the address bar');
  await p.locator('#save-shared').click();assert.equal(await sharedDialog.evaluate(el=>el.open),false);assert.equal(await p.locator('.list-row').count(),2,'Shared items merge into the list');
  assert.equal(await p.locator('#note-text').inputValue(),'Husk handlenett');
  assert.deepEqual(errors,[]);
  console.log(`PASS: ${checked} clear clickable product areas across all stores and responsive widths; two-sided product popup, outside dismissal, add/remove state, details, focus, zoom alignment, shopping-list persistence, share text and shared-list links.`);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
