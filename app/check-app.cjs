const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');const path=require('node:path');const fs=require('node:fs');const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({headless:true,executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'});
 try{
  const page=await browser.newPage({viewport:{width:420,height:915},deviceScaleFactor:1});page.setDefaultTimeout(6000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  const baseUrl=process.argv[2]||pathToFileURL(path.join(__dirname,'index.html')).href;
  const allowedOrigin=new URL(baseUrl).origin;
  const manifest=JSON.parse(fs.readFileSync(path.join(__dirname,'sources.json'),'utf8'));
  const selectedOffers=manifest.offers.filter(offer=>!offer.flyerOnly);
  // "På nett" feed (app/online.js, from Datohylla). Optional: the flyer checks count flyer cards only.
  const onlineFile=path.join(__dirname,'online.js');
  const onlineFeed=fs.existsSync(onlineFile)?JSON.parse(fs.readFileSync(onlineFile,'utf8').replace(/^window\.MATJAKTA_ONLINE = /,'').replace(/;\s*$/,'')):null;
  const onlineSources=onlineFeed?.items?.length?1:0;
  // Shops' own catalogs (app/catalogs.js, scripts/import-catalog.py): extra papers whose products join "På nett".
  const catalogsFile=path.join(__dirname,'catalogs.js');const today=new Date().toISOString().slice(0,10);
  const catalogs=(fs.existsSync(catalogsFile)?JSON.parse(fs.readFileSync(catalogsFile,'utf8').replace(/^[\s\S]*?window\.MATJAKTA_CATALOGS = /,'').replace(/;\s*$/,'')):[]).filter(c=>c.items?.length&&(!c.validUntil||c.validUntil>=today));
  const catalogItems=catalogs.flatMap(c=>c.items);const listedCatalogItems=catalogItems.filter(item=>!item.repeat);
  const papers=onlineSources+catalogs.length;
  const network=[];page.on('request',request=>{if(/^https?:/.test(request.url())&&new URL(request.url()).origin!==allowedOrigin)network.push(request.url());});
  await page.goto(baseUrl);
  assert.equal(await page.locator('.offer:not(.is-online)').count(),selectedOffers.filter(offer=>offer.category==='dinner').length);
  assert.ok(manifest.offers.length>=100,'Expanded selection must contain at least 100 products.');
  const firstChains=await page.locator('.offer-chain').allTextContents();
  assert.equal(new Set(firstChains.slice(0,5)).size,5,'First five dinner offers should represent all five chains.');
  assert.equal(await page.locator('.chain').count(),5+onlineSources);
  await page.locator('#search').fill('laksefilet');
  assert.ok(await page.locator('.offer').count()>=1);
  const salmonCard=page.locator('.offer').filter({has:page.locator('[data-save="salmon"]')});
  assert.match(await salmonCard.innerText(),/149/);
  await salmonCard.locator('.source-link').click();
  assert.equal(await page.locator('#reader').evaluate(el=>el.open),true);
  assert.equal(await page.locator('.reader-sheet').count(),31);
  assert.equal(await page.locator('#reader-position').textContent(),'Side 13 av 31');
  assert.equal(await page.locator('#previous,#next,#page-select').count(),0);
  await page.locator('[data-reader-page="13"] img').evaluate(image=>image.decode());
  const initialTop=await page.locator('#reader-viewport').evaluate(el=>el.scrollTop);
  await page.locator('#reader-viewport').hover();await page.mouse.wheel(0,850);
  await page.waitForFunction(top=>document.querySelector('#reader-viewport').scrollTop>top+500,initialTop);
  await page.waitForFunction(()=>document.querySelector('#reader-position').textContent!=='Side 13 av 31');
  const positionBeforeZoom=await page.locator('#reader-position').textContent();
  await page.locator('#reader-viewport').press('+');assert.equal(await {textContent:()=>page.evaluate(()=>Math.round(document.getElementById('reader-pages').offsetWidth/document.getElementById('reader-viewport').clientWidth*100)+' %')}.textContent(),'125 %');
  assert.equal(await page.locator('#reader-position').textContent(),positionBeforeZoom);
  await page.locator('#reader-viewport').press('0');
  await page.locator('#reader-viewport').evaluate(el=>el.scrollTop=document.querySelector('[data-reader-page="31"]').offsetTop);
  await page.waitForFunction(()=>document.querySelector('#reader-position').textContent==='Side 31 av 31');
  await page.locator('[data-reader-page="31"] img').evaluate(image=>image.decode());
  await page.locator('#reader-viewport').evaluate(el=>el.scrollTop=0);
  await page.waitForFunction(()=>document.querySelector('#reader-position').textContent==='Side 1 av 31');
  assert.equal(fs.readFileSync(path.join(__dirname,'pdfs/kiwi.pdf')).subarray(0,4).toString(),'%PDF');
  await page.keyboard.press('Escape');
  await page.locator('[data-save="salmon"]').click();
  await page.locator('[data-view="list"]').click();assert.match(await page.locator('#shopping-list').innerText(),/Laksefilet/);
  await page.locator('[data-view="flyers"]').click();assert.equal(await page.locator('.publication').count(),5+papers);
  await page.locator('[data-open="rema"]').filter({has:page.locator('.pub-cover')}).click();
  
  assert.equal(await page.locator('.reader-sheet').count(),27);
  await page.locator('#reader-viewport').evaluate(el=>el.scrollTop=document.querySelector('[data-reader-page="27"]').offsetTop);
  await page.waitForFunction(()=>document.querySelector('#reader-position').textContent==='Side 27 av 27');
  await page.keyboard.press('Escape');
  await page.locator('[data-action="preferences"]:visible').first().click();
  await page.locator('[data-preferred="extra"]').uncheck();
  await page.locator('[data-close="preferences-dialog"]').last().click();
  assert.equal(await page.locator('.publication').count(),4+papers);
  await page.reload();assert.equal(await page.locator('.publication').count(),4+papers);assert.equal(await page.locator('#nav-count').textContent(),'1');
  await page.locator('[data-action="preferences"]:visible').first().click();await page.locator('[data-preferred="extra"]').check();await page.locator('[data-close="preferences-dialog"]').last().click();
  await page.locator('[data-view="deals"]').click();
  await page.locator('[data-category="all"]').click();
  assert.equal(await page.locator('.offer:not(.is-online)').count(),selectedOffers.length);
  for(const chain of manifest.sources){
    await page.locator(`[data-chain="${chain.id}"]`).click();
    assert.equal(await page.locator('.offer').count(),selectedOffers.filter(offer=>offer.chain===chain.id).length);
    assert.ok(await page.locator('.offer').count()>=16,'Each chain has a substantial selection');
    await page.locator(`[data-chain="${chain.id}"]`).click();
  }
  if(onlineFeed){
    await page.locator('[data-chain="online"]').click();
    assert.equal(await page.locator('.offer').count(),onlineFeed.items.length+listedCatalogItems.length,'På nett shows every online offer, catalog repeats once');
    assert.equal(await page.locator('.offer.is-online').count(),onlineFeed.items.length+listedCatalogItems.length);
    for(const item of onlineFeed.items){assert.equal(fs.existsSync(path.join(__dirname,item.image)),true,item.id+' image');assert.match(item.url,/^https:\/\//,item.id+' link');assert.ok(item.price>0,item.id+' price');}
    assert.equal(new Set(onlineFeed.items.map(item=>item.id)).size,onlineFeed.items.length,'online ids are unique');
    const ad=onlineFeed.items.find(item=>item.affiliate);
    if(ad){
      await page.locator(`.offer-image[data-product-info="${ad.id}"]`).click();
      assert.equal(await page.locator('#product-body a.buy-button').getAttribute('href'),ad.url);
      assert.match(await page.locator('#product-body a.buy-button').getAttribute('rel'),/sponsored/);
      await assert.doesNotReject(page.locator('#product-body .ad-label').waitFor());
      await page.locator('#product-save').click();await page.keyboard.press('Escape');
      await page.locator('[data-view="list"]').click();
      assert.equal(await page.locator(`#shopping-list a[href="${ad.url}"]`).count(),1,'online item links to the shop from the list');
      await page.locator(`#shopping-list [data-save="${ad.id}"]`).click();
      await page.locator('[data-view="deals"]').click();
    }
    await page.locator('[data-chain="online"]').click();
    if(onlineFeed.avis){
      const placed=onlineFeed.items.filter(item=>item.page);
      for(let n=1;n<=onlineFeed.avis.pages;n++)assert.equal(fs.existsSync(path.join(__dirname,onlineFeed.avis.path,`${String(n).padStart(2,'0')}.jpg`)),true,'Nettavisa page '+n);
      for(const item of placed){const [l,t,r,b]=item.bounds;assert.ok(l>=0&&t>=0&&r<=1&&b<=1&&r>l&&b>t,item.id+' bounds');assert.ok(item.page>=1&&item.page<=onlineFeed.avis.pages,item.id+' page');}
      await page.locator('[data-view="flyers"]').click();
      await page.locator('.publication[data-open="online"]').click();
      assert.equal(await page.locator('.reader-sheet').count(),onlineFeed.avis.pages);
      assert.equal(await page.locator('.flyer-product').count(),placed.length,'every placed online item is tappable');
      assert.equal(await page.locator('#pdf-link').isHidden(),true,'Nettavisa has no PDF');
      await page.keyboard.press('Escape');
      await page.locator('[data-view="deals"]').click();
    }
  }
  for(const catalog of catalogs){
    for(let n=1;n<=catalog.pages;n++)assert.equal(fs.existsSync(path.join(__dirname,catalog.path,`${String(n).padStart(2,'0')}.jpg`)),true,catalog.id+' page '+n);
    for(const item of catalog.items){const [l,t,r,b]=item.bounds;assert.ok(l>=0&&t>=0&&r<=1&&b<=1&&r>l&&b>t,item.id+' bounds');assert.ok(item.page>=1&&item.page<=catalog.pages,item.id+' page');assert.equal(fs.existsSync(path.join(__dirname,item.image)),true,item.id+' image');assert.match(item.url,/^https:\/\//,item.id+' link');assert.ok(item.price>0,item.id+' price');assert.equal(item.paper,catalog.id);}
    assert.equal(new Set(catalog.items.map(item=>item.id)).size,catalog.items.length,catalog.id+' ids are unique');
    await page.locator('[data-view="flyers"]').click();
    await page.locator(`.publication[data-open="${catalog.id}"]`).click();
    assert.equal(await page.locator('.reader-sheet').count(),catalog.pages);
    assert.equal(await page.locator('.flyer-product').count(),catalog.items.length,'every catalog product is tappable');
    assert.equal(await page.locator('#pdf-link').isHidden(),true,'catalog PDF is not bundled');
    await page.keyboard.press('Escape');
    // From "På nett", a catalog product's sheet leads back to its page in the catalog.
    const item=listedCatalogItems.find(i=>i.paper===catalog.id);
    await page.locator('[data-view="deals"]').click();await page.locator('[data-chain="online"]').click();
    await page.locator(`.offer-image[data-product-info="${item.id}"]`).click();
    assert.match(await page.locator('#product-body .product-note').innerText(),/gjelder til/);
    await page.locator('#product-body .product-source').click();
    assert.equal(await page.locator('#reader-title').textContent(),catalog.title);
    await page.waitForFunction(p=>document.querySelector('#reader-position').textContent.startsWith(`Side ${p} `),item.page);
    await page.keyboard.press('Escape');
    // Hiding the catalog under Mine butikker hides its products too.
    await page.locator('[data-action="preferences"]:visible').first().click();await page.locator(`[data-preferred="${catalog.id}"]`).uncheck();await page.locator('[data-close="preferences-dialog"]').last().click();
    assert.equal(await page.locator('.offer').count(),onlineFeed.items.length+listedCatalogItems.length-listedCatalogItems.filter(i=>i.paper===catalog.id).length);
    await page.locator('[data-action="preferences"]:visible').first().click();await page.locator(`[data-preferred="${catalog.id}"]`).check();await page.locator('[data-close="preferences-dialog"]').last().click();
    await page.locator('[data-chain="online"]').click();
  }
  if(papers){
    // Store choices saved before På nett and the catalogs existed get the new papers switched on.
    await page.evaluate(()=>localStorage.setItem('matkupp-app-v2',JSON.stringify({view:'flyers',saved:[],preferred:['rema','kiwi','extra','meny','spar']})));
    await page.reload();assert.equal(await page.locator('.publication').count(),5+papers,'new papers start switched on');
    await page.locator('[data-view="deals"]').click();
  }
  for(const offer of manifest.offers){assert.equal(fs.existsSync(path.join(__dirname,offer.image)),true,offer.id+' crop');assert.ok(offer.price===null?Boolean(offer.offerLabel):offer.price>0&&Number.isFinite(offer.price),offer.id+' price or offer terms');assert.ok(offer.page>=1&&offer.page<=manifest.sources.find(s=>s.id===offer.chain).pages,offer.id+' source page');}
  let count=0;for(const source of manifest.sources){assert.equal(fs.readFileSync(path.join(__dirname,source.pdf)).subarray(0,4).toString(),'%PDF');if(/^https?:/.test(baseUrl)){const response=await page.request.head(new URL(source.pdf,baseUrl).href);assert.equal(response.status(),200,source.id+' hosted PDF');assert.match(response.headers()['content-type'],/application\/pdf/);}for(let n=1;n<=source.pages;n++){assert.equal(fs.existsSync(path.join(__dirname,`assets/${source.id}/${String(n).padStart(2,'0')}.jpg`)),true);count++;}}
  assert.equal(count,137);
  for(const width of [320,375,420,1280]){
   await page.setViewportSize({width,height:915});
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>window.innerWidth),false,'Overflow at '+width);
   await page.locator('[data-view="deals"]').click();
   await page.locator('[data-category="dinner"]').click();
   assert.equal(await page.locator('.price-row').evaluateAll(rows=>rows.some(row=>row.children[0].getBoundingClientRect().right>row.children[1].getBoundingClientRect().left)),false,'Price overlap at '+width);
   if(width===420)await page.screenshot({path:path.join(__dirname,'app-offers.png')});
   await page.locator('[data-view="flyers"]').click();
   await page.locator('.publication img').evaluateAll(images=>Promise.all(images.map(image=>image.decode())));
   if(width===420)await page.screenshot({path:path.join(__dirname,'app-flyers.png'),fullPage:true});
  }
  await page.setViewportSize({width:420,height:915});
  await page.locator('.publication').filter({hasText:'Extra'}).click();await page.locator('[data-reader-page="1"] img').evaluate(image=>image.decode());
  assert.equal(await page.locator('.reader-sheet').count(),35);
  await page.locator('#reader-viewport').evaluate(el=>el.scrollTop=document.querySelector('[data-reader-page="2"]').offsetTop-240);
  await page.locator('[data-reader-page="2"] img').evaluate(image=>image.decode());
  await page.screenshot({path:path.join(__dirname,'app-reader.png')});
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
  console.log('PASS: continuous scrolling, wheel input, live reading position, source-page jumps, first/last-page reachability, zoom preserving reading position, flyer assets/PDFs, shared shopping list, saved preferences, and responsive layouts. No browser errors or external runtime requests.');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exit(1);});
