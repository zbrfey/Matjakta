const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');const {pathToFileURL}=require('node:url');
(async()=>{
 const data=JSON.parse(fs.readFileSync(path.join(__dirname,'sources.json'),'utf8'));
 assert.ok(data.offers.length>500,'Coverage must expand beyond the original selected products');
 assert.equal(Object.values(data.coverage).reduce((sum,c)=>sum+c.reviewedPages.length,0),137);
 const ids=new Set();for(const o of data.offers){assert.ok(!ids.has(o.id));ids.add(o.id);assert.ok(fs.existsSync(path.join(__dirname,o.image)));assert.ok(o.price===null?o.offerLabel:o.price>0);}
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 try{
  const p=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});const errors=[];p.on('pageerror',e=>errors.push(e.message));
  await p.goto(process.argv[2]||pathToFileURL(path.join(__dirname,'index.html')).href);await p.locator('[data-view="flyers"]').click();
  const sourceInfo=async(id)=>{await p.locator(`#reader [data-product="${id}"]`).click();await p.locator("#quick-info").click();};
  await p.locator('.publication[data-open="kiwi"]').click();
  const firstPageNames=await p.locator('[data-reader-page="1"] .flyer-product').evaluateAll(groups=>groups.map(g=>g.getAttribute('aria-label')).join(' '));
  for(const term of [/tynnribbe/i,/klementiner/i,/julebrus/i,/pinnekjøtt/i,/kål/i])assert.match(firstPageNames,term,'All five products in the supplied KIWI example');
  await p.locator('[data-reader-page="1"] .reader-page').evaluate(img=>img.decode());await p.screenshot({path:path.join(__dirname,'coverage-catalog/kiwi-controls-mobile.png')});
  await p.locator('[data-close="reader"]').click();await p.locator('.publication[data-open="meny"]').click();
  assert.equal(await p.locator('[data-reader-page="1"] .flyer-product').count(),5,'All five MENY cover offers get controls');
  await p.locator('[data-reader-page="1"] .reader-page').evaluate(img=>img.decode());await p.screenshot({path:path.join(__dirname,'coverage-catalog/meny-controls-mobile.png')});
  for(const [id,label] of [['coverage-meny-p01-fiskeloins','20 % rabatt'],['coverage-meny-p01-jacobs','3 for 2']]){
   await sourceInfo(id);assert.match(await p.locator('.product-price').textContent(),new RegExp(label));
   assert.equal(await p.locator('#product-body').evaluate(el=>/NaN|null|undefined/.test(el.textContent)),false);
   await p.locator('#product-save').click();await p.locator('[data-close="product-sheet"]').click();
   await p.locator(`[data-product="${id}"]`).click();assert.equal(await p.locator("#quick-add").getAttribute("aria-pressed"),"true");await p.locator('[data-close="product-actions"]').click();
  }
  await p.locator('[data-close="reader"]').click();await p.locator('[data-view="list"]').click();
  assert.equal(await p.locator('.list-row').count(),2);assert.match(await p.locator('#shopping-list').textContent(),/20 % rabatt/);assert.match(await p.locator('#shopping-list').textContent(),/3 for 2/);
  await p.reload();assert.equal(await p.locator('.list-row').count(),2);
  await p.locator('[data-view="deals"]').click();await p.locator('#search').fill('fiskeloins');assert.ok(await p.locator('.offer').count()>=1,'New flyer products are searchable');
  assert.match(await p.locator('#offers').textContent(),/20 % rabatt/);assert.deepEqual(errors,[]);
  console.log(`PASS: ${data.offers.length} mapped offers, 137 reviewed pages, both supplied examples, percentage/multibuy details and list persistence, plus cross-store product search.`);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exit(1)});
