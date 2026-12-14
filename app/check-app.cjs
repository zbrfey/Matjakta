const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');const path=require('node:path');const fs=require('node:fs');const assert=require('node:assert/strict');
const {findChrome}=require('./test-chrome.cjs');
(async()=>{
 const executablePath=findChrome();
 const browser=await chromium.launch({headless:true,...(executablePath?{executablePath}:{})});
 try{
  const page=await browser.newPage({viewport:{width:420,height:915},deviceScaleFactor:1});page.setDefaultTimeout(6000);
  const errors=[];page.on('pageerror',error=>errors.push(error.message));
  const baseUrl=process.argv[2]||pathToFileURL(path.join(__dirname,'index.html')).href;
  const allowedOrigin=new URL(baseUrl).origin;
  const manifest=JSON.parse(fs.readFileSync(path.join(__dirname,'sources.json'),'utf8'));
  const extraFile=path.join(__dirname,'extra-chains.js');
  const extraFeed=fs.existsSync(extraFile)?JSON.parse(fs.readFileSync(extraFile,'utf8').replace(/^window\.MATJAKTA_EXTRA_CHAINS = /,'').replace(/;\s*$/,'')):null;
  const extraSources=extraFeed?.sources?.length||0;
  const selectedOffers=[...manifest.offers,...(extraFeed?.offers||[])].filter(offer=>!offer.flyerOnly);
  const onlineFile=path.join(__dirname,'online.js');
  const onlineFeed=fs.existsSync(onlineFile)?JSON.parse(fs.readFileSync(onlineFile,'utf8').replace(/^window\.MATJAKTA_ONLINE = /,'').replace(/;\s*$/,'')):null;
  const onlineSources=onlineFeed?.items?.length?1:0;
  const catalogsFile=path.join(__dirname,'catalogs.js');const today=new Date().toISOString().slice(0,10);
  const catalogs=(fs.existsSync(catalogsFile)?JSON.parse(fs.readFileSync(catalogsFile,'utf8').replace(/^[\s\S]*?window\.MATJAKTA_CATALOGS = /,'').replace(/;\s*$/,'')):[]).filter(c=>c.items?.length&&(!c.validUntil||c.validUntil>=today));
  const catalogItems=catalogs.flatMap(c=>c.items);const listedCatalogItems=catalogItems.filter(item=>!item.repeat);
  const papers=onlineSources+catalogs.length;
  const odaFile=path.join(__dirname,'oda.js');
  const odaFeed=fs.existsSync(odaFile)?JSON.parse(fs.readFileSync(odaFile,'utf8').replace(/^window\.MATJAKTA_ODA = /,'').replace(/;\s*$/,'')):null;
  const regionsFile=path.join(__dirname,'regions.js');
  const regionsFeed=fs.existsSync(regionsFile)?JSON.parse(fs.readFileSync(regionsFile,'utf8').replace(/^window\.MATJAKTA_REGIONS = /,'').replace(/;\s*$/,'')):null;
  const network=[];page.on('request',request=>{if(/^https?:/.test(request.url())&&new URL(request.url()).origin!==allowedOrigin)network.push(request.url());});
  await page.goto(baseUrl);
  assert.equal(await page.locator('.offer:not(.is-online)').count(),selectedOffers.filter(offer=>offer.category==='dinner').length);
  assert.ok(manifest.offers.length>=100,'Expanded selection must contain at least 100 products.');
  assert.equal(await page.locator('.chain').count(),5+extraSources+onlineSources);
  // Pick a real featured priced KIWI offer with page >= 2 (if available) to test search, reader jump, scrolling, and list
  const kiwiSource=manifest.sources.find(s=>s.id==='kiwi');
  const sampleOffer=selectedOffers.find(o=>o.chain==='kiwi'&&o.price!==null&&o.page>=2&&o.page<kiwiSource.pages)||selectedOffers.find(o=>o.chain==='kiwi'&&o.price!==null);
  assert.ok(sampleOffer,'KIWI must have a featured priced offer');
  await page.locator('[data-category="all"]').click();
  const searchWord=sampleOffer.name.split(/\s+/).find(w=>w.length>=4)||sampleOffer.name;
  await page.locator('#search').fill(searchWord.toLowerCase());
  assert.ok(await page.locator('.offer').count()>=1);
  const sampleCard=page.locator('.offer').filter({has:page.locator(`[data-save="${sampleOffer.id}"]`)}).first();
  await sampleCard.locator('.source-link').click();
  assert.equal(await page.locator('#reader').evaluate(el=>el.open),true);
  assert.equal(await page.locator('.reader-sheet').count(),kiwiSource.pages);
  assert.equal(await page.locator('#reader-position').textContent(),`Side ${sampleOffer.page} av ${kiwiSource.pages}`);
  assert.equal(await page.locator('#previous,#next,#page-select').count(),0);
  await page.locator(`[data-reader-page="${sampleOffer.page}"] img`).evaluate(image=>image.decode());
  const initialTop=await page.locator('#reader-viewport').evaluate(el=>el.scrollTop);
  await page.locator('#reader-viewport').hover();await page.mouse.wheel(0,850);
  await page.waitForFunction(top=>document.querySelector('#reader-viewport').scrollTop>top+400,initialTop);
  const positionBeforeZoom=await page.locator('#reader-position').textContent();
  await page.locator('#reader-viewport').press('+');assert.equal(await {textContent:()=>page.evaluate(()=>Math.round(document.getElementById('reader-pages').offsetWidth/document.getElementById('reader-viewport').clientWidth*100)+' %')}.textContent(),'125 %');
  assert.equal(await page.locator('#reader-position').textContent(),positionBeforeZoom);
  await page.locator('#reader-viewport').press('0');
  await page.locator('#reader-viewport').evaluate((el,lp)=>{el.scrollTop=document.querySelector(`[data-reader-page="${lp}"]`).offsetTop;},kiwiSource.pages);
  await page.waitForFunction(lp=>document.querySelector('#reader-position').textContent===`Side ${lp} av ${lp}`,kiwiSource.pages);
  await page.locator(`[data-reader-page="${kiwiSource.pages}"] img`).evaluate(image=>image.decode());
  await page.locator('#reader-viewport').evaluate(el=>el.scrollTop=0);
  await page.waitForFunction(lp=>document.querySelector('#reader-position').textContent===`Side 1 av ${lp}`,kiwiSource.pages);
  assert.equal(fs.readFileSync(path.join(__dirname,'pdfs/kiwi.pdf')).subarray(0,4).toString(),'%PDF');
  await page.keyboard.press('Escape');
  await page.locator(`[data-save="${sampleOffer.id}"]`).click();
  await page.locator('[data-view="list"]').click();
  assert.match(await page.locator('#shopping-list').innerText(),new RegExp(sampleOffer.name.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')));
  assert.match(await page.locator('#list-sum').innerText(),/Sum handleliste/);
  if(odaFeed?.matches?.[sampleOffer.id]){
    assert.match(await page.locator('#oda-remark').innerText(),/oda[\s\S]*ca\./i);
    assert.match(await page.locator('#oda-remark').innerText(),/eks\. levering/);
    await page.locator('.oda-remark').click();
    assert.equal(await page.locator('#oda-dialog').evaluate(el=>el.open),true);
    assert.match(await page.locator('#oda-body a.source-link').first().getAttribute('href'),/^https:\/\/oda\.com\//);
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('#oda-dialog').evaluate(el=>el.open),false);
  }
  if(regionsFeed){
    await page.locator('[data-action="area"]').click();
    await page.locator('#postcode-input').fill('9008');
    await page.locator('#postcode-form button[type="submit"]').click();
    assert.equal(await page.locator('#location-label').textContent(),'Tromsø');
    assert.equal(await page.locator('#oda-remark').count(),0,'Oda remark hidden outside delivery area');
    await page.locator('[data-view="flyers"]').click();
    assert.match(await page.locator('#publications').innerText(),/Regional utgave: Nord/);
    assert.match(await page.locator('#publications').innerText(),/Nord-Norge · hentet med 9008/);
    await page.locator('[data-action="area"]').click();
    await page.locator('#postcode-input').fill('6600');
    await page.locator('#postcode-form button[type="submit"]').click();
    assert.equal(await page.locator('#location-label').textContent(),'Sunndalsøra');
    assert.match(await page.locator('#publications').innerText(),/Regional utgave: Midt/);
    await page.locator('[data-action="area"]').click();
    await page.locator('#postcode-input').fill('2050');
    await page.locator('#postcode-form button[type="submit"]').click();
    assert.equal(await page.locator('#location-label').textContent(),'Jessheim');
    await page.locator('[data-action="area"]').click();
    await page.locator('[data-region="vest"]').click();
    assert.equal(await page.locator('#location-label').textContent(),'Vestlandet');
    assert.match(await page.locator('#publications').innerText(),/Helgø MENY/);
    await page.locator('.publication[data-open="meny"]').click();
    assert.equal(await page.locator('#reader-title').textContent(),'Helgø MENY');
    assert.equal(await page.locator('.reader-sheet').count(),regionsFeed.editions['meny-helgo'].pages);
    await page.keyboard.press('Escape');
    await page.locator('[data-action="area"]').click();
    await page.locator('[data-region="ost"]').click();
    assert.equal(await page.locator('#location-label').textContent(),'Østlandet');
  }
  const remaSource=manifest.sources.find(s=>s.id==='rema');
  await page.locator('[data-view="flyers"]').click();assert.equal(await page.locator('.publication').count(),5+extraSources+papers);
  await page.locator('[data-open="rema"]').filter({has:page.locator('.pub-cover')}).click();
  assert.equal(await page.locator('.reader-sheet').count(),remaSource.pages);
  await page.locator('#reader-viewport').evaluate((el,rp)=>{el.scrollTop=document.querySelector(`[data-reader-page="${rp}"]`).offsetTop;},remaSource.pages);
  await page.waitForFunction(rp=>document.querySelector('#reader-position').textContent===`Side ${rp} av ${rp}`,remaSource.pages);
  await page.keyboard.press('Escape');
  await page.locator('[data-action="preferences"]:visible').first().click();
  await page.locator('[data-preferred="extra"]').uncheck();
  await page.locator('[data-close="preferences-dialog"]').last().click();
  assert.equal(await page.locator('.publication').count(),4+extraSources+papers);
  await page.reload();assert.equal(await page.locator('.publication').count(),4+extraSources+papers);assert.equal(await page.locator('#nav-count').textContent(),'1');
  await page.locator('[data-action="preferences"]:visible').first().click();await page.locator('[data-preferred="extra"]').check();await page.locator('[data-close="preferences-dialog"]').last().click();
  await page.locator('[data-view="deals"]').click();
  await page.locator('[data-category="all"]').click();
  assert.equal(await page.locator('.offer:not(.is-online)').count(),selectedOffers.length);
  for(const chain of manifest.sources){
    await page.locator(`[data-chain="${chain.id}"]`).click();
    assert.equal(await page.locator('.offer').count(),selectedOffers.filter(offer=>offer.chain===chain.id).length);
    assert.ok(await page.locator('.offer').count()>=10,'Each chain has a substantial selection');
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
    const item=listedCatalogItems.find(i=>i.paper===catalog.id);
    await page.locator('[data-view="deals"]').click();await page.locator('[data-chain="online"]').click();
    await page.locator(`.offer-image[data-product-info="${item.id}"]`).click();
    assert.match(await page.locator('#product-body .product-note').innerText(),/gjelder til/);
    await page.locator('#product-body .product-source').click();
    assert.equal(await page.locator('#reader-title').textContent(),catalog.title);
    await page.waitForFunction(p=>document.querySelector('#reader-position').textContent.startsWith(`Side ${p} `),item.page);
    await page.keyboard.press('Escape');
    await page.locator('[data-action="preferences"]:visible').first().click();await page.locator(`[data-preferred="${catalog.id}"]`).uncheck();await page.locator('[data-close="preferences-dialog"]').last().click();
    assert.equal(await page.locator('.offer').count(),onlineFeed.items.length+listedCatalogItems.length-listedCatalogItems.filter(i=>i.paper===catalog.id).length);
    await page.locator('[data-action="preferences"]:visible').first().click();await page.locator(`[data-preferred="${catalog.id}"]`).check();await page.locator('[data-close="preferences-dialog"]').last().click();
    await page.locator('[data-chain="online"]').click();
  }
  if(extraFeed?.sources?.length){
    await page.locator('[data-view="flyers"]').click();
    for(const s of extraFeed.sources){
      assert.equal(await page.locator(`.publication[data-open="${s.id}"]`).count(),1,s.id+' flyer card');
    }
    const firstExtra=extraFeed.sources[0];
    await page.locator(`.publication[data-open="${firstExtra.id}"]`).click();
    assert.equal(await page.locator('#reader-title').textContent(),firstExtra.name);
    assert.equal(await page.locator('.reader-sheet').count(),firstExtra.pages);
    assert.ok(await page.locator('.flyer-product').count()>0,firstExtra.id+' has clickable products');
    await page.keyboard.press('Escape');
    const unpricedPromo=extraFeed.offers.find(o=>o.price===null&&o.offerLabel);
    if(unpricedPromo){
      await page.locator(`.publication[data-open="${unpricedPromo.chain}"]`).click();
      await page.locator(`.flyer-product[data-product="${unpricedPromo.id}"]`).click();
      await page.locator('#quick-add').click();
      await page.keyboard.press('Escape');
      await page.locator('[data-view="list"]').click();
      assert.match(await page.locator('#shopping-list').innerText(),new RegExp(unpricedPromo.name.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')));
      assert.match(await page.locator('#shopping-list').innerText(),new RegExp(unpricedPromo.offerLabel.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')));
      assert.match(await page.locator('#list-sum').innerText(),/uten fast pris ikke medregnet/);
      await page.locator(`#shopping-list [data-save="${unpricedPromo.id}"]`).click();
    }
    await page.locator('[data-view="deals"]').click();
  }
  if(papers){
    await page.evaluate(()=>localStorage.setItem('matkupp-app-v2',JSON.stringify({view:'flyers',saved:[],preferred:['rema','kiwi','extra','meny','spar']})));
    await page.reload();assert.equal(await page.locator('.publication').count(),5+extraSources+papers,'new papers start switched on');
    await page.locator('[data-view="deals"]').click();
  }
  for(const offer of manifest.offers){assert.equal(fs.existsSync(path.join(__dirname,offer.image)),true,offer.id+' crop');assert.ok(offer.price===null?Boolean(offer.offerLabel):offer.price>0&&Number.isFinite(offer.price),offer.id+' price or offer terms');assert.ok(offer.page>=1&&offer.page<=manifest.sources.find(s=>s.id===offer.chain).pages,offer.id+' source page');}
  let count=0;const expectedPages=manifest.sources.reduce((sum,s)=>sum+s.pages,0);
  for(const source of manifest.sources){assert.equal(fs.readFileSync(path.join(__dirname,source.pdf)).subarray(0,4).toString(),'%PDF');if(/^https?:/.test(baseUrl)){const response=await page.request.head(new URL(source.pdf,baseUrl).href);assert.equal(response.status(),200,source.id+' hosted PDF');assert.match(response.headers()['content-type'],/application\/pdf/);}for(let n=1;n<=source.pages;n++){assert.equal(fs.existsSync(path.join(__dirname,`assets/${source.id}/${String(n).padStart(2,'0')}.jpg`)),true);count++;}}
  assert.equal(count,expectedPages);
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
  const extraSource=manifest.sources.find(s=>s.id==='extra');
  await page.setViewportSize({width:420,height:915});
  await page.locator('.publication[data-open="extra"]').click();await page.locator('[data-reader-page="1"] img').evaluate(image=>image.decode());
  assert.equal(await page.locator('.reader-sheet').count(),extraSource.pages);
  await page.locator('#reader-viewport').evaluate(el=>el.scrollTop=document.querySelector('[data-reader-page="2"]').offsetTop-240);
  await page.locator('[data-reader-page="2"] img').evaluate(image=>image.decode());
  await page.screenshot({path:path.join(__dirname,'app-reader.png')});
  assert.deepEqual(errors,[]);assert.deepEqual(network,[]);
  console.log('PASS: continuous scrolling, wheel input, live reading position, source-page jumps, first/last-page reachability, zoom preserving reading position, flyer assets/PDFs, shared shopping list, saved preferences, and responsive layouts. No browser errors or external runtime requests.');
 }finally{await browser.close();}
})().catch(error=>{console.error(error);process.exit(1);});
