const copyButton = document.querySelector('.proposal-copy');
if (copyButton && navigator.clipboard && window.isSecureContext) {
  const status = document.querySelector('.proposal-share-status');
  copyButton.hidden = false;
  copyButton.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(copyButton.dataset.url);
      status.textContent = 'Link copied.';
    } catch {
      status.textContent = 'Could not copy the link. Copy the address from your browser instead.';
    }
  });
}
