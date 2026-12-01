'use strict';

async function showDownloadCount(element) {
  const tag = element.dataset.count;
  const key = 'pony-count-' + tag;
  const show = count => { element.textContent = '此版本完整包累计下载 ' + count.toLocaleString('zh-CN') + ' 次'; };
  const valid = count => Number.isSafeInteger(count) && count >= 0;
  try {
    const cached = JSON.parse(sessionStorage.getItem(key));
    const age = Date.now() - cached?.time;
    if (age >= 0 && age < 600000 && valid(cached.count)) { show(cached.count); return; }
  } catch { /* Storage is optional. */ }
  element.textContent = '正在读取此版本下载量…';
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 6000);
  try {
    const response = await fetch('https://api.github.com/repos/jiasu1017-beep/ponywork-website/releases/tags/' + encodeURIComponent(tag), {signal: controller.signal, credentials: 'omit'});
    if (!response.ok) throw new Error();
    const release = await response.json();
    const asset = release.assets.find(item => item.name === 'PonyWork-' + tag + '-win64.zip');
    if (release.tag_name !== tag || !valid(asset?.download_count)) throw new Error();
    show(asset.download_count);
    try { sessionStorage.setItem(key, JSON.stringify({time: Date.now(), count: asset.download_count})); } catch { /* Optional cache. */ }
  } catch {
    element.textContent = '下载统计暂不可用，仍可使用上方下载链接。';
  } finally {
    clearTimeout(timeout);
  }
}

const counter = document.querySelector('[data-count]');
if (counter) showDownloadCount(counter);
