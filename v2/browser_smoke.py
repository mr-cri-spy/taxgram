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
   page.goto(url)
   page.wait_for_selector('#overviewPage:not([hidden])')
   page.wait_for_function('document.querySelector("#overviewMetrics").children.length>=4')
   page.locator('[data-go="graph"]').first.click()
   page.wait_for_selector('.graphnode circle')
   assert page.locator('.graphnode circle').count()>10
   page.locator('#treeButton').click()
   page.wait_for_selector('.treeNode')
   assert page.locator('.treeNode').count()>2
   page.locator('.treeNode .toggle').first.dispatch_event('click')
   page.locator('#forward').click()
   page.wait_for_function('document.querySelector("#direction").value==="forward"')
   page.locator('#back').click()
   page.wait_for_function('document.querySelector("#direction").value==="back"')
   page.locator('[data-route="case"]').click()
   page.wait_for_function('document.querySelector("#status").dataset.view==="case"')
   page.locator('#contextPanel summary').click()
   assert page.locator('.contextRow').count()>0
   page.locator('[data-route="trace"]').click()
   page.wait_for_function('document.querySelector("#status").dataset.view==="trace"')
   page.locator('#field').select_option('1040 7a')
   page.wait_for_function('location.hash.includes("1040+7a")')
   page.locator('[data-route="forms"]').click()
   page.wait_for_selector('.formField')
   page.locator('#formSearch').fill('Total income')
   assert page.locator('.formField').count()>0
   page.locator('.formField button').first.click()
   page.wait_for_selector('.treeNode')
   page.locator('[data-route="sources"]').click()
   page.wait_for_selector('.sourceCard')
   page.locator('#sourceSearch').fill('Form 1040')
   assert page.locator('.sourceCard').count()>0
   page.locator('.sourceCard button').first.click()
   page.wait_for_selector('#sourceDetail:not([hidden])')
   page.locator('#sourceDetail .contextRow').first.click()
   page.wait_for_selector('.graphnode circle')
   page.locator('#search').fill('Total income')
   page.locator('#matches button').filter(has_text='Total income').first.click()
   page.wait_for_function('document.querySelector("#detail .detailtitle")?.textContent === "Total income"')
   page.locator('#traversalPanel summary').click()
   page.locator('#traverseDirection').select_option('backward')
   page.locator('#runTraversal').click()
   page.wait_for_function('document.querySelector("#traversalStatus").textContent.includes("nodes reached")')
   page.locator('#verifyField').click()
   page.wait_for_function('document.querySelector("#verification").textContent.includes("Trace consistent")')
   page.locator('[data-route="decisions"]').click()
   page.wait_for_selector('.decisionCard')
   page.locator('.decisionCard select').first.select_option('0')
   page.locator('.decisionCard textarea').first.fill('Synthetic review rationale')
   page.get_by_role('button',name='Record decision').first.click()
   page.wait_for_function('document.querySelector(".decisionCard").textContent.includes("Decision recorded")')
   page.wait_for_function('document.querySelector("#reviewHistory").textContent.includes("Synthetic review rationale")')
   page.locator('#reviewHistory button').first.click()
   page.wait_for_function('location.hash.startsWith("#case")')
   with page.expect_download() as download:
    page.locator('#publishPdf').click()
   assert download.value.suggested_filename=='TaxGram-2025-Review.pdf'
   page.locator('[data-route="admin"]').click()
   page.wait_for_selector('#adminPage:not([hidden]) .listItem')
   page.locator('#ruleSearch').fill('Total income')
   assert page.locator('#ruleList .listItem').count()>0
   page.locator('#query').select_option('mfj_rules')
   page.locator('#run').click()
   page.wait_for_function('document.querySelector("#results").textContent.includes("https://")')
   page.locator('[data-route="activity"]').click()
   page.wait_for_selector('.activityItem')
   page.reload()
   page.wait_for_selector('.activityItem')
   page.locator('#clearActivity').click()
   page.locator('#cancelClear').click()
   assert not errors,errors
   mobile=browser.new_page(viewport={'width':390,'height':844})
   mobile.goto(url+'/#graph')
   mobile.wait_for_selector('.graphnode circle')
   assert mobile.locator('[data-route="tree"]').is_visible()
   mobile.close()
   if os.getenv('TAXGRAM_SCREENSHOT'):page.screenshot(path=os.environ['TAXGRAM_SCREENSHOT'])
   browser.close()
  print('Synthetic browser smoke passed.')
 finally:
  proc.terminate()
  try:proc.wait(timeout=5)
  except subprocess.TimeoutExpired:proc.kill()
if __name__=='__main__':main()
