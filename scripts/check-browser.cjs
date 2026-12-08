/* Run with Playwright available in NODE_PATH. Preview must run on port 4173. */
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const root=path.resolve(__dirname,'..');
const output=path.join(root,'.work','verification');
fs.mkdirSync(output,{recursive:true});
const reportFile=path.join(output,process.argv.includes('--interactions-only')?'browser-interactions-report.json':'browser-report.json');
const paths=[...fs.readFileSync(path.join(root,'sitemap.xml'),'utf8').matchAll(/<loc>(.*?)<\/loc>/g)].map(m=>new URL(m[1]).pathname);
const core=paths.filter(p=>p==='/ehemproject/'||/\/(all-about|what-we-do|dissemination|newsroom|sant-quirze-de-pedret-prj|santa-maria-antiqua-prj|ekleistra-neophitos-prj)\/$/.test(p));
const results={pages:[],errors:[],externalRequests:[],interactions:[]};
let browser;
(async()=>{
  browser=await chromium.launch({headless:true,...(process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE?{executablePath:process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE}:{})});
  const context=await browser.newContext({reducedMotion:'reduce'});
  await context.route('**/*',route=>{
    const url=route.request().url();
    if(url.startsWith('http://127.0.0.1:4173/')||url.startsWith('data:'))return route.continue();
    results.externalRequests.push(url);return route.abort();
  });
  const page=await context.newPage();
  let current='';
  page.on('pageerror',e=>results.errors.push({page:current,error:e.message}));
  page.on('response',r=>{if(r.status()>=400)results.errors.push({page:current,status:r.status(),url:r.url()})});
  for(const width of process.argv.includes('--interactions-only')?[]:[1440,768,390]){
    await page.setViewportSize({width,height:1000});
    for(const route of width===1440?paths:core){
      current=`${width} ${route}`;
      const response=await page.goto('http://127.0.0.1:4173'+route,{waitUntil:'networkidle',timeout:45000});
      await page.evaluate(()=>document.querySelectorAll('img').forEach(img=>img.loading='eager'));
      await page.waitForTimeout(150);
      const info=await page.evaluate(()=>({
        width:innerWidth,scrollWidth:document.documentElement.scrollWidth,
        brokenImages:[...document.images].filter(i=>i.complete&&i.naturalWidth===0).map(i=>i.src),
        forms:document.querySelectorAll('form').length,
        notice:!!document.querySelector('.archive-notice'),
        title:document.title,
        overflow:[...document.body.querySelectorAll('*')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.right>innerWidth+2&&r.left>=0&&getComputedStyle(e).position!=='fixed'}).slice(0,8).map(e=>[e.tagName,e.className]),
      }));
      results.pages.push({route,viewport:width,status:response.status(),...info});
      if(width===390&&route==='/ehemproject/'||width===1440&&/santa-maria-antiqua-prj/.test(route)){
        for(let y=0;y<await page.evaluate(()=>document.body.scrollHeight);y+=800){await page.evaluate(y=>scrollTo(0,y),y);await page.waitForTimeout(40)}
        await page.evaluate(()=>scrollTo(0,0));await page.waitForTimeout(200);
        await page.screenshot({path:path.join(output,width===390?'home-mobile.png':'monument-desktop.png'),fullPage:true});
      }
    }
    console.log('Checked viewport',width);
  }
  await page.setViewportSize({width:390,height:900});
  await page.goto('http://127.0.0.1:4173/ehemproject/dissemination/',{waitUntil:'networkidle'});
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'Long publication links overflow');
  results.interactions.push('Mobile publication links wrap');
  current='mobile navigation';
  await page.goto('http://127.0.0.1:4173/ehemproject/',{waitUntil:'networkidle'});
  const toggle=page.locator('.e-n-menu-toggle:visible').first();
  await toggle.click();
  await assert.doesNotReject(()=>page.locator('.e-n-menu-heading a:visible').filter({hasText:'all about'}).first().click());
  await page.waitForURL('**/all-about/');
  results.interactions.push('Mobile navigation');
  current='accordion and video';
  const accordion=page.locator('.e-n-accordion-item').first();
  await accordion.locator('summary').click();
  assert.equal(await accordion.getAttribute('open'),'');
  results.interactions.push('Accordion');
  const video=page.locator('video').first();
  assert.equal(await video.count(),1);
  const videoSource=await video.getAttribute('src') || await video.locator('source').first().getAttribute('src');
  assert.ok(videoSource.startsWith('/ehemproject/'));
  results.interactions.push('Local video source');
  await video.evaluate(async element=>{element.muted=true;await element.play()});
  assert.ok(await video.evaluate(element=>element.duration>0&&!element.paused));
  await video.evaluate(element=>element.pause());
  results.interactions.push('Local video playback');
  current='gallery';
  await page.goto('http://127.0.0.1:4173/ehemproject/sant-quirze-de-pedret-prj/',{waitUntil:'networkidle'});
  await page.locator('.elementor-gallery-item').first().click();
  await page.locator('.elementor-lightbox').waitFor({state:'visible'});
  await page.waitForFunction(()=>{const img=document.querySelector('.elementor-lightbox .swiper-slide-active img');return img?.complete&&img.naturalWidth>0});
  assert.ok(await page.locator('.elementor-lightbox .swiper-slide-active img').first().evaluate(img=>img.complete&&img.naturalWidth>0));
  await page.keyboard.press('Escape');
  results.interactions.push('Gallery lightbox and Escape');
  current='map navigation';
  for(const [id,destination] of [['spot-3233','sant-quirze-de-pedret-prj'],['spot-793','santa-maria-antiqua-prj'],['spot-8456','ekleistra-neophitos-prj']]){
    await page.goto('http://127.0.0.1:4173/ehemproject/',{waitUntil:'networkidle'});
    const pin=page.locator('#'+id+'[role="link"]');
    await pin.focus();await pin.press('Enter');
    await page.waitForURL('**/'+destination+'/');
  }
  results.interactions.push('Three map markers with keyboard navigation');
  current='news carousel';
  await page.goto('http://127.0.0.1:4173/ehemproject/',{waitUntil:'networkidle'});
  const index=await page.locator('.swiper').first().evaluate(element=>element.swiper.realIndex);
  await page.locator('.elementor-swiper-button-next').first().click();
  await page.waitForFunction(index=>document.querySelector('.swiper').swiper.realIndex!==index,index);
  results.interactions.push('News carousel');
  await page.setViewportSize({width:1440,height:1000});
  await page.goto('http://127.0.0.1:4173/ehemproject/',{waitUntil:'networkidle'});
  for(let y=0;y<await page.evaluate(()=>document.body.scrollHeight);y+=800){await page.evaluate(y=>scrollTo(0,y),y);await page.waitForTimeout(50)}
  await page.evaluate(()=>scrollTo(0,0));await page.waitForTimeout(300);
  await page.screenshot({path:path.join(output,'home-desktop-final.png'),fullPage:true});
  await browser.close();
  fs.writeFileSync(reportFile,JSON.stringify(results,null,2));
  const failed=results.pages.filter(p=>p.status!==200||p.scrollWidth>p.width+1||p.forms||p.brokenImages.length);
  console.log(JSON.stringify({pages:results.pages.length,failed,errors:results.errors,externalRequests:[...new Set(results.externalRequests)],interactions:results.interactions},null,2));
  assert.equal(failed.length,0,'Page checks failed');
  assert.equal(results.errors.length,0,'Browser errors');
  assert.equal(results.externalRequests.length,0,'Unexpected external resource requests');
})().catch(async error=>{fs.writeFileSync(reportFile,JSON.stringify(results,null,2));console.error(error);await browser?.close();process.exitCode=1});
