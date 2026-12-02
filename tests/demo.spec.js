const {test,expect}=require('@playwright/test');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const url=process.env.TEST_URL||pathToFileURL(path.resolve(__dirname,'../docs/index.html')).href;
test.beforeEach(async({page})=>{await page.goto(url);await page.locator('#aurora').scrollIntoViewIfNeeded();await expect.poll(()=>page.evaluate(()=>!!demo.ready)).toBe(true);});

test('presets, refinements and undo preserve the seed',async({page})=>{
  await page.locator('#pause').click();
  const original=await page.evaluate(()=>demo.recipe());
  await page.locator('#preset').selectOption('flow');
  expect(await page.evaluate(()=>demo.options.speed)).toBe(3.5);
  await page.locator('[data-refine=right]').click();
  expect(await page.evaluate(()=>demo.options.offsetX)).toBe(.08);
  await page.locator('#undo').click();
  expect(await page.evaluate(()=>demo.options.offsetX)).toBe(0);
  await page.locator('[data-refine=warmer]').click();
  expect(await page.evaluate(()=>demo.options.colors.length)).toBe(4);
  await page.locator('[data-refine=calmer]').click();
  expect(await page.evaluate(()=>demo.options.amplitude)).toBeLessThan(.7);
  await page.locator('[data-refine=grain]').click();
  expect(await page.evaluate(()=>demo.options.grain)).toBeLessThan(original.grain);
  expect(await page.evaluate(()=>demo.options.seed)).toBe(original.seed);
});

test('saved file imports complete state; bad imports are transactional',async({page})=>{
  await page.evaluate(()=>{demo.pause();demo.time=13.25;demo.set({speed:4,offsetX:.16,softness:1.4});});
  const before=await page.evaluate(()=>demo.recipe());
  const downloading=page.waitForEvent('download');await page.locator('#save').click();
  const download=await downloading;const saved=fs.readFileSync(await download.path());
  expect(JSON.parse(saved).time).toBe(13.25);
  await page.locator('#seed').click();
  await page.locator('#recipe-file').setInputFiles({name:'saved.json',mimeType:'application/json',buffer:saved});
  await expect(page.locator('#notice')).toContainText('Settings restored');
  expect(await page.evaluate(()=>demo.recipe())).toEqual(before);
  await page.locator('#recipe-file').setInputFiles({name:'bad.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({...before,speed:9}))});
  await expect(page.locator('#notice')).toContainText('Could not import');
  expect(await page.evaluate(()=>demo.recipe())).toEqual(before);
});

test('PNG captures the shared renderer and exact saved moment',async({page})=>{
  const result=await page.evaluate(async()=>{
    demo.pause();demo.time=11;demo.draw();const gl=demo.gl,w=demo.canvas.width,h=demo.canvas.height;
    const live=new Uint8Array(4);gl.readPixels(100,h-101,1,1,gl.RGBA,gl.UNSIGNED_BYTE,live);
    const saved=demo.recipe();const blob=await demo.snapshot();const bitmap=await createImageBitmap(blob);
    const c=document.createElement('canvas');c.width=w;c.height=h;const ctx=c.getContext('2d');ctx.drawImage(bitmap,0,0);
    const exported=[...ctx.getImageData(100,100,1,1).data];bitmap.close();
    demo.time=20;demo.draw();demo.restore(saved);demo.draw();const restored=new Uint8Array(4);gl.readPixels(100,h-101,1,1,gl.RGBA,gl.UNSIGNED_BYTE,restored);
    return{live:[...live],exported,restored:[...restored],type:blob.type,size:blob.size};
  });
  expect(result.type).toBe('image/png');expect(result.size).toBeGreaterThan(1000);
  expect(result.exported).toEqual(result.live);expect(result.restored).toEqual(result.live);
});

test('screen reference and transparent overlay remain local and separate',async({page})=>{
  await page.locator('summary').click();
  const png=await page.evaluate(()=>{const c=document.createElement('canvas');c.width=32;c.height=32;const ctx=c.getContext('2d');ctx.fillStyle='white';ctx.fillRect(2,2,8,8);return c.toDataURL().split(',')[1];});
  await page.locator('#screen-file').setInputFiles({name:'ui.png',mimeType:'image/png',buffer:Buffer.from(png,'base64')});
  await expect(page.locator('#reference')).toBeVisible();
  await page.locator('#overlay').check();await expect(page.locator('.screen-overlay')).toBeVisible();await expect(page.locator('.ui')).toBeHidden();
  await page.locator('#clear-screen').click();await expect(page.locator('.screen-overlay')).toBeHidden();await expect(page.locator('.ui')).toBeVisible();
  await page.locator('#heading').fill('Your actual screen');await expect(page.locator('#preview-title')).toHaveText('Your actual screen');
});

test('reduced motion, pause, offscreen suspension, limits and mobile',async({page})=>{
  await page.emulateMedia({reducedMotion:'reduce'});await expect.poll(()=>page.evaluate(()=>demo.raf)).toBe(0);
  const time=await page.evaluate(()=>demo.time);await page.waitForTimeout(150);expect(await page.evaluate(()=>demo.time)).toBe(time);
  await page.locator('#pause').click();await page.locator('#pause').click();expect(await page.evaluate(()=>demo.raf)).toBe(0);
  await page.emulateMedia({reducedMotion:'no-preference'});await expect.poll(()=>page.evaluate(()=>demo.time)).toBeGreaterThan(time);
  await page.evaluate(()=>demo.set({speed:6}));expect(await page.evaluate(()=>demo.options.speed)).toBe(6);
  await page.evaluate(()=>{document.querySelector('.stage').style.marginTop='2500px';scrollTo(0,0);});await expect.poll(()=>page.evaluate(()=>demo.raf)).toBe(0);
  await page.evaluate(()=>document.querySelector('.stage').style.marginTop='0');await page.setViewportSize({width:390,height:844});
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth)).toBe(true);
});

test('fallback, context restoration, disposal and no script errors',async({page})=>{
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  const hasExtension=await page.evaluate(()=>{window.loss=demo.gl.getExtension('WEBGL_lose_context');loss?.loseContext();return !!loss;});
  expect(hasExtension).toBe(true);await expect.poll(()=>page.evaluate(()=>demo.lost)).toBe(true);
  await page.evaluate(()=>loss.restoreContext());await expect.poll(()=>page.evaluate(()=>demo.lost)).toBe(false);
  expect(await page.evaluate(()=>demo.ready&&demo.gl.getError()===0)).toBe(true);
  expect(await page.evaluate(()=>{const c=document.createElement('canvas'),p=document.createElement('div');p.append(c);document.body.append(p);c.getContext=()=>null;const a=new Aurora(c);const fallback=c.style.opacity==='0'&&!a.raf;a.dispose();p.remove();return fallback&&a.disposed;})).toBe(true);
  expect(errors).toEqual([]);
});
