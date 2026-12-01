'use strict';

const root = document.documentElement;
const themeButton = document.querySelector('.theme-toggle');
const systemTheme = matchMedia('(prefers-color-scheme: dark)');
let theme;
try { theme = localStorage.getItem('pony-theme'); } catch { /* Private browsing. */ }
function updateTheme() {
  const dark = theme === 'dark' || (theme !== 'light' && systemTheme.matches);
  root.dataset.theme = dark ? 'dark' : 'light';
  themeButton.setAttribute('aria-label', dark ? '切换为浅色主题' : '切换为深色主题');
  themeButton.title = themeButton.getAttribute('aria-label');
}
updateTheme();
themeButton.hidden = false;
themeButton.addEventListener('click', () => {
  theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
  try { localStorage.setItem('pony-theme', theme); } catch { /* Session-only choice. */ }
  updateTheme();
});
systemTheme.addEventListener('change', updateTheme);

root.classList.add('enhanced');
const menu = document.querySelector('.mobile-menu');
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && menu.open) {
    menu.open = false;
    menu.querySelector('summary').focus();
  }
});

const gallery = document.querySelector('[data-gallery]');
if (gallery) {
  const slides = [['workspace', '应用管理'], ['worklog', '工作日志'], ['shutdown', '定时关机']];
  const preview = gallery.querySelector('[data-preview]');
  gallery.querySelectorAll('[data-slide]').forEach(button => {
    button.addEventListener('click', () => {
      const [file, label] = slides[Number(button.dataset.slide)];
      const prefix = 'images/optimized/' + file;
      preview.src = prefix + '-large.webp';
      preview.alt = '小马办公' + label + '窗口';
      gallery.querySelector('[data-full]').href = preview.src;
      gallery.querySelector('[data-caption]').textContent = label + ' · v1.2.0 实拍';
      gallery.querySelectorAll('[data-slide]').forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    });
  });
}

const search = document.querySelector('[data-search]');
if (search) {
  const items = [...document.querySelectorAll('[data-search-item]')];
  const status = document.querySelector('[data-search-status]');
  function filter() {
    const query = search.value.trim().toLocaleLowerCase();
    let count = 0;
    for (const item of items) {
      item.hidden = !item.textContent.toLocaleLowerCase().includes(query);
      if (!item.hidden) count++;
    }
    if (status) status.textContent = query ? (count ? '找到 ' + count + ' 项结果' : '没有匹配结果，请换一个关键词。') : '';
  }
  search.addEventListener('input', filter);
  document.querySelectorAll('a[href^="#"]').forEach(link => link.addEventListener('click', () => {
    if (search.value) { search.value = ''; filter(); }
  }));
}

const copyCommand = document.querySelector('[data-copy]');
if (copyCommand) {
  copyCommand.hidden = false;
  copyCommand.addEventListener('click', async () => {
    const code = document.getElementById(copyCommand.dataset.copy);
    const status = document.querySelector('[data-copy-status]');
    try {
      await navigator.clipboard.writeText(code.textContent);
      status.textContent = '校验命令已复制。';
    } catch {
      const range = document.createRange();
      range.selectNodeContents(code);
      const selection = window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      status.textContent = '命令已选中，请使用系统复制操作。';
    }
  });
}
