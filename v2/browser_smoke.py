"""Synthetic browser smoke test. Install Playwright and Chromium first."""
import os,socket,subprocess,sys,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

def main():
 root=Path(__file__).resolve().parent
 with socket.socket() as sock:
  sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 proc=subprocess.Popen([sys.executable,'-m','uvicorn','api:app','--host','127.0.0.1','--port',str(port)],
                       cwd=root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  url=f'http://127.0.0.1:{port}'
  for _ in range(100):
   try:
    urllib.request.urlopen(url+'/health',timeout=1).close();break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('Explorer failed to start')
  with sync_playwright() as p:
   options={'headless':True,'args':['--no-sandbox']}
   if os.getenv('CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['CHROMIUM_EXECUTABLE']
   browser=p.chromium.launch(**options)
   page=browser.new_page(viewport={'width':1440,'height':900})
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(url);page.wait_for_selector('svg circle')
   assert page.locator('svg circle').count()>10
   for view in ('case','calculation','trace','ontology'):
    page.locator(f'[data-view="{view}"]').click()
    page.wait_for_function('(v)=>document.querySelector("#status").dataset.view===v',arg=view)
    page.wait_for_selector('svg circle')
   page.locator('#tree').click()
   page.wait_for_selector('.treeNode')
   assert page.locator('.treeNode').count()>2
   page.locator('.treeNode .toggle').first.dispatch_event('click')
   page.locator('#forward').click()
   page.locator('#back').click()
   page.locator('#search').fill('1040 9')
   page.locator('#matches button').first.click()
   assert 'Total income' in page.locator('#detail').inner_text()
   page.locator('#force').click()
   page.wait_for_selector('.graphnode circle')
   page.locator('.graphnode circle').first.dispatch_event('click')
   page.locator('#focus').click()
   page.wait_for_selector('.treeNode')
   page.locator('#reset').click()
   page.locator('#field').select_option('1040 7a')
   page.wait_for_function('document.querySelector("#status").dataset.view==="ontology"')
   page.locator('[data-view="trace"]').click()
   page.wait_for_function('document.querySelector("#status").dataset.view==="trace"')
   page.locator('#force').click()
   page.wait_for_selector('.graphnode circle')
   page.locator('#adminMode').click()
   assert page.locator('#adminTools').is_visible()
   assert page.locator('.adminMeta').count()==1
   page.locator('#query').select_option('mfj_rules')
   page.locator('#run').click()
   page.wait_for_function('document.querySelector("#results").textContent.includes("https://")')
   page.locator('#userMode').click()
   assert not page.locator('#adminTools').is_visible()
   assert not errors,errors
   if os.getenv('TAXGRAM_SCREENSHOT'):page.screenshot(path=os.environ['TAXGRAM_SCREENSHOT'])
   browser.close()
  print('Synthetic browser smoke passed.')
 finally:
  proc.terminate()
  try:proc.wait(timeout=5)
  except subprocess.TimeoutExpired:proc.kill()
if __name__=='__main__':main()
