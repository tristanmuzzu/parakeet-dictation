// Disposable browser verification. Does not access the user's browser profile.
const {chromium} = require('/home/tristan/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');

(async()=>{
  const browser = await chromium.launch({executablePath:'/opt/google/chrome/chrome', headless:true});
  const results = [], errors = [];
  try {
    const page = await browser.newPage({viewport:{width:1440,height:1080},deviceScaleFactor:1});
    page.on('pageerror', e=>errors.push(e.message));
    page.on('console', m=>{if(m.type()==='error')errors.push(m.text())});
    await page.goto(pathToFileURL(path.join(__dirname,'concept.html')).href);
    await page.screenshot({path:path.join(__dirname,'concept-listening.png'),fullPage:true,animations:'disabled'});
    await page.locator('.desktop').screenshot({path:path.join(__dirname,'concept-listening-detail.png'),animations:'disabled'});
    for(const name of ['idle','listening','finishing','inserted','recover','mic']) {
      await page.locator(`[data-state="${name}"]`).click();
      assert.match(await page.locator('#capsule').getAttribute('class'),new RegExp(name));
      assert.equal(await page.locator(`[data-state="${name}"]`).getAttribute('aria-pressed'),'true');
      results.push(`state ${name}`);
    }
    await page.getByRole('button',{name:'Open microphone settings',exact:true}).click();
    assert.equal(await page.locator('#settings-panel').isVisible(),true);
    await page.getByLabel('Microphone',{exact:true}).selectOption('USB microphone');
    await page.getByLabel('Hands-free mode',{exact:true}).check();
    await page.getByRole('tab',{name:'My words',exact:true}).click();
    await page.getByLabel('Correct word or phrase',{exact:true}).fill('WebAssembly');
    await page.getByRole('button',{name:'Add',exact:true}).click();
    assert.match(await page.locator('#word-list').innerText(),/WebAssembly/);
    await page.keyboard.press('Escape');
    assert.equal(await page.locator('#shelf').isVisible(),false);
    results.push('microphone, preference, vocabulary and Escape');
    await page.locator('[data-state="recover"]').click();
    await page.getByRole('button',{name:'Open paste recovery',exact:true}).click();
    await page.screenshot({path:path.join(__dirname,'concept-recovery.png'),fullPage:true,animations:'disabled'});
    await page.locator('.desktop').screenshot({path:path.join(__dirname,'concept-detail.png'),animations:'disabled'});
    await page.getByRole('button',{name:'Paste into demo',exact:true}).click();
    assert.match(await page.locator('#sample-editor').inputValue(),/important controls within reach/);
    assert.equal(await page.locator('#pill-title').innerText(),'Inserted');
    assert.equal(await page.locator('#sample-editor').evaluate(el=>el===document.activeElement),true);
    results.push('recovery inserts into demo and focuses destination');
    await page.getByRole('button',{name:'Open recent dictations',exact:false}).click();
    await page.locator('[data-record="1"]').click();
    assert.match(await page.locator('#recovery-text').innerText(),/search field/);
    // Mock the web clipboard: test both UI outcomes without changing the user's clipboard.
    await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async t=>{window.auditCopied=t}}}));
    await page.getByRole('button',{name:'Copy text',exact:true}).click();
    assert.match(await page.locator('#recovery-status').innerText(),/Copied/);
    assert.match(await page.evaluate(()=>window.auditCopied),/search field/);
    await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async()=>{throw new Error('blocked')}}}));
    await page.getByRole('button',{name:'Copy text',exact:true}).click();
    assert.match(await page.locator('#recovery-status').innerText(),/manually/);
    results.push('history selection and mocked clipboard success/failure');
    await page.getByRole('tab',{name:'Recent',exact:true}).focus();
    await page.keyboard.press('ArrowRight');
    assert.equal(await page.getByRole('tab',{name:'My words',exact:true}).getAttribute('aria-selected'),'true');
    results.push('keyboard tab navigation');
    await page.getByRole('button',{name:'Reset demo',exact:true}).click();
    await page.getByRole('button',{name:'Finish demo dictation',exact:true}).click();
    assert.equal(await page.locator('#pill-title').innerText(),'Finishing your words');
    await page.waitForFunction(()=>document.getElementById('pill-title').textContent==='Inserted');
    assert.match(await page.locator('#sample-editor').inputValue(),/simplify the settings/);
    results.push('listening → finishing → inserted');
    await page.getByRole('button',{name:'Start another demo dictation',exact:true}).click();
    await page.getByRole('button',{name:'Finish demo dictation',exact:true}).click();
    await page.getByRole('button',{name:'Cancel demo dictation',exact:true}).click();
    assert.equal(await page.locator('#pill-title').innerText(),'Ready when you are');
    await page.waitForTimeout(1900);
    assert.equal(await page.locator('#sample-editor').inputValue(),'');
    assert.equal(await page.locator('#pill-title').innerText(),'Ready when you are');
    results.push('cancel processing prevents late demo insertion');
    await page.setViewportSize({width:390,height:844});
    await page.getByRole('button',{name:'Reset demo',exact:true}).click();
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    await page.screenshot({path:path.join(__dirname,'concept-mobile.png'),fullPage:true,animations:'disabled'});
    await page.getByRole('button',{name:'Open recent dictations',exact:false}).click();
    assert.equal(await page.locator('#shelf').isVisible(),true);
    const box=await page.locator('#shelf').boundingBox();assert(box.x>=0&&box.x+box.width<=390);
    await page.screenshot({path:path.join(__dirname,'concept-mobile-panel.png'),fullPage:true,animations:'disabled'});
    await page.emulateMedia({reducedMotion:'reduce'});
    assert.equal(await page.locator('#wave i').first().evaluate(el=>getComputedStyle(el).animationName),'none');
    results.push('390px viewport: no overflow, panel fits, reduced motion');
    assert.deepEqual(errors,[]);
    fs.writeFileSync(path.join(__dirname,'visual-verification.json'),JSON.stringify({results,errors,scope:'Isolated Chromium, file URL. No native GTK, microphone, ASR or real clipboard verification.'},null,2)+'\n');
    console.log(JSON.stringify({checks:results.length,errors}));
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exit(1)});
