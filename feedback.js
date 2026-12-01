(() => {
  const form = document.getElementById('feedback-form');
  if (!form) return;

  const draft = document.getElementById('feedback-draft');
  const actions = document.getElementById('draft-actions');
  const status = document.getElementById('draft-status');
  const subject = document.getElementById('subject');
  const description = document.getElementById('description');
  const mail = document.getElementById('draft-email');
  document.getElementById('feedback-editor').hidden = false;

  form.addEventListener('input', event => {
    event.target.setCustomValidity('');
    actions.hidden = true;
    status.textContent = '';
    draft.value = '';
    mail.href = 'mailto:wintersjia@163.com';
  });

  form.addEventListener('submit', event => {
    event.preventDefault();
    for (const field of [subject, description]) {
      if (!field.value.trim()) {
        field.setCustomValidity('请填写文字内容。');
        field.reportValidity();
        return;
      }
    }
    const kind = document.getElementById('kind').value;
    const version = document.getElementById('software-version').value.trim();
    const os = document.getElementById('os-version').value.trim();
    const title = '【' + kind + '】' + subject.value.trim();
    const lines = [title, version && '软件版本：' + version, os && '操作系统：' + os].filter(Boolean);
    draft.value = [...lines, '', description.value.trim()].join('\n');

    const address = 'mailto:wintersjia@163.com?subject=' + encodeURIComponent(title);
    const message = address + '&body=' + encodeURIComponent(draft.value);
    const fitsMailLink = message.length <= 1800;
    mail.href = fitsMailLink ? message : address;
    actions.hidden = false;
    status.textContent = fitsMailLink
      ? '草稿已生成。请检查内容后自行发送。'
      : '正文较长，请先复制正文，再粘贴到邮件中。';
    document.getElementById('draft-heading').focus();
  });

  document.getElementById('copy-feedback').addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(draft.value);
      status.textContent = '反馈正文已复制。';
    } catch {
      draft.focus();
      draft.select();
      status.textContent = '浏览器无法自动复制，已选中正文，请使用系统复制操作。';
    }
  });
})();
