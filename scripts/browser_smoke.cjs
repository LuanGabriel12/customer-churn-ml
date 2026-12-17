
/* Optional browser verification, isolated context. Run with Node and Playwright/axe on NODE_PATH. */
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const base = process.env.CHURN_DEMO_URL || 'http://127.0.0.1:8765';
const out = path.resolve(process.env.CHURN_SCREENSHOTS || 'docs/images');
const executablePath = process.env.CHURN_CHROME;
const axePath = require.resolve('axe-core/axe.min.js');
const maxAllowedOverflow = 2;

(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ ...(executablePath ? { executablePath } : {}), headless: true });
  try {
    const desktop = await browser.newContext({ viewport: { width: 1440, height: 1100 } });
    const page = await desktop.newPage();
    let sent = 0;
    const jsErrors = [];
    page.on('pageerror', e => jsErrors.push(e.message));
    page.on('request', r => { if (r.method()==='POST' && r.url().includes('/predict')) sent++; });
    await page.goto(base+'/demo');
    await page.locator('#use-recommended:not(:disabled)').waitFor();
    await page.keyboard.press('Tab');
    assert.equal(await page.locator(':focus').textContent(), 'Pular para a demonstração');
    await page.keyboard.press('Enter');
    await page.locator('#predict').focus();
    await Promise.all([page.waitForResponse(r => r.url().endsWith('/predict') && r.status()===200),
                       page.keyboard.press('Enter')]);
    await page.getByText('Previsão concluída.', { exact:true }).waitFor();
    const a = await page.locator('.probability').textContent();
    assert.match(a, /%/);
    await page.locator('#threshold').focus();
    await page.keyboard.press('End');
    assert.equal(await page.locator('#threshold-value').textContent(),'100%');
    assert.equal(await page.locator('.probability').textContent(),a);
    assert.equal(sent,1);
    assert.equal(await page.locator('#flagged').textContent(),'0');
    await page.locator('#use-recommended').click();
    assert.equal(await page.locator('#threshold-value').textContent(),'24%');
    assert.equal(await page.locator('#flagged').textContent(),'608');
    await page.locator('#batch').click();
    await page.getByText('Previsões em lote concluídas.', {exact:true}).waitFor();
    assert.equal(await page.locator('.probability').count(),3);
    assert.equal(await page.locator('.probability').first().textContent(),a);
    await page.route('**/demo/axe-check.js', r=>r.fulfill({path:axePath,contentType:'text/javascript'}));
    await page.addScriptTag({url:'/demo/axe-check.js'});
    const desktopAudit = await page.evaluate(async ()=>(await axe.run({
      runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']},
    })).violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)})));
    assert.deepEqual(desktopAudit,[]);
    await page.evaluate(()=>window.scrollTo(0,0));
    await page.screenshot({path:path.join(out,'v3-desktop.png'),fullPage:true,animations:'disabled'});
    const first = page.locator('input[name=tenure]');
    await first.fill("60");
    assert.equal(await page.locator(".probability").count(),0);
    await page.locator("#predict").click();
    await page.locator(".probability").waitFor();
    await page.locator("#reset").click();
    assert.equal(await page.locator(".probability").count(),0);
    await page.route("**/predict",async route=>{
      const response=await route.fetch();
      await first.fill("32");
      await route.fulfill({response});
    });
    await page.locator("#predict").click();
    await page.locator("#predict:enabled").waitFor();
    await page.unroute("**/predict");
    assert.equal(await page.locator(".probability").count(),0,"Resposta de perfil anterior");
    await page.locator("#predict").click();
    await page.locator(".probability").waitFor();
    await page.locator('#profile').selectOption('1');
    assert.equal(await page.locator('.probability').count(),0,'Resultado antigo após troca de perfil');
    await page.locator('#profile').selectOption('0');
    await first.fill('-1');
    assert.equal(await page.locator(".probability").count(),0,"Resultados antigos após edição");
    await page.locator('#predict').click();
    await page.getByText('Revise os campos destacados no formulário.', {exact:true}).waitFor();
    await page.locator('#reset').click();
    assert.equal(await first.inputValue(),'12');
    for (const el of await page.locator('#checks input').all()) await el.uncheck();
    await page.locator('#batch').click();
    await page.getByText('Selecione ao menos um perfil para o lote.', {exact:true}).waitFor();
    const empty = await desktop.request.post(base+'/predict/batch', {data:{clientes:[]}});
    const oversize = await desktop.request.post(base+'/predict/batch',{data:{clientes:Array(101).fill({})}});
    assert.equal(empty.status(),422);
    assert.equal(oversize.status(),422);
    await page.route('**/predict',route=>route.fulfill({status:503,json:{detail:'test'}}));
    await page.locator('#predict').click();
    await page.getByText('Serviço ou modelo indisponível no momento. Tente novamente mais tarde.', {exact:true}).waitFor();
    await page.unroute('**/predict');
    await page.route('**/predict',route=>route.fulfill({status:429,json:{detail:'test'}}));
    await page.locator('#predict').click();
    await page.getByText('Limite de requisições atingido. Tente em instantes.', {exact:true}).waitFor();
    assert.deepEqual(jsErrors,[]);

    const mobile = await browser.newContext({ viewport:{width:390,height:844}, deviceScaleFactor:1, isMobile:true, hasTouch:true });
    const phone = await mobile.newPage();
    await phone.goto(base+'/demo');
    await phone.locator('#use-recommended:not(:disabled)').waitFor();
    await phone.locator('#profile').selectOption('2');
    await phone.locator('input[name=tenure]').fill('22');
    await phone.locator('#predict').click();
    await phone.getByText('Previsão concluída.', {exact:true}).waitFor();
    assert.match(await phone.locator('#predictions').textContent(), /Internet DSL/);
    await phone.locator('#use-recommended').click();
    assert.ok(await phone.evaluate(()=>document.documentElement.scrollWidth-innerWidth)<=maxAllowedOverflow);
    await phone.route('**/demo/axe-check.js', r=>r.fulfill({path:axePath,contentType:'text/javascript'}));
    await phone.addScriptTag({url:'/demo/axe-check.js'});
    const mobileAudit = await phone.evaluate(async ()=>(await axe.run({
      runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']},
    })).violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)})));
    assert.deepEqual(mobileAudit,[]);
    await phone.evaluate(()=>window.scrollTo(0,0));
    await phone.screenshot({path:path.join(out,'v3-mobile.png'),fullPage:true,animations:'disabled'});
    console.log(JSON.stringify({desktop:'1440x1100',mobile:'390x844',keyboard:true, realSingleAndBatch:true,
      fixedProbability:true,invalid:true,emptyAndOverLimit422:true,
      simulated503and429:true, axeViolations:{desktop:desktopAudit.length,mobile:mobileAudit.length},
      browser:browser.version(), screenshots:out},null,2));
  } finally { await browser.close(); }
})().catch(e=>{ console.error(e);process.exitCode=1; });
